<div align="center">

<img src="docs/assets/banner-en.svg" alt="NotebookLM Unified API Architecture Banner" width="100%"/>

<p>
  <a href="README.md">简体中文</a> &nbsp;|&nbsp; <strong>English</strong>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#-official-personal-beta-api-setup-41-steps-no-enterprise-needed">Personal Beta Setup</a>
  &nbsp;·&nbsp;
  <a href="#-universal-agent-compatibility--one-click-cloud-deploy">Agents &amp; Cloud Deploy</a>
  &nbsp;·&nbsp;
  <a href="#-dual-track-selector">Quick Selector</a>
  &nbsp;·&nbsp;
  <a href="#-track-a-zero-code-3-minute-beginner-quickstart">Beginner Quickstart</a>
  &nbsp;·&nbsp;
  <a href="#-track-b-developer--hardware-integration">Developers &amp; IoT</a>
  &nbsp;·&nbsp;
  <a href="#-rest-api--remote-mcp-endpoint-reference">API Reference</a>
</p>

[![CI](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml/badge.svg)](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/wangsiyi7/NotebookLM-Unified-API?color=0891b2&label=Release)](https://github.com/wangsiyi7/NotebookLM-Unified-API/releases)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](notebooklm_unified_api/server.py)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP%20%2B%20stdio-f59e0b)](notebooklm_unified_api/mcp_server.py)
[![License](https://img.shields.io/badge/License-MIT-10b981)](LICENSE)

</div>

> **Built for individual builders—no Gemini Enterprise or paid Google Workspace license required.**  
> Unifies Google's November 2026 **Official Personal Beta Gemini Notebook API (`notebook.googleapis.com/v1` + `upload/v1`)** for consumer Gmail accounts, **Official Live MCP (`notebook.googleapis.com/mcp`)**, and optional multi-account `notebooklm-py` (`[ch2]`) automation behind one lightweight gateway—serving **zero-code beginners via Swagger UI**, **Python/FastAPI/Node.js apps**, **AI Agents**, and **ESP32 / Raspberry Pi edge devices**, with built-in self-update & upstream drift checks.

---

## Core Architecture & 3-Channel Fusion Matrix

| Channel | Upstream Endpoint / Engine | Capabilities & Scope | Access & Auth | Synergy |
| :--- | :--- | :--- | :--- | :--- |
| **Channel 1a** (`official_rest`) | `notebook.googleapis.com/v1` + `upload/v1` | Notebooks & sources CRUD, URL/text ingest, native binary uploads up to **200 MiB** | **Free for consumer `@gmail.com`** (no Enterprise needed); auto-refreshing desktop OAuth | Zero cookie expiry; primary CRUD & upload channel |
| **Channel 1b** (`official_mcp`) | `notebook.googleapis.com/mcp` | Official Streamable HTTP 7-tool MCP access & schema drift baseline verification | Unauthenticated reachability probe (`200 OK`); OAuth Bearer for `tools/call` | Continuously tracked against `official_mcp_baseline.json` |
| **Channel 2** (`session_ch2`) | Optional `[ch2]` (`notebooklm-py` / `NotebookLM-Fleet`) | Grounded Q&A (`ask`) & Studio Audio/Video/Slide generation | Local session pool | Fills Q&A & Studio gaps not yet exposed in Official v1/MCP |

> **Why Personal Beta (`notebook.googleapis.com`)?** Most builders do not hold an Enterprise / Workspace license. Google's Personal Public Preview lets you enable `notebook.googleapis.com` inside a **single free personal GCP project** and authorize consumer Gmail accounts under OAuth Testing mode without app verification review.

---

## 🔑 Official Personal Beta API Setup (4+1 Steps, No Enterprise Needed)

Follow these verified steps (**do NOT** enable Discovery Engine / Gemini Enterprise):

1. **Create 1 Free Personal Google Cloud Project**: Visit [console.cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate) and note its **Project ID** (sent as `x-goog-user-project`; 1 project serves multiple personal Gmail accounts).
2. **Enable Gemini Notebook API (`notebook.googleapis.com`)**: Open [APIs Library -> notebook.googleapis.com](https://console.cloud.google.com/apis/library/notebook.googleapis.com) and click **Enable**.
3. **Configure OAuth Consent Screen & Test Users**: Open [OAuth Audience](https://console.cloud.google.com/auth/audience), select **External**, leave publishing status in **Testing** (**no Google review required**), and add your **consumer Gmail address(es)** under **Test users** (Public Preview supports consumer Gmail only, not Workspace accounts).
4. **Download Desktop `client_secret.json` & Authenticate in One Command**: Open [OAuth Clients](https://console.cloud.google.com/auth/clients) -> **Create Client** -> **Desktop app** -> **Download JSON**, then run:
   ```bash
   pip install "notebooklm-unified-api[all]"
   nlm-api auth-oauth --client-secret ./client_secret.json
   ```
   > Automatically stores `client_secret.json`, auto-populates `project_id` into `~/.notebooklm_unified_api/config.json`, opens browser consent once, and caches auto-refreshing `refresh_token`.
5. **Mandatory First-Run Browser Initialization**: Visit [notebooklm.google.com](https://notebooklm.google.com/) once in a browser with that Gmail before your first API call (otherwise the initial call returns `404 NOT_FOUND`).

> Prefer a detailed walkthrough with `403`/`404` troubleshooting? See the **[Zero-Code 5-Step Beginner Guide ->](docs/QUICKSTART_BEGINNER.en.md)**.

---

## 🧭 Dual-Track Selector

| Persona | Recommended Path | What You Get | Time |
| :--- | :--- | :--- | :--- |
| **Beginner / Non-Coder** | **[Track A: Zero-Code Swagger UI](#-track-a-zero-code-3-minute-beginner-quickstart)** ([Full 5-Step Guide](docs/QUICKSTART_BEGINNER.en.md)) | 3 terminal commands -> browser playground at `/docs` with zero coding | ~3 min |
| **Python / FastAPI Engineer** | **[Track B: Python SDK & 3-Line Router Mount](#-track-b-developer--hardware-integration)** | Async `NotebookLMGateway` client or drop-in `create_notebooklm_router()` | ~2 min |
| **Embedded / ESP32 / Pi Builder** | **[Track B: Edge IoT `/v1/device/*` Routes](#-track-b-developer--hardware-integration)** | Lean JSON payloads & 200 MiB raw byte uploads + Arduino/Pi examples | ~5 min |
| **Claude / Cursor / Antigravity Agent** | **[Track B: stdio MCP Server (`nlm-api-mcp`)](#-track-b-developer--hardware-integration)** | 12 local stdio MCP tools or Remote Streamable HTTP `/mcp` | ~1 min |
| **ChatGPT `.bot` / Gemini / Coze / Dify** | **[Universal Agent Compatibility & Cloud Deploy](#-universal-agent-compatibility--one-click-cloud-deploy)** ([Full Cloud Guide](docs/CLOUD_DEPLOY_AGENTS.en.md)) | Auto-generated ChatGPT OpenAPI 3.1.0, Gemini secret-path MCP, and Render/Docker/Cloudflare 1-click deploy | ~3 min |

---

## 🤖 Universal Agent Compatibility & One-Click Cloud Deploy

Built-in **Universal Agent Adapters** and **Cloud Deployment Templates** let any cloud AI Agent use **100% of NotebookLM capabilities** (CRUD, URL/text, 200 MiB Base64 uploads, grounded Q&A, Studio generation, and Official MCP passthrough):

| Agent Platform | Native Protocol | One-Click Endpoint |
| :--- | :--- | :--- |
| **ChatGPT Custom GPT / `.bot`** | OpenAPI 3.1.0 Actions (12 full-capability operations + `x-openai-isConsequential` + Bearer auth) | `https://<domain>/v1/agents/openapi-chatgpt.json` |
| **Gemini Web Connected Apps** | Secret-path Remote Streamable HTTP MCP (2 composite tools `nlm_read` / `nlm_write`, minimal consent prompts) | `https://<domain>/s/<NLM_API_KEY>/mcp` |
| **Claude / Cursor / Antigravity** | Remote Streamable HTTP MCP (`POST /mcp`) or local stdio `nlm-api-mcp` (12 tools) | `https://<domain>/mcp` + `Bearer` |
| **Coze / Dify / FastGPT / n8n** | OpenAPI 3.1.0 import + OpenAI Function Calling tool schemas | `GET /v1/agents/manifests` |

### 3-Step Cloud Launch (Zero-Cost Options Included)

```bash
# 1. Export your local Personal Beta OAuth credentials as Base64 cloud env vars
nlm-api export-cloud-env --reveal

# 2. Deploy via any bundled template:
#    - Zero-credit-card instant HTTPS: docker compose --profile tunnel up -d
#    - Render.com Free Blueprint: bundled render.yaml + Dockerfile
#    - Railway / Fly.io: bundled railway.toml / fly.toml

# 3. Export ready-to-paste Agent configs (OpenAPI + GPT Instructions + Multi-Platform Manifests)
nlm-api agent-export --base-url https://your-gateway-domain.example.com --out ./agent-pack
```

> Full step-by-step cloud & Agent instructions: **[Multi-Agent & Cloud Deployment Guide ->](docs/CLOUD_DEPLOY_AGENTS.en.md)**

---

## 🟢 Track A: Zero-Code 3-Minute Beginner Quickstart

```bash
# 1. Install full bundle (CLI, FastAPI gateway, and MCP server)
pip install "notebooklm-unified-api[all]"

# 2. Initialize workspace and probe Google Personal Beta endpoints (REST 401 + MCP 200 = healthy)
nlm-api init
nlm-api probe

# 3. Import client_secret.json & complete browser OAuth consent
nlm-api auth-oauth --client-secret ./client_secret.json

# 4. Launch the gateway with built-in Swagger UI
nlm-api serve --host 127.0.0.1 --port 8788
```

Open **`http://127.0.0.1:8788/docs`** to create notebooks, ingest sources, ask questions, and check updates right from your browser.

---

## ⚙️ Track B: Developer & Hardware Integration

### Architecture & Request Flow

```mermaid
flowchart LR
    subgraph Clients["Connected Clients (Zero-Lock-In Reuse)"]
        C1["Browser / Swagger UI"]
        C2["Python SDK / FastAPI / Node.js"]
        C3["ESP32 / Raspberry Pi (/v1/device/*)"]
        C4["AI Agent (stdio MCP: nlm-api-mcp)"]
    end

    subgraph Core["NotebookLM Unified Gateway"]
        AUTH["Auth Layer: X-API-Key / Bearer"]
        ROUTER["Unified Router (/v1)"]
        AUTO["Smart Channel Dispatcher & Fallback"]
        WATCH["GitHub Release + MCP Drift Monitor"]
    end

    subgraph Upstream["Upstream Backends"]
        CH1["Channel 1a: Official Personal Beta REST/Upload v1"]
        CH1B["Channel 1b: Official Streamable HTTP MCP"]
        CH2["Channel 2: Fleet Chat & Studio"]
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

### Copy-Paste Integration Recipes (Expandable)

<details open>
<summary><strong>1. Async Python SDK</strong></summary>

Source reference: [`notebooklm_unified_api/gateway.py`](notebooklm_unified_api/gateway.py) · [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)

```python
import asyncio
from notebooklm_unified_api import NotebookLMGateway, load_config

async def demo() -> None:
    gw = NotebookLMGateway(load_config())

    # Inspect Personal Beta REST (notebook.googleapis.com) + Official MCP reachability
    print(await gw.probe())

    # Create notebook -> ingest sources (dispatched via Personal Beta REST / MCP / Ch2)
    nb = await gw.create_notebook(title="Hardware Telemetry Notes")
    nb_id = nb["data"]["id"]
    await gw.add_url(notebook_id=nb_id, url="https://example.com/spec")
    await gw.add_text(notebook_id=nb_id, title="Calibration", content="Thermal drift < 0.2C")

    # Requires optional [ch2] for grounded Q&A
    answer = await gw.ask(notebook_id=nb_id, question="Summarize key calibration thresholds.")
    print(answer)

asyncio.run(demo())
```

</details>

<details>
<summary><strong>2. Embed Into Any Existing FastAPI App in 3 Lines</strong></summary>

Full runnable example: [`examples/fastapi_embed.py`](examples/fastapi_embed.py)

```python
from fastapi import FastAPI
from notebooklm_unified_api import create_notebooklm_router

app = FastAPI(title="My Existing Backend")
app.include_router(create_notebooklm_router(prefix="/v1"))
```

Or run standalone via ASGI: `uvicorn notebooklm_unified_api.server:create_app --factory --port 8788`.

</details>

<details>
<summary><strong>3. Hardware & IoT Edge Integration (ESP32 / Raspberry Pi)</strong></summary>

Ready-to-use device examples:
- Arduino / ESP32 HTTP telemetry + Q&A sketch: [`examples/esp32_arduino_ingest.ino`](examples/esp32_arduino_ingest.ino)
- Raspberry Pi voice-note ingestion script: [`examples/raspberry_pi_voice_note.py`](examples/raspberry_pi_voice_note.py)

Dedicated `/v1/device/*` routes keep payloads tiny for constrained microcontrollers:
- `POST /v1/device/ingest` — Compact JSON (`nb`, `title`, `text`/`url`, `ch`)
- `POST /v1/device/upload-raw` — Raw binary stream upload (up to **200 MiB** via Official `upload/v1`)
- `POST /v1/device/ask` — Truncated `a` response tailored for OLEDs & TTS (`nb`, `q`, `max_chars`)

</details>

<details>
<summary><strong>4. AI Agent MCP Integration (Claude / Cursor / Antigravity)</strong></summary>

Server implementation: [`notebooklm_unified_api/mcp_server.py`](notebooklm_unified_api/mcp_server.py)

Add to your `mcp_config.json`:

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

Exposes **12 standard local MCP tools**:
`nlm_capabilities` · `nlm_probe` · `nlm_list_notebooks` · `nlm_create_notebook` · `nlm_list_sources` · `nlm_add_url` · `nlm_add_text` · `nlm_add_file` · `nlm_ask` · `nlm_generate_studio` · `nlm_call_official_mcp` · `nlm_check_update`

</details>

<details>
<summary><strong>5. Node.js / cURL Cross-Language Examples</strong></summary>

Full ESM example: [`examples/node_ts_client.mjs`](examples/node_ts_client.mjs)

```bash
# Unauthenticated health probe
curl http://127.0.0.1:8788/v1/health

# Ingest sensor/device telemetry using compact /v1/device/ingest schema
curl -X POST http://127.0.0.1:8788/v1/device/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"nb":"nb_123","title":"Node Telemetry","text":"Battery 92%, Solar 14.2W"}'

# Query grounded knowledge (requires [ch2])
curl -X POST http://127.0.0.1:8788/v1/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"notebook_id":"nb_123","question":"Is battery and solar telemetry healthy?"}'
```

</details>

---

## 📡 REST API & Remote MCP Endpoint Reference

Defined in [`notebooklm_unified_api/server.py`](notebooklm_unified_api/server.py) and [`notebooklm_unified_api/agent_adapters.py`](notebooklm_unified_api/agent_adapters.py) under default prefix `/v1`:

| Group | Method & Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| **Health & Probe** | `GET /v1/health` | Public | Lightweight readiness probe for Docker / Render / K8s / IoT heartbeats |
| | `GET /v1/capabilities` | API Key (if set) | Returns Personal Beta REST / MCP & `[ch2]` readiness metadata |
| | `GET /v1/probe` | API Key (if set) | Live connectivity probe across `notebook.googleapis.com` REST/MCP + drift check |
| **Config & Auth** | `GET /v1/config` | API Key (if set) | Inspect sanitized runtime configuration |
| | `PUT /v1/config` | API Key (if set) | Update `project_id`, proxy, language, default account & routing |
| | `POST /v1/auth/client-secret` | API Key (if set) | Store Desktop OAuth `client_secret.json` & auto-populate empty `project_id` |
| **Notebooks & Sources** | `GET /v1/notebooks` | API Key (if set) | List accessible notebooks |
| | `POST /v1/notebooks` | API Key (if set) | Create a new notebook |
| | `GET /v1/notebooks/{notebook_id}/sources` | API Key (if set) | List ingested sources inside a notebook |
| | `POST /v1/sources/url` | API Key (if set) | Add a web URL source to a notebook |
| | `POST /v1/sources/text` | API Key (if set) | Add raw text/markdown as a notebook source |
| | `POST /v1/sources/upload-base64` | API Key (if set) | Base64 binary upload for JSON-only cloud Agents (up to 200 MiB) |
| **Q&A / Studio / MCP** | `POST /v1/ask` | API Key (if set) | Grounded Q&A (via `session_ch2`) |
| | `POST /v1/studio/generate` | API Key (if set) | Generate Audio/Video/Slide/Quiz Studio artifacts (via `session_ch2`) |
| | `POST /v1/mcp/call` | API Key (if set) | Pass-through invocation against Google Official Streamable HTTP MCP |
| **Universal Agents** | `GET /v1/agents/openapi-chatgpt.json` | Public Schema | Dynamic OpenAPI 3.1.0 schema for ChatGPT `.bot` / Custom GPT / Coze / Dify |
| | `GET /v1/agents/manifests` | Sanitized Public | Ready-to-paste configs & system prompts (never leaks real secrets) |
| | `POST / HEAD /mcp` | API Key (if set) | Remote Streamable HTTP MCP (`nlm_read` + `nlm_write` composite tools) |
| | `POST / HEAD /s/{secret}/mcp` | Secret Path | Gemini Web Connected Apps secret-path Remote MCP (no OAuth required) |
| **IoT Edge Routes** | `POST /v1/device/ingest` | API Key (if set) | Compact JSON ingestion (`nb`, `title`, `text`/`url`) for hardware nodes |
| | `POST /v1/device/upload-raw` | API Key (if set) | Raw binary stream upload (up to 200 MiB) |
| | `POST /v1/device/ask` | API Key (if set) | Minimal Q&A payload (`nb`, `q`, `max_chars` -> `a`) for displays & TTS |
| **System Maintenance** | `GET /v1/system/check-update` | API Key (if set) | Check latest GitHub Release & upstream MCP tool drift status |

---

## 🔧 Environment Variables

Defined in [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py) to override `~/.notebooklm_unified_api/config.json`:

| Variable | Purpose | Default / Example |
| :--- | :--- | :--- |
| `NLM_API_HOME` | Directory for local config & cached OAuth tokens | `~/.notebooklm_unified_api` |
| `NLM_API_PROJECT_ID` | Free personal Google Cloud Project ID (`x-goog-user-project`) | Auto-filled from `client_secret.json` |
| `NLM_API_DEFAULT_ACCOUNT` | Default account alias | `default` |
| `NLM_API_DEFAULT_CHANNEL` | Preferred routing strategy (`auto` / `official_rest` / `official_mcp` / `session_ch2`) | `auto` |
| `NLM_API_LANGUAGE` | Default Studio language hint | `zh_Hans` |
| `NLM_API_PROXY` | Outbound HTTP/HTTPS proxy URL | `http://127.0.0.1:7890` |
| `NLM_API_KEY` | Enforces `X-API-Key` / `Authorization: Bearer` on `/v1/*` and `/mcp` | Unset (strongly recommended for cloud) |
| `NLM_API_PUBLIC_URL` | Public HTTPS URL embedded in ChatGPT OpenAPI & Agent manifests | `https://your-app.onrender.com` |
| `NLM_API_CLIENT_SECRET_B64` | Base64 `client_secret.json` auto-decoded on cloud container startup | Generate via `nlm-api export-cloud-env --reveal` |
| `NLM_API_OAUTH_TOKEN_B64` | Base64 OAuth token auto-decoded on cloud container startup | Generate via `nlm-api export-cloud-env --reveal` |
| `NLM_API_GITHUB_REPO` | Target GitHub repository checked by update commands | `wangsiyi7/NotebookLM-Unified-API` |

---

## 🔄 Auto-Update & Upstream Protocol Drift Watch

To track upstream evolution cleanly as Google's Personal Beta API (`notebook.googleapis.com/mcp`) matures:

1. **Client-Side Self-Update**:
   - Run `nlm-api check-update` or `GET /v1/system/check-update` to check newer GitHub Releases and diff live Google MCP tools against `protocol_snapshots/official_mcp_baseline.json` (7 tools: `list_notebooks`, `get_notebook`, `create_notebook`, `update_notebook`, `list_sources`, `get_source`, `create_source`).
   - Run `nlm-api update --apply` to upgrade cleanly.
2. **Weekly GitHub Actions Surveillance ([`.github/workflows/upstream-watch.yml`](.github/workflows/upstream-watch.yml))**:
   - Scheduled workflow polls `notebook.googleapis.com/mcp` and opens/updates a tracking issue whenever upstream tool schemas drift.

---

## 🛡️ Security & Isolation Boundaries

- **Zero Secrets Committed**: No personal emails, notebook IDs, or OAuth secrets live inside the repository; credentials reside strictly inside user-local `NLM_API_HOME`.
- **Optional Gateway Guard**: Setting `NLM_API_KEY` enforces `X-API-Key` / `Authorization: Bearer` verification via constant-time `hmac.compare_digest` on all non-health routes.
- **Automated Verification**: Every commit runs unit tests via [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## ❓ FAQ

<details>
<summary><strong>Q1: Do consumer Gmail accounts really work without Gemini Enterprise / Workspace?</strong></summary>

Yes. Google's `notebook.googleapis.com` Public Preview specifically targets consumer `@gmail.com` accounts at zero cost. Creating 1 free GCP project, enabling `notebook.googleapis.com`, and adding your Gmail under OAuth **Test users** gives immediate access without Enterprise licensing or app verification review.

</details>

<details>
<summary><strong>Q2: <code>nlm-api probe</code> shows Official REST 401 and Official MCP 200 OK—is that normal?</strong></summary>

Yes—your network reaches `notebook.googleapis.com` cleanly. `401` just means no OAuth token is cached yet; run `nlm-api auth-oauth --client-secret ./client_secret.json` once to sign in.

</details>

<details>
<summary><strong>Q3: Can I install only the minimal SDK without FastAPI or `[ch2]`?</strong></summary>

Yes. Run `pip install notebooklm-unified-api` for the lean core SDK & CLI, adding `[mcp]`, `[ch2]`, or `[all]` only when needed.

</details>

---

## 🔗 Ecosystem Repositories

- **[NotebookLM-Fleet](https://github.com/wangsiyi7/NotebookLM-Fleet)** — Multi-account quota pool, batch Chat Q&A, and Studio audio/video automation hub (plugs directly into `Channel 2`).
- **[Colab-Cloud-Relay](https://github.com/wangsiyi7/Colab-Cloud-Relay)** — High-throughput cloud relay bypassing local VPN bandwidth bottlenecks.

---

## 📄 License

Released under the [MIT License](LICENSE).
