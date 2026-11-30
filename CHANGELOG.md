# Changelog

## v0.1.0 (2026-11-30)

- Initial standalone release of `NotebookLM-Unified-API`.
- **Dual-Official + Ch2 Architecture**:
  - Official Gemini Notebook REST API v1 (`https://notebook.googleapis.com/v1` + 200 MiB `/upload/v1`, OAuth 2.0 loopback flow with auto-refresh & HTTP 429 retry).
  - Official Remote MCP client (`https://notebook.googleapis.com/mcp`, Streamable HTTP JSON & SSE).
  - Optional Channel 2 (`notebooklm-py`) engine for Chat Q&A, Studio artifacts, quota polling, and strict `zh_Hans` / `cinematic_video` language normalization.
- **Software & Hardware Integration**:
  - Async Python SDK (`NotebookLMGateway`), drop-in FastAPI Router factory (`create_notebooklm_router`), standalone API gateway with `X-API-Key` & CORS, ultra-compact IoT/ESP32 endpoints (`/v1/device/ingest`, `/v1/device/upload-raw`, `/v1/device/ask`), 9-tool FastMCP server (`nlm-api-mcp`), and `nlm-api` CLI.
- **Maintenance & Auto-Update**:
  - Built-in `updater.py` (`nlm-api check-update`, `nlm-api update --apply`, `/v1/system/check-update`) plus Official MCP schema drift detection, GitHub Actions CI, weekly `upstream-watch.yml`, and `dependabot.yml`.
