# 安全政策

## 支援範圍

安全修正以本 fork 的最新 `main` 為主；上游版本的問題也會視需要回報原作者。

## 私下回報

請使用 GitHub Security Advisories 的 **Report a vulnerability**
私下回報：<https://github.com/SanHsien/khoj/security/advisories/new>。
若該入口不可用，請透過 GitHub 個人檔案聯絡維護者，不要先建立公開 Issue。

回報請包含影響範圍、重現步驟、受影響版本與最小必要證據。請勿附上真實 API key、cookie、
帳號，或可識別個人的筆記與聊天內容。

若問題也存在於上游，維護者會視需要轉報 [`khoj-ai/khoj`](https://github.com/khoj-ai/khoj)。不要在公開 Issue 放密鑰或 exploit 細節。

## 特別注意

- Khoj 會索引本機文件。不要把真實筆記、客戶文件或憑證提交進 repo。
- `--anonymous-mode` 沒有任何登入：能連到埠的人（含你瀏覽器裡透過 DNS rebinding 把自己網域指到 127.0.0.1 的網頁）就能讀寫全部資料並消耗模型額度。只在本機單人使用，不要搭配公開網域或對區網開放。本 fork 的 FastAPI 會檢查 Host 標頭，只接受 `localhost`、`127.0.0.1`、`[::1]`、`KHOJ_DOMAIN`／`KHOJ_ALLOWED_DOMAIN`（含子網域）與 `KHOJ_TRUSTED_HOSTS`（逗號分隔的額外主機；`*` 關閉檢查），其餘回 400。這只擋 rebinding，不取代登入。
- 本 fork 的 `docker-compose.yml` 把 `42110` 綁在 `127.0.0.1`、關掉 `--anonymous-mode`、預設 `KHOJ_TELEMETRY_DISABLE=True`。computer 服務要 `--profile operator` 才會啟動，VNC `5900` 也只綁 loopback。
- 檔裡仍有範例管理員密碼；`KHOJ_DJANGO_SECRET_KEY` 不設就自動產生並存在 `khoj_config` 磁碟區（2.0 起），舊檔留著的範例值 `secret` 會被忽略。本機試用可以；把埠改成對區網或網際網路開放前必須換成自己的值。
- Django／Session 的程式 fallback secret 仍是 `!secret`（見 `src/khoj/app/settings.py`）。from-source 未設環境變數時不要當成正式密鑰。
- 把文件丟進雲端模型（OpenAI / Anthropic / Gemini 等）前需另行審查該供應商的資料政策。本機 Ollama 路徑才把推論留在自己的電腦。
- 本 fork 不發佈官方映像或 PyPI 套件；不要把本 repo 的 tag 當成上游發行。
