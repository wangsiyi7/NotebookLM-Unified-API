<div align="center">

<img src="docs/assets/banner-zh.svg" alt="NotebookLM Unified API Architecture Banner" width="100%"/>

<p>
  <strong>简体中文</strong> &nbsp;|&nbsp; <a href="README.en.md">English</a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#-双轨导航选对你的接入方式">双轨上手</a>
  &nbsp;·&nbsp;
  <a href="#-轨道-a小白零代码-3-分钟上手">小白 3 分钟版</a>
  &nbsp;·&nbsp;
  <a href="#-轨道-b开发者与硬件工程师集成">开发者 / IoT 版</a>
  &nbsp;·&nbsp;
  <a href="#-rest-api-完整端点速查17-个路由">API 文档</a>
</p>

[![CI](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml/badge.svg)](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/wangsiyi7/NotebookLM-Unified-API?color=0891b2&label=Release)](https://github.com/wangsiyi7/NotebookLM-Unified-API/releases)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](notebooklm_unified_api/server.py)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP%20%2B%20stdio-f59e0b)](notebooklm_unified_api/mcp_server.py)
[![License](https://img.shields.io/badge/License-MIT-10b981)](LICENSE)

</div>

> **把官方能力与自研灵活性装进同一个轻量级网关**：将 Google NotebookLM Enterprise 官方 REST API、官方 Live MCP 协议以及自研多账号 Chat / Studio 自动化方案融合为一套统一接口——既能让**零基础小白** 3 分钟开箱在浏览器里点点鼠标体验，也能让**软件开发者、AI Agent 与 ESP32 / 树莓派硬件设备**一行依赖直接嵌入生产系统。

---

## 核心能力与三通道矩阵

不同项目对 NotebookLM 的需求截然不同：企业与硬件项目看重官方接口稳定性，AI 研究与内容创作需要交互问答与音视频生成，而 AI Agent 需要标准 MCP 协议。`NotebookLM-Unified-API` 在底层自动协同三条通道，向上只暴露一套简洁模型：

| 通道标识 | 底层协议 / 引擎 | 核心擅长场景 | 认证方式 | 自动降级与互补 |
| :--- | :--- | :--- | :--- | :--- |
| **Channel 1** | Google 官方 Enterprise REST API | 笔记本管理、多源资料入库（URL / 文本 / 字节流） | OAuth 桌面授权 (`client_secret.json`) / `gcloud` | 当未配置企业项目时自动提示并切换 |
| **Channel 1b** | Google 官方 Streamable HTTP MCP | 探测与直连官方 7 大 MCP 工具与协议漂移基线比对 | 零配置可探测 (`200 OK`) + OAuth 令牌调用 | 作为协议基线监控上游变动 |
| **Channel 2** | 自研 `[ch2]` 多账号自动化桥接 | 深度引用问答（`ask`）、Audio/Video/Slide Studio 生产 | 本地会话池（复用 `NotebookLM-Fleet` 架构） | 为官方接口暂未开放的问答/生成能力补位 |

---

## 🧭 双轨导航：选对你的接入方式

无论你是刚接触 AI 工具的新手，还是准备把知识库塞进微服务或单片机里的工程师，这里都有为你定制的最短路径：

| 你的身份 | 推荐路径 | 你将得到什么 | 耗时 |
| :--- | :--- | :--- | :--- |
| **新手 / 非开发者 / 产品体验** | **[轨道 A：小白零代码可视化版](#-轨道-a小白零代码-3-分钟上手)**（附[图文步步指引](docs/QUICKSTART_BEGINNER.md)） | 3 条终端命令 + 打开浏览器 `/docs` 页面直接鼠标试玩，无需写任何代码 | ~3 分钟 |
| **Python / Web / FastAPI 开发者** | **[轨道 B：SDK & FastAPI 路由挂载](#-轨道-b开发者与硬件工程师集成)** | `NotebookLMGateway` 原生 Python 对象，或 3 行代码挂载 `/v1/*` 到现有后端 | ~2 分钟 |
| **嵌入式 / ESP32 / 树莓派工程师** | **[轨道 B：IoT 精简端点 `/v1/device/*`](#-轨道-b开发者与硬件工程师集成)** | 专为小内存设备优化的窄字段 JSON 接口与原始二进制上传入口 + 现成固件示例 | ~5 分钟 |
| **Claude / Cursor / Antigravity Agent** | **[轨道 B：stdio MCP Server (`nlm-api-mcp`)](#-轨道-b开发者与硬件工程师集成)** | 9 个标准化的 MCP Tool，复制 JSON 配置即可让你的 Agent 自主读写笔记本 | ~1 分钟 |

---

## 🟢 轨道 A：小白零代码 3 分钟上手

如果你不想写任何 Python / JS 代码，只想马上在自己电脑上跑起来并用网页操作：

```bash
# 1. 安装完整版（包含网关服务与 MCP 模块）
pip install "notebooklm-unified-api[all]"

# 2. 初始化本地配置目录并自检连通性（绿色即正常）
nlm-api init
nlm-api probe

# 3. 启动网关服务（自带可视化网页界面）
nlm-api serve --host 127.0.0.1 --port 8788
```

启动后，直接在浏览器打开 **`http://127.0.0.1:8788/docs`**，即可在 **Swagger UI** 里直接点击测试创建笔记本、导入网页、向 AI 提问、检查版本更新。

> 需要手把手教你怎么申请 Google OAuth 桌面端 `client_secret.json` 并完成一次登录？请查看专为零基础准备的详细手册：**[小白零代码 5 步上手完整指南 →](docs/QUICKSTART_BEGINNER.md)**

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
        CH1["Channel 1: 官方 Enterprise REST"]
        CH1B["Channel 1b: 官方 Streamable HTTP MCP"]
        CH2["Channel 2: 自研 Fleet 问答 / Studio"]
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
<summary><strong>1. Python SDK 直接调用（同步 / 轻量嵌入式集成）</strong></summary>

源码参考：[`notebooklm_unified_api/gateway.py`](notebooklm_unified_api/gateway.py) · [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)

```python
from notebooklm_unified_api import GatewayConfig, NotebookLMGateway

gw = NotebookLMGateway(GatewayConfig.load())

# 探测官方 REST / MCP 与 Channel 2 就绪状态
print(gw.probe())

# 自动选择可用通道：创建笔记本 -> 注入资料 -> 提问
nb = gw.create_notebook(title="Hardware Telemetry Notes")
gw.add_url(notebook_id=nb["notebook_id"], url="https://example.com/spec")
gw.add_text(notebook_id=nb["notebook_id"], title="Sensor Calibration", content="Temp drift < 0.2C")
answer = gw.ask(notebook_id=nb["notebook_id"], prompt="总结传感器校准阈值与注意事项")
print(answer)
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

你也可以直接启动开箱即用的完整 ASGI App：`uvicorn notebooklm_unified_api.server:create_app --factory --port 8788`。

</details>

<details>
<summary><strong>3. ESP32 / 树莓派等物联网硬件接入（窄包体低内存优化）</strong></summary>

完整固件与边缘脚本示例：
- Arduino / ESP32 HTTP 上报与问答：[`examples/esp32_arduino_ingest.ino`](examples/esp32_arduino_ingest.ino)
- 树莓派语音转写笔记同步：[`examples/raspberry_pi_voice_note.py`](examples/raspberry_pi_voice_note.py)

网关专门提供 `/v1/device/*` 精简路由族，去除了冗余嵌套字段，减少单片机 JSON 解析内存开销：
- `POST /v1/device/ingest` — 一键上报传感器文本/日志到指定笔记本
- `POST /v1/device/upload-raw` — 直接上传原始音频/文本字节流 (`Content-Type: application/octet-stream` 或通用二进制请求体 + 查询参数)
- `POST /v1/device/ask` — 返回精简版 `answer` 字符串，适合 OLED / 语音播报输出

</details>

<details>
<summary><strong>4. AI Agent 标准 MCP 工具挂载（Claude / Cursor / Antigravity）</strong></summary>

服务端实现：[`notebooklm_unified_api/mcp_server.py`](notebooklm_unified_api/mcp_server.py)

在任意支持 MCP `stdio` 的客户端配置文件（如 `mcp_config.json`）中加入：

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

暴露的 **9 个标准 MCP Tools**：
`nlm_capabilities` · `nlm_probe` · `nlm_list_notebooks` · `nlm_create_notebook` · `nlm_add_url` · `nlm_add_text` · `nlm_add_file` · `nlm_ask` · `nlm_check_update`

</details>

<details>
<summary><strong>5. Node.js / cURL 跨语言调用示例</strong></summary>

完整 TypeScript / ESM 示例：[`examples/node_ts_client.mjs`](examples/node_ts_client.mjs)

```bash
# 健康检查（免 API Key）
curl http://127.0.0.1:8788/v1/health

# 硬件设备上送一段状态记录
curl -X POST http://127.0.0.1:8788/v1/device/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"notebook_id":"nb_123","title":"Node Telemetry","content":"Battery 92%, Solar 14.2W"}'

# 向知识库提问
curl -X POST http://127.0.0.1:8788/v1/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"notebook_id":"nb_123","prompt":"当前供电和电量是否健康？"}'
```

</details>

---

## 📡 REST API 完整端点速查（17 个路由）

网关基于 [`notebooklm_unified_api/server.py`](notebooklm_unified_api/server.py) 构建，默认前缀 `/v1`：

| 分组 | Method & Path | 鉴权要求 | 功能说明 |
| :--- | :--- | :--- | :--- |
| **健康与探测** | `GET /v1/health` | 免鉴权 | 轻量级存活探针，适合 Docker / K8s / 设备心跳检测 |
| | `GET /v1/capabilities` | 可选 API Key | 返回当前环境已激活的通道能力与版本信息 |
| | `GET /v1/probe` | 可选 API Key | 实时探测官方 REST、官方 MCP 与 Channel 2 状态及工具漂移情况 |
| **配置与认证** | `GET /v1/config` | 可选 API Key | 查看脱敏后的当前网关配置 |
| | `PUT /v1/config` | 可选 API Key | 动态更新代理、默认语言、默认账号与通道优先级 |
| | `POST /v1/auth/client-secret` | 可选 API Key | 导入并持久化 Google Cloud `client_secret` 桌面授权配置 |
| **笔记本与资料** | `GET /v1/notebooks` | 可选 API Key | 列出当前账号或项目下的所有 Notebook |
| | `POST /v1/notebooks` | 可选 API Key | 创建一个新的 Notebook |
| | `GET /v1/notebooks/{notebook_id}/sources` | 可选 API Key | 查看指定 Notebook 内的全部来源资料 |
| | `POST /v1/sources/url` | 可选 API Key | 向 Notebook 添加网页/文档 URL 资料 |
| | `POST /v1/sources/text` | 可选 API Key | 向 Notebook 直接写入纯文本来源 |
| **问答与官方 MCP** | `POST /v1/ask` | 可选 API Key | 基于指定 Notebook 发起问答（自动路由至可用通道） |
| | `POST /v1/mcp/call` | 可选 API Key | 透传调用 Google 官方 Streamable HTTP MCP 工具 |
| **硬件物联网专口** | `POST /v1/device/ingest` | 可选 API Key | 硬件设备低开销 JSON 文本入库接口 |
| | `POST /v1/device/upload-raw` | 可选 API Key | 硬件设备原始字节流上传入库接口 |
| | `POST /v1/device/ask` | 可选 API Key | 硬件设备窄字段精简问答返回接口 |
| **系统维护** | `GET /v1/system/check-update` | 可选 API Key | 查询 GitHub Releases 新版本与上游 MCP 工具漂移状态 |

---

## 🔧 环境变量配置参考

所有运行参数均支持通过环境变量覆盖本地 `config.json`（定义于 [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)）：

| 环境变量 | 说明 | 示例 / 默认值 |
| :--- | :--- | :--- |
| `NLM_API_HOME` | 本地配置文件与 OAuth 缓存存储目录 | `~/.notebooklm-unified-api` |
| `NLM_API_PROJECT_ID` | Google Cloud 项目 ID（官方 Enterprise REST 使用） | 你的 GCP Project ID |
| `NLM_API_DEFAULT_ACCOUNT` | Channel 2 多账号池默认选用的账号标签 | `default` / 账号别名 |
| `NLM_API_DEFAULT_CHANNEL` | 默认优先调度通道 (`auto` / `official_rest` / `official_mcp` / `ch2`) | `auto` |
| `NLM_API_LANGUAGE` | 默认输出语言偏好 | `zh-CN` |
| `NLM_API_PROXY` | HTTP / HTTPS 网络代理地址 | `http://127.0.0.1:7890` |
| `NLM_API_KEY` | 开启后要求非健康检查接口携带 `X-API-Key` 或 `Bearer` 令牌 | 留空则仅建议本机回环使用 |
| `NLM_API_GITHUB_REPO` | 自动检查更新所跟踪的 GitHub 仓库 | `wangsiyi7/NotebookLM-Unified-API` |

---

## 🔄 自动更新与协议漂移探测

为了避免 Google 上游 MCP 接口悄然新增或变更参数导致下游业务静默失效，本仓库内置了双层演进机制：

1. **客户端在线检查与自更新**：
   - 执行 `nlm-api check-update` 或调用 `GET /v1/system/check-update`，即时对比当前包版本与 GitHub 最新 Release，同时与实时官方 MCP 返回工具集对比 `protocol_snapshots/official_mcp_baseline.json`（基线包含 `list_notebooks`、`get_notebook`、`create_notebook`、`update_notebook`、`list_sources`、`get_source`、`create_source` 共 7 个官方工具）。
   - 执行 `nlm-api update --apply` 即可自动拉取并安装新版。
2. **GitHub Actions 每周上游巡检（[`.github/workflows/upstream-watch.yml`](.github/workflows/upstream-watch.yml)）**：
   - 自动定时拉取官方 MCP 工具清单，一旦探测到与仓库基线不一致，自动生成或更新跟踪 Issue，提醒维护者同步适配。

---

## 🛡️ 安全与隐私边界

- **零密钥入库**：仓库自身与示例代码中不包含任何账号邮箱、个人笔记本 ID 或 OAuth Secret；所有授权文件均落盘在用户主目录（`NLM_API_HOME`）内。
- **可控接入鉴权**：在局域网或公网暴露网关时，只需设置 `NLM_API_KEY`，所有业务端点的请求均会校验 `X-API-Key` 或 `Authorization: Bearer`。
- **持续集成与安全扫描**：每次推送均通过 [`.github/workflows/ci.yml`](.github/workflows/ci.yml) 执行 `pytest` 单元测试。

---

## ❓ 常见问题 FAQ

<details>
<summary><strong>Q1: 没有 Google Cloud Enterprise 项目 ID 还能使用哪些功能？</strong></summary>

你可以立刻使用 `nlm-api probe` 检测官方服务连通性与 MCP 协议状态，使用 `/v1/health`、`/v1/capabilities`、`/v1/system/check-update`；而实际知识库读写和问答只需启用 `[ch2]` 本地自研自动化通道即可完整运行。

</details>

<details>
<summary><strong>Q2: <code>nlm-api probe</code> 显示 Official REST 401，而 Official MCP 200 OK，正常吗？</strong></summary>

完全正常。这说明你的机器到 Google 服务器的链路完全通畅：`401` 仅代表你尚未提供 OAuth 令牌，按[小白指南第 4 步](docs/QUICKSTART_BEGINNER.md#-第-4-步4-步拿到-google-oauth-授权仅官方通道需要)导入 `client_secret.json` 并完成一次授权即可。

</details>

<details>
<summary><strong>Q3: 如何只作为轻量级依赖引用，不装 FastAPI 服务端？</strong></summary>

使用 `pip install notebooklm-unified-api` 即可仅安装最小核心与 CLI / SDK 依赖；按需追加 `[mcp]` 或 `[all]`。

</details>

---

## 🔗 相关生态项目

- **[NotebookLM-Fleet](https://github.com/wangsiyi7/NotebookLM-Fleet)** — 多账号配额监控、批量问答与 Studio 音视频自动化调度母舰（可无缝充当本网关 `Channel 2` 引擎）。
- **[Colab-Cloud-Relay](https://github.com/wangsiyi7/Colab-Cloud-Relay)** — 云端网盘高带宽零本地流量数据中继站。

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎自由集成、二次开发与硬件联动。
