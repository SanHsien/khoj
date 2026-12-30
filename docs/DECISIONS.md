# 維護決策

## 2026-08-27：建立 Windows-first 維護型 fork

**決定**：fork `khoj-ai/khoj`，保留 GNU AGPL v3.0 與完整歷史。本線預設分支用 `main`；上游仍是 `master`。本線聚焦繁中文件、Windows 開發 gate、Windows CI，以及逐筆審查的上游追蹤。

**理由**：Khoj 已是可用的自託管第二大腦（本機文件、Ollama、Obsidian、Docker 一行啟動），符合重視隱私的筆記工作流。缺的是 Windows 11 上可重現的開發／驗收骨架，以及繁中入口。直接用上游 repo 難以長期記錄 fork 取捨。

**限制**：

- 不把 fork 包裝成原創專案，不移除原作者與官方連結。
- 不發佈 PyPI、GHCR、docs.khoj.dev、Obsidian 外掛或桌面安裝檔。
- 維護 gate 不安裝產品 ML 依賴。
- 上游更新必須逐筆審查。

## 2026-08-27：發佈 workflow 加上游 repo 閘門

**決定**：在 `pypi.yml`、`dockerize.yml`、`github_pages_deploy.yml`、`release.yml`、`desktop.yml`、`dockerize_telemetry_server.yml`、`run_evals.yml` 加上 `if: github.repository == 'khoj-ai/khoj'`。

**理由**：這些 workflow 聽 `master` 或 tag。本線雖改用 `main`，tag 或誤推 `master` 仍可能把套件發到 PyPI、把文件推到 `docs.khoj.dev`，或用本 fork 的 token 推 GHCR。閘門讓那些工作在本 fork 直接跳過。同步上游時若衝突，保留閘門。

## 2026-08-27：依賴新鮮度只看維護工具

**決定**：`tools/check_dependency_freshness.py` 只讀 `requirements-dev.txt`。`pyproject.toml` 的產品 pin 交給 Dependabot。

**理由**：上游有數十個精確 pin（torch、Django、transformers…）。每月拿它們對 PyPI 會永遠紅燈，報告會被忽略。Dependabot 已能對產品依賴開 PR；維護工具的地板檢查保持可讀。

## 2026-08-27：不啟用 Dependabot 自動合併

**決定**：Dependabot 只開 PR；CI 與人工讀 diff 通過後才合併。

**理由**：產品依賴會改 RAG 品質、Windows 安裝體積與授權面，不適合自動合併。

## 2026-08-27：維護工具宣告 pytest 9

**決定**：`requirements-dev.txt` 寫 `pytest>=9`。本機 gate 已在 Python 3.14 用 9.1.1 跑過 20 個測試。CI 矩陣最低 3.10，符合 pytest 9 的下限。

**理由**：第一次每月檢查對 `pytest>=8.3.0` 報 9.1.1 待審。這不是消音，是把已驗證的執行環境寫進相容性承諾。

## 2026-08-27：審查後只修 overlay 契約，不改產品預設

**決定**：全庫審查（`REVIEW.md`）修 gitignore、安全文件與契約測試。不改 `docker-compose.yml` 預設密碼／匿名模式／遙測，不改 `src/khoj` 的 `eval(`／`shell=True`。

**理由**：那些是上游 quickstart 與產品行為。本線改了會在每次 `upstream/master` 同步衝突，也會讓 docs.khoj.dev 的 Docker 步驟對不上。殘餘風險寫進 `SECURITY.md` 與 `REVIEW.md`。

## 2026-08-27：審查可修項改在本線 overlay，不回貢

**決定**：推翻上一則「不改 Compose／operator」的限制。本線硬化 `docker-compose.yml`（loopback、關匿名、關遙測、computer 走 profile）、UI-TARS 改 `ast.literal_eval`、operator 本機指令改 `bash -c`、產品 CI workflow 加上游 repo 閘門。不 pin 已閘門 workflow 的浮動 Action tag。不把產品 Python 上限改成 3.14。不回貢上游。

**理由**：維護者要求審查裡可修的都修，且先不考慮回貢。Compose 與 `src/khoj` 的 overlay 會在上游同步時衝突，合併時以本線硬化為準。

## 2026-08-27：日常直接推 main

**決定**：日常修改在本機跑 `tools\dev_check.ps1` 後直接推 `origin/main`。Dependabot 與外部貢獻仍走 PR，合併前讀 diff。

**理由**：對齊其他 SanHsien 維護 fork。產品測試仍在上游 `test.yml`；本線 gate 是維護骨架。

## 2026-08-29：上游檢查補上 PR 與 issue 兩個面向

**決定**：`check_upstream_updates.py` 補上以 `--state all` 收集上游 PR／issue 的邏輯，
`upstream-check.yml` 補 `GH_TOKEN: ${{ github.token }}`，新增 `tests/test_upstream_updates.py`。
Baseline 既有的水位不動。

**理由**：`docs/UPSTREAM.md` 早就寫著「四個面向都要看」，`upstream_baseline.json` 也記著
`reviewed_pr_through` 與 `reviewed_issue_through`——但**沒有任何程式讀那兩個欄位**，檢查器只比對
commit 水位。那兩個面向不是「查過沒發現」，是根本沒查，而每週的排程報告長得跟查過一樣綠。
這是艦隊層級的問題：24 個 fork 裡 21 個都這樣（`SanHsien/repo-fleet-ops` 的 `docs/INCIDENTS.md`
第十條）。參考實作是 `SanHsien/harness-guard`。

三個性質，缺一不可：

- **`--state all`**：只查 `open` 看不到「開了又關、沒有合併」的 PR，而那正是「上游拒收、但可能對
  本 fork 有價值」的一類——已合併的遲早會經由 commit 抵達，被關掉的永遠不會。
- **`gh` 失敗時回 `None` 不回 `[]`**，報告寫 `Not checked` 並 **fail closed**（exit 2）。
  「沒查到」和「沒有」在綠色報告裡長得一樣，只有一個是真的。
- **`GH_TOKEN`**：`gh` 在 Actions 裡沒有憑證就列舉不到，配上 fail closed 會讓紅燈的意思變成
  「檢查器壞了」而不是「上游有東西」。

**證據**：落地後實跑 `python tools/check_upstream_updates.py`，三個面向都印出水位與待辦數；
本 repo 的 gate 全綠。

**已知代價**：水位以上真的有東西時，每週的 upstream-check 會回 exit 1。那是它該做的事——先前的
綠燈不是「沒有待辦」，是沒有人看。

**觸發條件**：報告列出項目時逐筆讀 diff、把採用／略過理由寫進本檔，然後才推進 baseline 的水位。


## 2026-08-30：上游 PR #1417 採用（本 fork 實測重現），issue #1416 無可引用內容

PR 水位 1412 → 1417；issue 水位 1415 → 1416。

### 採用：`FileFilter.defilter()` 沒有清掉排除型檔案過濾器（上游 PR #1417）

**缺陷**：`defilter()` 只做一次 `re.sub(file_filter_regex, ...)`，而 `file_filter_regex` 帶
`(?<!-)` 前瞻否定，刻意不匹配 `-file:"..."`。結果排除型過濾器**整段留在查詢字串裡**送進搜尋，
過濾語法本身變成查詢詞。

**在本 fork 實測重現**（載入 `src/khoj/search_filter/file_filter.py` 這支真檔，只 stub 掉與本次
無關、會擋住 import 的 `anthropic` 與 `LRU`）：

| 輸入 | 修正前 | 修正後 |
| --- | --- | --- |
| `head -file:"file 1.org" tail` | `head -file:"file 1.org" tail` | `head tail` |
| `head file:"a.org" -file:"b.org" tail` | `head -file:"b.org" tail` | `head tail` |
| `head tail` | `head tail` | `head tail` |

`get_filter_terms()` 不受影響（仍回 `['a.org', '-file 1.org']`）。

**為什麼是真缺陷不是設計**：同一個 repo 的 `WordFilter.defilter` 本來就同時移除 required 與
blocked 兩種詞，`FileFilter` 只做一半是不一致。兩條 substitution 因為 `(?<!-)` 而彼此獨立，
順序無關。

**測試**：`tests/test_file_filter.py` 加一條涵蓋四種輸入。注意那份是**產品測試**，不在
`tools/dev_check.ps1` 的 fork gate（gate 只跑 `tools/tests`），而且本機缺 `anthropic` 跑不起來
——所以另外用上面那個載入真檔的方式實跑驗證過，不是只靠推理。

### 不引用：issue #1416

內容是**設定寫法說明**：自架 Khoj 要建兩筆 admin 資料（AI Model API 的 `api_base_url` 指到
`/v1` 根、Chat Model 的 `model_type` 選 `Openai`），並附一份 YAML 範例。沒有回報缺陷、也沒有
要求程式改動——是上游 admin UI 的使用說明。本 fork 沒有對應可引用的變更。

**觸發條件**：這個 issue 之後若轉成「某某設定組合在程式裡會壞」的缺陷回報，再重評。

## 2026-09-19：移除替上游收費服務廣告與外部付費導流

**決定**：全面清除非必要之上游商業收費服務宣傳與導流連結。

1. **文件層面（`README.md`、`README.en.md`）**：移除頂部「🔥 雲端試用（`app.khoj.dev`）」按鈕、內文推廣上游付費雲端的文案，以及推銷 Enterprise 收費商業方案（`khoj.dev/teams`）的章節，維持純粹的開源與自託管定位。
2. **首頁與介面層面（`src/khoj/interface/web/home/index.html`）**：移除首頁的 `Khoj Cloud` 宣傳橫幅、導覽列的 `Pricing` 連結，以及包含 Stripe 刷卡連結（`buy.stripe.com`）的定價方案區塊（Humanist / Futurist 付費卡片）。
3. **導覽選單（`src/interface/web/app/components/navMenu/navMenu.tsx`）**：移除導向 `https://khoj.dev/teams` 商業版頁面的選單項目與未使用的圖標引用。
4. **限額與客戶端提示（`src/khoj/routers/helpers.py`、`src/interface/desktop/`）**：將 API 請求超限或同步超額時誘導至 `https://app.khoj.dev/settings#subscription` 訂閱升級的文案，替換為中性的本機/伺服器容量與配額提示。

**理由**：本倉庫為純開源自託管的維護型 fork，自架用戶不應在本地或私有環境使用時看到替上游收費服務推廣、促銷定價或外連至 Stripe 付費的廣告內容。

## 2026-09-29：依賴安全升級

**已升級**（除 `esbuild` 為 0.x 破壞性小版升級外，都不跨主版）：

- 網頁：`next`／`eslint-config-next` 15.5.24，`bun run build` 通過。
- Obsidian 外掛：`esbuild` 0.14 → 0.25（`esbuild.config.mjs` 改用 `context().watch()`），
  resolutions 鎖 `undici ^7.29.1`、`dompurify ^3.4.13`、`brace-expansion ^2.1.2`；`yarn build` 通過。
- 桌面：`electron` 39.8.10，resolutions 鎖 `fast-uri ^3.1.6`、`brace-expansion ^1.1.18`、`builder-util-runtime ^9.7.0`、
  `js-yaml ^4.3.2`。只驗過 `electron-updater`、`js-yaml`、`minimatch` 可載入；Electron 本體未在本機實際啟動。
- 文件站：`yarn upgrade` 在既有範圍內刷新鎖檔，另鎖 `uuid ^11.1.1`（`sockjs` 只用 `v4()`）；`docusaurus build` 通過。
- Python：`mcp` 1.30.0、`soupsieve` 2.10（`uv lock --upgrade-package`）。`mcp` 已在隔離環境確認
  `processor/tools/mcp.py` 用到的 API 仍在。

resolutions 一律用 `^` 限在依賴方要求的主版內：`>=` 會把 `undici`、`brace-expansion` 拉到下一個
主版，建置照過，但執行期會壞。

**延後**（被 `pyproject.toml` 的固定版本或依賴上限擋住，上游也一樣）：

| 套件 | 現在 | 修補版 | 延後原因 |
| --- | --- | --- | --- |
| `torch` | 2.6.0（`== 2.6.0`） | 2.13.0；部分漏洞無修補版 | 跨 7 個小版且綁 `sentence-transformers == 3.4.1`，要實跑伺服器與 embedding 才能驗 |
| `transformers` | 4.53.3 | 5.10.0 | 主版升級；`sentence-transformers == 3.4.1` 要求 `transformers <5`，兩者要一起升 |
| `langchain`／`langchain-core`／`langchain-text-splitters` | 0.3.x | 1.x | 主版升級，`langchain-community == 0.3.31` 也要一起動 |
| `langsmith` | 0.8.5 | 0.8.18 | 本身只是小版更新，但要把 `websockets == 13.0` 升到 15；khoj 未直接使用 `langsmith`，漏洞在 `TracingMiddleware`。**2026-10-25 已解除**，見文末同日條目 |
| `extract-zip`（桌面） | 2.0.1 | 無修補版 | 只在 `electron` 安裝時使用 |

**觸發條件**：上游升這些版本、或能在本機用 Docker 實跑伺服器與 embedding 測試時，整組一起升。

## 2026-09-30：依賴 PR #18–#23 收尾

**已採用**：GitHub Actions 群組（#23，只改 workflow 版本）、`tzdata` 2026.4（#19，純時區資料）、
`stripe` 7.14、`twilio` 8.13、`pytest-django` 4.14、`email-validator` 2.3（#24、#27，小版，`uv.lock` 同步）、
`django` 5.2.17、`docx2txt` 0.9、`google-auth` 放寬到 `<2.59`（#45、#47、#48）、`pyjson5` 1.6.9、`psycopg2-binary` 2.9.13（#44、#41，補丁）、`beautifulsoup4`／`anyio` 範圍放寬（#38、#35）、`pytest-asyncio` 0.21.2（#34）、`einops` 0.8.2、`pytz` 放寬到 `<2027`（#33、#30）、
`apscheduler` 放寬到 `>=3.10,<3.12`（#20，`uv.lock` 同步到 3.11.3；3.11 不再依賴 `pytz`／`six`，
`pytz` 已在 `pyproject.toml` 直接宣告，並在隔離環境確認 `BackgroundScheduler`＋`CronTrigger` 可用）。
#19、#20 因 Dependabot 只改 `pyproject.toml`，不含 `uv.lock`，改為直接提交含鎖檔的版本。

**延後**：

| 套件 | 提案 | 延後原因 | 觸發條件 |
| --- | --- | --- | --- |
| `pyjson5` | 1.6.7 → 2.0.1（#22） | 主版升級，`processor` 解析 LLM 輸出用到，沒有產品測試覆蓋 | 有產品測試或本機實跑伺服器可驗 JSON5 解析 |
| `magika` | `~=0.5.1` → `<1.1.0`（#21） | 範圍放寬會納入 1.0.x，模型與執行期改版，檔案類型判斷行為可能變動 | 實跑檔案匯入並比對 1.x 偵測結果 |
| `gunicorn`／`stripe`／`twilio`／`pytest-asyncio`（`prod`／`dev` extras） | 22→26、7→15、8→9、0.21→1.4（#18） | 四個都是主版，`stripe`／`twilio` 只在託管服務路徑，`pytest-asyncio` 1.x 改變 event loop 設定；本 fork 不跑產品測試 | 逐一升級並在有產品測試環境驗證 |
| `pytest-asyncio` | 0.21.1 → 0.26.0（#24 內） | 0.23 起改 event loop 管理，上游 async 測試未在此驗證；其餘 #24 小版升級已採用 | 有產品測試環境時升級 |
| `anthropic` | 0.75 → 1.8（#28） | 主版，Anthropic 呼叫路徑無測試覆蓋 | 有產品測試或可實呼叫 API 驗證 |
| `resend` | 1.2 → 2.48（#26） | 主版，只在寄信路徑，無測試覆蓋 | 需要寄信功能時實測 |
| `django-unfold` | 0.42.0 → 0.81.0（#37） | 0.x 跨近 40 個小版，管理後台樣板與設定可能變動，無測試覆蓋 | 可實跑管理後台時 |
| `anthropic` | 0.75 → 0.125（#36） | 同上列，跨版過大且無測試覆蓋 | 同上 |
| `magika` | 0.5.1 → 0.6.x（#42，取代前述 1.x 提案） | 0.x 小版也換模型與輸出，檔案匯入判斷需比對 | 實跑檔案匯入並比對偵測結果 |
| `openai` | `<3` → `<4`（#39） | 範圍放寬納入 3.x 主版，無測試覆蓋 | 有產品測試時 |
| `torch`／`langchain-community` 等 | #43、#40 | 沿用 2026-09-29 延後項（torch、langchain 家族、langsmith），Dependabot 已加 `ignore` | 見 2026-09-29 觸發條件 |
| `markdownify` | `~=0.14.1` → `<1.3`（#50） | 範圍放寬納入 1.x 主版，HTML 轉 Markdown 輸出可能變動，無測試覆蓋 | 有產品測試時 |
| `cron-descriptor` | 1.4.3 → 2.1.0（#49） | 主版，與 `django-apscheduler == 0.7.0` 一起使用，需實跑排程頁 | 實跑排程管理頁時 |
| `websockets` | 13.0 → 16.1.1（#46） | 主版；與 2026-09-29 延後的 `langsmith` 同一組（`websockets == 13.0` 是刻意釘住），需一起驗證 | 隨 langsmith 升級一起處理。**2026-10-25 已解除**，見文末同日條目 |
| `django-phonenumber-field` | 7.3 → 8.5（#25） | 主版，與 Django 模型欄位／遷移有關，需實跑遷移驗證 | 可用 Docker 實跑伺服器與遷移時 |
| `sentence-transformers` | 3.4.1 → 6.1.0（#31） | 主版，與 `torch`／`transformers` 延後項綁在一起 | 隨 torch／transformers 一起升 |
| `markdown-it-py` | `~=3.0.0` → `<4.3`（#32） | 範圍放寬納入 4.x 主版，無測試覆蓋 | 有產品測試時 |
| `pgvector` | 0.2.4 → 0.5.0（#29） | 0.x 多個小版，向量型別與 psycopg2 介面可能變動，需實跑資料庫 | 可用 Docker 實跑 Postgres 時 |

Dependabot 已對上述主版加 `ignore`（`semver-major`），避免重複開 PR。

## 2026-09-30：上游審查（commit 無新增；PR 1417 → 1444；issue 1416 → 1439）

上游 `master` 仍在 `ae229ca`，無新提交。14 筆 PR 與 7 筆 issue 全部未合併（PR 皆 OPEN；issue 1422、1431 已關閉）。本 fork 不跑產品測試，只採用小而自成一體、能在本機驗證的修正。

### 採用（3 筆，皆為本 fork 檔案中實際存在的缺陷）

| PR | 變更 | 本 fork 證據 | 驗證 |
| --- | --- | --- | --- |
| #1443 | `api_chat.py`：`elif event_type == REFERENCES or METADATA or stream` 改為 `in (...)`（1 行） | `src/khoj/routers/api_chat.py` 原為 `== ChatEvent.REFERENCES or ChatEvent.METADATA or stream`，恆為真 | `py_compile` |
| #1444 | `helpers.py` `generate_summary_from_files`：`file_objects or []`、`send_status_func` 判空、例外分支 `yield result` 改 `yield response_log`（+5/-3） | 原檔例外分支 `yield result`，`result` 未綁定即 `UnboundLocalError`；`file_objects=None` 且有 `query_files` 時迭代 `None` | `py_compile` |
| #1441 | `helpers.py` grep 前處理移除 `\b`／`\B`（+4）與一筆測試 | Postgres 把 `\b` 當 backspace，`\bword\b` 永遠不匹配 | 抽出 `re.sub` 表達式實測：`\bsailing\b` → `sailing`、`a\Bb\d` → `ab\d`、`\\b` 不動；`py_compile` |

以 `gh pr diff` 套用（PR 尚未合併，無上游 SHA 可 `cherry-pick -x`）。#1441 的 Postgres 端到端測試在本 fork 不會執行。
觸發條件：上游合併後若內容有異，於下一輪對照。

### 採用待辦（adoption pending）

2026-11-08 已處理完，逐筆結果與實測證據見 2026-11-08 條目。

| 項目 | 結論 | 觸發條件 | 證據 |
| --- | --- | --- | --- |
| #1424（PDF 暫存檔在 Windows 無法重開，+114/-7） | 不採用：本 fork 已有等價修正（`87368053`，`pdf_to_entries.py` 的暫存檔 `delete=False` 並在重開前關閉） | 上游合併 #1424 且寫法與本線不同；或本線在 Windows 的 PDF 匯入再出現暫存檔無法重開 | 2026-11-08 實跑 PDF 匯入成功 |
| #1430（工具選擇 fallback 崩潰，+42/-4） | 已採用 | 上游合併後對照 diff，內容有異就在下一輪審查處理 | 2026-11-08 條目 |
| #1432（inline HTML 文字，+191/-7） | 已採用 | 同上 | 2026-11-08 條目 |
| #1440／#1437（markdown 標題無文字時卡住） | 已採用 | 同上 | 2026-11-08 條目 |
| #1442／#1439（operator 拿到最近對話輪次） | 已採用 | 同上 | 2026-11-08 條目 |

### 跟隨上游／不適用

| 項目 | 判斷 |
| --- | --- |
| #1418（Gandr TTS）、#1419／#1427（llmman、API Route 提供者命名）、#1425（Ollama 健康檢查）、#1435／#1434（Superfast Decision Gate，預設關閉） | follow-upstream：新功能或第三方服務整合，非缺陷修正 |
| #1426（搜尋查詢清理測試） | follow-upstream：僅新增上游測試 |
| issue #1421、#1422、#1431 | not-applicable：分析文章、新手詢問、社群指南（已關閉） |
| issue #1438 | 已由 #1441 採用 |

PR 水位 1417 → 1444；issue 水位 1416 → 1439。

## 2026-10-01：依賴安全升級與 Dependabot PR #54–#59 採用

PR #54（桌面 `axios` 1.20.0，修復 11 筆 Axios 漏洞）、PR #55（`pyjwt` 2.15.0，修復 11 筆 PyJWT 漏洞）、PR #56（`click <8.5.1`）已直接合併進 `main`。

**本提交採用**：
- Obsidian 外掛：resolutions 鎖定 `moment ^2.31.0`，修復 Alert #206 路徑周遊漏洞；`esbuild` production build 通過。
- Python 鎖檔（`uv.lock`）：
  - `urllib3` 2.7.0 → 2.8.0，修復 3 筆 urllib3 漏洞（Alert #230–#232）。
  - `virtualenv` 20.38.0 → 21.14.2，修復 Alert #242 與 #243。
  - `gitpython` 3.1.59 → 3.1.62，修復 Alert #236、#237、#238、#240。
- Python 生產相依（`pyproject.toml` 與 `uv.lock` 同步）：
  - PR #58（小版與修補版）：`schedule` 1.2.2、`pymupdf` 1.28.2、`authlib` 1.8.0、`itsdangerous` 2.2.0、`pgvector` 0.2.5、`lxml` 6.1.3、`websockets` 13.1、`cron-descriptor` 1.4.5。
  - PR #59：`e2b-code-interpreter` 範圍放寬至 `>=1.0,<2.11`。

**延後**：
- PR #60：`phonenumbers` 8.13.27 → 9.0.40（跨主版，受 `django-phonenumber-field == 7.3.0` 綁定，待後續整體 Django 欄位遷移驗證時一併評估）。

## 2026-10-03：修正 sentence-transformers 本機模型載入風險

PR #61 提議升至 5.6.0，雖符合 Dependabot 警報 #234、#235 標示的首個修補版本，但實測遭竄改的本機模型 `modules.json` 仍可在 `trust_remote_code=False` 下執行自訂 Python 模組。本 fork 因此改採 `sentence-transformers == 6.1.0`，並將 `transformers` 下限設為本輪實測的 5.18.0（排除 GHSA-29pf-2h5f-8g72 所述低於 5.3.0 的版本）；`torch == 2.6.0` 暫不變。

隔離 Python 3.12 環境的完整依賴安裝、Khoj 查詢／文件 embedding 與本機微型 reranker 均通過。Windows 維護 gate 使用系統 Python 3.14 執行，38 個測試通過。6.1.0 對相同惡意 `modules.json` 拋出 `ValueError`，未執行自訂模組。同步改用新版 `CrossEncoder` 的 `model_name_or_path` 與 `activation_fn` 參數。未跑需要 Postgres 與外部模型的完整 `tests/test_text_search.py`；其餘 `torch` 安全負債仍須另外處理。

Dependabot 對這兩個套件改為只延後下一個主版的一般版本 PR，安全更新仍可提出；不再封鎖目前 5.x／6.x 系列的修補版。

## 2026-10-03：採用低風險依賴更新

採用 Dependabot #66 的 `phonenumbers` 8.13.55，仍維持 8.x；#60 的 9.x 主版繼續延後。採用 #68 將 `google-auth` 允許上限從 `<2.59` 放寬到 `<2.60`，並在 `uv.lock` 鎖定 2.59.1。鎖檔檢查、Windows 維護 gate、隔離 Python 3.12 的電話號碼解析與 Google credential transport smoke 已通過；PR CI 另行確認。

## 2026-10-04：採用 google-genai 2.x

採用 Dependabot #67 的 `google-genai == 2.25.0`，並同步 `uv.lock` 所需的 Pydantic 2.13.5。Khoj 使用的 Gemini 對話、串流、圖片與 Vertex client 呼叫面已在隔離 Python 3.12 環境做離線 API smoke；Windows 維護 gate 與鎖檔檢查通過。未用真實 API key 呼叫 Gemini／Vertex，也未跑需要資料庫的完整產品測試。

## 2026-10-04：採用 langchain-core 1.x 安全修補

採用 Dependabot #71 的 `langchain-core 1.3.3`，涵蓋安全警報 #120、#121 的首個修補版；`uv.lock` 同步解析 `langchain 1.2.18` 與相關依賴。Windows 實測發現舊 PDF／DOCX loader 在暫存檔仍開啟時重新讀取會失敗，因此改為先關檔、讀完後刪檔。隔離 Python 3.12 的產品模組匯入、PDF／DOCX 擷取、鎖檔與 Windows gate 通過；未跑需要資料庫的完整產品測試。`langchain`／`langchain-core` 後續小版與修補版恢復 Dependabot 提案，其他 LangChain 家族主版仍逐項評估。

## 2026-10-04：採用 GitPython 3.2 與 google-genai 2.26

採用 Dependabot #75 的 GitPython 3.2 相容範圍及 #76 的 `google-genai == 2.26.0`，同步更新 `uv.lock`。GitPython 仍是開發依賴；google-genai 本輪更新後再次檢查 Khoj 使用的 SDK 呼叫面。兩筆變更合併驗收，以免宣告與鎖檔分離。

## 2026-10-04：採用 Torch 2.13 安全更新

採用 Dependabot #78 的 `torch == 2.13.0`，同步更新 `uv.lock` 的 Linux CUDA 13 相依與 `sympy`／`triton`。Windows Python 3.12 安裝官方 CPU wheel 後，`torch 2.13.0+cpu`、`sentence-transformers 6.1.0`、`transformers 5.18.0` 的相依檢查通過。

Dependabot 對 Torch 改為只延後下一個主版的一般版本 PR，允許 2.x 後續小版／修補版及安全更新提案。

Khoj 的 Django 初始化、預設 `thenlper/gte-small` embedding 查詢與文件向量化、預設 `mixedbread-ai/mxbai-rerank-xsmall-v1` reranker 推論均在 CPU 實測通過（384 維向量、兩筆文件與兩筆 rerank 分數）。Windows 維護 gate 38 個測試與鎖檔檢查通過。未跑需要 Postgres 的完整伺服器測試；Linux CUDA 路徑由鎖檔平台標記解析，未在本機 GPU 驗證。

## 2026-10-25：Dependabot 警示清理（前端、文件站、桌面、langchain 組）

- **`websockets` 解除釘版**：`== 13.1` 改 `>= 15.0, < 17`，鎖檔升到 16.1.1。這是 `langsmith`（警示 #130）、`langgraph-sdk`（#255）、`langchain`（#129）一起被擋住的根因：新版都要 `websockets >= 14／15`，2026-09-29 的延後項因此作廢。khoj 沒有直接 `import websockets`，只有 uvicorn 的 WebSocket 實作會用；實測鎖檔版本的 uvicorn 0.41.0／starlette 1.3.1／fastapi 0.138.0 搭 `websockets 16.1.1`，用 `--ws websockets` 起 `/ws` 端點，客戶端來回 echo 正常。
- `uv.lock`：`langchain` 1.4.7、`langchain-core` 1.7.0、`langgraph` 1.2.17、`langgraph-sdk` 0.4.9、`langsmith` 0.14.12、`certifi` 2026.10.23、`filelock`（Python 3.11 以上）4.2.4。`langchain-community == 0.3.31` 與 `langchain-text-splitters == 1.1.2` 維持；隔離 Python 3.12 環境匯入產品用到的 loader、splitter、`ChatMessage`、`PromptTemplate` 皆正常。
- **網頁介面**：`next` 15.5.28（critical #285、high #284）、`katex` ^0.18.2、`zod` ^4.6.6（high #350，3.x 沒有修補版）。zod 4 移除 `required_error` 與 `ZodError.errors`，改為 `error:` 與 `.issues`；`@hookform/resolvers` 3.10 不支援 zod 4，升 5.9.2。`bun run build` 通過；以 node 實測 zod 4 的必填訊息與 `issues` 路徑。
- **文件站**：`launch-editor` 2.14.2、`tinypool` 2.2.0（critical #249、#250）、`postcss-selector-parser` 7.1.7、`serialize-javascript` 7.1.4（皆以 resolutions 固定），`yarn build` 通過。`http-cache-semantics` 4.2.0 已是最新版、沒有修補版（#245），無法處理。
- **Obsidian**：`dompurify` 3.4.17（critical #283）、`source-map-js` 1.2.2，`yarn build` 通過。**桌面**：`follow-redirects` 1.16.1。
- `.github/dependabot.yml` 移除 `websockets >=14`、`langsmith >=0.8.6` 兩條 ignore，兩者的一般版本 PR 恢復。`uv.lock` 用 uv 0.13.5 產生（`revision = 5`）；`langsmith` 0.14 新帶入 `httpx2`／`httpcore2`（pydantic 維護的 httpx 分支）與 `truststore`，後者讓 langsmith 的 TLS 改用作業系統憑證庫。
- **刻意未處理**：(1) Pillow（約 50 筆，含 critical 5）修補版 13.0.0 需要 Python 3.11 以上，(2) `filelock` 在 Python 3.10 分支仍鎖 4.1.0（警示 #354、#362、#363），兩者都因 `requires-python = ">=3.10"` 與 Docker 映像使用 Python 3.10；觸發條件：維護者決定放棄 Python 3.10（3.10 於 2026-10 結束支援）。**(1)(2) 已於同日解除**，見文末「放棄 Python 3.10 支援」條目。(3) `http-cache-semantics` 4.2.0 已是最新、無修補版（#245）。(4) `bun.lock` 內 `mermaid` 自帶 `katex 0.16.38`，仍落在警示 #254 的範圍，該警示的 manifest 是 `package.json`（已升 0.18），實際打包仍含舊版 katex；觸發條件：mermaid 升級其 katex 依賴。
- **桌面程式 Electron 42**：實機啟動 `electron .`（獨立 user-data-dir）可開窗、載入設定，無伺服器時 API 404 為預期。發現 Node 24 已移除 `Dirent.path`，`processDirectory` 會在第一個檔案拋 `TypeError`；改用 `folder.path` 組路徑，並修掉 catch 內引用不存在的 `error`。

## 2026-10-25：上游審查（commit 無新增；PR 1444 → 1460；issue 1439 → 1446）

上游 `master` 仍在 `ae229ca`，沒有新提交。新增 PR #1445、#1447–#1460、issue #1446 全部讀過 diff（`--state all`），掃過藏碼特徵（超長行、`eval`／`new Function`、長 base64／hex）皆無命中。

| 項目 | 結論 | 本 fork 驗證／理由 |
| --- | --- | --- |
| #1452 Gemini 回應沒有 `usage_metadata` 會崩潰 | **採用**（直接採用上游 PR #1452 的 diff，含其測試 `tests/test_google_usage.py`；作者見上游 PR） | 本 fork `google/utils.py` 的兩處 `response.usage_metadata.prompt_token_count … if response else 0` 在 `usage_metadata` 為 `None`（被擋的提示）時會 `AttributeError`。抽成 `get_usage_token_counts()`，用真實 `google-genai 2.32.0` 型別跑 3 個案例（上游自帶的測試，有值、缺值補 0、無 metadata／`None`）通過，`py_compile` 通過 |
| #1456 網路搜尋的連線檢查 | **採用** | `is_internet_connected()` 的 `requests.head` 沒有逾時，又在 event loop 上同步執行；加 `timeout=5` 並改 `asyncio.to_thread`。兩處皆為單行，`py_compile` 通過；上游同 PR 的 `tests/test_web_search_connectivity.py`（+90 行，需 FastAPI 與資料庫 fixture）未帶入 |
| #1453 速率限制原子預留 | 不採用 | 只在啟用計費的多使用者託管環境才會被並行請求繞過；本 fork 是自架，觸發條件：開啟 billing 或對外多人使用 |
| #1454 限制研究模式並行工具呼叫 | 已於 2026-11-08 採用 | 見 2026-11-08 條目 |
| #1445 串流失敗時完整收尾 | 已於 2026-11-08 採用（含一處 fork 調整，不是上游內容） | 見 2026-11-08 條目 |
| #1455 自架環境顯示他人公開代理 | 延後 | 改變代理可見性，屬產品行為取捨；觸發條件：維護者要多人共用 |
| #1457、#1458 Emacs 搜尋顯示 | 不採用 | `khoj.el` 用戶端顯示細節，本 fork 不維護 Emacs 介面 |
| #1459 自架 SMTP 寄信 | 不採用 | 新功能（+343 行），本 fork 不寄信 |
| #1460 簡體中文 README | 不採用 | 本 fork 的 `README.md` 是繁體中文且有自己的結構 |
| #1448、#1449 README 連結與 Docker Compose 指令 | 不採用 | 只動上游英文文件，本 fork 的 README 另有維護 |
| #1447、#1450、#1451（已關閉）、issue #1446、#1439 | 無需處理 | 已關閉的文件／提供者新增；issue 為詢問或已在先前條目處理 |

水位：PR 1444 → 1460、issue 1439 → 1446。#1441、#1443、#1444 已在 2026-09-30 採用，未變動。

## 2026-10-25：放棄 Python 3.10 支援

**決定**：`requires-python` 從 `>=3.10, <3.13` 改為 `>=3.11, <3.13`；Docker 基底從 `ubuntu:jammy`（Python 3.10）改為 `ubuntu:noble`（Python 3.12）。

**理由**：
- Python 3.10 於 2026-10 結束支援。
- Pillow 的 50 筆警示（含 critical 5）修補版 13.0.0 需要 Python 3.11 以上；`filelock` 4.2.x（警示 #354、#362、#363）同樣需要 3.11 以上。不放棄 3.10，鎖檔的 3.10 分支就永遠停在有漏洞的版本。
- 上游 `khoj-ai/khoj` 目前仍是 `>=3.10`、Docker 仍用 `ubuntu:jammy`，沒有可對齊的版本；本 fork 先走一步，之後上游若升級再比對。

**變更**：`pyproject.toml`（`requires-python`、移除 3.10 classifier、`pillow >= 13.0.0`）、`uv.lock`（Pillow 13.0.0、`filelock` 4.2.4，移除只給 3.10 用的 `exceptiongroup`、`async-timeout`、`tomli` 與分版的 `networkx` 3.4.2、`platformdirs` 4.12.4）、`Dockerfile`／`prod.Dockerfile`（`ubuntu:noble`、site-packages 路徑改 `python3.12`、加 `PIP_BREAK_SYSTEM_PACKAGES=1`，因 Ubuntu 24.04 的系統 Python 受 PEP 668 限制）、CI 矩陣與 ruff `--target-version`、`test.yml`、`run_evals.yml`，以及文件中的版本說明。

**驗證**：Pillow 13.0.0 實測 `Image.open`、`ImageDraw.Draw`、WEBP 存取（產品只用到這些）；本機維護 gate 綠。新增 `docker-build-check.yml`（手動觸發，或推到 `verify/*` 分支時觸發），在 GitHub 上建置兩個 Dockerfile 並在映像內匯入 Pillow、websockets、langchain-core。本機沒有 Docker。**使用者影響**：已在 Python 3.10 部署的人要先升級 Python 或改用新映像。

## 2026-10-26：`http-cache-semantics` 警報維持公開，未以版本號假解

Dependabot Alert #245（GHSA-ch52-4w7c-c8xp／CVE-2026-93748）指向
`documentation/yarn.lock` 的 transitive runtime dependency：`got 12.6.1`
→ `cacheable-request 10.2.14` → `http-cache-semantics 4.2.0`。

**決定**：暫不把 `http-cache-semantics` 強制升到 npm registry 的 4.3.0，也不關閉警報。
2026-10-26 實查 GitHub Advisory 的 vulnerable range 仍為 `<= 4.2.0`，
`first_patched_version` 為空；雖然 4.3.0 已發布，4.2.0→4.3.0 的套件 source
diff 沒有修改 `max-stale` 判斷。用兩版各自的實際套件做最小 shared-cache
reproduction（含 `Set-Cookie` 與 `Cache-Control: max-stale=31536000`）都取得快取
回應。因此只靠版本已離開 Advisory range 無法證明修復，強制 resolution 只會掩蓋
尚未排除的跨使用者快取風險。

**限制與觸發條件**：這個依賴只在文件站的開發／建置 dependency chain，不是 Khoj
伺服器 runtime；上述重現僅驗證 library-level 行為，沒有證明 Khoj 真實服務存在跨使用者
快取洩漏。供應商明確確認修補版前仍保留為 open alert，後續依兩條路徑驗收：

1. **官方修補版**：對實際候選 `http-cache-semantics` 套件跑相同 reproduction，確認不再
   回傳該快取；再更新候選 lockfile，跑文件站 build 與 Windows 維護 gate。
2. **移除依賴鏈**：先產生候選 manifest 與 lockfile，再用 dependency graph 確認
   `http-cache-semantics` 已完全不存在；此路徑不要求載入已移除的套件跑 reproduction，之後跑
   文件站 build 與 Windows 維護 gate。

## 2026-10-26（續）：以 `update-notifier` resolution 移除 `http-cache-semantics` 依賴鏈（Alert #245）

上一條記錄的第 2 條驗收路徑（移除依賴鏈）實測可行，已執行。

**依賴圖**：`documentation/yarn.lock` 裡 `http-cache-semantics` 只有一條來路：
`@docusaurus/core 3.10.2` → `update-notifier ^6.0.2` → `latest-version 7` → `package-json 8.1.1`
→ `got 12.6.1` → `cacheable-request 10.2.14` → `http-cache-semantics 4.2.0`。
Docusaurus 3.10.2（npm `latest`）仍宣告 `update-notifier ^6.0.2`，無法靠升級 Docusaurus 解決。

**決定**：在 `documentation/package.json` 的 `resolutions` 加 `"update-notifier": "^7.3.1"`。
`update-notifier 7.3.1` → `latest-version 9` → `package-json 10.0.1`（改用 `ky`，不再用 `got`）。
這與 Docusaurus 4.0.0-canary 自己宣告的 `update-notifier ^7.3.1` 相同，不是自創組合；
`@docusaurus/core` 3.10.2 只在 `bin/beforeCli.mjs` 用它做版本更新提示。

**變更範圍**：`yarn.lock` 只動 `update-notifier` 子樹（`got`、`cacheable-request`、`http-cache-semantics`、
`@types/http-cache-semantics` 等移除；`boxen`、`configstore`、`dot-prop`、`ky` 等隨 `update-notifier` 7 更新）。
`grep -c http-cache-semantics documentation/yarn.lock` 為 0。

**驗證**：`yarn install --frozen-lockfile`（yarn 1.22.22）通過；`yarn build` 於 Node 26 完成並產出靜態檔
（exit 0）。沒有載入已移除的套件跑 reproduction，依上一條第 2 條路徑不需要。

**警示狀態**：#245 在這個變更推上 `main` 且 GitHub 重新掃描前仍是 open；不 dismiss，
推送後以 `gh api repos/SanHsien/khoj/dependabot/alerts/245` 查證是否自動轉為 fixed。

## 2026-10-27：深度掃描 fork 自有程式（維護工具、workflow、產品 overlay、文件站依賴）

只看 fork 自己加或改過的東西；上游原封不動的產品碼不在範圍。每個缺陷先寫在修前會失敗的重現測試。
`tools\dev_check.ps1` 全綠（71 項測試）。

**已修（重現測試都在 `tools/tests/`，每個都實跑過「修前紅、修後綠」）**

| 缺陷 | 輸入／情境 → 錯成什麼 | commit |
| --- | --- | --- |
| 遙測伺服器啟動即崩 | `src/telemetry/telemetry.py` 匯入 `khoj.utils.security`，但遙測映像只複製該目錄（`COPY telemetry.py /app/main.py`）→ `ModuleNotFoundError: khoj`。改為內嵌同一支函式，並測試「兩份行為一致」 | `5621f81d` |
| 自動化寄信內容變成字面 HTML | fork 開了 Jinja autoescape，但 `task.html` 印的 `result` 已被 `send_task_email` 轉成 HTML → 每封自動化信的內文顯示 `<p>…</p>` 原文。`result` 改 `\|safe`，`subject`／`query`／`name`／回饋文字仍跳脫。`jinja2` 進 `requirements-dev.txt` | `62cc7046` |
| `bootstrap_dev.ps1` 在 gate 失敗後仍宣告「維護環境可用」且 exit 0 | PowerShell 不會因原生指令的非零 exit code 停下；`& pwsh … dev_check.ps1` 沒檢查。三個原生步驟都補檢查並 `throw` | `44ead7de` |
| 上游檢查在沒有 `gh`／`git` 的機器上崩潰 | `subprocess.run` 對不存在的執行檔丟 `FileNotFoundError`，不是非零 exit code → 沒寫報告、exit 1（`--strict` 的「有待審」），不是 fail-closed 的 2。改為「Not checked」／`UpstreamCheckError`；順手補上 exit code 契約測試（2／1／0） | `461fd5d4` |
| 三支工具在管線／非 UTF-8 主控台輸出時崩潰 | stdout 被導向時 Windows 用 ANSI 碼頁；上游 PR 標題（emoji／CJK）、deferral 理由與 `check_links` 摘要（中文）在報告檔寫完**之後**的 `print` 拋 `UnicodeEncodeError`。三支各自在 `main` 開頭把 stdout 設為 `errors="replace"`，報告檔不受影響 | `816200ae`、`bf0bd10e`、`4a320d0b` |
| 依賴新鮮度的 deferral 比對不認 `_`／`.` | PyPI 視 `-_.` 為同一字元，查找卻只 `lower()` → `typing_extensions` 這種 key 對不上 `typing-extensions`，已審查的套件報告仍是紅燈。統一 PEP 503 正規化（deferral key、查找、重複過濾） | `6c730132` |
| 連結檢查漏看 `<a href>` | README 語言切換是 `<a href="README.en.md">`，壞了也綠 | `f40d58a5` |
| 連結檢查對 `[t](path "title")`、`<path> "title"` 誤報找不到；壞圖片重複列兩次 | 把標題當成路徑的一部分 | `f2965327` |
| 連結檢查把程式碼範例當成連結 | 反引號或 fenced code 裡寫的 `[text](path)`、`<a href>` 被報成找不到檔（寫這份說明時 gate 就被它擋下）。比對前先剝掉 code span／fence；連結文字本身是 code 的連結仍檢查 | `c3c1f128` |
| 連結檢查不看 `docs/` 新檔 | 清單是手寫的，新增文件要再改一次才會被檢查；改為列舉 `docs/*.md` | `43b14677` |

**補測試（沒有現存缺陷）**：`tools/tests/test_workflow_gates.py`——`test_fork_docs` 只確認閘門字串出現在檔案裡，
新增的 job 若沒有自己的 `if:` 仍會過；改成逐 job 檢查所有非 fork 自寫的 workflow（連同日後同步進來的新 workflow）。
刻意移除 `dockerize.yml` `manifest` 的閘門，偵測器會點名。

**已處理（維護者授權代決）：自動化信不放行原始 HTML**。`task.html` 的 `result` 標為安全後，渲染它的
`MarkdownIt()` 預設（commonmark）放行原始 HTML，模型輸出或網頁內容裡的 `<script>`、`<img src=…>` 追蹤圖片、
`<a href=javascript:…>` 會原樣進信。`send_task_email` 改用 `MarkdownIt("commonmark", {"html": False})`：原始 HTML 被跳脫成可讀文字，
Markdown 語法（粗體、清單、連結、`![]()` 圖片）照常渲染；markdown-it 本身不渲染 `javascript:` 連結。
取捨：模型若刻意輸出 HTML 標籤，信裡會看到標籤原文，不再渲染。重現測試在 `tools/tests/test_email_rendering.py`
（`markdown-it-py` 進 `requirements-dev.txt`，測試改用真的渲染器）。

**刻意不修（需維護者決定或超出範圍）**

- `documentation/package.json` 的 `"picomatch": ">=2.3.2"`（初始提交就有）讓所有 `picomatch@^2` 的依賴方解析到 4.0.7，
  正是 2026-09-29 條目警告過的 `>=` 風險；目前建置通過，改動風險大於收益。觸發條件：文件站建置壞掉，或下次動 resolutions 時改成 `^4`。
- `grep_files` 剝除 `\b` 的正規式遇到字元類 `[\b]x` 會留下 `[]x`（Postgres 報錯）；來自採用的上游 #1441，模型少寫這種式子。觸發條件：日誌出現。
- `generate_summary_from_files`（採用 #1444 的函式）目前沒有任何呼叫端，該修正沒有任何執行路徑覆蓋。觸發條件：上游接回呼叫端。
- 連結檢查仍不驗證 Windows 上的大小寫（Ubuntu 的 CI 會抓到）、也不解析 reference-style 連結。

**文件同步**：`FORK.md` 的 overlay 清單補齊（原本只列三項，實際還有日誌防護、Groq 主機比對、autoescape、暫存檔關檔等），
`docs/UPSTREAM.md` 寫明 `--strict` 的 exit 1／2 意義。

**驗證**：文件站 `yarn.lock` 以腳本檢查依賴閉包（2578 條依賴參照、0 條缺漏）；`update-notifier` 7.3.1 實際下載並比對
`@docusaurus/core` 3.10.2 的 `bin/beforeCli.mjs` 用到的成員（`config`、`check()`、`update`），都存在；`uv lock --check` 通過；
`CrossEncoder`／`predict` 的 `model_name_or_path`、`activation_fn` 在 `sentence-transformers` 6.2.0 的 wheel 內確認存在。

## 2026-10-28：上游審查（commit 無新增；PR 無新增；issue 1446 → 1461）

上游 `master` 仍在 `ae229ca`，PR 在 #1460 之後沒有新項目（`--state all`）。唯一的新項目是 issue #1461。

| 項目 | 結論 | 本 fork 驗證／理由 |
| --- | --- | --- |
| issue #1461 Debian 13 用 pip 安裝失敗（magika 不支援 Python 3.13） | 不處理（記觸發條件） | 本 fork 的 `pyproject.toml:10` 是 `requires-python = ">=3.11, <3.13"`，`pyproject.toml:47` 是 `magika ~= 0.5.1`，`uv.lock` 鎖 0.5.1；PyPI 上 magika 0.5.1 宣告 `>=3.8,<3.13`，0.6.3 起與最新 1.0.3 才是 `>=3.8`。所以 Debian 13 內建的 Python 3.13 在本 fork 一樣裝不起來，只是會在 `requires-python` 那一步就被擋下、錯誤訊息比上游清楚。要支援 3.13 必須把 magika 移到 0.6 以上，而產品碼直接用舊 API（`src/khoj/utils/helpers.py:58,138`、`src/khoj/processor/content/github/github_to_entries.py:18,160` 的 `Magika().identify_bytes(...).output.group`），屬於產品碼移植。issue 沒有附 diff，無程式可引用、無藏碼可掃。觸發條件：上游移植 magika，或維護者決定支援 Python 3.13 |

水位：issue 1446 → 1461。commit `ae229ca`、PR 1460 不變。

## 2026-10-28：Dependabot #105–#108（產品依賴範圍）

本線 `ci.yml` 只驗維護工具，PR 的綠燈不代表產品行為沒事，所以每筆在 Python 3.11 隔離環境對產品實際用到的路徑做了新舊版對照。

| PR | 結論 | 驗證 |
| --- | --- | --- |
| #105 `google-auth` `<2.62.0` → `<2.63.0` | **合併**（`001dcc2a`） | `service_account.Credentials.from_service_account_info`＋signer（`src/khoj/utils/helpers.py:1102`）在 2.59.1 與 2.62.0 都可用；`id_token.verify_oauth2_token`（`src/khoj/routers/auth.py:200,283`）簽章兩版相同 |
| #107 `e2b-code-interpreter` `<2.11` → `<2.12` | **合併**（`b0b2a4fc`） | `execute_e2b`（`src/khoj/processor/tools/run_code.py:232`）用到的 `AsyncSandbox.create`、`run_code`、`files.list/read/write` 簽章在 2.10.5 與 2.11.5 相同 |
| #108 `websockets` `<17` → `<18` | **合併**（`cd71c45a`） | 產品不直接 import；uvicorn 0.41.0＋FastAPI WebSocket 收發在 16.1.1 與 17.3 都正常 |
| #106 `pymupdf` `== 1.28.2` → `== 2.0` | **延後、關閉 PR** | `PyMuPDFLoader`（`src/khoj/processor/content/pdf/pdf_to_entries.py:108`）對同一份兩頁 PDF（含繁中）新舊版輸出相同；新增的 `pymupdf-layout`、`pymupdf4llm` 2.0 都是空殼套件，其他新相依原本就在 `uv.lock`，授權仍是 AGPL-3.0／Artifex 商業雙授權。**不升的原因是平台缺口**：2.0 只有 macOS arm64、manylinux x86_64／aarch64、win_amd64 的 wheel，少了 1.28.2 有的 macOS x86_64、musllinux x86_64、win32、win_arm64。`pyproject.toml` 是精確釘版，這些平台 `pip install khoj` 會被迫從 89 MB 原始碼編譯，而 `documentation/docs/get-started/setup.mdx:128` 把 Intel macOS 列為支援平台。Windows x64 與 Docker（`ubuntu:noble`）不受影響。記在 `.github/dependency-deferrals.json`（`deferredLatest` 2.0）；新鮮度檢查只讀 `requirements-dev.txt`，那筆不會自動過期，實際的重新追問是 Dependabot 對 2.0 之後的版本開新 PR。觸發：pymupdf 補齊 Intel macOS wheel，或 khoj 放棄 Intel macOS |

`uv.lock` 以 uv 0.13.6 `uv lock`（不升版）同步三個範圍（`4a91fac7`），鎖定版本不變（google-auth 2.59.1、e2b-code-interpreter 1.0.5、websockets 16.1.1），`revision` 維持 5。


## 2026-10-28：`deepmerge` 警報 #367 延後（無修補版，維持 open）

Dependabot Alert #367（GHSA-gcqx-w48m-w2h4／CVE-2026-93753，low）指向 `documentation/yarn.lock` 的 `deepmerge 4.3.1`
（`mergeObject()` 原型污染；vulnerable range `>= 4.2.0, <= 4.3.1`，`first_patched_version` 為空）。

**依賴圖**：唯一來路是 `@docusaurus/preset-classic` → `@docusaurus/plugin-svgr 3.10.2` → `@svgr/webpack ^8.1.0`
→ `@svgr/plugin-svgo 8.1.0` → `deepmerge ^4.3.1`。2026-10-28 實查 npm：`deepmerge` 最新版（`latest`）就是 4.3.1，
`@svgr/plugin-svgo`／`@svgr/webpack` 最新版仍是 8.1.0（`next` 是 6.0.0 alpha，更舊），所以沒有可升的修補版，也沒有可以
換掉的上游版本；用 `resolutions` 強制別的版本號只會掩蓋問題（沿用 2026-10-26 `http-cache-semantics` 的判準）。
`deepmerge` 在 `@svgr/plugin-svgo` 只用來合併建置時的 SVGO 設定，輸入是文件站自己的設定檔，不含外部使用者資料。

**決定**：不改任何程式或鎖檔，警報維持 open、不 dismiss。範圍是文件站建置期 dependency（不是 Khoj 伺服器 runtime），
嚴重度 low。若維護者之後決定 dismiss，建議理由為 `tolerable_risk`。
**最終決定（2026-11-08）**：維護者已授權代為決定。因無修補版、無可執行之修復動作，且僅為文件站建置期依賴、不接觸外部資料，依艦隊維護準則以 `tolerable_risk` dismiss 本告警，避免盤點雜訊。重新評估觸發條件見下方。

**重新評估觸發條件**（任一成立就重查）：

1. npm 出現 `deepmerge` > 4.3.1，或該 GHSA 的 `first_patched_version` 有值；
2. `@svgr/plugin-svgo` 發布不再依賴 `deepmerge` 的版本，或 Docusaurus 移除 `plugin-svgr`（可用 `grep -c deepmerge documentation/yarn.lock` 確認為 0）；
3. 文件站建置開始把外部／使用者提供的物件餵給 SVGO 設定合併。

**狀態更正**：先前記為延後的 #245（`http-cache-semantics`）已在 2026-10-26 15:35Z 轉為 fixed（`update-notifier` resolution，見上方條目），
目前 khoj 的 open Dependabot 警報只剩 #367。


## 2026-10-31：新增 Docker Compose smoke workflow

**決定**：新增 `.github/workflows/docker-compose-smoke.yml`，沿用 `docker-build-check.yml` 的手動 dispatch 或推送到 `verify/*` 分支的觸發方式。

**理由**：先前產品依賴升級、Python 3.10 → 3.11、`ubuntu:noble` 基底與 fork overlay 只有映像內 import 的靜態檢查證據，未曾自動化啟動完整 Khoj 伺服器與 Postgres 資料庫，導致多批上游 PR 修正卡在 adoption pending。新增 Compose smoke 讓 CI 能真實啟動 Postgres 與 Khoj 伺服器並自動驗證服務健康與管理員登入。

**驗證機制**：
1. 於 Ubuntu runner 以本地 Dockerfile 建置 `ghcr.io/khoj-ai/khoj:latest` 映像。
2. 執行 `docker compose up -d database server` 啟動 Postgres（pgvector）與 Khoj 伺服器容器。
3. 輪詢 `GET http://127.0.0.1:42110/api/health` 直至回傳 HTTP 200。
4. 以 Compose 預設管理員帳號（`username@example.com` / `password`）提交登入表單至 `/server/admin/login/`，驗證跟隨重定向後停在 `/server/admin/`、HTTP 200 且 cookie jar 有 `sessionid`（Compose 另疊 `compose.smoke.yml` 設 `KHOJ_NO_HTTPS=True`、`KHOJ_DOMAIN=127.0.0.1`，否則 CSRF cookie 帶 `Secure` 不會經 HTTP 送出）。
5. 任一步驟失敗即 exit 1 並印出容器日誌。
6. 本機 gate `tools\dev_check.ps1` 綠燈（更新 `tools/tests/test_workflow_gates.py` 納入 `FORK_OWN`）；GitHub 實測已成功：[run 41187490343](https://github.com/SanHsien/khoj/actions/runs/41187490343)（2026-10-31，HEAD `4d9cf94495f8246656f5ad733d759a2c76f8c181`，2026-11-02 補登）。日誌確認 `/api/health` 第 5 次取得 200、管理員登入回 200 並通過 session 與導向檢查，job conclusion 為 `success`。此證據涵蓋該 HEAD 的通用啟動／登入，不代表 adoption pending 修正的個別路徑已驗證，也不代表 Windows 本機已啟動產品。


## 2026-11-02：Dependency freshness 紅燈來源與維持宣告

**證據**：[run 41295250267](https://github.com/SanHsien/khoj/actions/runs/41295250267)（2026-11-01，HEAD `4d9cf94495f8246656f5ad733d759a2c76f8c181`）的宣告檢查沒有 `REVIEW UPDATE` 或 `CHECK FAILED`，`CHECKER_NEEDS_ATTENTION: false`。當時仍開啟的 Dependabot PR 是 #111（desktop `follow-redirects`）、#112（`joserfc`）、#113（documentation `joi`）、#114（`pyasn1`）；因此 `Include open Dependabot pull requests` 將 `needs_attention` 設為 true，最後 `Mark maintenance as required` exit 1。2026-11-02 重查另有 #115（開發依賴 `stripe`）、#116（production-minor-and-patch 群組），共 6 筆 open PR。

| 套件 | 宣告 | run 與本次 PyPI latest | 判定／處置 |
| --- | --- | --- | --- |
| `pytest` | `>=9` | `9.2.0` | OK；同一主版本符合既有下限精度，不調高相容性下限 |
| `ruff` | `>=0.16` | `0.17.3` | HELD；沿用行末理由：僅檢查 E9、F，CI 安裝最新版本，0.16.0 與 0.17.3 已有 lint 驗證 |
| `jinja2` | `>=3` | `3.1.6` | OK；同一主版本符合既有下限精度 |
| `markdown-it-py` | `>=3` | `4.2.0` | HELD；沿用行末理由：對齊產品 `~=3.0.0`，3.0.0／4.2.0 已有寄信渲染驗證，隨產品 pin 再調整 |

**決定與理由**：不改 `requirements-dev.txt`、不新增 deferral、不改 workflow，也不關閉或合併 PR。宣告檢查本身正常，不能靠抬高下限、無依據的延後或移除 PR 提醒掩蓋紅燈。上述 PR 涉及產品／客戶端依賴，各自仍需完整 diff 與使用路徑驗證；本次只授權宣告檢查與 smoke 證據補登，未進行這些產品升級。未審 PR 的後續工作統一列在 `ROADMAP.md`。

**本機驗證**：`python tools/check_dependency_freshness.py --strict` exit 0，四列依序為 OK／HELD／OK／HELD；沒有程式缺陷修正，因此無新增回歸測試或先紅後綠紀錄。遠端舊 run 仍為 failure，本機 exit 0 不等同整個 workflow 已轉綠。

## 2026-11-04：Dependabot 告警 minimatch 與 deepmerge 的處置

**證據**：2026-11-04 實查 open 告警 4 筆。

| 告警 | 套件／位置 | 關係 | 修補版 | 處置 |
| --- | --- | --- | --- | --- |
| #374 | `minimatch` 9.0.9，`src/interface/obsidian/yarn.lock` | 間接（`@typescript-eslint/typescript-estree`） | 11.0.1 | 已修：`package.json` 加 resolution `minimatch ^11.0.1`，並把 `brace-expansion` resolution 由 `^2.1.2` 改 `^5.0.12`（minimatch 11 需要 5.x 的具名 `expand`，2.x 會讓含大括號的 pattern 當掉）；lock 解析為 minimatch 11.0.4／brace-expansion 5.0.12。驗證：`npm run build` 通過，且 `minimatch("a.ts","*.{ts,js}")` 為 true（大括號 pattern 實測） |
| #373 | `minimatch` 3.1.5，`src/interface/desktop/yarn.lock` | 間接（`@todesktop/runtime`（desktop 的 `dependencies`）→ `del@6` → `rimraf@3` → `glob@7`，要求 `^3.1.1`） | 11.0.1 | 延後 |
| #370 | `minimatch` 3.1.5，`documentation/yarn.lock` | 間接（`serve-handler`，精確釘 `3.1.5`） | 11.0.1 | 延後 |
| #367 | `deepmerge` 4.3.1，`documentation/yarn.lock` | 間接 | 無（`>= 4.2.0, <= 4.3.1` 全受影響） | 延後 |

**決定與理由**：

- #373、#370：`glob@7` 要求 `minimatch ^3`，`serve-handler` 精確釘 `3.1.5`；minimatch 3 與 11 跨了 8 個主版本（含 CommonJS 匯出形式與 Node 版本下限變動），強制 resolution 沒有上游測試背書，且這兩條鏈在本 repo 沒有可驗證 11 相容的測試。#370 只在文件預覽工具鏈；#373 隨 desktop 的自動更新 runtime 出貨，但路徑是 runtime 內部用 `del` 清檔。漏洞是 glob pattern 放大造成的 DoS，需要攻擊者能控制 pattern；依依賴鏈判斷這些 pattern 由程式碼自己產生、不接外部輸入（未逐行審 `@todesktop/runtime`）。
- #367：上游尚無修補版，無法升級。
- 不用 `dismiss` 關閉告警，保持可見，等上游動作。

**觸發條件**：`@todesktop/runtime` 不再依賴 `del@6`，或 `del` 升到 8 以上（`del@7` 仍依賴 `rimraf@3`；`@todesktop/runtime` 2.1.4 仍要求 `del ^6.1.1`）（#373）；`serve-handler` 釋出不釘 `minimatch@3.1.5` 的版本（#370）；`deepmerge` 釋出 4.3.2 以上或有修補版（#367）。Dependabot 開新 PR 時依 AGENTS.md 流程審查。

## 2026-11-08：採用 adoption pending 上游 PR，並在 Windows 實跑伺服器驗證

`ROADMAP.md` 中期的 adoption pending 列涵蓋 7 筆上游 PR（#1424、#1430、#1432、#1440／#1437、#1442／#1439、#1445、#1454），上游 `master` 仍是 `ae229ca`，7 筆在 2026-11-08 查都是 OPEN、未合併，所以以 `gh pr diff` 套用，沒有上游 SHA 可 `cherry-pick -x`。結果：**採用 6 筆，#1424 不採用**。

### 驗證環境

- `uv sync --frozen --python 3.11 --extra dev`（Python 3.11.15，依 `uv.lock`：`pyarrow` 24.0.0、`tzdata` 2026.5、`pgserver` 0.1.4），環境放在 repo 外。
- `USE_EMBEDDED_DB=true`、匿名模式、port 42117，資料目錄在 repo 外。本機 Ollama：`smollm:135m` 跑 PDF 匯入與聊天；研究模式要工具呼叫，`smollm:135m` 回 `400 does not support tools`，改用 `qwen3:0.6b`。
- 重現步驟見 [`DEVELOPMENT.md`](DEVELOPMENT.md)「用內嵌 Postgres 在 Windows 跑伺服器」。
- 每筆都在複本裡把修正還原成 `944454b3` 的版本跑一次（紅），再放回修正跑一次（綠）。真實工作樹跑相關測試共 52 passed：`test_agents.py` 只跑 fallback 那 1 個測試（全檔有 11 個，其餘未跑）；`test_plaintext_to_entries.py`、`test_read_webpage.py`、`test_markdown_to_entries.py`、`test_conversation_utils.py`、`tests/unit/test_failed_chat_stream.py`、`test_research_limits.py` 整檔都跑。

### 逐筆結果

| PR | 結論 | 變更 | 先紅後綠 | 伺服器實跑 |
| --- | --- | --- | --- | --- |
| #1424 | 不採用 | 無。本 fork 的 `pdf_to_entries.py` 已有等價修正（`87368053`：暫存檔 `delete=False`，重開前先關閉） | 不適用 | `PUT /api/content` 傳 `singlepage.pdf`、`multipage.pdf` 回 200；log 顯示 `Converted 7 PDF entries`、`Added 13 pdf entries to database`；搜尋 `rice` 取回 PDF 原文 |
| #1430 | 採用 | `routers/helpers.py`：工具選擇失敗的 fallback 把 agent 的字串工具轉成 `ConversationCommand` | 紅：`test_tool_selection_fallback_returns_conversation_commands` 在 `assert all(isinstance(cmd, ConversationCommand) ...)` 失敗；綠：1 passed | 聊天的工具選擇路徑正常（`Selected Tools: default, image`）；fallback 分支只在模型回壞 JSON 時觸發，以單元測試為準 |
| #1432 | 採用 | `plaintext_to_entries.py` 新增 `html_to_text`（行內標籤留在同一行）；`online_search.py` 的 `read_webpage_at_url` 改用它，並如上游刪掉 `from markdownify import markdownify` | 紅：`test_html_inline_elements_stay_in_their_line`、`test_read_webpage_at_url_keeps_sentences_and_identifiers` 失敗（2 failed, 6 passed）；綠：8 passed | 上傳 `inline.html`（`<p>Read the <b>setup</b> guide ...`），回 200，搜尋取回 `Read the setup guide before you start.` 與 `Set MAX_TOKENS in your config_file.` 兩行完整句子 |
| #1440／#1437 | 採用 | `markdown_to_entries.py`：切分迴圈以條目內最深的標題層級為界，標題沒有文字（空 `#` 行）就不再無限迴圈；切不開時整段存成單一條目 | 紅：`test_extract_markdown_with_heading_markers_without_titles` 失敗，`AssertionError: Extracting markdown entries did not finish`（舊程式迴圈不收斂，測試用 10 秒逾時線程擋住；1 failed, 9 passed）；綠：10 passed | 上傳含 `####` 空標題與 `#<Tab>` 標題的 `empty-headings.md`，回 200，條目成功入庫並可搜尋 |
| #1442／#1439 | 採用 | `conversation/utils.py` 的 `construct_chat_history_for_operator`：先收齊再取最近 `n` 輪，不再取最舊的 | 紅：`test_keeps_most_recent_turns` 失敗（1 failed, 11 passed）；綠：12 passed | 需要 operator 環境（Playwright 未安裝），未實跑；以單元測試為準 |
| #1445 | 採用，含一處 fork 調整 | `api_chat.py`：回應生成與迭代包進 `try`，模型失敗時送錯誤訊息並補齊 `END_LLM_RESPONSE`、`END_RESPONSE`，`finally` 關閉 provider 與中斷監控 | 紅：16 failed, 2 passed；綠：18 passed | 非串流與串流各聊一次，都回 200；串流回應含 `start_llm_response`、`end_llm_response`、`usage`、`end_response` 各一個事件 |
| #1454 | 採用 | `research.py`：`apick_next_tool` 依剩餘迭代數截斷並行工具呼叫，`execute_tool` 限制單次 `read_webpage` 的網頁數 | 紅：3 failed（`...[0-5]`、`...[3-2]`、`test_read_webpage_reads_at_most_max_webpages_per_call`）；綠：3 passed | 以 `qwen3:0.6b` 跑 `/research`：同一輪模型要求 2 個並行工具（`semantic_search_files`、`regex_search_files`），都在剩餘迭代數內被接受；`semantic_search_files` 搜到兩份 PDF，`regex_search_files` 因模型亂寫參數失敗（見最後的觀察），回 200 並收尾 |

### #1445 的 fork 調整（不是上游內容）

`api_chat.py` 的 `send_event` 裡，這一行與上游 PR 不同：

```python
elif event_type in (ChatEvent.REFERENCES, ChatEvent.METADATA, ChatEvent.END_LLM_RESPONSE, ChatEvent.END_RESPONSE) or stream:
```

- 原因：上游 `master` 的條件寫成 `event_type == REFERENCES or METADATA or stream`，因為 `ChatEvent.METADATA` 恆為真，這個條件永遠成立，非串流模式也會送出所有事件。#1445 的測試 `stream=False` 案例因此期待收到 `END_RESPONSE`。本線在 2026-09-30 已用 #1443 把條件改成 `in (REFERENCES, METADATA)`，非串流時 `END_LLM_RESPONSE`、`END_RESPONSE` 就不再送出，那些測試會失敗。所以本線把兩個終端事件加進 tuple，保持上游原有的實際行為。
- 紅綠：拿掉兩個事件後 `tests/unit/test_failed_chat_stream.py` 8 failed, 10 passed（失敗的全是 `stream=False`）；放回後 18 passed。
- 觸發條件：上游合併 #1445 或 #1443 時，重新對照這一行。

### 不屬於這 7 筆 PR 的改動，逐項判定

| 項目 | 判定 | 理由與重現 |
| --- | --- | --- |
| `settings.py` 從 pgserver URI 取 host 與 port | **必要**，改成程式 `khoj.utils.embedded_db.connection_from_uri` | `pgserver` 在 Windows 沒有 Unix socket，聽 `127.0.0.1` 的隨機 TCP port。`944454b3` 的設定把 `DB_HOST` 設成資料目錄、`DB_PORT` 設成空字串，伺服器啟動即失敗：`OperationalError: Unix-domain socket path ".../pgdata/.s.PGSQL.5432" is too long (maximum 107 bytes)`。Linux／macOS 的 URI 沒有 host 與 port，行為不變。`tools/tests/test_embedded_db.py` 釘住兩種 URI，並用假的 Django、pgserver 執行 `settings.py`，確認 `USE_EMBEDDED_DB` 時會先補時區資料再啟動 pgserver，且 Django 拿到 `connection_from_uri` 的 host 與 port；還原成 `944454b3` 的 `settings.py` 時該測試轉紅 |
| 把 tzdata 複製進 `.venv` 的 pgserver | **必要**，改成啟動時自動做：`embedded_db.ensure_timezone_data` | `pgserver` 0.1.4 的 Windows wheel 沒有 `share/postgresql/timezone`，Django 每次連線的 `SET TIME ZONE 'UTC'` 失敗：`DataError: invalid value for parameter "TimeZone": "UTC"`。專案已依賴的 `tzdata` 套件有同樣編譯過的區域檔，缺目錄時複製過去，已有則不動。重現：刪掉該目錄再啟動，伺服器自動補齊並起得來。不再需要手動複製 |
| venv 裝 `pyarrow` 19.0.1 | **不必要**，不採用 | 鎖檔的 24.0.0 下，伺服器啟動、PDF 匯入、聊天、研究模式都正常 |
| `tools/pytest.ini` 加 `-p no:asyncio` | **不必要**，已還原 | 沒有這個旗標時 `pytest -c tools/pytest.ini tools/tests` 仍是 67 passed |

### 發現：`uv.lock` 與 `pyproject.toml` 不同步

`uv lock --check` 在 `944454b3` 就失敗：`pyproject.toml` 要求 `tzdata == 2026.6`、`stripe == 7.14.1`，鎖檔是 2026.5 與 7.14.0；`uv lock --dry-run` 還會連動 `torch`、`google-genai` 與 CUDA 套件。這次沒動鎖檔，環境用 `--frozen` 依現有鎖檔重建，所以驗證的是鎖檔版本，不是 `pyproject.toml` 的新版。已列入 `ROADMAP.md` 近期項目。

### 觀察（不在變更範圍）

研究模式實跑時，小模型把 `regex_search_files` 的參數寫成 `path_pattern`，log 出現 `TypeError: grep_files() got an unexpected keyword argument 'path_pattern'`。研究迴圈攔下並記錄，回應仍正常收尾；`grep_files` 這次沒有改。

## 2026-11-09：google-genai 契約測試改成真的會跑，並修 Google 圖片生成

**起因**：2026-10-15 被放棄的 Codex 任務（已關閉的 PR #85，google-genai 升版）留下未追蹤的 `tools/tests/test_google_genai_contract.py`。它用 `pytest.importorskip("google.genai")`，而維護 gate 不裝 google-genai，所以一旦提交就永遠被略過，只是裝飾。對 `main` 的 `google-genai == 2.34.0` 實跑有 4 個失敗，分兩類。

| 失敗 | 判定 | 證據 |
| --- | --- | --- |
| `test_sync_completion_uses_actual_sdk`×2、`test_async_stream_uses_actual_sdk`：`NameError: get_usage_token_counts` | **測試過期**，不是產品錯 | 採用上游 #1452 後產品多了 `get_usage_token_counts()`，測試用 AST 只載入名單內的函式，名單沒跟上。現在改成載入該模組所有函式，名單只留類別與常數 |
| `test_google_image_product_paths[imagen-4.0-generate-001]`：`ValueError: This method is only supported in Gemini Enterprise Agent Platform mode, not in Gemini Developer API mode.` | **產品錯**（API 金鑰模式） | SDK 2.34.0 `models.py` 的 `_generate_images` 在 `not self._api_client.vertexai` 時直接 raise，沒有 Developer API 分支；Google 的[停用表](https://ai.google.dev/gemini-api/docs/deprecations#imagen-models)列 `imagen-3.0-generate-002` 2025-11-10、`imagen-4.0-*-001` 2026-08-17 在 Gemini API 停用，建議換 Gemini 圖片模型。產品的 `generate_image_with_google` 一律 `genai.Client(api_key=...)`，所以 API 金鑰用戶選 Imagen 必失敗；`initialization.py` 的預設圖片模型還是 `imagen-3.0-generate-002` |

**產品修正（最小）**：`generate_image_with_google` 改用模型名分流：非 `imagen*` 一律走 `generate_content`（原本只認 `gemini-2.5-flash-image`、`gemini-3-pro-image-preview` 兩個寫死名稱，其餘包含停用表上現行的 `gemini-3-pro-image`、`gemini-3.1-flash-image`、`gemini-nano-banana-2.1` 都會掉進必失敗的 `generate_images`）；`imagen*` 在 `client.vertexai` 為真時照舊呼叫 `generate_images`，否則在送出任何請求前丟出 `UnsupportedImageModelError`（`ValueError` 子類）並建議 `gemini-2.5-flash-image`；重試判斷對它不重試，`text_to_image` 在通用 `ValueError` 分支之前攔下它，回 400 並帶出建議訊息。`is_multimodal_model` 改為「`gemini` 開頭且名稱含 `image` 或 `nano-banana`」。預設圖片模型改 `gemini-2.5-flash-image`。用戶端建立方式不動，所以靠環境變數 `GOOGLE_GENAI_USE_VERTEXAI` 的 Vertex 用戶行為與上游相同。

**契約測試**：`tools/install_contract_deps.py` 從 `pyproject.toml` 讀 `google-genai`／`google-auth`／`httpx`／`pillow` 的釘版安裝；`dev_check.ps1` 與 `ci.yml` 的 Ubuntu 矩陣在跑 pytest 前執行它，並設 `KHOJ_REQUIRE_GENAI_CONTRACT=1`（缺 SDK 失敗而非略過）；`tools/tests/test_contract_gate_wiring.py` 釘住這個接線。契約測試涵蓋對話、串流、五個 Gemini 圖片模型名、Imagen 在 API 金鑰模式（明確報錯且不送請求）與 Vertex 模式（`:predict`）。用 `ChatMessage` 的最小替身，不再為了測試安裝 langchain-core。紅綠：還原產品修正後該檔 4 failed（三個現行 Gemini 圖片模型名與 Imagen API 金鑰案例），套上後全數通過。Imagen API 金鑰案例丟 `UnsupportedImageModelError`（`ValueError` 子類）：重試判斷對它不重試（立即失敗），`text_to_image` 回 400 並帶出建議訊息，不再是重試 3 次後的 unknown error。

**未做**：Vertex 用戶若把服務帳戶設在 `ai_model_api`（以 googleapis 網址）而非環境變數，圖片路徑仍不支援，與上游一致，另列 `ROADMAP.md`。`uv.lock` 解析的是 `google-genai` 2.32.0、`pyproject.toml` 釘 2.34.0（既有的鎖檔不同步，見 2026-11-08 條目與 `ROADMAP.md`）；契約測試以 `pyproject.toml` 為準。無真實 Gemini 金鑰，沒有對線上 API 驗證。

## 2026-11-14：`uv.lock` 與 `pyproject.toml` 重新同步並在 Windows 實測伺服器

**做法**：`uv lock` 重新解析，`uv lock --check` 通過（Resolved 226 packages）。版本變動含 `tzdata` 2026.5→2026.6、`stripe` 7.14.0→7.14.1、`google-genai` 2.32.0→2.34.0（與 `pyproject.toml` 一致）、`torch` 2.14.1→2.15.0，以及連動的 CUDA 套件（`nvidia-*` 升級、新增 `nvidia-cuda-cccl`、移除 `nvidia-curand`）。

**實測**（依 [`DEVELOPMENT.md`](DEVELOPMENT.md)「用內嵌 Postgres 在 Windows 跑伺服器」，`uv sync --frozen --python 3.11 --extra dev`，venv 與資料目錄都在 repo 外；本機 Ollama `qwen3:0.6b`）：

- PDF 匯入：`PUT /api/content?t=pdf` 傳 `tests/data/pdf/singlepage.pdf`、`multipage.pdf` 回 200，log 有 `Converted 7 PDF entries`、`Added 13 pdf entries to database`。
- 聊天：`POST /api/chat`（`stream=false`）回 200 並有回覆，匯入後立刻送出也成功。
- 研究模式：`/research` 回 200 並收尾。模型以工具呼叫選了 `list_files` 2 次（`path=user_khoj_files`、`pattern=*`），第 2 次被判為重複呼叫而略過，結果是「Found 0 files」；最後一輪回「Failed to get results」，最終以文字回覆收尾。也就是說，工具呼叫的流程跑通了，但沒有找到內容；小模型的檢索品質與 2026-11-08 的觀察一樣不可靠。

**觀察（未重現）**：第一次啟動的伺服器上，第一個聊天請求在 PDF 匯入後 4 秒回了 500。log 只剩 asyncio 例外處理器在用 rich 印 traceback 時遇到 `RecursionError`，原始例外被吞掉。重啟後同樣的請求連續 4 次（含匯入後立刻送出）都是 200，無法重現，所以沒有改程式。再遇到時先設 `COLUMNS=300` 讓 rich 印出完整 traceback。

## 2026-11-14：dnspython 與 soupsieve 安全修補，Python 下限提到 3.11.5

**背景**：推送 `0d2f9ec6` 時 GitHub 列出 4 個 open Dependabot 告警，都在 `uv.lock`：dnspython #383（high，修補版 2.9.2）、soupsieve #380（high，descendant combinator 多項式時間 DoS，`< 4.0.0` 受影響）、#381、#382。都是 2026-11-13～14 才公告的新弱點，與鎖檔同步無關。

**做法**：`uv lock --upgrade-package dnspython --upgrade-package soupsieve` 後，dnspython 升到 2.9.2；soupsieve 卻分成兩份：Python `>= 3.11.5` 用 4.1，`< 3.11.5` 仍留 2.10（4.x 要求 Python 3.11.5 以上）。`pyproject.toml` 原本寫 `>=3.11`，只要 2.10 還在鎖檔，告警就會一直開著。

**決定**：`requires-python` 由 `>=3.11, <3.13` 改為 `>=3.11.5, <3.13`，重新鎖定後只剩 soupsieve 4.1。CI 矩陣與發版流程用的 3.11 都是最新修補版（`pypi.yml` 固定 3.11.12），3.11.0～3.11.4 是 2023 年以前的版本，提高下限沒有實際影響。

**驗證**：`uv lock --check` 通過；依新鎖檔重建環境（soupsieve 4.1、dnspython 2.9.2、bs4 4.15.0），`tests/test_plaintext_to_entries.py` 與 `tests/test_read_webpage.py` 共 8 passed；BeautifulSoup 的 CSS 選擇器（`div.a p`、`p.b`、`:not()`）與 lxml 文字擷取實跑結果正確。Dependabot PR #124（dnspython）會因 main 已更新而自動關閉。

## 2026-11-14：Dependabot #120、#122、#123 改在 main 上套用並重新鎖定

這三個 PR 只改 `pyproject.toml`（authlib 1.9.1→1.9.5、django 5.2.18→5.2.19、anyio 上限 `<4.16`→`<4.17`），沒有更新 `uv.lock`；直接合併會再次造成這次剛修好的鎖檔不同步。因此在 main 上照 PR 內容改 `pyproject.toml` 後 `uv lock`（鎖檔 authlib 1.9.5、django 5.2.19，anyio 解析版本不變），`uv lock --check` 通過。依新鎖檔重建環境後 `tests/unit`、`tests/test_plaintext_to_entries.py`、`tests/test_read_webpage.py` 共 26 passed，`tools/dev_check.ps1` 綠。PR 由 Dependabot 依 main 現況自動關閉。#121（pymupdf 2.1）照 `ROADMAP.md` 中期列「`pymupdf` 升 2.x」的觸發條件繼續延後，不合併。

## 2026-11-15：上游 PR #1464、#1465 分類

上游 `khoj-ai/khoj` 的 `master` 仍為 `ae229ca894c0b80ad84664afcfdde523b5e87057`。PR 水位由 #1460 推進至 #1465；issue 無新增，維持 #1461。水位代表已審查，不代表採用。

| PR | 結論 | 理由 | 重新審查條件 |
| --- | --- | --- | --- |
| [#1464](https://github.com/khoj-ai/khoj/pull/1464) 加密 PDF | **skip** | 已關閉、未合併（2026-11-08 作者自行關閉，留言「Closing PR opened in error」；內文的「Fixes #1204」指向的是無關的「索引與搜尋時排除檔案」issue）；審查 head `ad310fbef371ec60083713369b4ac0a75a2175ce` 的完整四檔 diff。新增的 `document_processor.py` 依賴 SQLModel Session、本線不存在的 `Document`／`ProcessingStatus` 與 `file_to_entries`；新增 `text_extractor.py` 使用 pypdf，未接入現行 `PdfToEntries`／PyMuPDFLoader 上傳路徑。現行 `extract_text` 已捕捉解析例外並回傳空清單，不能由此 PR 推定本線也有 PROCESSING 狀態卡住的缺陷：`src/khoj`、`pyproject.toml` grep 不到 `sqlmodel`、`ProcessingStatus`、`file_to_entries`、`pypdf`；2026-11-15 以本線釘住的 `pymupdf 1.28.2`＋`langchain-community 0.3.31` 對 AES-256 加使用者密碼的 PDF 實跑 `PyMuPDFLoader(...).load()`，丟出 `TypeError: 'NoneType' object is not iterable`，正落在 `extract_text` 的 `except Exception`，結果是該檔記警告、不索引，其他檔照常處理（未啟動伺服器走完整上傳流程）。已知的不足是使用者只在伺服器日誌看得到原因，介面不會說明這份 PDF 因加密被略過；這不是此 PR 修的東西。不移植未接線且不相容的處理器，也不新增 SQLModel 依賴。 | 上游提供接入實際 PyMuPDF 上傳路徑的修訂，或本線重現加密 PDF 導致整批上傳失敗／狀態卡住，或維護者要在介面上看到「因加密被略過」的提示時，以該路徑的失敗測試重新評估。 |
| [#1465](https://github.com/khoj-ai/khoj/pull/1465) Outcrawl 搜尋與網頁讀取 | **defer** | 審查 head `80a453d6c0a4e0580d770ce5f40f0eaec25e643e` 的完整八檔 diff。透過 `OUTCRAWL_API_KEY` 的 Bearer 金鑰呼叫第三方雲端 `/v1/search`、`/v1/scrape`，並新增 WebScraper 選項、migration 0100、環境設定與文件；PR 在 2026-11-15 仍為 OPEN、未合併，作者自述任職於 Outcrawl。金鑰是必要的（未設 `OUTCRAWL_API_KEY` 時整段不啟用），但不一定要付費：PR 文件寫免費方案每月 1,000 credits，此額度未另行查證。屬新供應商功能、非缺陷修正，沿用 2026-09-30 對第三方服務整合的 follow-upstream 分類（2026-10-25 對新功能 #1459 與提供者新增也未採用），保留現有搜尋與直接讀網頁路徑。 | 上游合併進 master 後隨同步重新審查，或本線明確需要此供應商並具備金鑰、資料傳送範圍與配額驗收條件時再評估。 |

## 2026-11-17：Dependabot #125、#126、#127 改在 main 上套用並重新鎖定

**決定**：#125（`sentence-transformers` 6.3.0）、#127（`click < 8.5.2`）、#126（`google-genai` 3.3.0）都手動改 `pyproject.toml` 並 `uv lock`，不合併 PR（Dependabot 不更新 `uv.lock`）。

**#126 根因**：google-genai 3.x 預設改用 `httpx2`（pydantic 維護的 httpx 分支），不再是 `httpx`。(1) 契約測試只替換 `httpx` 的 transport，請求直接連外，被網路禁令擋下，造成 CI 5 項紅燈；(2) 產品 `_is_retryable_error` 只認 `httpx` 的逾時／網路例外，改版後 `httpx2` 例外不會被重試。**處置**：測試同時替換兩個後端；產品改成兩個後端的例外都重試，並加 `test_timeouts_from_every_http_backend_are_retried`（對舊碼會失敗）。

**驗證**：`uv lock --check`、`tools\dev_check.ps1`（以 3.3.0 跑契約測試）通過。未用真實 API 金鑰呼叫 Gemini／Vertex，也未跑需要資料庫的產品測試。

## 2026-11-21：上游 PR #1469–#1475、issue #1473–#1474 分類

上游 `khoj-ai/khoj` 的 `master` 仍為 `ae229ca894c0b80ad84664afcfdde523b5e87057`（無新提交）。PR 水位由 #1465 推進至 #1475、issue 水位由 #1461 推進至 #1474；所有項目 2026-11-21 查皆為 OPEN、未合併，逐筆讀完整 diff。水位代表已審查，不代表採用。結果：**adopt 1（部分重做）、skip 5**。

| 項目 | 結論 | 理由 | 重新審查條件 |
| --- | --- | --- | --- |
| [#1470](https://github.com/khoj-ai/khoj/pull/1470) 聊天費用的快取讀取、思考 token 與新模型 | **adopt（部分重做，不含 `llm-prices`）** | 審查 head `430ef144ca096681e06b702e32ea2f8e342f1339` 的完整七檔 diff。本線確實有這些缺陷：Gemini 的快取價格放在 `cache_read_tokens` 鍵，`get_cost_of_chat_message` 只讀 `cache_read`，快取讀取一律算 $0；Gemini 思考 token 沒有 `thought` 價格，一律 $0；`gemini-2.0-flash-lite` 輸入價寫成 0.0075（少一位）；Claude Opus 4.5 快取讀取 1.50（應為 0.50）、Haiku 4.5 快取讀寫 0.08／1.0（應為 0.10／1.25）；Gemini 與 OpenAI 相容 chat completions 的 prompt token 已含快取 token，又另計 cache read（Responses API 同步路徑本來就扣掉，兩條路徑不一致）；Gemini 串流路徑丟掉 cache read。**不採用**的部分：新增執行期依賴 `llm-prices`（PR 作者自述是該套件維護者），把價格來源交給第三方套件屬供應鏈與產品面擴大，不符本線「只採用能在本機驗證的缺陷修正」；新模型（gpt-5.1、claude-sonnet-4-6 等）因此仍算 $0，與現況相同。費用只進 usage 事件、`chat_metadata` 與日誌，不影響計費或限流。 | 上游合併 #1470 後隨同步對照，本線的 `get_chat_completion_usage_token_counts` 與價格表會衝突，以上游為準重新評估；或本線需要新模型的費用數字時再考慮補價格表。 |
| [#1469](https://github.com/khoj-ai/khoj/pull/1469) Ollama 文件連結 | **skip** | 只改 `documentation/docs/advanced/ollama.mdx` 一個外部連結（+1/−1）。`documentation/` 是上游部署的產品文件站，本線「行為變更才動」，沿用 #1448、#1449 只動上游文件不採用的分類。 | 上游合併進 `master` 後隨同步進來。 |
| [#1471](https://github.com/khoj-ai/khoj/pull/1471) 隱私頁錯字與遙測程式連結 | **skip** | 只改 `documentation/docs/get-started/privacy-security.md`（+2/−2：錯字與 `helpers.py` 行號錨點），理由同 #1469。 | 同上。 |
| [#1475](https://github.com/khoj-ai/khoj/pull/1475) Rapid-MLX 設定文件 | **skip** | 新增 `documentation/docs/advanced/rapid-mlx.md`（+51）與 `use-openai-proxy.md` 一個連結；只適用 Apple Silicon，作者自述是 Rapid-MLX 維護者，本線是 Windows-first、不維護文件站。走現有 OpenAI 相容路徑，無程式變更。 | 上游合併進 `master` 後隨同步進來。 |
| issue [#1474](https://github.com/khoj-ai/khoj/issues/1474) Rapid-MLX 設定文件提案 | **skip** | #1475 的提案 issue，無程式變更，處置同 #1475。 | 同 #1475。 |
| issue [#1473](https://github.com/khoj-ai/khoj/issues/1473) Webz.io 新聞搜尋 | **skip** | 新增需 `WEBZ_API_TOKEN` 的第三方搜尋服務的功能請求，沒有附程式；沿用 #1465 與 2026-09-30 對第三方服務整合不採用的分類。 | 上游出現實作並合併進 `master`，或本線明確需要新聞搜尋並具備金鑰、資料傳送範圍與配額驗收條件時。 |

### #1470 的本線重做

- `utils/constants.py`：Gemini 三筆快取價格改用 `cache_read` 鍵；`gemini-2.0-flash-lite` 輸入 0.075；Opus 4.5 快取讀取 0.50、Haiku 4.5 快取讀寫 0.10／1.25（與 PR 測試引用的供應商價目一致）。
- `utils/helpers.py`：`thought` 沒有獨立價格時以 `output` 價格計（只有 Gemini 轉接層傳 `thought_tokens`；OpenAI 已把 reasoning token 併入 output、Anthropic 不傳，所以不會重算）。
- `google/utils.py`：`get_usage_token_counts` 回傳的 input 扣掉 `cached_content_token_count`；串流路徑把 cache read 傳進費用計算。
- `openai/utils.py`：新增 `get_chat_completion_usage_token_counts`，兩條 chat completions 路徑共用（input 扣掉快取、`cached_tokens`／`reasoning_tokens` 為 null 時當 0）。PR 是在兩處各自 inline 修改；本線抽成函式是為了能在維護 gate 裡測，這是與上游的寫法差異。
- 本線額外發現並一起修（不是 PR 內容）：Responses API 串流路徑 `responses_chat_completion_with_backoff` 完全沒算 cache read，改成與同步路徑相同（扣掉 `input_tokens_details.cached_tokens` 並傳入）。這段沒有單元測試，只有 `py_compile` 與 ruff。

**先紅後綠**：新增 `tools/tests/test_chat_cost.py`（AST 載入產品函式，不需 Django、torch 或供應商 SDK，所以在 `dev_check` 與 CI 都會跑）。修正前 6 failed、1 passed（`test_unknown_and_local_models_cost_nothing` 是回歸護欄，新舊都過）；修正後 7 passed。產品測試 `tests/test_google_usage.py` 的期望值同步改為扣掉快取後的 input（`(8, 5, 3, 2)`），但這份測試需要完整產品環境，本輪**未執行**。未用真實金鑰呼叫任何供應商，也未啟動伺服器看 usage 事件。

**依賴**：未新增依賴，`pyproject.toml`、`uv.lock` 未變動，`uv lock --check` 通過。

## 2026-11-22：上游 PR #1476、#1477 分類

上游 `khoj-ai/khoj` 的 `master` 仍為 `ae229ca894c0b80ad84664afcfdde523b5e87057`（無新提交）。PR 水位由 #1475 推進至 #1477；issue 無新增，維持 #1474。兩筆 2026-11-22 查皆為 OPEN、未合併、無 review，逐筆讀完整 diff；拒收條件（混淆、`eval`、長 base64、`curl | sh`、新網路端點或遙測）皆未命中。水位代表已審查，不代表採用。結果：**defer 1（列入 `monitored`）、skip 1**。

| 項目 | 結論 | 理由 | 重新審查條件 |
| --- | --- | --- | --- |
| [#1476](https://github.com/khoj-ai/khoj/pull/1476) FilesMenu 重新掛載與過期的檔案請求 | **defer（monitored）** | 審查 head `6c74bfbd564054fec635600294cbd6bfe4c06ffa` 的完整兩檔 diff（+130/−97）。(1) `allConversations.tsx` 把定義在 `FilesMenu()` 內的 `FilesMenuCommandBox` 提到模組層並改用 props；本線同一處（第 264 行）確實是每次 render 產生新的元件身分，切換檔案過濾時 `<CommandInput>` 會被卸載重掛、搜尋字串與焦點消失。(2) `search/page.tsx` 為 `fetchFiles`／`fetchSpecificFile` 加 `AbortSignal`，effect cleanup 時中止，避免較慢的舊回應覆蓋目前的預覽或清單；只對既有的 `api/content/files`、`/api/content/file` 請求加 `signal`，沒有新端點、新依賴。判斷是範圍小、讀起來正確且與本線相關的修正（靜態閱讀，未 build、未在瀏覽器重現）。但 PR 仍 OPEN、無維護者 review，CI 只有 GitGuardian；依慣例未合併的 PR 不先行移植，本輪不 cherry-pick。已在 `tools/upstream_baseline.json` 的 `monitored` 釘住 head 與 `open` 狀態，head 變動或關閉／合併時檢查器會再報。 | 檢查器回報 `monitored` 漂移（head 變動、合併或關閉）時重讀；合併進 `master` 後隨同步進來。或本線使用者實際遇到搜尋字串被清掉／預覽被舊回應覆蓋時，先在瀏覽器重現、再以該 head 為準移植並 build 驗證。 |
| [#1477](https://github.com/khoj-ai/khoj/pull/1477) 多語文件改建議多語 reranker | **skip** | 審查 head `0c986ceaee8f924042d99a26e36812c7455f3059`；只改 `documentation/docs/advanced/support-multilingual-docs.md` 一行（+1/−1），把 `cross_encoder` 的建議由 `mixedbread-ai/mxbai-rerank-xsmall-v1` 換成 `syntriq/lupe-multilingual-reranker-small` 或 `BAAI/bge-reranker-v2-m3`。作者自述是 Lupe 的訓練者；模型的語言數與參數量未另行查證。只動上游文件站、無程式變更，新增的只是文件裡兩個 Hugging Face 連結；沿用 #1469、#1471、#1475 只動上游文件不採用的分類。 | 上游合併進 `master` 後隨同步進來。 |

## 2026-11-22：FastAPI 加 Host 標頭檢查（防 DNS rebinding）

**問題**：FastAPI（埠 42110）沒有 Host 檢查，Django 的 `ALLOWED_HOSTS` 只管 Django 那一半。`--anonymous-mode` 沒有登入，DNS rebinding 網頁可讀寫全部資料並耗用模型額度；預設需登入時風險低。本線 Compose 已關匿名模式。

**做法**：`main.py` 最外層加 Starlette `TrustedHostMiddleware`（`www_redirect=False`）。主機清單在 `khoj/utils/security.py::trusted_hosts`：loopback 三名、`testserver`（TestClient 用，不是可解析名稱，rebinding 頁送不出）、`KHOJ_DOMAIN` 與 `KHOJ_ALLOWED_DOMAIN`（未設則同 `KHOJ_DOMAIN`）各加其子網域（與 Django 的 `.domain` 一致）、`KHOJ_TRUSTED_HOSTS` 額外項（`*` 關閉）。

**刻意不做**：不回貢上游（FORK.md 回貢需當次對話同意）。`KHOJ_DOMAIN` 未設時只接受 loopback，與 `settings.py` 預設 `khoj.dev` 不同，因為沒設網域的部署只能從本機或用 IP／別名連入，要別名請設 `KHOJ_TRUSTED_HOSTS`。

**測試**：`tools/tests/test_trusted_hosts.py`（壞 Host 400、好 Host 200、lookalike 400、docker 服務名、IP 網域、`*`、`main.py` 接線）；`install_contract_deps.py` 新增 `fastapi` 讓 gate 與 CI 有 Starlette。**重新審查條件**：Starlette 的 Host 解析行為變動，或上游加入自己的 Host 檢查。

## 2026-11-22：Anthropic 請求面跟上現行 Claude 模型、預設模型換掉已退役的兩個

**問題**：首次啟動種入的 `claude-sonnet-4-0`（＝`claude-sonnet-4-20250514`，2026-06-15 退役）與 `claude-3-5-haiku-latest`（2026-02-19 退役）都會回 404。使用者改選現行模型時，`anthropic/utils.py` 每次都送 `temperature`，開 deepthought 時送 `thinking.budget_tokens`（`REASONING_MODELS` 的 `claude-opus-4` 前綴也匹配 `claude-opus-4-7`／`4-8`），`json_object` 還會 prefill 一個 `{`，三者在 Opus 4.7+／Claude 5.x 都回 400。依據：Anthropic 模型遷移指南 `shared/model-migration.md` 的「Retired Model Replacements」、「Migrating to Opus 4.7 → Breaking changes」、「Migrating to Claude Haiku 5.5 → Breaking change 1–3」、「Migrating to Claude Sonnet 5 → Breaking changes」與「Migrating to the 4.6 family → Assistant-turn prefills return 400」（Opus 4.6／Sonnet 4.6 已拒收 prefill）。

**做法**（fork overlay，上游檔）：

- `utils/constants.py` 預設改 `claude-sonnet-5-5`、`claude-haiku-5-5`。已種入資料庫的舊列不動，管理員要自己改。
- `anthropic/utils.py` 新增 `is_adaptive_thinking_model`（Opus 4.7／4.8 與所有 Claude 5.x）：這些模型不送 `temperature`、deepthought 改送 `{"type": "adaptive"}`、`max_tokens` 加上原有的 reasoning 額度（思考也算進上限）。新增 `rejects_assistant_prefill`（上述模型加 Opus 4.6／Sonnet 4.6）：這些模型的 `json_object` 不再 prefill `{`。舊模型的行為（budget、`temperature=1.0`、context-management beta、prefill）原樣保留。

**刻意不做**：

- `processor/operator/operator_agent_anthropic.py`（operator computer use）只記不改：它送 `thinking={"type":"disabled"}`、`budget_tokens: 1024`、`temperature`，工具版本表只到 `claude-*-4`，5.x 模型在 `model_default_tool` 直接 `ValueError`；Opus 5.5 拒收 `disabled` 與 `computer_20251124`，要改用 `computer_toolset_20260801`，agent loop 也得改成依 `tool_use.name` 分派（指南「Migrating to Claude Opus 5.5 → Breaking change 1、4」）。這是改 agent loop 的重做，留在 `ROADMAP.md`。
- `model_to_cost`、`model_to_prompt_size` 沒有新模型的列（成本記成 0、prompt 大小走預設），本輪不補。
- 無 schema 的 `json_object` 呼叫改用 `output_config.format` 未做；現行模型上這幾支不再有 prefill 保證，靠 prompt 與既有的 JSON 清理。
- 不回貢上游（FORK.md：回貢需維護者當次對話同意）。

**測試**：`tools/tests/test_anthropic_request_shape.py`（AST 載入產品函式、假 client 記錄請求：現行模型不帶 temperature／budget／prefill、4.6 不 prefill、舊模型保留 budget 與 `temperature=1.0` 與 prefill、預設模型不在退役清單）。沒有真實 API key，**未實呼叫 API**。**重新審查條件**：上游自己改 Anthropic 請求面、或 Anthropic 再改 sampling／thinking 規則。

## 2026-12-09：Dependabot 告警處理（上游 manifest 的升版）

上游已修的依賴告警，在 fork 自己的鎖檔直接升（`src/interface/*` 與 `documentation/` 都是上游擁有的 manifest；之後同步上游這幾個鎖檔會衝突，以本條為準重做一次升版）。

- **`src/interface/desktop`**：`resolutions` 加 `cross-spawn ^7.1.2`，鎖檔 7.0.6 → 7.1.2（#436–#438，1 嚴重 2 高）。同輪 `yarn install` 順帶把 `follow-redirects` 1.16.2 → 1.16.3（resolutions 本來就是 `^1.16.2`，鎖檔落後）。
- **`documentation`**：`resolutions` 加 `websocket-driver 0.8.3`（#425–#435 中的 8 筆，2 嚴重 6 高），websocket-extensions 連帶升到 0.3.0。yarn v1 的 resolutions 管不到 sockjs 底下的 `^0.7.4` 範圍（每次 install 都再長出 0.7.5 的條目），所以鎖檔裡把該範圍手動併進 0.8.3 的條目；`yarn install --frozen-lockfile` 通過。cross-spawn 那三筆（#425、#432、#433）已有 Dependabot PR #137，不重做。
- **`src/interface/obsidian`**：`minimatch` 11.0.4 → 11.0.12（#388、#440）；`yarn upgrade` 順手加進 `dependencies` 的那一行已還原。
- **`src/interface/web`**：`next` 15.5.28 → 15.5.29（精確版本，bun；#384–#386）。
- **驗證**：documentation `yarn build`、obsidian `yarn build`（tsc＋esbuild）、web `bun run build`（next build）全部通過；desktop 沒有測試或建置腳本，只確認 `yarn install --frozen-lockfile` 通過。
- **#439 glob（中）以 tolerable_risk 駁回**：glob 7.2.3 只經 `@todesktop/runtime → del → rimraf` 進來，用途是刪暫存目錄；弱點要求呼叫端傳「絕對路徑 `ignore`」且 root 路徑含大括號，rimraf 沒傳 `ignore`，我們也沒有直接呼叫 glob。修補版本是 14.0.6，rimraf 3 不接受，沒有可升的路。

## 2026-12-09：CodeQL 告警 #33、#34 駁回

- **#34（`tools/tests/test_google_genai_contract.py:359`，`used in tests`）**：契約測試裡對假 adapter 捕捉到的請求 URL 做斷言，不是 URL 清理；同一行還用 `endswith` 檢查路徑。
- **#33（`tools/tests/test_no_control_characters.py:15`，`false positive`）**：`[\x00-\x08\x0b\x0c\x0e-\x1f]` 就是要抓 C0 控制字元（排除 tab、LF、CR）的 repo 衛生測試，「可疑範圍」是刻意的集合。

## 2026-12-25：文件站的 parse5、websocket-driver 告警

`documentation/package.json` 的 `resolutions` 加入 `parse5` ^8.1.1 與 `websocket-driver` 0.8.3（原本另一條相依仍鎖在 0.7.5）。`yarn build` 通過。

`cheerio` 那條相依的 `domutils`（GHSA-67qx-9g9r-35qr、GHSA-42h4-gpjh-8xhf 等）延後：`cheerio-select` 2.1.0 與 `css-select` 4／5 不相容 4.1.x，強制換版後查詢會拋出 `adapter.isTag is not a function`（在 AIHOT 實測）。只在建置文件時處理 repo 自己的內容，外部輸入碰不到。`cheerio` 或 `cheerio-select` 支援 4.1 以上時再升。

`orjson` 的兩項告警沒有修正版（目前最新 3.13.0 仍受影響），維持延後。

## 2026-12-25：`semver`、`postcss-selector-parser` 告警修補，其餘延後

- 桌面版 `semver` 7.7.4 → 7.8.6（GHSA-rfgr-cjwv-66j6）；文件站 `postcss-selector-parser` 升到 7.1.8 以上（GHSA-67xj-gfww-g738），`yarn build` 通過。
- 文件站的 `css-what`、`domutils`：由 `css-select` 4／5 帶入，修正版跨主版本，等 Docusaurus 的相依更新。
- `pillow`（GHSA-rr9w-vmjp-9cg9）：沒有修正版，只影響 `ImageMath`，本 repo 沒有使用。`orjson` 維持延後，理由見前文。

## 2026-12-25：同步上游 87 個提交（Khoj 2.0.0）

以三方合併套用 `ae229ca..df727c9`。PR 水位 #1477 → #1564，issue 水位 #1474 → #1550。

**與上游不同的地方**

- **舊款 Claude 不送思考參數**：上游 2.0 對所有 Claude 模型都送 `thinking: adaptive` 與 `effort`，但 4.5 以前的型號會因此回 400。本線仍保留這些型號的價格，所以 `anthropic/utils.py` 的 `supports_adaptive_thinking` 會讓它們兩個參數都不送。舊的 `budget_tokens`、`temperature`、assistant prefill 處理已隨上游移除。
- **Gemini 照上游**：2.0 起所有 Gemini 模型都用 `thinking_level`，不再用 `thinking_budget`。只有管理者替模型設定思考強度時才會送出。Google 的文件沒有說明 2.5 Pro／Flash 收到它會怎樣，也沒有用真實金鑰試過；若有人回報 400，先把該模型的思考強度清空。
- **保留的 fork overlay**：README／CONTRIBUTING／Issue 範本、發佈閘門、Compose 硬化、寄信 autoescape、Host 標頭檢查、日誌注入防護、桌面版的相依覆寫、正確的模型價格。
- **沒有帶入**：上游新增的 `pr-gate.yml`、`auto-triage.yml`、`codespell.yml`，只服務上游自己的 Issue／PR 流程。
- **產品測試改在 GitHub 上跑**：上游的 `test.yml` 只在上游 repo 執行，本線的 CI 只測 `tools/`。新增 `product-tests.yml`，推到 `verify/**` 分支就在 Windows 上跑整套產品測試。
- `starlette` 鎖檔升級：原本鎖定的 1.3.1 在 Host 檢查時會把 `[::1]` 切壞，用 IPv6 本機位址連線會得到 400。

**另外採用的上游 PR**（以下都是未合併就關閉的 PR，逐筆讀過 diff 才套用）

| PR | 修正 |
| --- | --- |
| #1531 | PDF 頁面連結使用正確檔名 |
| #1534 | 思考內容延後送出時不再遺失最後一段 |
| #1535 | Notion 巢狀區塊全部納入索引 |
| #1551 | 超過回溯上限時仍保留最近的對話 |
| #1552 | 日期篩選的上限日不再多算一天 |
| #1553 | PDF、DOCX 各頁先合併再存檔 |
| #1554 | 內容相同的不同檔案保留各自出處 |
| #1555 | 刪除全部內容時一併刪除檔案物件 |
| #1556 | 搜尋涵蓋 DOCX 與圖片 |
| #1557 | 內容轉換處理 charset 與缺少的 MIME 類型 |
| #1559 | 更新記憶時保留所屬 agent |
| #1564 | 連續的 system 訊息不再被丟掉 |

**不採用**

- **#1558**：同步 GitHub／Notion 時會刪除「這次沒抓到」的項目。來源只是暫時抓取失敗時，整份索引會被誤刪。上游補上「抓取成功才刪除」後再審。
- **#1560**：改動串流輸出的判斷，範圍大且沒有對應問題回報。
- 其餘 PR 已包含在這 87 個提交內，或只新增供應商、只改文件。

## 2026-12-26：13 筆 Dependabot 告警延後

| 告警 | 套件 | 為什麼現在不修 | 重新處理的條件 |
| --- | --- | --- | --- |
| #458（critical）、#459、#460 | `orjson` 3.11.7，`uv.lock` | 查 PyPI 與 GHSA 都沒有修補版（最新 3.13.0 仍受影響）。產品程式沒有直接匯入，只由 `langsmith`、`langgraph-sdk` 帶入 | `orjson` 釋出 3.13.0 以後的版本，就 `uv lock --upgrade-package orjson` |
| #468 | `pillow` 13.0.0，`uv.lock` | 沒有修補版。問題在 `ImageMath`，產品程式沒有使用 | `pillow` 釋出 13.0.0 以後的版本 |
| #470–#475 | `domutils` 2.8.0／3.2.2，`documentation/yarn.lock` | 修補版 4.1.0 只有 ESM，且要 `domhandler` 6；現用的 `cheerio`、`css-select`、`htmlparser2` 仍要求 2.x／3.x，硬改 `resolutions` 等於強迫它們跨大版本。文件站只在建置時解析自己的文件，本線也不部署它 | `cheerio` 或 Docusaurus 改用 `domutils` 4 |
| #448–#450 | `css-what` 6.2.2，`documentation/yarn.lock` | 同上，修補版是 8.1.0，`css-select` 4.x／5.x 要求 6.x | `css-select` 5.x 的相依改用 `css-what` 8，或 `cheerio-select` 升級 |

## 2026-12-26：在 Windows 跑 Khoj 自己的測試

**決定**：新增 `product-tests.yml`，推到 `verify/*` 分支時在 GitHub 的 Windows 上用內嵌 Postgres 跑 `tests/`。同步上游或升級產品依賴前先推驗證分支，看過結果再併入 `main`。上游的 `test.yml` 只在 `khoj-ai/khoj` 執行，本線原本沒有跑過完整的產品測試。

**第一次跑就找到的錯誤**：Khoj 在 D 槽執行、家目錄在 C 槽時，`orgnode.normalize_filename` 會因為 Windows 沒有跨磁碟機的相對路徑而失敗，所有 `.org` 檔都不會被索引，只在日誌留下 `Unable to process file`。改成退回絕對路徑，測試在 `tests/test_orgnode.py`。

**刻意不測的部分**：

- `datasets`、`pandas`、`pyarrow` 不安裝。只有 `tests/evals` 用得到，一般安裝也沒有；裝了之後 `sentence-transformers` 啟動時會載入 `pyarrow`，在該環境會存取違規而崩潰。
- 本機模式的 operator 編輯檔案測試在 Windows 略過。它用 `bash`、`sed`、`python3`，而產品固定在 Linux 容器內執行它。
- Unix socket 與檔案權限位元的檢查在 Windows 略過，因為 Windows 沒有對應的功能。

**照上游收掉的本線調整**：非串流模式（`stream=False`）不再送 `END_LLM_RESPONSE`、`END_RESPONSE`。本線先前保留它們，是因為上游當時的條件恆為真、實際上會送；Khoj 2.0 已把條件修好並明確列出要送的事件，所以改照上游，`tests/unit/test_failed_chat_stream.py` 的非串流案例同步更新。伺服器自己的讀取端 `read_chat_stream` 不使用這兩個事件。

## 2026-12-26：CodeQL 告警 #35–#41

| 告警 | 位置 | 處理 |
| --- | --- | --- |
| #39、#41（記錄外部文字） | `routers/auth.py` 登入失敗訊息、`routers/helpers.py` 時區 | **修正**：錯誤代碼與時區由請求帶入，可夾換行偽造日誌。改用 `!r` 跳脫後再記錄 |
| #40（記錄外部文字） | `routers/auth.py` 缺少 `id_token` 的訊息 | 誤報：`provider` 已由 `get_oauth_client` 限定在設定過的供應商 |
| #35–#37（明文記錄敏感資料） | `routers/auth.py` | 誤報：記錄的是供應商名稱、使用者 UUID 與錯誤代碼，沒有 token 或密碼 |
| #38（不驗證憑證） | `internal_api_client` | 接受風險：伺服器只呼叫自己的綁定位址，憑證通常不是發給該位址。若改成連到其他主機，必須恢復驗證 |

## 2026-12-26：`orjson` 警示修正，其餘不受影響者關閉

`orjson` 三筆（GHSA-x24x-6cph-g679、GHSA-8w9h-qcf8-jg86、GHSA-xx49-6mph-j9xm）沒有修正版。`langsmith`、`langgraph-sdk` 等上游已改用 `meteorjson`——Trail of Bits 維護的修補版，PyPI 發布證明指向 `trailofbits/meteorjson`，承諾維護到 2027-05-31。

- `langgraph-sdk` 0.4.17、`langsmith` 0.18.3 之後，鎖檔不再有 `orjson`（#458–#460）。
- `pillow`（GHSA-rr9w-vmjp-9cg9）沒有修正版，只影響 `ImageMath` 的除法與取餘數；本 repo 沒有使用 `ImageMath`，以「不受影響」關閉警示。
- 文件站的 `domutils`、`css-what`（#448–#450、#470–#475）：只在建置靜態網站時處理本 repo 自己的文件，沒有外部輸入，最壞情況是建置變慢。以「可容忍風險」關閉。什麼時候重看：文件站開始處理外部內容，或 Docusaurus 的相依升到 `domutils` 4.1 以上。

## 2026-12-26：CI 只在 Windows 跑

維護者只使用 Windows（2026-12-22 決定不維護 macOS 與 Linux）。Linux 測試矩陣已移除，Windows 用最低版 Python 3.11 與最新版 3.14 各跑一次 `tools/dev_check.ps1`；中間版本不再逐一測。上面或下面仍提到 Ubuntu 的舊決定只供追溯。CodeQL、上游檢查與相依檢查留在 Linux runner，因為它們與平台無關。

**重審條件**：要在 Linux 或 macOS 上實際使用時。

## 2026-12-26：上游 issue #1566

建議刪除桌面版三個視窗的 `nodeIntegration: true`。不先改：Electron 39 預設的 `contextIsolation` 已經擋住網頁取得 Node 權限，提案者也沒有實際執行過修改後的程式，仍在上游等分類。

**重審條件**：上游合併，或有人證明目前可以取得 Node 權限。

## 2026-12-27：GitHub 不提醒 `bun.lock` 的漏洞，改用 `bun audit`

Dependabot alerts 一直是 0，但 `bun audit` 在網頁介面的 `bun.lock` 列出 86 筆，包含會進到使用者瀏覽器的 `dompurify`、`markdown-it`、`mermaid`。

**決定**：範圍內能升的全部升級（79 筆）；`katex`、`lodash-es`、`postcss` 用 `overrides` 換到修正版。網頁介面建置通過，10 個靜態頁全部產生；沒有在瀏覽器逐頁操作過。新增每週的 `Bun audit` workflow。

**不處理的兩筆**：`minimatch`（GHSA-g3hv-75wg-m249、GHSA-c859-jr93-m5j4，中度）只被 eslint 與 nodemon 使用，樣式都是本 repo 自己寫的；bun 的覆寫不能只換其中一版，全部換掉會讓 eslint 8 壞掉。

**重審條件**：eslint 升到 9 以上，或 GitHub 開始對 `bun.lock` 發警示。

## 2026-12-28：MCP 用戶端改用 `mcp` 2.x

Dependabot 只把範圍放寬到 `<3`，CI 全綠，但 2.x 把 `inputSchema`、`mimeType` 改名為 `input_schema`、`mime_type`，合併後列工具與回傳圖片、音訊都會失敗；原本沒有任何測試碰到這段程式。

**決定**：程式改用新名稱，範圍改為 `>= 2.4.1, < 3`（兩個大版本的名稱不相容，不同時支援）。新增 `tests/test_mcp_client.py`，啟動真的本機 MCP 伺服器，列出並執行工具。

**同時修正**：本機伺服器路徑用 Windows 反斜線時會被當成 npm 套件名稱，改以副檔名判斷。

**沒有驗證**：遠端 SSE 伺服器與 npm 套件形式的伺服器。

**重審條件**：`mcp` 出 3.x。

## 2026-12-29：上游 PR #1567、#1569 與 issue #1568

- **#1568、#1569（快取的提示詞被重複計費）**：不用採用。本版的 `get_chat_completion_usage_token_counts`、`get_responses_usage_token_counts`、`get_usage_token_counts` 已經先扣掉快取數量，價格表的欄位也已經是 `cache_read`。
- **#1567**：是 issue #1566 的實作（刪除桌面版三個視窗的 `nodeIntegration: true`），上游沒有合併就關閉了。維持 2026-12-26 的結論：不先改。

**重審條件**：不變，見該條。

## 2026-12-30：減少不必要的 Actions 執行

維護者有其他 repo 因為推送時執行太多流程而被 GitHub 停用 Actions。本 repo 改為：只改維護紀錄的推送不跑 CI，只改文件的推送不跑 CodeQL。PR、排程與手動執行不變，所以必過檢查不受影響。維護紀錄的連結由推送前的本機檢查把關。

**重審條件**：文件類修改弄壞檢查卻沒被發現時。

## 2026-12-31：`pyarrow`、`minimatch` 升級，`html-minifier-terser` 不適用

- **`pyarrow` 24.0.0 → 26.0.1（#488，重大，GHSA-9v8h-qqgm-4m35）**：內含的 Brotli 解壓縮程式會寫出界。只由開發用的 `datasets` 帶入，產品程式沒有使用。鎖檔用 `uv lock --upgrade-package pyarrow==26.0.1` 重解，只動這一個套件；Dependabot PR #153 會連帶改寫其他條目，以這次修改取代。CI 不安裝 `pyarrow`，所以另外用 `datasets` 5.2.0 實測 Parquet 寫入、讀回、轉換與篩選，內容一致。
- **`minimatch` 11.0.12 → 11.0.25（#487，中，GHSA-p9q2-3w37-w9wr）**：Obsidian 外掛的開發工具。`resolutions` 釘住第一個修正版，`yarn build` 通過。
- **`html-minifier-terser` 6.1.0／7.2.0（#479～#486，高 2、中 6）以 tolerable_risk 關閉**：這個套件沒有修正版。後繼套件 `html-minifier` 5.6.4 已修，但它只能用 `import` 載入，Docusaurus 與 `html-webpack-plugin` 用 `require`，實測建置失敗（`ERR_PACKAGE_PATH_NOT_EXPORTED`）。弱點的前提是壓縮別人提供的 HTML，或壓縮後再交給樣板引擎；文件站只壓縮本 repo 自己的文件，輸出是靜態檔，本線也不部署它。

**重審條件**：Docusaurus 改用 `html-minifier`；或文件站開始收錄外部內容、由本線部署。
