<div align="center">

<img src="docs/assets/banner-zh.svg" alt="NotebookLM Unified API Architecture Banner" width="100%"/>

<p>
  <strong>简体中文</strong> &nbsp;|&nbsp; <a href="README.en.md">English</a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#-官方个人内测-api-配置41-步免企业版">个人内测配置 (免企业版)</a>
  &nbsp;·&nbsp;
  <a href="#-全平台-agent-兼容与一键云端部署chatgpt-bot--gemini--claude">Agent 兼容 &amp; 云端部署</a>
  &nbsp;·&nbsp;
  <a href="#-轨道-a小白零代码-3-分钟上手">小白 3 分钟版</a>
  &nbsp;·&nbsp;
  <a href="#-轨道-b开发者与硬件工程师集成">开发者 / IoT 版</a>
  &nbsp;·&nbsp;
  <a href="#-rest-api-与云端-mcp-完整端点速查">API 文档</a>
</p>

[![CI](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml/badge.svg)](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/wangsiyi7/NotebookLM-Unified-API?color=0891b2&label=Release)](https://github.com/wangsiyi7/NotebookLM-Unified-API/releases)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](notebooklm_unified_api/server.py)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP%20%2B%20stdio-f59e0b)](notebooklm_unified_api/mcp_server.py)
[![License](https://img.shields.io/badge/License-MIT-10b981)](LICENSE)

</div>

> **专为普通个人开发者与极客打造，不需要昂贵的 Gemini Enterprise / Workspace 企业版！**  
> 将 Google 2026 年 11 月面向**消费级个人 Gmail** 开放的 **官方个人内测 Gemini Notebook API (`notebook.googleapis.com/v1` + `upload/v1`)**、**官方远程 MCP (`notebook.googleapis.com/mcp`)** 以及自研多账号 `notebooklm-py` (`[ch2]`) 融合为一套轻量统一网关——既支持**小白 3 分钟零代码网页操作**，也支持 **FastAPI 3 行嵌入、AI Agent MCP 挂载与 ESP32 / 树莓派硬件接入**，内置版本自更新与上游协议漂移监测。

---

## 核心能力与三通道融合矩阵

Google 官方个人内测版（Public Preview）与自研自动化方案各有最擅长的位置，`NotebookLM-Unified-API` 让三者自动协同路由：

| 通道标识 | 官方端点 / 底层引擎 | 适用能力与边界 | 账号门槛与认证方式 | 互补策略 |
| :--- | :--- | :--- | :--- | :--- |
| **Channel 1a** (`official_rest`) | `notebook.googleapis.com/v1` + `upload/v1` | 笔记本与来源 CRUD、URL/文本注入、最高 **200 MiB** 原生二进制上传 | **普通个人 Gmail 免费可用**（无需企业版），桌面 OAuth `refresh_token` 自动续期 | 免 Cookie 过期，主通道首选 |
| **Channel 1b** (`official_mcp`) | `notebook.googleapis.com/mcp` | Streamable HTTP 官方 7 大 MCP 工具直连 & 上游协议基线监测 | 零鉴权支持连通探测 (`200 OK`)；`tools/call` 使用个人 OAuth Token | 随时与 `official_mcp_baseline.json` 校验漂移 |
| **Channel 2** (`session_ch2`) | 自研可选 `[ch2]` (`notebooklm-py` / `NotebookLM-Fleet`) | 深度引用问答（`ask`）、Audio/Video/Slide Studio 音视频生成 | 本地会话缓存（多账号池兼容） | 为官方内测版暂未开放的 Chat / Studio 补位 |

> **为什么强调「个人内测 API」？** 大多数用户没有企业版 Google Workspace / Gemini Enterprise 许可。Google 在 `notebook.googleapis.com` 开放的 Personal Beta 只需要 1 个**免费个人 Google Cloud 项目 + 个人 Gmail 测试用户**即可跑通完整官方 REST & MCP（且 1 个 GCP 项目可同时复用多个个人账号）。

---

## 🔑 官方个人内测 API 配置（4+1 步，免企业版）

按照下面经过实测验证的步骤操作，**不要**去开 `Discovery Engine` / 企业版接口：

1. **创建 1 个免费个人 Google Cloud 项目**：打开 [cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate) 新建项目，记下 **Project ID**（作为 `x-goog-user-project` 请求头）。
2. **启用 Gemini Notebook API（`notebook.googleapis.com`）**：打开 [APIs Library → notebook.googleapis.com](https://console.cloud.google.com/apis/library/notebook.googleapis.com)，确认选中该项目并点击 **启用 / Enable**。
3. **配置 OAuth 同意屏幕并添加个人 Gmail 测试用户**：打开 [OAuth Audience](https://console.cloud.google.com/auth/audience)，受众选 **External（外部）**，保持 **Testing（测试中）** 状态（**无需提交 Google 审核**），在 **Test users** 中加入你的**个人消费级 Gmail**（内测期暂不支持 Workspace 域账号）。
4. **下载桌面端 `client_secret.json` 并一条命令完成导入授权**：打开 [OAuth Clients](https://console.cloud.google.com/auth/clients) → **Create Client** → 选 **Desktop app** → 下载 JSON，随后运行：
   ```bash
   pip install "notebooklm-unified-api[all]"
   nlm-api auth-oauth --client-secret ./client_secret.json
   ```
   > 该命令会自动保存 `client_secret.json`、提取并回填 `project_id` 到 `~/.notebooklm_unified_api/config.json`，并在浏览器完成授权后持久保存自动续期的 `refresh_token`。
5. **首调必做一次网页初始化**：首次通过 API 访问前，用该 Gmail 在浏览器里访问并登录过一次 [notebooklm.google.com](https://notebooklm.google.com/)（否则官方服务端首次调用会返回 `404 NOT_FOUND`）。

> 想要手把手截图式指引与常见 `403`/`404` 排障？直接看：**[小白零代码 5 步上手完整指南 →](docs/QUICKSTART_BEGINNER.md)**

---

## 🧭 双轨导航：选对你的接入方式

| 你的身份 | 推荐路径 | 你将得到什么 | 耗时 |
| :--- | :--- | :--- | :--- |
| **新手 / 非开发者 / 产品体验** | **[轨道 A：小白零代码可视化版](#-轨道-a小白零代码-3-分钟上手)**（附[完整 5 步手册](docs/QUICKSTART_BEGINNER.md)） | 3 条命令启动服务 + 浏览器打开 `/docs` 直接点击试玩官方接口 | ~3 分钟 |
| **Python / Web / FastAPI 开发者** | **[轨道 B：SDK & FastAPI 路由挂载](#-轨道-b开发者与硬件工程师集成)** | `NotebookLMGateway` 异步 SDK，或 3 行代码挂载 `/v1/*` 到现有后端 | ~2 分钟 |
| **嵌入式 / ESP32 / 树莓派工程师** | **[轨道 B：IoT 精简端点 `/v1/device/*`](#-轨道-b开发者与硬件工程师集成)** | 窄包体低内存 JSON 接口 + 原生 200 MiB 二进制上传 + 现成固件示例 | ~5 分钟 |
| **Claude / Cursor / Antigravity Agent** | **[轨道 B：stdio MCP Server (`nlm-api-mcp`)](#-轨道-b开发者与硬件工程师集成)** | 12 个标准化本地 MCP Tool，或云端 Remote Streamable HTTP `/mcp` 直连 | ~1 分钟 |
| **ChatGPT `.bot` / Gemini / Coze / Dify** | **[多平台 Agent 兼容与一键云端部署](#-全平台-agent-兼容与一键云端部署chatgpt-bot--gemini--claude)**（附[云端部署全指南](docs/CLOUD_DEPLOY_AGENTS.md)） | 自动生成 ChatGPT OpenAPI 3.1.0、Gemini 免 OAuth 密钥路径 MCP 与 Render/Docker/Cloudflare 一键上云 | ~3 分钟 |

---

## 🤖 全平台 Agent 兼容与一键云端部署（ChatGPT `.bot` / Gemini / Claude）

本仓库内置了完整的 **Universal Agent Adapter** 与**一键云端部署套件**，让任意云端 Agent 平台都能无缝调用 NotebookLM 的**全部能力**（笔记本 CRUD、URL/文本入库、200 MiB Base64 文件上传、引用问答 `ask`、Studio 音视频生成与官方 MCP 透传）：

| 目标 Agent 平台 | 原生兼容接入方式 | 一键配置入口 |
| :--- | :--- | :--- |
| **ChatGPT Custom GPT / `.bot`** | OpenAPI 3.1.0 Actions（12 个精简全能力接口 + `x-openai-isConsequential` 标注 + Bearer 鉴权） | 导入 `https://<域名>/v1/agents/openapi-chatgpt.json` |
| **Gemini Web Connected Apps** | Remote Streamable HTTP MCP 密钥路径直连（2 个聚合工具 `nlm_read` / `nlm_write`，只读免反复弹窗） | `https://<域名>/s/<NLM_API_KEY>/mcp` |
| **Claude / Cursor / Antigravity** | Remote Streamable HTTP MCP（`POST /mcp`）或本机 stdio `nlm-api-mcp`（12 个工具） | `https://<域名>/mcp` + `Bearer` |
| **Coze / Dify / FastGPT / n8n** | 标准 OpenAPI 3.1.0 导入 + OpenAI Function Calling 工具 JSON | `GET /v1/agents/manifests` |

### 3 步快速上云（支持零成本免绑卡）

```bash
# 1. 把本机已授权的个人内测 OAuth 凭据导出为云端 Base64 环境变量（容器启动自动解码落盘）
nlm-api export-cloud-env --reveal

# 2. 任选一种部署方式（已内置全部模板）：
#    - 零成本免信用卡 60 秒公网 HTTPS：docker compose --profile tunnel up -d
#    - Render.com 免费层 Blueprint：仓库内置 render.yaml + Dockerfile
#    - Railway / Fly.io：仓库内置 railway.toml / fly.toml

# 3. 导出所有 Agent 平台的即用配置包（OpenAPI + GPT 指令提示词 + 多端 Manifest）
nlm-api agent-export --base-url https://your-gateway-domain.example.com --out ./agent-pack
```

> 完整图文步骤与各平台粘贴指引请查看：**[多平台 Agent 接入与一键云端部署指南 →](docs/CLOUD_DEPLOY_AGENTS.md)**

---

## 🟢 轨道 A：小白零代码 3 分钟上手

```bash
# 1. 安装完整版（含 CLI、FastAPI 网关与 MCP 模块）
pip install "notebooklm-unified-api[all]"

# 2. 初始化配置并探测官方个人内测服务（REST 401 + MCP 200 即表示网络已通）
nlm-api init
nlm-api probe

# 3. 若已按上方下载 client_secret.json，一键导入并浏览器登录授权
nlm-api auth-oauth --client-secret ./client_secret.json

# 4. 启动本地服务（自带可视化 Swagger 控制台）
nlm-api serve --host 127.0.0.1 --port 8788
```

浏览器打开 **`http://127.0.0.1:8788/docs`**，即可在网页里鼠标点击完成建本、导入链接/文本/文件、提问与检查更新。

---

## ⚙️ 轨道 B：开发者与硬件工程师集成

### 架构与请求调度流

```mermaid
flowchart LR
    subgraph Clients["接入终端 (零侵入复用)"]
        C1["小白浏览器 / Swagger UI"]
        C2["Python SDK / FastAPI / Node.js"]
        C3["ESP32 / Raspberry Pi (/v1/device/*)"]
        C4["AI Agent (stdio MCP: nlm-api-mcp)"]
    end

    subgraph Core["NotebookLM Unified Gateway"]
        AUTH["鉴权层: X-API-Key / Bearer"]
        ROUTER["Unified Router (/v1)"]
        AUTO["智能路由与通道降级引擎"]
        WATCH["GitHub Release + MCP 漂移监测"]
    end

    subgraph Upstream["上游能力池"]
        CH1["Channel 1a: 官方个人内测 REST/Upload v1"]
        CH1B["Channel 1b: 官方 Streamable HTTP MCP"]
        CH2["Channel 2: 自研 Chat / Studio"]
    end

    C1 --> AUTH
    C2 --> AUTH
    C3 --> AUTH
    C4 --> ROUTER
    AUTH --> ROUTER
    ROUTER --> AUTO
    AUTO --> CH1
    AUTO --> CH1B
    AUTO --> CH2
    WATCH -.-> CH1B
```

### 按场景复制即用代码示例（点击展开）

<details open>
<summary><strong>1. Python 异步 SDK 直接调用</strong></summary>

源码参考：[`notebooklm_unified_api/gateway.py`](notebooklm_unified_api/gateway.py) · [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)

```python
import asyncio
from notebooklm_unified_api import NotebookLMGateway, load_config

async def demo() -> None:
    gw = NotebookLMGateway(load_config())

    # 探测官方个人内测 REST (notebook.googleapis.com) + Official MCP + 基线漂移
    print(await gw.probe())

    # 创建笔记本 -> 写入资料（优先走官方个人内测通道，自动兼容 MCP/Ch2）
    nb = await gw.create_notebook(title="Hardware Telemetry Notes")
    nb_id = nb["data"]["id"]
    await gw.add_url(notebook_id=nb_id, url="https://example.com/spec")
    await gw.add_text(notebook_id=nb_id, title="Sensor Calibration", content="Temp drift < 0.2C")

    # 启用了 [ch2] 时可继续发起带引用问答
    answer = await gw.ask(notebook_id=nb_id, question="总结传感器校准阈值与注意事项")
    print(answer)

asyncio.run(demo())
```

</details>

<details>
<summary><strong>2. FastAPI 项目 3 行代码直接挂载（不另起进程）</strong></summary>

完整可运行示例：[`examples/fastapi_embed.py`](examples/fastapi_embed.py)

```python
from fastapi import FastAPI
from notebooklm_unified_api import create_notebooklm_router

app = FastAPI(title="My Existing Backend")
app.include_router(create_notebooklm_router(prefix="/v1"))
```

或直接启动独立 ASGI 服务：`uvicorn notebooklm_unified_api.server:create_app --factory --port 8788`。

</details>

<details>
<summary><strong>3. ESP32 / 树莓派等物联网硬件接入（窄包体低内存优化）</strong></summary>

完整固件与边缘脚本示例：
- Arduino / ESP32 HTTP 上报与问答：[`examples/esp32_arduino_ingest.ino`](examples/esp32_arduino_ingest.ino)
- 树莓派语音转写笔记同步：[`examples/raspberry_pi_voice_note.py`](examples/raspberry_pi_voice_note.py)

网关专门提供 `/v1/device/*` 精简路由族，减少单片机 JSON 解析内存开销：
- `POST /v1/device/ingest` — 紧凑字段（`nb`、`title`、`text`/`url`、`ch`）一键上报传感器文本或网页到指定笔记本
- `POST /v1/device/upload-raw` — 直接上传原始音频/文档字节流（经官方 `upload/v1` 最高支持 **200 MiB**）
- `POST /v1/device/ask` — 请求体（`nb`、`q`、`max_chars`）返回截断友好的 `a` 字段，适合 OLED / 语音播报输出

</details>

<details>
<summary><strong>4. AI Agent 标准 MCP 工具挂载（Claude / Cursor / Antigravity）</strong></summary>

服务端实现：[`notebooklm_unified_api/mcp_server.py`](notebooklm_unified_api/mcp_server.py)

在任意支持 MCP `stdio` 的客户端配置（如 `mcp_config.json`）中加入：

```json
{
  "mcpServers": {
    "notebooklm-unified": {
      "command": "nlm-api-mcp",
      "env": {
        "NLM_API_PROXY": "http://127.0.0.1:7890"
      }
    }
  }
}
```

暴露的 **12 个标准本地 MCP Tools**：
`nlm_capabilities` · `nlm_probe` · `nlm_list_notebooks` · `nlm_create_notebook` · `nlm_list_sources` · `nlm_add_url` · `nlm_add_text` · `nlm_add_file` · `nlm_ask` · `nlm_generate_studio` · `nlm_call_official_mcp` · `nlm_check_update`

</details>

<details>
<summary><strong>5. Node.js / cURL 跨语言调用示例</strong></summary>

完整 ESM 示例：[`examples/node_ts_client.mjs`](examples/node_ts_client.mjs)

```bash
# 健康检查（免 API Key）
curl http://127.0.0.1:8788/v1/health

# 硬件设备使用紧凑字段上报一段状态记录
curl -X POST http://127.0.0.1:8788/v1/device/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"nb":"nb_123","title":"Node Telemetry","text":"Battery 92%, Solar 14.2W"}'

# 向知识库提问（需启用 [ch2]）
curl -X POST http://127.0.0.1:8788/v1/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"notebook_id":"nb_123","question":"当前供电和电量是否健康？"}'
```

</details>

---

## 📡 REST API 与云端 MCP 完整端点速查

定义于 [`notebooklm_unified_api/server.py`](notebooklm_unified_api/server.py) 与 [`notebooklm_unified_api/agent_adapters.py`](notebooklm_unified_api/agent_adapters.py)，默认前缀 `/v1`：

| 分组 | Method & Path | 鉴权要求 | 功能说明 |
| :--- | :--- | :--- | :--- |
| **健康与探测** | `GET /v1/health` | 免鉴权 | 轻量级存活探针，适合 Docker / Render / K8s / 设备心跳检测 |
| | `GET /v1/capabilities` | 可选 API Key | 返回当前已激活的个人内测 REST / MCP 与 `[ch2]` 就绪状态 |
| | `GET /v1/probe` | 可选 API Key | 实时探测 `notebook.googleapis.com` REST/MCP 与工具漂移情况 |
| **配置与认证** | `GET /v1/config` | 可选 API Key | 查看脱敏后的当前网关配置 |
| | `PUT /v1/config` | 可选 API Key | 动态更新 `project_id`、代理、默认语言、默认账号与通道优先级 |
| | `POST /v1/auth/client-secret` | 可选 API Key | 导入 `client_secret.json`，当 `project_id` 为空时自动提取回填 |
| **笔记本与资料** | `GET /v1/notebooks` | 可选 API Key | 列出当前账号或项目下的所有 Notebook |
| | `POST /v1/notebooks` | 可选 API Key | 创建一个新的 Notebook |
| | `GET /v1/notebooks/{notebook_id}/sources` | 可选 API Key | 查看指定 Notebook 内的全部来源资料 |
| | `POST /v1/sources/url` | 可选 API Key | 向 Notebook 添加网页/文档 URL 资料 |
| | `POST /v1/sources/text` | 可选 API Key | 向 Notebook 直接写入纯文本来源 |
| | `POST /v1/sources/upload-base64` | 可选 API Key | 云端 Agent 专用 Base64 文件上传（PDF/音视频/文档，最高 200 MiB） |
| **问答 / Studio / MCP** | `POST /v1/ask` | 可选 API Key | 基于指定 Notebook 发起问答（`session_ch2` 提供引用回答） |
| | `POST /v1/studio/generate` | 可选 API Key | 生成音视频 / 幻灯片 / 思维导图 / 测验等 Studio 资产（`session_ch2`） |
| | `POST /v1/mcp/call` | 可选 API Key | 透传调用 Google 官方 Streamable HTTP MCP 工具 |
| **多平台 Agent 适配** | `GET /v1/agents/openapi-chatgpt.json` | 公开 Schema | 动态生成 ChatGPT `.bot` / Custom GPT / Coze / Dify OpenAPI 3.1.0 |
| | `GET /v1/agents/manifests` | 脱敏公开 | 输出全平台 Agent 粘贴配置与推荐指令（绝不泄露真实密钥） |
| | `POST / HEAD /mcp` | 可选 API Key | 云端 Remote Streamable HTTP MCP（`nlm_read` + `nlm_write` 聚合工具） |
| | `POST / HEAD /s/{secret}/mcp` | 路径密钥鉴权 | Gemini Web Connected Apps 免 OAuth 密钥路径直连 MCP |
| **硬件物联网专口** | `POST /v1/device/ingest` | 可选 API Key | 硬件设备低开销紧凑 JSON（`nb`, `title`, `text`/`url`）入库接口 |
| | `POST /v1/device/upload-raw` | 可选 API Key | 硬件设备原始字节流上传入库接口（上限 200 MiB） |
| | `POST /v1/device/ask` | 可选 API Key | 硬件设备窄字段（`nb`, `q`, `max_chars`）精简问答返回接口 |
| **系统维护** | `GET /v1/system/check-update` | 可选 API Key | 查询 GitHub Releases 新版本与上游 MCP 工具漂移状态 |

---

## 🔧 环境变量配置参考

所有参数支持通过环境变量覆盖 `~/.notebooklm_unified_api/config.json`（定义于 [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)）：

| 环境变量 | 说明 | 示例 / 默认值 |
| :--- | :--- | :--- |
| `NLM_API_HOME` | 本地配置文件与 OAuth 缓存存储目录 | `~/.notebooklm_unified_api` |
| `NLM_API_PROJECT_ID` | 个人 Google Cloud Project ID（用于 `x-goog-user-project` 请求头） | 导入 `client_secret.json` 时可自动回填 |
| `NLM_API_DEFAULT_ACCOUNT` | 多账号场景下的默认账号别名 | `default` |
| `NLM_API_DEFAULT_CHANNEL` | 默认路由策略（`auto` / `official_rest` / `official_mcp` / `session_ch2`） | `auto` |
| `NLM_API_LANGUAGE` | 默认输出语言代码 | `zh_Hans` |
| `NLM_API_PROXY` | HTTP / HTTPS 网络代理地址 | `http://127.0.0.1:7890` |
| `NLM_API_KEY` | 开启后要求非健康检查接口携带 `X-API-Key` 或 `Bearer` 令牌 | 留空（公网部署强烈建议设置） |
| `NLM_API_PUBLIC_URL` | 云端公网 HTTPS 根地址（用于生成 ChatGPT OpenAPI 与 Agent Manifest） | `https://your-app.onrender.com` |
| `NLM_API_CLIENT_SECRET_B64` | 云端无状态容器启动时自动解码落盘的 `client_secret.json` Base64 | 用 `nlm-api export-cloud-env --reveal` 生成 |
| `NLM_API_OAUTH_TOKEN_B64` | 云端无状态容器启动时自动解码落盘的 OAuth Token Base64 | 用 `nlm-api export-cloud-env --reveal` 生成 |
| `NLM_API_GITHUB_REPO` | 自动检查更新所跟踪的 GitHub 仓库 | `wangsiyi7/NotebookLM-Unified-API` |

---

## 🔄 自动更新与协议漂移探测

为了第一时间捕获 Google 个人内测 API（`notebook.googleapis.com/mcp`）从 Public Preview 向正式版演进期间的接口变更：

1. **客户端在线检查与自更新**：
   - 执行 `nlm-api check-update` 或调用 `GET /v1/system/check-update`，即时对比 GitHub 最新 Release，并与 `protocol_snapshots/official_mcp_baseline.json`（基线包含 `list_notebooks`、`get_notebook`、`create_notebook`、`update_notebook`、`list_sources`、`get_source`、`create_source` 共 7 个官方工具）对比增删变化。
   - 执行 `nlm-api update --apply` 即可自动完成仓库拉取或 `pip` 升级。
2. **GitHub Actions 每周上游巡检（[`.github/workflows/upstream-watch.yml`](.github/workflows/upstream-watch.yml)）**：
   - 自动定时拉取官方 MCP 工具清单，一旦探测到与基线不一致，自动创建/更新跟踪 Issue。

---

## 🛡️ 安全与隐私边界

- **零密钥入库**：仓库与示例代码不包含任何账号邮箱、个人笔记本 ID 或 OAuth Secret；凭据全部隔离在用户本机 `NLM_API_HOME` 内。
- **可控接入鉴权**：设置 `NLM_API_KEY` 后，除 `/v1/health` 外的所有端点均使用恒定时间比对校验 `X-API-Key` 或 `Authorization: Bearer`。
- **持续集成验证**：每次提交均通过 [`.github/workflows/ci.yml`](.github/workflows/ci.yml) 运行 `pytest` 单元测试。

---

## ❓ 常见问题 FAQ

<details>
<summary><strong>Q1: 没有企业版 / Google Workspace 账号，个人 Gmail 真能直接用官方 API 吗？</strong></summary>

可以。Google `notebook.googleapis.com` Public Preview 本身就是为个人消费者 Gmail 开放的，而且完全免费。你只需建 1 个免费个人 Google Cloud 项目、启用 `notebook.googleapis.com` 并把你的 Gmail 加入 OAuth **Test users** 即可，无需企业许可，也无需提交应用审核。

</details>

<details>
<summary><strong>Q2: <code>nlm-api probe</code> 显示 Official REST 401，而 Official MCP 200 OK，正常吗？</strong></summary>

完全正常。说明你的机器到 `notebook.googleapis.com` 的链路已畅通：`401` 仅提示尚未导入 OAuth Token，按[第 3 步：个人内测 API 配置](#-官方个人内测-api-配置41-步免企业版)运行一次 `nlm-api auth-oauth --client-secret ./client_secret.json` 即可打通。

</details>

<details>
<summary><strong>Q3: 只装核心包而不装 <code>[ch2]</code> 或 FastAPI 可以吗？</strong></summary>

可以。`pip install notebooklm-unified-api` 仅安装最小 SDK 与官方 REST/MCP 依赖；按需再安装 `[mcp]`、`[ch2]` 或 `[all]`。

</details>

---

## 🔗 相关生态项目

- **[NotebookLM-Fleet](https://github.com/wangsiyi7/NotebookLM-Fleet)** — 多账号配额监控、批量问答与 Studio 音视频自动化调度母舰（可无缝充当本网关 `Channel 2` 引擎）。
- **[Colab-Cloud-Relay](https://github.com/wangsiyi7/Colab-Cloud-Relay)** — 云端网盘高带宽零本地流量数据中继站。

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎自由集成、二次开发与硬件联动。
