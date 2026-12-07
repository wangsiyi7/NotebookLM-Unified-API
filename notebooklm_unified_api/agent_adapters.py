"""Universal Agent adapters: ChatGPT Custom GPT (.bot) OpenAPI, multi-platform manifests, and Remote Streamable HTTP MCP."""

from __future__ import annotations

import base64
import binascii
import json
from typing import Any

from . import __version__
from .gateway import NotebookLMGateway
from .updater import check_github_update

MCP_PROTOCOL_VERSION = "2024-11-05"

# Explicit, tool-name-bound MCP annotations (strictly no regex over descriptions)
REMOTE_MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "nlm_read",
        "description": (
            "Unified read-only NotebookLM gateway tool. Use `action` to inspect capabilities, probe Google upstream, "
            "list notebooks, list sources in a notebook, ask a grounded question, or check for updates."
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["capabilities", "probe", "list_notebooks", "list_sources", "ask", "check_update"],
                    "description": "Read-only operation to perform.",
                },
                "notebook_id": {
                    "type": "string",
                    "description": "Target notebook ID (required for list_sources and ask).",
                },
                "question": {
                    "type": "string",
                    "description": "Grounded question to ask (required for action='ask').",
                },
                "save_as_note": {
                    "type": "boolean",
                    "default": False,
                    "description": "Optional: save answer as a note when action='ask'.",
                },
                "account": {"type": "string", "description": "Optional account alias."},
                "channel": {
                    "type": "string",
                    "enum": ["auto", "official_rest", "official_mcp", "session_ch2"],
                    "description": "Optional channel override.",
                },
            },
            "required": ["action"],
        },
    },
    {
        "name": "nlm_write",
        "description": (
            "Unified write/ingest/generate NotebookLM gateway tool. Use `action` to create a notebook, import a web/YouTube URL, "
            "import Markdown/text, upload a Base64-encoded file (up to 200 MiB), generate a Studio artifact (audio/video/slides/quiz), "
            "or invoke an Official Remote MCP tool directly."
        ),
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "create_notebook",
                        "add_url",
                        "add_text",
                        "add_base64_file",
                        "generate_studio",
                        "call_official_mcp",
                    ],
                    "description": "Write/generation operation to perform.",
                },
                "notebook_id": {"type": "string", "description": "Target notebook ID."},
                "title": {"type": "string", "description": "Notebook title or source display name."},
                "url": {"type": "string", "description": "Webpage or YouTube URL (for action='add_url')."},
                "content": {"type": "string", "description": "Markdown or plain text content (for action='add_text')."},
                "mime_type": {"type": "string", "description": "MIME type (e.g. text/markdown, application/pdf)."},
                "filename": {"type": "string", "description": "Filename for action='add_base64_file'."},
                "content_base64": {"type": "string", "description": "Base64 file bytes for action='add_base64_file'."},
                "kind": {
                    "type": "string",
                    "description": "Studio artifact kind (e.g. audio, video, slide_deck, study_guide, mind_map, quiz, flashcards).",
                },
                "language": {"type": "string", "description": "Output language code (e.g. zh_Hans, en)."},
                "instructions": {"type": "string", "description": "Custom instructions for Studio generation."},
                "tool_name": {"type": "string", "description": "Official MCP tool name (for action='call_official_mcp')."},
                "arguments": {"type": "object", "description": "Arguments dict for action='call_official_mcp'."},
                "account": {"type": "string", "description": "Optional account alias."},
                "channel": {
                    "type": "string",
                    "enum": ["auto", "official_rest", "official_mcp", "session_ch2"],
                    "description": "Optional channel override.",
                },
            },
            "required": ["action"],
        },
    },
]

MCP_SERVER_INSTRUCTIONS = (
    "NotebookLM Unified API exposes two composite tools: `nlm_read` (read-only: list_notebooks, list_sources, ask, "
    "probe, capabilities, check_update) and `nlm_write` (write/ingest/generate: create_notebook, add_url, add_text, "
    "add_base64_file, generate_studio, call_official_mcp). Prefer batching and calling `nlm_read` once per step to "
    "minimize fragmented tool calls."
)


def normalize_server_url(server_url: str | None) -> str:
    raw = (server_url or "").strip().rstrip("/")
    return raw or "https://your-gateway-domain.example.com"


def build_chatgpt_openapi(server_url: str | None = None) -> dict[str, Any]:
    """Generate a ChatGPT Custom GPT (.bot) / Coze / Dify ready OpenAPI 3.1.0 schema covering all gateway capabilities."""
    base = normalize_server_url(server_url)
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "NotebookLM Unified API (Universal Agent Edition)",
            "description": (
                "Full-capability NotebookLM gateway combining Google Official Personal Beta API "
                "(notebook.googleapis.com REST/Upload + MCP) and optional Channel 2 Chat & Studio generation. "
                "Compatible with ChatGPT Custom GPT Actions (.bot), Coze, Dify, FastGPT, and n8n."
            ),
            "version": __version__,
        },
        "servers": [{"url": base, "description": "Deployed NotebookLM Unified API Gateway"}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "description": "Set to your NLM_API_KEY value (Authentication Type: API Key -> Bearer).",
                }
            },
            "schemas": {
                "NotebookCreateRequest": {
                    "type": "object",
                    "required": ["title"],
                    "properties": {
                        "title": {"type": "string", "description": "Title of the new NotebookLM notebook."},
                        "account": {"type": "string", "description": "Optional account alias."},
                        "channel": {"type": "string", "enum": ["auto", "official_rest", "official_mcp", "session_ch2"]},
                    },
                },
                "SourceUrlRequest": {
                    "type": "object",
                    "required": ["notebook_id", "url"],
                    "properties": {
                        "notebook_id": {"type": "string", "description": "Target notebook ID."},
                        "url": {"type": "string", "description": "Webpage or YouTube URL to import."},
                        "title": {"type": "string", "description": "Optional display title."},
                        "account": {"type": "string"},
                        "channel": {"type": "string", "enum": ["auto", "official_rest", "official_mcp", "session_ch2"]},
                    },
                },
                "SourceTextRequest": {
                    "type": "object",
                    "required": ["notebook_id", "content"],
                    "properties": {
                        "notebook_id": {"type": "string"},
                        "title": {"type": "string", "default": "Note"},
                        "content": {"type": "string", "description": "Markdown or plain text content."},
                        "mime_type": {"type": "string", "default": "text/markdown"},
                        "account": {"type": "string"},
                        "channel": {"type": "string", "enum": ["auto", "official_rest", "official_mcp", "session_ch2"]},
                    },
                },
                "SourceBase64Request": {
                    "type": "object",
                    "required": ["notebook_id", "filename", "content_base64"],
                    "properties": {
                        "notebook_id": {"type": "string"},
                        "filename": {"type": "string", "description": "Original filename (e.g. report.pdf, voice.mp3)."},
                        "content_base64": {"type": "string", "description": "Base64-encoded file bytes (up to 200 MiB)."},
                        "mime_type": {"type": "string", "description": "Optional MIME type."},
                        "account": {"type": "string"},
                    },
                },
                "AskRequest": {
                    "type": "object",
                    "required": ["notebook_id", "question"],
                    "properties": {
                        "notebook_id": {"type": "string"},
                        "question": {"type": "string", "description": "Question grounded in the notebook's sources."},
                        "save_as_note": {"type": "boolean", "default": False},
                        "account": {"type": "string"},
                    },
                },
                "StudioGenerateRequest": {
                    "type": "object",
                    "required": ["notebook_id", "kind"],
                    "properties": {
                        "notebook_id": {"type": "string"},
                        "kind": {
                            "type": "string",
                            "description": "Studio artifact kind: audio, video, slide_deck, study_guide, mind_map, quiz, flashcards.",
                        },
                        "language": {"type": "string", "default": "zh_Hans"},
                        "instructions": {"type": "string", "description": "Optional steering prompt."},
                        "account": {"type": "string"},
                    },
                },
                "OfficialMcpCallRequest": {
                    "type": "object",
                    "required": ["tool_name"],
                    "properties": {
                        "tool_name": {"type": "string", "description": "Official Google MCP tool name (e.g. list_notebooks)."},
                        "arguments": {"type": "object", "additionalProperties": True},
                        "account": {"type": "string"},
                    },
                },
            },
        },
        "security": [{"BearerAuth": []}],
        "paths": {
            "/v1/capabilities": {
                "get": {
                    "operationId": "getCapabilities",
                    "summary": "Check active NotebookLM channels and OAuth status",
                    "x-openai-isConsequential": False,
                    "responses": {"200": {"description": "Gateway capabilities summary"}},
                }
            },
            "/v1/probe": {
                "get": {
                    "operationId": "probeGateway",
                    "summary": "Probe Google Personal Beta REST/MCP reachability and drift",
                    "x-openai-isConsequential": False,
                    "responses": {"200": {"description": "Live probe diagnostics"}},
                }
            },
            "/v1/notebooks": {
                "get": {
                    "operationId": "listNotebooks",
                    "summary": "List all accessible NotebookLM notebooks",
                    "x-openai-isConsequential": False,
                    "parameters": [
                        {"name": "account", "in": "query", "required": False, "schema": {"type": "string"}},
                        {"name": "channel", "in": "query", "required": False, "schema": {"type": "string"}},
                    ],
                    "responses": {"200": {"description": "List of notebooks"}},
                },
                "post": {
                    "operationId": "createNotebook",
                    "summary": "Create a new NotebookLM notebook",
                    "x-openai-isConsequential": False,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/NotebookCreateRequest"}}},
                    },
                    "responses": {"200": {"description": "Created notebook metadata"}},
                },
            },
            "/v1/notebooks/{notebook_id}/sources": {
                "get": {
                    "operationId": "listSources",
                    "summary": "List all sources inside a notebook",
                    "x-openai-isConsequential": False,
                    "parameters": [
                        {"name": "notebook_id", "in": "path", "required": True, "schema": {"type": "string"}},
                        {"name": "account", "in": "query", "required": False, "schema": {"type": "string"}},
                    ],
                    "responses": {"200": {"description": "List of sources"}},
                }
            },
            "/v1/sources/url": {
                "post": {
                    "operationId": "addUrlSource",
                    "summary": "Import a webpage or YouTube URL into a notebook",
                    "x-openai-isConsequential": False,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/SourceUrlRequest"}}},
                    },
                    "responses": {"200": {"description": "Imported URL source"}},
                }
            },
            "/v1/sources/text": {
                "post": {
                    "operationId": "addTextSource",
                    "summary": "Import inline Markdown or plain text into a notebook",
                    "x-openai-isConsequential": False,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/SourceTextRequest"}}},
                    },
                    "responses": {"200": {"description": "Imported text source"}},
                }
            },
            "/v1/sources/upload-base64": {
                "post": {
                    "operationId": "uploadFileBase64",
                    "summary": "Upload a Base64-encoded PDF, audio, or document file (up to 200 MiB)",
                    "x-openai-isConsequential": False,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/SourceBase64Request"}}},
                    },
                    "responses": {"200": {"description": "Uploaded file source"}},
                }
            },
            "/v1/ask": {
                "post": {
                    "operationId": "askNotebook",
                    "summary": "Ask a grounded question against a notebook (Channel 2)",
                    "x-openai-isConsequential": False,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/AskRequest"}}},
                    },
                    "responses": {"200": {"description": "Grounded answer"}},
                }
            },
            "/v1/studio/generate": {
                "post": {
                    "operationId": "generateStudio",
                    "summary": "Generate a NotebookLM Studio artifact (audio, video, slide_deck, quiz, etc.)",
                    "x-openai-isConsequential": True,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/StudioGenerateRequest"}}},
                    },
                    "responses": {"200": {"description": "Studio generation result"}},
                }
            },
            "/v1/mcp/call": {
                "post": {
                    "operationId": "callOfficialMcp",
                    "summary": "Directly invoke any Google Official Remote MCP tool",
                    "x-openai-isConsequential": False,
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/OfficialMcpCallRequest"}}},
                    },
                    "responses": {"200": {"description": "Official MCP tool payload"}},
                }
            },
            "/v1/system/check-update": {
                "get": {
                    "operationId": "checkUpdate",
                    "summary": "Check GitHub Releases and Google Official MCP schema drift",
                    "x-openai-isConsequential": False,
                    "responses": {"200": {"description": "Update and schema drift status"}},
                }
            },
        },
    }


def build_openai_function_tools() -> list[dict[str, Any]]:
    """Return OpenAI Function Calling / Agents SDK compatible tool definitions."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["inputSchema"],
            },
        }
        for tool in REMOTE_MCP_TOOLS
    ]


def build_chatgpt_bot_instructions(server_url: str | None = None) -> str:
    base = normalize_server_url(server_url)
    return (
        "# NotebookLM Assistant (.bot / Custom GPT Instructions)\n\n"
        "You are a knowledgeable NotebookLM research & studio assistant connected to the user's "
        f"NotebookLM Unified API gateway (`{base}`).\n\n"
        "## Core Workflow\n"
        "1. Always call `listNotebooks` first when the user refers to a notebook by name so you use the exact `notebook_id`.\n"
        "2. To ingest knowledge: use `addUrlSource` for webpages/YouTube links, `addTextSource` for notes/Markdown, "
        "and `uploadFileBase64` for binary PDFs/audio/documents.\n"
        "3. To answer questions grounded in sources: call `askNotebook` (requires Channel 2 `[ch2]` enabled on the gateway).\n"
        "4. To create Audio Overviews, Slide Decks, Study Guides, Quizzes, or Videos: call `generateStudio` with the requested `kind`.\n"
        "5. If a channel returns an error or missing auth hint, call `getCapabilities` or `probeGateway` and report the exact actionable step.\n"
    )


def build_agent_manifests(server_url: str | None = None, *, api_key_configured: bool = False) -> dict[str, Any]:
    """Build sanitized, ready-to-paste integration manifests for all major Agent platforms."""
    base = normalize_server_url(server_url)
    key_hint = "<YOUR_NLM_API_KEY>" if api_key_configured else "<SET_NLM_API_KEY_BEFORE_PUBLIC_DEPLOY>"
    return {
        "gateway_version": __version__,
        "public_base_url": base,
        "api_key_configured": api_key_configured,
        "chatgpt_gpt_bot": {
            "openapi_import_url": f"{base}/v1/agents/openapi-chatgpt.json",
            "authentication": {"type": "API Key", "auth_type": "Bearer", "token": key_hint},
            "setup_steps": [
                "Open ChatGPT -> Explore GPTs -> Create (or your .bot Actions panel)",
                "Go to Configure -> Actions -> Create new action -> Import from URL",
                f"Paste: {base}/v1/agents/openapi-chatgpt.json",
                "Set Authentication -> API Key -> Auth Type: Bearer -> paste your NLM_API_KEY",
                "Paste the recommended instructions from `chatgpt_bot_instructions`",
            ],
            "chatgpt_bot_instructions": build_chatgpt_bot_instructions(base),
        },
        "gemini_web_connector": {
            "mode": "Remote Streamable HTTP MCP (secret-path, no OAuth required)",
            "mcp_url": f"{base}/s/{key_hint}/mcp",
            "composite_tools": ["nlm_read", "nlm_write"],
            "notes": "Requires NLM_API_KEY set on the gateway; /.well-known/oauth-* returns 404 cleanly per RFC 9728.",
        },
        "claude_cursor_antigravity_remote_mcp": {
            "mcpServers": {
                "notebooklm-unified-cloud": {
                    "url": f"{base}/mcp",
                    "headers": {"Authorization": f"Bearer {key_hint}"},
                }
            }
        },
        "dify_coze_fastgpt_n8n": {
            "openapi_schema_url": f"{base}/v1/agents/openapi-chatgpt.json",
            "auth_header": {"Authorization": f"Bearer {key_hint}"},
        },
        "openai_function_tools": build_openai_function_tools(),
    }


def _jsonrpc_ok(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_err(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
        "structuredContent": payload if isinstance(payload, dict) else {"result": payload},
        "isError": is_error,
    }


async def _dispatch_composite_tool(gw: NotebookLMGateway, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
    action = str(args.get("action") or "").strip()
    acct = args.get("account")
    ch = args.get("channel")

    if tool_name == "nlm_read":
        if action == "capabilities":
            return gw.capabilities(account=acct)
        if action == "probe":
            return await gw.probe()
        if action == "list_notebooks":
            return await gw.list_notebooks(account=acct, channel=ch)
        if action == "list_sources":
            nb_id = str(args.get("notebook_id") or "").strip()
            if not nb_id:
                raise ValueError("Missing required parameter: notebook_id")
            return await gw.list_sources(nb_id, account=acct, channel=ch)
        if action == "ask":
            nb_id = str(args.get("notebook_id") or "").strip()
            q = str(args.get("question") or "").strip()
            if not nb_id or not q:
                raise ValueError("Missing required parameters: notebook_id and question")
            return await gw.ask(nb_id, q, account=acct, save_as_note=bool(args.get("save_as_note", False)))
        if action == "check_update":
            upd = await check_github_update(
                __version__, repo=gw.config.github_repo, transport=gw.transport, proxy=gw.config.proxy_url
            )
            probe_res = await gw.probe()
            return {"package_update": upd, "mcp_schema_drift": probe_res.get("mcp_schema_drift")}
        raise ValueError(f"Unsupported nlm_read action: {action!r}")

    if tool_name == "nlm_write":
        if action == "create_notebook":
            title = str(args.get("title") or "").strip()
            if not title:
                raise ValueError("Missing required parameter: title")
            return await gw.create_notebook(title, account=acct, channel=ch)
        if action == "add_url":
            nb_id = str(args.get("notebook_id") or "").strip()
            url = str(args.get("url") or "").strip()
            if not nb_id or not url:
                raise ValueError("Missing required parameters: notebook_id and url")
            return await gw.add_url(nb_id, url, title=args.get("title"), account=acct, channel=ch)
        if action == "add_text":
            nb_id = str(args.get("notebook_id") or "").strip()
            content = str(args.get("content") or "").strip()
            if not nb_id or not content:
                raise ValueError("Missing required parameters: notebook_id and content")
            title = str(args.get("title") or "Note").strip()
            mime = str(args.get("mime_type") or "text/markdown").strip()
            return await gw.add_text(nb_id, title, content, mime_type=mime, account=acct, channel=ch)
        if action == "add_base64_file":
            nb_id = str(args.get("notebook_id") or "").strip()
            filename = str(args.get("filename") or "").strip()
            b64 = str(args.get("content_base64") or "").strip()
            if not nb_id or not filename or not b64:
                raise ValueError("Missing required parameters: notebook_id, filename, content_base64")
            try:
                raw_bytes = base64.b64decode("".join(b64.split()).encode("ascii"), validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ValueError(f"Invalid content_base64: {exc}") from exc
            return await gw.add_bytes(nb_id, raw_bytes, filename, mime_type=args.get("mime_type"), account=acct)
        if action == "generate_studio":
            nb_id = str(args.get("notebook_id") or "").strip()
            kind = str(args.get("kind") or "").strip()
            if not nb_id or not kind:
                raise ValueError("Missing required parameters: notebook_id and kind")
            out_dir = gw.config.home_path() / "studio_outputs"
            return await gw.generate_studio(
                nb_id,
                kind,
                out_dir,
                language=args.get("language"),
                instructions=args.get("instructions"),
                account=acct,
            )
        if action == "call_official_mcp":
            tname = str(args.get("tool_name") or "").strip()
            if not tname:
                raise ValueError("Missing required parameter: tool_name")
            targs = args.get("arguments")
            return await gw.call_official_mcp(tname, targs if isinstance(targs, dict) else {}, account=acct)
        raise ValueError(f"Unsupported nlm_write action: {action!r}")

    raise ValueError(f"Unknown MCP tool: {tool_name!r}")


async def handle_remote_mcp_rpc(gw: NotebookLMGateway, payload: Any) -> tuple[int, dict[str, Any] | None]:
    """Handle one Streamable HTTP JSON-RPC 2.0 MCP request."""
    if not isinstance(payload, dict):
        return 400, _jsonrpc_err(None, -32600, "Invalid Request: expected JSON object")

    req_id = payload.get("id")
    method = str(payload.get("method") or "").strip()
    params = payload.get("params") if isinstance(payload.get("params"), dict) else {}

    if method == "notifications/initialized":
        return 202, None

    if method == "ping":
        return 200, _jsonrpc_ok(req_id, {})

    if method == "initialize":
        client_ver = str(params.get("protocolVersion") or MCP_PROTOCOL_VERSION)
        return 200, _jsonrpc_ok(
            req_id,
            {
                "protocolVersion": client_ver,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "notebooklm-unified-api", "version": __version__},
                "instructions": MCP_SERVER_INSTRUCTIONS,
            },
        )

    if method == "tools/list":
        return 200, _jsonrpc_ok(req_id, {"tools": REMOTE_MCP_TOOLS})

    if method == "tools/call":
        tool_name = str(params.get("name") or "").strip()
        arguments = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            result = await _dispatch_composite_tool(gw, tool_name, arguments)
            return 200, _jsonrpc_ok(req_id, _tool_result(result, is_error=False))
        except Exception as exc:  # noqa: BLE001
            return 200, _jsonrpc_ok(req_id, _tool_result({"error": str(exc)}, is_error=True))

    return 200, _jsonrpc_err(req_id, -32601, f"Method not found: {method}")
