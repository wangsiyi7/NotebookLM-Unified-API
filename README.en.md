<div align="center">

<img src="docs/assets/banner-en.svg" alt="NotebookLM Unified API Architecture Banner" width="100%"/>

<p>
  <a href="README.md">简体中文</a> &nbsp;|&nbsp; <strong>English</strong>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#-dual-track-selector">Quick Selector</a>
  &nbsp;·&nbsp;
  <a href="#-track-a-zero-code-3-minute-beginner-quickstart">Beginner Quickstart</a>
  &nbsp;·&nbsp;
  <a href="#-track-b-developer--hardware-integration">Developers &amp; IoT</a>
  &nbsp;·&nbsp;
  <a href="#-rest-api-endpoint-reference-17-routes">API Reference</a>
</p>

[![CI](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml/badge.svg)](https://github.com/wangsiyi7/NotebookLM-Unified-API/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/wangsiyi7/NotebookLM-Unified-API?color=0891b2&label=Release)](https://github.com/wangsiyi7/NotebookLM-Unified-API/releases)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](notebooklm_unified_api/server.py)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP%20%2B%20stdio-f59e0b)](notebooklm_unified_api/mcp_server.py)
[![License](https://img.shields.io/badge/License-MIT-10b981)](LICENSE)

</div>

> **Official reliability + self-hosted flexibility behind one lightweight gateway**: Unifies Google's NotebookLM Enterprise REST API, live Streamable HTTP MCP protocol, and self-hosted multi-account Chat / Studio automation into a single portable API—accessible to **zero-code beginners via browser Swagger UI**, **Python/FastAPI/Node.js apps**, **AI Agents**, and **ESP32 / Raspberry Pi edge hardware**.

---

## Core Architecture & 3-Channel Fusion Matrix

Every downstream project has different constraints—enterprise deployments need official REST predictability, AI agents expect MCP, while interactive workflows rely on grounded Q&A and audio/video generation. `NotebookLM-Unified-API` bridges all three channels under one clean contract:

| Channel | Underlying Protocol / Engine | Best For | Authentication | Fallback & Synergy |
| :--- | :--- | :--- | :--- | :--- |
| **Channel 1** | Official NotebookLM Enterprise REST API | Notebook lifecycle & multi-source ingestion (URL / text / raw bytes) | Desktop OAuth (`client_secret.json`) / `gcloud` | Transparently routes or surfaces actionable status |
| **Channel 1b** | Official Streamable HTTP MCP | Live upstream capability probing & 7-tool protocol drift baseline checks | Unauthenticated probe (`200 OK`) + OAuth call | Continuously validates upstream schema alignment |
| **Channel 2** | Self-hosted `[ch2]` Multi-Account Pool | Grounded Q&A (`ask`) & Audio/Video/Slide Studio generation | Local session pool (compatible with `NotebookLM-Fleet`) | Complements gaps where official endpoints are unavailable |

---

## 🧭 Dual-Track Selector

Pick the path tailored to your background:

| Persona | Recommended Path | What You Get | Time |
| :--- | :--- | :--- | :--- |
| **Beginner / Non-Coder** | **[Track A: Zero-Code Swagger UI](#-track-a-zero-code-3-minute-beginner-quickstart)** ([Full 5-Step Guide](docs/QUICKSTART_BEGINNER.en.md)) | 3 terminal commands -> click-and-test web playground at `/docs` without writing code | ~3 min |
| **Python / FastAPI Engineer** | **[Track B: Python SDK & 3-Line Router Mount](#-track-b-developer--hardware-integration)** | Native `NotebookLMGateway` client or drop-in `create_notebooklm_router()` | ~2 min |
| **Embedded / ESP32 / Pi Builder** | **[Track B: Edge IoT `/v1/device/*` Routes](#-track-b-developer--hardware-integration)** | Lean JSON payloads & raw byte upload endpoints + ready-to-flash Arduino & Pi examples | ~5 min |
| **Claude / Cursor / Antigravity Agent** | **[Track B: stdio MCP Server (`nlm-api-mcp`)](#-track-b-developer--hardware-integration)** | 9 standardized MCP tools ready to copy into `mcp_config.json` | ~1 min |

---

## 🟢 Track A: Zero-Code 3-Minute Beginner Quickstart

Run NotebookLM locally and interact visually from your browser—zero programming required:

```bash
# 1. Install full bundle (CLI, FastAPI gateway, and MCP server)
pip install "notebooklm-unified-api[all]"

# 2. Initialize local workspace and check Google upstream reachability
nlm-api init
nlm-api probe

# 3. Start the gateway server with built-in interactive web UI
nlm-api serve --host 127.0.0.1 --port 8788
```

Open **`http://127.0.0.1:8788/docs`** in any browser to test creating notebooks, adding web sources, asking questions, and checking updates via **Swagger UI**.

> Need step-by-step instructions on creating a Google Cloud desktop `client_secret.json`? Follow the **[Beginner 5-Step Walkthrough →](docs/QUICKSTART_BEGINNER.en.md)**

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
        CH1["Channel 1: Official Enterprise REST"]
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
<summary><strong>1. Python SDK (Direct Import)</strong></summary>

Source reference: [`notebooklm_unified_api/gateway.py`](notebooklm_unified_api/gateway.py) · [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)

```python
from notebooklm_unified_api import GatewayConfig, NotebookLMGateway

gw = NotebookLMGateway(GatewayConfig.load())

# Inspect live upstream channels
print(gw.probe())

# Auto-dispatched workflow: create notebook -> ingest sources -> ask
nb = gw.create_notebook(title="Hardware Telemetry Notes")
gw.add_url(notebook_id=nb["notebook_id"], url="https://example.com/spec")
gw.add_text(notebook_id=nb["notebook_id"], title="Calibration", content="Thermal drift < 0.2C")
answer = gw.ask(notebook_id=nb["notebook_id"], prompt="Summarize key calibration thresholds.")
print(answer)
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

Or launch the standalone ASGI server directly: `uvicorn notebooklm_unified_api.server:create_app --factory --port 8788`.

</details>

<details>
<summary><strong>3. Hardware & IoT Edge Integration (ESP32 / Raspberry Pi)</strong></summary>

Ready-to-use device examples:
- Arduino / ESP32 HTTP telemetry + Q&A sketch: [`examples/esp32_arduino_ingest.ino`](examples/esp32_arduino_ingest.ino)
- Raspberry Pi voice-note ingestion script: [`examples/raspberry_pi_voice_note.py`](examples/raspberry_pi_voice_note.py)

Dedicated `/v1/device/*` routes minimize RAM usage and JSON parsing overhead for microcontrollers:
- `POST /v1/device/ingest` — Compact JSON ingestion for sensor readings or transcripts
- `POST /v1/device/upload-raw` — Direct raw byte payload upload endpoint
- `POST /v1/device/ask` — Concise `answer` response tailored for displays and TTS playback

</details>

<details>
<summary><strong>4. AI Agent MCP Integration (Claude / Cursor / Antigravity)</strong></summary>

Server implementation: [`notebooklm_unified_api/mcp_server.py`](notebooklm_unified_api/mcp_server.py)

Add to your MCP client configuration (`mcp_config.json`):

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

Exposes **9 standard MCP tools**:
`nlm_capabilities` · `nlm_probe` · `nlm_list_notebooks` · `nlm_create_notebook` · `nlm_add_url` · `nlm_add_text` · `nlm_add_file` · `nlm_ask` · `nlm_check_update`

</details>

<details>
<summary><strong>5. Node.js / cURL Cross-Language Examples</strong></summary>

Full ESM example: [`examples/node_ts_client.mjs`](examples/node_ts_client.mjs)

```bash
# Unauthenticated health probe
curl http://127.0.0.1:8788/v1/health

# Ingest sensor/device log from edge hardware
curl -X POST http://127.0.0.1:8788/v1/device/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"notebook_id":"nb_123","title":"Node Telemetry","content":"Battery 92%, Solar 14.2W"}'

# Query grounded knowledge
curl -X POST http://127.0.0.1:8788/v1/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"notebook_id":"nb_123","prompt":"Is battery and solar telemetry healthy?"}'
```

</details>

---

## 📡 REST API Endpoint Reference (17 Routes)

Defined in [`notebooklm_unified_api/server.py`](notebooklm_unified_api/server.py) under default prefix `/v1`:

| Group | Method & Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| **Health & Probe** | `GET /v1/health` | Public | Lightweight readiness probe for Docker / K8s / IoT heartbeats |
| | `GET /v1/capabilities` | API Key (if set) | Returns active channels and gateway metadata |
| | `GET /v1/probe` | API Key (if set) | Live connectivity probe across Official REST, Official MCP, and Channel 2 + drift check |
| **Config & Auth** | `GET /v1/config` | API Key (if set) | Inspect sanitized runtime gateway configuration |
| | `PUT /v1/config` | API Key (if set) | Update proxy, language, default account, and routing preferences |
| | `POST /v1/auth/client-secret` | API Key (if set) | Store Google Cloud `client_secret` desktop OAuth configuration locally |
| **Notebooks & Sources** | `GET /v1/notebooks` | API Key (if set) | List accessible notebooks |
| | `POST /v1/notebooks` | API Key (if set) | Create a new notebook |
| | `GET /v1/notebooks/{notebook_id}/sources` | API Key (if set) | List ingested sources inside a notebook |
| | `POST /v1/sources/url` | API Key (if set) | Add a web URL source to a notebook |
| | `POST /v1/sources/text` | API Key (if set) | Add raw text content as a notebook source |
| **Q&A & Official MCP** | `POST /v1/ask` | API Key (if set) | Grounded Q&A dispatched automatically across available channels |
| | `POST /v1/mcp/call` | API Key (if set) | Pass-through invocation against Google Official Streamable HTTP MCP |
| **IoT Edge Routes** | `POST /v1/device/ingest` | API Key (if set) | Low-overhead JSON text ingestion for hardware nodes |
| | `POST /v1/device/upload-raw` | API Key (if set) | Raw binary stream upload endpoint for constrained devices |
| | `POST /v1/device/ask` | API Key (if set) | Minimal payload Q&A response for edge displays & TTS |
| **System Maintenance** | `GET /v1/system/check-update` | API Key (if set) | Check latest GitHub Release & upstream MCP tool drift status |

---

## 🔧 Environment Variables

All runtime settings can override local `config.json` via environment variables (defined in [`notebooklm_unified_api/config.py`](notebooklm_unified_api/config.py)):

| Variable | Purpose | Default / Example |
| :--- | :--- | :--- |
| `NLM_API_HOME` | Directory for local config & cached OAuth tokens | `~/.notebooklm-unified-api` |
| `NLM_API_PROJECT_ID` | Google Cloud Project ID (for Official Enterprise REST) | Your GCP Project ID |
| `NLM_API_DEFAULT_ACCOUNT` | Default account key when using Channel 2 pool | `default` |
| `NLM_API_DEFAULT_CHANNEL` | Preferred routing strategy (`auto` / `official_rest` / `official_mcp` / `ch2`) | `auto` |
| `NLM_API_LANGUAGE` | Default response language hint | `zh-CN` |
| `NLM_API_PROXY` | Outbound HTTP/HTTPS proxy URL | `http://127.0.0.1:7890` |
| `NLM_API_KEY` | Enables `X-API-Key` / `Authorization: Bearer` enforcement on `/v1/*` (except `/v1/health`) | Unset (localhost mode) |
| `NLM_API_GITHUB_REPO` | Target GitHub repository checked by update commands | `wangsiyi7/NotebookLM-Unified-API` |

---

## 🔄 Auto-Update & Upstream Protocol Drift Watch

To prevent silent breakage when Google adds or changes official MCP tools upstream, this repository pairs runtime checks with automated CI surveillance:

1. **Client-Side Self-Update**:
   - Run `nlm-api check-update` or hit `GET /v1/system/check-update` to check newer GitHub Releases and diff live Google MCP tools against `protocol_snapshots/official_mcp_baseline.json` (7 baseline tools: `list_notebooks`, `get_notebook`, `create_notebook`, `update_notebook`, `list_sources`, `get_source`, `create_source`).
   - Run `nlm-api update --apply` to upgrade cleanly.
2. **Weekly GitHub Actions Surveillance ([`.github/workflows/upstream-watch.yml`](.github/workflows/upstream-watch.yml))**:
   - Scheduled workflow polls Google's official MCP endpoint and opens/updates a tracking issue automatically if upstream tool definitions drift from the snapshot.

---

## 🛡️ Security & Isolation Boundaries

- **Zero Secrets Committed**: No personal emails, notebook IDs, or OAuth secrets live inside the repository; credentials reside strictly inside user-local `NLM_API_HOME`.
- **Optional Gateway Guard**: Setting `NLM_API_KEY` enforces `X-API-Key` or `Authorization: Bearer` authentication on all non-health routes when exposing the server on LAN/WAN.
- **Automated Verification**: Every commit runs unit tests via [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

---

## ❓ FAQ

<details>
<summary><strong>Q1: Can I use the gateway without a Google Cloud Enterprise Project ID?</strong></summary>

Yes. `nlm-api probe`, `/v1/health`, `/v1/capabilities`, and `/v1/system/check-update` require no Enterprise Project ID. Notebook reads/writes and Q&A work immediately once either Channel 1 credentials or `[ch2]` automation is enabled.

</details>

<details>
<summary><strong>Q2: <code>nlm-api probe</code> shows Official REST 401 and Official MCP 200 OK—is something broken?</strong></summary>

That output confirms your network reaches Google's official endpoints cleanly. `401` simply indicates no OAuth token is present yet—follow [Step 4 of the Beginner Guide](docs/QUICKSTART_BEGINNER.en.md#step-4-4-click-google-oauth-setup-official-channel) to authorize once.

</details>

<details>
<summary><strong>Q3: How do I install only the minimal SDK without FastAPI?</strong></summary>

Run `pip install notebooklm-unified-api` for core CLI & Python SDK functionality, or add `[mcp]` / `[all]` extras when needed.

</details>

---

## 🔗 Ecosystem Repositories

- **[NotebookLM-Fleet](https://github.com/wangsiyi7/NotebookLM-Fleet)** — Multi-account quota pool, batch Chat Q&A, and Studio audio/video automation hub (plugs directly into `Channel 2`).
- **[Colab-Cloud-Relay](https://github.com/wangsiyi7/Colab-Cloud-Relay)** — High-throughput cloud relay bypassing local VPN bandwidth bottlenecks.

---

## 📄 License

Released under the [MIT License](LICENSE).
