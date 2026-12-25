"""Offline contract between khoj's Gemini adapters and the pinned google-genai SDK.

Why this exists: Dependabot bumps `google-genai` and the maintenance gate stays green
without touching the code that calls it. 2.x removed Imagen from the Gemini Developer
API (`generate_images` raises there), which no other check noticed.

How: AST-load the unchanged product function bodies (no Django/torch import) and replace
only the HTTP transport, so request serialization and response parsing run through the
actual SDK. Retry wrappers, credential loading, tracing and billing are out of scope.
No real credentials or model calls: external sockets are denied.

The SDK version is khoj's own pin (`pyproject.toml`), checked below. In the gate and CI
`KHOJ_REQUIRE_GENAI_CONTRACT=1`, so a missing SDK is a failure, never a skip; other
environments may skip. `tools/install_contract_deps.py` installs the pinned set.
"""

import ast
import asyncio
import base64
import importlib
import importlib.util
import io
import json
import logging
import os
import re
import socket
from copy import deepcopy
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from typing import Any

import pytest

REQUIRED = os.environ.get("KHOJ_REQUIRE_GENAI_CONTRACT") == "1"


def need(module):
    """Import a module; a missing one fails when the contract is required, else skips."""
    if REQUIRED:
        return importlib.import_module(module)
    return pytest.importorskip(module, reason="Product SDK is not part of this environment")


genai = need("google.genai")
httpx = need("httpx")
gtypes = need("google.genai.types")
# google-genai 3.x defaults to `httpx2` (pydantic's httpx fork) and only uses `httpx` when told to.
# The transport stub must cover every backend the SDK can pick, or requests leave the machine.
httpx2 = importlib.import_module("httpx2") if importlib.util.find_spec("httpx2") else None
Image = need("PIL.Image")
_credentials = need("google.auth.credentials")
AnonymousCredentials, Credentials = _credentials.AnonymousCredentials, _credentials.Credentials


@dataclass
class ChatMessage:
    """Stand-in for langchain_core's ChatMessage: the adapters only read these fields."""

    role: str
    content: Any
    additional_kwargs: dict = field(default_factory=dict)


ROOT = Path(__file__).resolve().parents[2] / "src/khoj"


PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"


def load_bodies(relative_path, names, namespace, all_functions=False):
    """Execute exact product bodies with deferred annotations and no decorators.

    `all_functions` also loads every function in the module, so a helper that product
    code starts calling (e.g. `get_usage_token_counts`) does not silently go missing
    from this harness; `names` still lists the classes and constants that must exist.
    """
    path = ROOT / relative_path
    tree = ast.parse(path.read_text(encoding="utf-8"))
    selected = []
    found = set()
    for node in tree.body:
        is_function = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        if (is_function and all_functions) or (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name in names
        ):
            node.decorator_list = []
            selected.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in names for target in node.targets
        ):
            selected.append(node)
            found.update(target.id for target in node.targets if isinstance(target, ast.Name))
    assert set(names) <= found, (relative_path, set(names) - found)
    future = ast.parse("from __future__ import annotations").body
    exec(compile(ast.Module(body=future + selected, type_ignores=[]), str(path), "exec"), namespace)


@pytest.fixture
def adapter(monkeypatch):
    socket_connect = socket.socket.connect

    def deny_network(sock, address):
        # Windows asyncio creates its internal wake-up pipe via loopback TCP.
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return socket_connect(sock, address)
        raise AssertionError("External network is forbidden by the SDK contract")

    monkeypatch.setattr(socket.socket, "connect", deny_network)
    for name in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI", "GOOGLE_CLOUD_PROJECT"):
        monkeypatch.delenv(name, raising=False)
    captured = []
    output = {"parts": [{"text": "offline answer"}]}

    def transport(request, response_cls):
        body = json.loads(request.content)
        captured.append((str(request.url), body))
        response = {
            "candidates": [{"content": {"role": "model", "parts": output["parts"]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 2, "candidatesTokenCount": 3},
        }
        if request.url.path.endswith(":predict"):
            response = {"predictions": [{"bytesBase64Encoded": output["image"], "mimeType": "image/png"}]}
        if "streamGenerateContent" in request.url.path:
            return response_cls(
                200, content=f"data: {json.dumps(response)}\n\n".encode(), headers={"content-type": "text/event-stream"}
            )
        return response_cls(200, json=response)

    def patch_backend(backend):
        """Route every client of one httpx-compatible backend through the stub transport."""
        sync_init, async_init = backend.Client.__init__, backend.AsyncClient.__init__

        def init_sync(self, *args, **kwargs):
            kwargs["transport"] = backend.MockTransport(lambda request: transport(request, backend.Response))
            sync_init(self, *args, **kwargs)

        def init_async(self, *args, **kwargs):
            kwargs["transport"] = backend.MockTransport(lambda request: transport(request, backend.Response))
            async_init(self, *args, **kwargs)

        monkeypatch.setattr(backend.Client, "__init__", init_sync)
        monkeypatch.setattr(backend.AsyncClient, "__init__", init_async)

    for backend in (httpx, httpx2):
        if backend is not None:
            patch_backend(backend)
    # With aiohttp installed (as in the product) the SDK streams through it, past the stub and out to the network.
    monkeypatch.setattr("google.genai._api_client.has_aiohttp", False, raising=False)
    namespace = dict(
        genai=genai,
        gtypes=gtypes,
        gerrors=genai.errors,
        httpx=httpx,
        httpx2=httpx2,
        json=json,
        logging=logging,
        os=os,
        deepcopy=deepcopy,
        perf_counter=perf_counter,
        io=io,
        Image=Image,
        Enum=Enum,
        logger=logging.getLogger(__name__),
        gemini_clients={},
        is_none_or_empty=lambda value: value is None or value == "",
        is_promptrace_enabled=lambda: False,
        get_chat_usage_metrics=lambda *a, **kw: {"offline": True},
        get_ai_api_info=lambda key, url: SimpleNamespace(api_key=key, region=None, project=None, credentials=None),
    )
    load_bodies("utils/helpers.py", {"get_gemini_client", "convert_image_to_webp", "ImageShape"}, namespace)
    load_bodies("processor/conversation/utils.py", {"ResponseWithThought", "ToolCall"}, namespace)
    load_bodies(
        "processor/conversation/google/utils.py",
        {
            "GeminiRetryableClientError",
            "SAFETY_SETTINGS",
            "MAX_OUTPUT_TOKENS_GEMINI",
            "THINKING_LEVELS",
        },
        namespace,
        all_functions=True,
    )
    yield namespace, captured, output
    for client in namespace["gemini_clients"].values():
        client.close()
        asyncio.run(client.aio.aclose())


def test_api_and_vertex_client_construction(adapter):
    namespace, _, _ = adapter
    api = namespace["get_gemini_client"]("synthetic-not-a-real-key")
    assert not api.vertexai
    api.close()
    namespace["get_ai_api_info"] = lambda key, url: SimpleNamespace(
        api_key=None, region="us-central1", project="synthetic-project", credentials=AnonymousCredentials()
    )
    vertex = namespace["get_gemini_client"](None)
    assert vertex.vertexai
    vertex.close()


@pytest.mark.parametrize("model,effort", [("gemini-2.5-flash", None), ("gemini-3-flash-preview", "low")])
def test_sync_completion_uses_actual_sdk(adapter, model, effort):
    namespace, captured, _ = adapter
    result = namespace["gemini_completion_with_backoff"](
        [ChatMessage(role="user", content="synthetic prompt")],
        "synthetic system",
        model,
        api_key="synthetic-not-a-real-key",
        effort=effort,
        tracer={},
    )
    assert result.text == "offline answer" and result.raw_content[0]["text"] == "offline answer"
    assert len(captured) == 1
    body = captured[0][1]
    assert body["contents"][0]["parts"][0]["text"] == "synthetic prompt"
    assert body["systemInstruction"]["parts"][0]["text"] == "synthetic system"
    assert body["generationConfig"]["maxOutputTokens"] == 20000
    assert body["generationConfig"]["thinkingConfig"] == (
        {"thinking_level": "LOW", "include_thoughts": True} if effort else {"include_thoughts": True}
    )


def test_async_stream_uses_actual_sdk(adapter):
    namespace, captured, output = adapter
    output["parts"] = [{"text": "synthetic thought", "thought": True}, {"text": "offline answer"}]

    async def collect():
        return [
            part
            async for part in namespace["gemini_chat_completion_with_backoff"](
                [ChatMessage(role="user", content="synthetic stream")],
                "gemini-2.5-flash",
                "synthetic-not-a-real-key",
                None,
                tracer={},
                effort="high",
            )
        ]

    chunks = asyncio.run(collect())
    assert [part.thought for part in chunks if part.thought] == ["synthetic thought"]
    assert "".join(part.text or "" for part in chunks) == "offline answer"
    assert len(captured) == 1 and "streamGenerateContent" in captured[0][0]
    assert captured[0][1]["generationConfig"]["thinkingConfig"] == {"thinking_level": "HIGH", "include_thoughts": True}


class StaticTokenCredentials(Credentials):
    """Valid credentials with a fake bearer token: no refresh, so no token endpoint call."""

    def __init__(self):
        super().__init__()
        self.token = "synthetic-not-a-real-token"

    def refresh(self, request):
        pass


def image_namespace(adapter):
    """One namespace per test, so exception classes raised and checked are the same objects."""
    if "_image_namespace" not in adapter[0]:
        namespace = dict(adapter[0])  # generate.py has its own format_messages_for_gemini
        load_bodies("processor/image/generate.py", {"UnsupportedImageModelError"}, namespace, all_functions=True)
        adapter[0]["_image_namespace"] = namespace
    return adapter[0]["_image_namespace"]


def run_image_product_path(adapter, model, config):
    """Call the unchanged `generate_image_with_google` body; returns (webp bytes, requests)."""
    _, captured, output = adapter
    namespace = image_namespace(adapter)
    png = io.BytesIO()
    Image.new("RGB", (1, 1), "white").save(png, "PNG")
    output["image"] = base64.b64encode(png.getvalue()).decode()
    output["parts"] = [{"inlineData": {"mimeType": "image/png", "data": output["image"]}}]
    image = namespace["generate_image_with_google"](
        "synthetic image",
        config,
        model,
        shape=namespace["ImageShape"].LANDSCAPE,
    )
    return image, captured


def assert_webp_pixel(image):
    with Image.open(io.BytesIO(image)) as decoded:
        assert decoded.format == "WEBP" and decoded.size == (1, 1)


# Names from https://ai.google.dev/gemini-api/docs/deprecations (Nano Banana models), plus
# the two the product recognised before: they must all take the generate_content path.
@pytest.mark.parametrize(
    "model",
    [
        "gemini-2.5-flash-image",
        "gemini-3-pro-image-preview",
        "gemini-3-pro-image",
        "gemini-3.1-flash-image",
        "gemini-nano-banana-2.1",
    ],
)
def test_gemini_image_models_use_generate_content(adapter, model):
    config = SimpleNamespace(api_key="synthetic-not-a-real-key")
    image, captured = run_image_product_path(adapter, model, config)
    assert_webp_pixel(image)
    assert len(captured) == 1
    url, body = captured[0]
    assert url.endswith(f"models/{model}:generateContent")
    assert body["generationConfig"]["responseModalities"] == ["IMAGE"]
    if model.startswith("gemini-3"):
        assert body["generationConfig"]["imageConfig"]["imageSize"] == "2K"


@pytest.mark.parametrize("backend", [httpx, httpx2], ids=["httpx", "httpx2"])
def test_timeouts_from_every_http_backend_are_retried(adapter, backend):
    """google-genai 3.x raises httpx2 errors by default; they must still be retried."""
    if backend is None:
        pytest.skip("httpx2 is not installed (google-genai < 3)")
    namespace, _, _ = adapter
    assert namespace["_is_retryable_error"](backend.ReadTimeout("synthetic timeout"))
    assert namespace["_is_retryable_error"](backend.ConnectError("synthetic network error"))
    assert not namespace["_is_retryable_error"](RuntimeError("synthetic"))


def test_imagen_with_api_key_fails_clearly_and_sends_nothing(adapter):
    """google-genai 2.x only implements generate_images for Vertex; Google shut Imagen
    down on the Gemini Developer API (2026-08-17). Fail with advice, not an SDK error."""
    config = SimpleNamespace(api_key="synthetic-not-a-real-key")
    with pytest.raises(ValueError, match="gemini-2.5-flash-image") as raised:
        run_image_product_path(adapter, "imagen-4.0-generate-001", config)
    assert adapter[1] == []
    # Fail fast: the retry predicate must not retry a model this client can never serve,
    # while a plain ValueError (e.g. the SDK's own validation errors) stays retryable.
    namespace = image_namespace(adapter)
    assert type(raised.value).__name__ == "UnsupportedImageModelError"
    assert not namespace["_is_retryable_image_error"](raised.value)
    assert namespace["_is_retryable_image_error"](ValueError("transient validation error"))


def test_imagen_on_vertex_still_uses_generate_images(adapter, monkeypatch):
    """Vertex users keep Imagen: the client comes from the environment, as upstream does."""
    import google.auth

    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "synthetic-project")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    monkeypatch.setattr(google.auth, "default", lambda *a, **kw: (StaticTokenCredentials(), "synthetic-project"))
    config = SimpleNamespace(api_key=None, ai_model_api=SimpleNamespace(api_key=None))
    image, captured = run_image_product_path(adapter, "imagen-4.0-generate-001", config)
    assert_webp_pixel(image)
    assert len(captured) == 1
    url, body = captured[0]
    assert "aiplatform.googleapis.com" in url and url.endswith("imagen-4.0-generate-001:predict")
    assert body["parameters"]["aspectRatio"] == "4:3"
    assert body["parameters"]["sampleCount"] == 1


def test_installed_sdk_is_the_version_khoj_pins():
    """The contract is only meaningful against the SDK khoj declares, not whatever is installed."""
    pinned = re.search(r'"google-genai\s*==\s*([^"\s]+)"', PYPROJECT.read_text(encoding="utf-8"))
    assert pinned, "pyproject.toml no longer pins google-genai exactly; update this contract"
    assert genai.__version__ == pinned.group(1), "run: python tools/install_contract_deps.py"


def collect_text_to_image(adapter, make_error):
    """Run the unchanged `text_to_image` with the Google call replaced by one raising `make_error(namespace)`."""
    import contextlib

    namespace = image_namespace(adapter)
    config = SimpleNamespace(model_name="imagen-4.0-generate-001", model_type="google")
    sentinel = type("ModelType", (), {"OPENAI": "openai", "REPLICATE": "replicate", "GOOGLE": "google"})

    async def get_config(user):
        return config

    async def better_prompt(*args, **kwargs):
        return {"description": "a cat", "shape": namespace["ImageShape"].SQUARE}

    def fail(*args, **kwargs):
        raise make_error(namespace)

    openai_stub = SimpleNamespace(
        OpenAIError=type("OpenAIError", (Exception,), {}),
        BadRequestError=type("BadRequestError", (Exception,), {}),
        APIConnectionError=type("APIConnectionError", (Exception,), {}),
    )
    namespace.update(
        openai=openai_stub,
        requests=__import__("requests"),
        timer=lambda *args, **kwargs: contextlib.nullcontext(),
        ConversationAdapters=SimpleNamespace(aget_user_text_to_image_model=get_config),
        TextToImageModelConfig=SimpleNamespace(ModelType=sentinel),
        generate_better_image_prompt=better_prompt,
        generate_image_with_google=fail,
        Intent=lambda **kwargs: None,
        ChatMessageModel=lambda **kwargs: None,
    )

    async def collect():
        return [
            item
            async for item in namespace["text_to_image"]("draw a cat", SimpleNamespace(uuid="u"), [], None, [], {})
            if isinstance(item, tuple)
        ]

    return namespace, asyncio.run(collect())


def test_text_to_image_reports_unsupported_model_as_400_with_advice(adapter):
    advice = "use gemini-2.5-flash-image instead"
    _, results = collect_text_to_image(adapter, lambda ns: ns["UnsupportedImageModelError"](advice))
    assert results == [(None, 400, advice)]


def test_text_to_image_keeps_unknown_error_for_a_plain_value_error(adapter):
    # Together with the 400 case above this proves the subclass branch is checked first:
    # the same ValueError family gives 500 here and 400 there.
    _, results = collect_text_to_image(adapter, lambda ns: ValueError("boom"))
    assert len(results) == 1 and results[0][0] is None and results[0][1] == 500
    assert "unknown error" in results[0][2]
