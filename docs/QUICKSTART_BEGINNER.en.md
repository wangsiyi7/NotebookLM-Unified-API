<div align="center">

<img src="./assets/banner-en.svg" alt="NotebookLM Unified API" width="100%"/>

<p>
  <a href="QUICKSTART_BEGINNER.md">简体中文</a> &nbsp;|&nbsp; <strong>English</strong>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="../README.en.md">← Back to Repository Home</a>
</p>

<h1>Zero-Code Beginner Guide (5-Step Quickstart)</h1>

<p>No programming experience required. Copy and paste a few commands to spin up your local NotebookLM API gateway with a built-in visual Swagger UI in under 3 minutes.</p>

</div>

---

## 0. What Do You Need?

- A computer with internet access (Windows, macOS, or Linux)
- **Python 3.11 or newer** (run `python --version` in your terminal to verify)
- A Google account for NotebookLM (plus a Google Cloud project if you want to enable the official Enterprise REST channel)

---

## Step 1: Install NotebookLM Unified API

Open your terminal (PowerShell on Windows, Terminal on macOS/Linux) and run:

```bash
pip install "notebooklm-unified-api[all]"
```

> **Tip**: If you cloned the repository from GitHub, run editable install inside the repo root:
> ```bash
> pip install -e ".[all]"
> ```

This installs two ready-to-use commands: `nlm-api` and `nlm-api-mcp`.

---

## Step 2: Initialize & Run Environment Doctor

```bash
nlm-api init
nlm-api doctor
```

- `nlm-api init` creates a clean workspace at `~/.notebooklm-unified-api/` with a local `config.json` (credentials stay strictly on your machine and are never stored inside code repositories).
- `nlm-api doctor` verifies Python dependencies, network proxy configuration, credential readiness, and optional Channel 2 engine availability.

---

## Step 3: Probe Google Upstream Reachability

Before setting up any credentials, test whether your network can reach Google's official NotebookLM endpoints:

```bash
nlm-api probe
```

Expected healthy output:

| Channel | Healthy Status | What It Means |
| :--- | :--- | :--- |
| **Official REST** | `HTTP 401` | **Reachable!** Your network reaches Google's official gateway; it simply needs your OAuth sign-in. |
| **Official MCP** | `HTTP 200 OK` | **Connected!** Also compares live tools against `protocol_snapshots/official_mcp_baseline.json` (7 baseline tools) to detect upstream drift. |

> **Behind an HTTP proxy?** Export `NLM_API_PROXY=http://127.0.0.1:7890` (replace with your proxy port) or save it inside `~/.notebooklm-unified-api/config.json`.

---

## Step 4: 4-Click Google OAuth Setup (Official Channel)

To unlock the official Enterprise REST API (`Channel 1`):

1. Open [Google Cloud Console](https://console.cloud.google.com/), pick or create a project, go to **APIs & Services -> Library**, and enable **Discovery Engine API**.
2. Go to **OAuth consent screen** and add your Google account under Test Users.
3. Go to **Credentials -> Create Credentials -> OAuth client ID**, choose **Desktop app**, and download the JSON file (e.g., `client_secret.json`).
4. Authenticate once from your terminal:

```bash
nlm-api auth-oauth --client-secret /path/to/client_secret.json
```

Approve access in the browser popup. Tokens are persisted locally in your config directory and automatically refreshed.

> **Prefer trying without Google Cloud first?** When paired with the `[ch2]` self-hosted browser pool backend, `Channel 2` supports interactive Chat (`/v1/ask`) and Studio generation without requiring an Enterprise project ID.

---

## Step 5: Launch the Visual Swagger UI (Zero Code)

Start the local gateway:

```bash
nlm-api serve --host 127.0.0.1 --port 8788
```

Open your browser and navigate to:

> **Interactive Playground (Swagger UI)**: `http://127.0.0.1:8788/docs`

Click any endpoint right inside the browser:

1. Expand `GET /v1/probe` -> click **Try it out** -> **Execute** to inspect upstream health.
2. Expand `POST /v1/notebooks` -> pass `{"title": "My First Notebook"}` -> **Execute**.
3. Expand `POST /v1/sources/url` -> ingest any web article into that notebook.
4. Expand `POST /v1/ask` -> ask grounded questions and receive cited answers immediately.

---

## Step 6 (Bonus): Self-Update & Upstream Drift Watch

Keep your local gateway aligned with new releases and upstream Google MCP tool additions:

```bash
# Check GitHub Releases + compare live Google MCP tool definitions
nlm-api check-update

# Apply upgrade safely in one command
nlm-api update --apply
```

---

## Beginner FAQ

<details>
<summary><strong>1. How do I expose this safely on my LAN for ESP32 / Raspberry Pi / mobile?</strong></summary>

By default `--host 127.0.0.1` restricts traffic to localhost. Before binding `0.0.0.0`, set a strong API key:
- Windows PowerShell: `$env:NLM_API_KEY="your-strong-secret-key"`
- macOS / Linux: `export NLM_API_KEY="your-strong-secret-key"`
Once configured, every route except `/v1/health` requires `X-API-Key` or `Authorization: Bearer`.

</details>

<details>
<summary><strong>2. My terminal says <code>nlm-api</code> command is not found?</strong></summary>

Your Python `Scripts/` folder is not on `PATH`. Run the module directly instead:
```bash
python -m notebooklm_unified_api.cli serve
```

</details>

<details>
<summary><strong>3. Can I inspect status without an Enterprise Project ID?</strong></summary>

Yes. `GET /v1/health`, `GET /v1/capabilities`, `GET /v1/probe`, and `GET /v1/system/check-update` work immediately without an Enterprise Project ID. Reading/writing notebooks uses either Channel 1 credentials or your Channel 2 (`[ch2]`) engine.

</details>
