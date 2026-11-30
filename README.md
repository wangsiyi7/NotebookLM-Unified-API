# NotebookLM-Unified-API

> **轻量、可插拔、全场景兼容的 NotebookLM 统一 API 网关与 SDK** —— 将 **Google 官方 Gemini Notebook REST API v1 + 官方 Remote MCP** 与 **自研/社区会话通道（`notebooklm-py`）** 融合为单一标准接口，开箱兼容 **Python 应用、FastAPI 微服务、AI Agent MCP 客户端、Web/Node.js 前端、以及 ESP32 / Arduino / 树莓派等硬件物联网设备**，并内置 **GitHub 自动更新与官方协议漂移监测**。

---

## 为什么需要它？

| 接入通道 | 优势 | 局限 | 在 Unified API 中的角色 |
| :--- | :--- | :--- | :--- |
| **Channel 1a · Official REST v1** (`notebook.googleapis.com/v1` + `/upload/v1`) | 官方 OAuth 2.0 授权、零网页风控、支持最高 **200 MiB** 二进制文件/音频/PDF 直传 | 暂不覆盖 Studio 音视频/幻灯片生成与对话问答 | **主通道**：建本、文档/URL/硬件二进制上传 |
| **Channel 1b · Official Remote MCP** (`notebook.googleapis.com/mcp`) | 标准 Streamable HTTP JSON-RPC 2.0（支持 SSE + JSON），可直接被 Agent/LLM 生态对接 | 覆盖官方核心 7 工具（持续演进中） | **互补官方通道** + 协议基线漂移监测 |
| **Channel 2 · Session Engine (`[ch2]`)** | 支持 `ask` 问答、Audio/Video/Slides/MindMap/Quiz 生成与配额查询，内置 `zh-Hans -> zh_Hans` 归一化 | 需浏览器 Cookie 会话，重型安装时可选跳过 | **可选增强引擎**：问答、Studio 与自动降级兜底 |

---

## 快速安装（按需轻量化）

```bash
# 1. 核心轻量版（仅 Official REST v1 + Remote MCP + FastAPI/IoT 网关 + CLI + 自动更新）
pip install git+https://github.com/wangsiyi7/NotebookLM-Unified-API.git

# 2. 启用 Channel 2（包含问答 Chat 与 Studio 生成能力）
pip install "notebooklm-unified-api[ch2] @ git+https://github.com/wangsiyi7/NotebookLM-Unified-API.git"

# 3. 完整版（含 Channel 2 + 9 工具 FastMCP Server）
pip install "notebooklm-unified-api[all] @ git+https://github.com/wangsiyi7/NotebookLM-Unified-API.git"
```

---

## 核心架构与接入模式

```mermaid
flowchart LR
    HW["ESP32 / Arduino / 树莓派 / 传感器"] -->|"/v1/device/* (X-API-Key)"| GW["FastAPI Unified Gateway"]
    SW["Node.js / Web / Python 微服务"] -->|"REST /v1/*"| GW
    PY["Python 项目一行挂载"] -->|"create_notebooklm_router()"| GW
    AI["Antigravity / Claude / Cursor"] -->|"stdio MCP"| MCP["nlm-api-mcp"]
    GW --> CORE["NotebookLMGateway 智能路由"]
    MCP --> CORE
    CORE --> CH1["Channel 1a REST v1 + /upload/v1"]
    CORE --> CH1M["Channel 1b Remote MCP"]
    CORE --> CH2["Channel 2 notebooklm-py [可选]"]
    UPD["updater.py + Weekly Action"] -->|"GitHub Release & MCP 基线对比"| CORE
```

### 1. 一键初始化与诊断

```bash
# 初始化 ~/.notebooklm_unified_api/config.json（支持环境变量 NLM_API_* 覆盖）
nlm-api init --project-id your-gcp-project-id --api-key dev-secret-key

# 免鉴权探测 Google 官方 REST 与 Remote MCP 连通性 + 协议基线检查
nlm-api probe

# 交互式浏览器完成 Google OAuth 2.0 授权并保存 Token
nlm-api auth-oauth

# 启动统一 REST & 硬件 IoT 网关（默认 127.0.0.1:8788）
nlm-api serve --host 0.0.0.0 --port 8788
```

### 2. Python SDK 接入

```python
import asyncio
from notebooklm_unified_api import NotebookLMGateway, GatewayConfig

async def demo():
    gw = NotebookLMGateway(GatewayConfig(project_id="my-gcp-project"))
    print(await gw.probe())
    nb = await gw.create_notebook("硬件传感器研究集")
    await gw.add_text(nb["data"]["id"], "温度采集日志", "# Sensor Log\nTemp: 24.3C")

asyncio.run(demo())
```

### 3. FastAPI 一行嵌入既有项目

```python
from fastapi import FastAPI
from notebooklm_unified_api import create_notebooklm_router

app = FastAPI()
app.include_router(create_notebooklm_router(prefix="/api/nlm"))
```

### 4. 硬件与嵌入式设备精简接口（`/v1/device/*`）

为内存受限的 MCU（ESP32 / ESP8266 / Arduino）与嵌入式边缘板（树莓派 / Jetson）专门设计的极简接口：
- `POST /v1/device/ingest`：超短字段 `{"nb":"<ID>","title":"ESP32 Log","text":"..."}`，回包仅 `{"ok":true,"nb_id":"...","src_id":"...","ch":"official_rest"}`（极小 JSON 缓冲即可解析）。
- `POST /v1/device/upload-raw?nb=<ID>&name=mic.wav`：直接流式 POST 原始二进制音频/文档/传感器数据，省去 Base64 与 Multipart 内存开销。
- `POST /v1/device/ask`：带 `max_chars` 截断参数，直接适配 OLED 屏幕 / 串口播报输出。

完整硬件与多语言示例见 [`examples/`](./examples/)：
- ESP32 Arduino C++：[`examples/esp32_arduino_ingest.ino`](./examples/esp32_arduino_ingest.ino)
- 树莓派原始音频上传：[`examples/raspberry_pi_voice_note.py`](./examples/raspberry_pi_voice_note.py)
- Node.js / Browser `fetch`：[`examples/node_ts_client.mjs`](./examples/node_ts_client.mjs)
- FastAPI 路由器嵌入：[`examples/fastapi_embed.py`](./examples/fastapi_embed.py)

---

## 自动更新与长期维护机制

1. **内置版本与协议漂移检查**：
   ```bash
   # 检查 GitHub 最新 Release 及官方 MCP 工具列表是否新增/变更
   nlm-api check-update

   # 预览更新命令（默认 dry-run）
   nlm-api update

   # 自动执行更新（源码克隆自动 git pull --ff-only，pip 安装自动从 GitHub 升级）
   nlm-api update --apply
   ```
   也可在服务端开启 HTTP 接口 `GET /v1/system/check-update` 接入各类运维看板。
2. **GitHub Actions 自动化守护**：
   - `.github/workflows/ci.yml`：每次 Push / PR 在 Python `3.11 / 3.12 / 3.13` 矩阵上运行全部测试与零密钥安全扫描。
   - `.github/workflows/upstream-watch.yml`：每周一自动探测 `https://notebook.googleapis.com/mcp` 与 PyPI `notebooklm-py` 最新版本，若发现官方 MCP 工具定义变更，自动更新 [`protocol_snapshots/official_mcp_baseline.json`](./protocol_snapshots/official_mcp_baseline.json) 并发起 Pull Request。
   - `.github/dependabot.yml`：每周自动检查依赖安全更新。

---

## 安全边界

- 本地凭据目录（默认 `~/.notebooklm_unified_api/`）仅存放 `config.json`、`client_secret.json` 与 `tokens/oauth_*.json`，通过 `.gitignore` 严格隔离于 Git 之外。
- `GET /v1/config` 自动将 `api_key` 脱敏为 `<REDACTED>`，并剥离代理 URL 中的账密信息。
- 开启 `api_key` 后，除 `/v1/health` 外的所有 REST、硬件设备端与更新检查接口均使用常量时间比较（`hmac.compare_digest`）校验 `X-API-Key` 或 `Authorization: Bearer`。
