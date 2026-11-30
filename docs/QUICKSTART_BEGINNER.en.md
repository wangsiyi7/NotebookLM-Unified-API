<div align="center">

<img src="./assets/banner-en.svg" alt="NotebookLM Unified API" width="100%"/>

<p>
  <a href="QUICKSTART_BEGINNER.md">简体中文</a> &nbsp;|&nbsp; <strong>English</strong>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="../README.en.md">← Back to Repository Home</a>
</p>

<h1>Zero-Code 5-Step Beginner Guide (Official Personal Beta API)</h1>

<p><strong>No Gemini Enterprise or Google Workspace subscription required.</strong> Google's November 2026 Public Preview (<code>notebook.googleapis.com</code>) is <strong>free for ordinary consumer Gmail accounts</strong>. Follow these copy-paste steps to unlock the official API and browser Swagger playground without writing code.</p>

</div>

---

## 0. Prerequisites

- Windows, macOS, or Linux machine with internet access
- **Python 3.11 or newer** (check with `python --version`)
- A **consumer Gmail account** (Personal Public Preview targets personal `@gmail.com` accounts—no Enterprise license required)

---

## Step 1: Install NotebookLM Unified API

Open your terminal and run:

```bash
pip install "notebooklm-unified-api[all]"
```

> **From cloned source?** Run `pip install -e ".[all]"` inside the repository directory.

This installs both `nlm-api` and `nlm-api-mcp` CLI commands.

---

## Step 2: Initialize Workspace & Probe Google Personal Beta Upstream

```bash
nlm-api init
nlm-api probe
```

- `nlm-api init` creates a clean local home at `~/.notebooklm_unified_api/` with `config.json` (secrets stay strictly on your machine).
- `nlm-api probe` tests reachability directly against Google's Personal Beta endpoints:

| Channel | Healthy Probe Status | Meaning |
| :--- | :--- | :--- |
| **Official REST (`notebook.googleapis.com/v1`)** | `HTTP 401` | **Reachable!** Your network connects cleanly to Google's Personal Beta REST API; it just needs Step 3 OAuth consent. |
| **Official MCP (`notebook.googleapis.com/mcp`)** | `HTTP 200 OK` | **Connected!** Compares live official tools against `protocol_snapshots/official_mcp_baseline.json` (7 tools) for schema drift. |

> **Behind an HTTP proxy?** Export `NLM_API_PROXY=http://127.0.0.1:7890` or pass `--proxy http://127.0.0.1:7890` to `nlm-api init`.

---

## Step 3: 4-Minute Setup for Official Personal Beta Gemini Notebook API

> **Important distinction**: You do **NOT** need Gemini Enterprise or Discovery Engine API. Enable `notebook.googleapis.com` directly using these **4 + 1 steps**:

1. **Create 1 Free Personal Google Cloud Project**  
   Open [https://console.cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate), create a project, and note its **Project ID** (1 free project can serve multiple personal Gmail accounts).

2. **Enable Gemini Notebook API (`notebook.googleapis.com`)**  
   Select that project at the top-left and click **Enable**:  
   [https://console.cloud.google.com/apis/library/notebook.googleapis.com](https://console.cloud.google.com/apis/library/notebook.googleapis.com)

3. **Configure OAuth Consent Screen & Add Test Users (Crucial)**  
   Open [https://console.cloud.google.com/auth/audience](https://console.cloud.google.com/auth/audience):  
   - Choose **External**, keep the app in **Testing** mode (**no Google verification review needed!**), and add your **consumer Gmail address(es)** under **Test users**.

4. **Create Desktop OAuth Credentials & Authenticate in One Command**  
   Open [https://console.cloud.google.com/auth/clients](https://console.cloud.google.com/auth/clients) -> **Create Client** -> **Desktop app** -> **Download JSON** (`client_secret.json`).  
   Run:

   ```bash
   nlm-api auth-oauth --client-secret /path/to/client_secret.json
   ```

   This automatically imports `client_secret.json`, extracts `project_id` into your config if unset, opens the browser consent prompt once, and persists auto-refreshing OAuth tokens at `~/.notebooklm_unified_api/tokens/oauth_default.json`.

5. **Mandatory First-Run Browser Initialization**  
   Before your first API call with that Gmail, visit [https://notebooklm.google.com/](https://notebooklm.google.com/) (or [https://notebook.google.com/](https://notebook.google.com/)) once in a browser—otherwise the initial API call returns `404 NOT_FOUND`.

---

## Step 4: Launch the Visual Swagger UI (Zero Code)

```bash
nlm-api serve --host 127.0.0.1 --port 8788
```

Open your browser at:

> **Interactive Playground (Swagger UI)**: `http://127.0.0.1:8788/docs`

Test everything visually with clicks:

1. `GET /v1/probe` -> verify Official Personal Beta REST & MCP connectivity.
2. `POST /v1/notebooks` -> pass `{"title": "My Personal Beta Notebook"}`.
3. `POST /v1/sources/url` -> add web URLs (`POST /v1/device/upload-raw` supports raw media/PDF uploads up to **200 MiB**).
4. With optional `[ch2]` (`pip install "notebooklm-unified-api[ch2]"`), `POST /v1/ask` handles grounded Q&A while Channel 2 complements Studio audio/video features not yet exposed on Official v1/MCP.

---

## Step 5 (Bonus): Auto-Update & Protocol Drift Watch

```bash
# Check GitHub Releases + compare live notebook.googleapis.com/mcp tool schemas
nlm-api check-update

# Apply upgrade safely
nlm-api update --apply
```

---

## Beginner Troubleshooting FAQ

<details>
<summary><strong>1. Getting <code>HTTP 404 NOT_FOUND</code> from Official REST?</strong></summary>

Sign into `https://notebooklm.google.com/` once in a browser using that exact Gmail account so Google provisions your NotebookLM workspace, then retry.

</details>

<details>
<summary><strong>2. Getting <code>HTTP 403</code> Permission Denied?</strong></summary>

Check three items:
1. You enabled `notebook.googleapis.com` (Personal Beta), not Discovery Engine / Enterprise;
2. Your Gmail is listed under OAuth Consent Screen -> **Test users**;
3. You are authenticating a consumer `@gmail.com` account (Public Preview does not support Google Workspace domain accounts).

</details>

<details>
<summary><strong>3. How do I protect LAN access for ESP32 / Raspberry Pi?</strong></summary>

Set `NLM_API_KEY` before starting on `0.0.0.0`:
- PowerShell: `$env:NLM_API_KEY="your-strong-secret-key"`
- macOS / Linux: `export NLM_API_KEY="your-strong-secret-key"`
All endpoints except `/v1/health` will require `X-API-Key` or `Authorization: Bearer`.

</details>
