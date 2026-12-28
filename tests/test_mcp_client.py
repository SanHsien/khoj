"""Run khoj's MCP client against a real local server, so an SDK upgrade cannot rename fields unnoticed."""

import asyncio
import base64
import os
import sys

import pytest

from khoj.processor.tools.mcp import MCPClient

SERVER = '''
from mcp.server.mcpserver import Image, MCPServer

server = MCPServer("test")


@server.tool()
def greet(name: str) -> str:
    """Greet someone."""
    return f"hello {name}"


@server.tool()
def picture() -> Image:
    """Return a picture."""
    return Image(data=b"pixels", format="png")


server.run()
'''


@pytest.mark.parametrize("to_path", [lambda p: p.as_posix(), str], ids=["forward-slashes", "native-separators"])
def test_lists_and_runs_tools_of_a_local_python_server(tmp_path, monkeypatch, to_path):
    script = tmp_path / "server.py"
    script.write_text(SERVER, encoding="utf-8")
    # The client starts "python" from PATH; make that the interpreter that has the SDK.
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"])

    async def use_server():
        client = MCPClient("test", to_path(script))
        try:
            tools = {tool.name: tool for tool in await client.get_tools()}
            text = await client.run_tool("greet", {"name": "khoj"})
            image = await client.run_tool("picture", {})
        finally:
            await client.close()
        return tools, text, image

    tools, text, image = asyncio.run(asyncio.wait_for(use_server(), 60))

    assert tools["greet"].description == "Greet someone."
    # khoj/routers/research.py passes this schema on to the chat model.
    assert list(tools["greet"].input_schema["properties"]) == ["name"]
    assert text == ["hello khoj"]
    assert image == [{"data": base64.b64encode(b"pixels").decode(), "format": "image/png"}]
