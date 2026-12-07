"""Drop-in FastAPI Router Factory & standalone REST/IoT API Gateway."""

from __future__ import annotations

import base64
import binascii
import hmac
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import __version__
from .agent_adapters import build_agent_manifests, build_chatgpt_openapi, handle_remote_mcp_rpc
from .channels import official_rest
from .config import (
    DEFAULT_PROJECT_ID,
    GatewayConfig,
    bootstrap_credentials_from_env,
    load_config,
    redact_config_dict,
    save_config,
)
from .gateway import NotebookLMGateway
from .updater import check_github_update


class NotebookCreateBody(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    account: str | None = None
    channel: str | None = None


class SourceUrlBody(BaseModel):
    notebook_id: str = Field(..., min_length=1)
    url: str = Field(..., min_length=1)
    title: str | None = None
    account: str | None = None
    channel: str | None = None


class SourceTextBody(BaseModel):
    notebook_id: str = Field(..., min_length=1)
    title: str = Field(default="Note", min_length=1, max_length=500)
    content: str = Field(..., min_length=1)
    mime_type: str = "text/markdown"
    account: str | None = None
    channel: str | None = None


class SourceBase64Body(BaseModel):
    notebook_id: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1, max_length=500)
    content_base64: str = Field(..., min_length=1)
    mime_type: str | None = None
    account: str | None = None


class AskBody(BaseModel):
    notebook_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    save_as_note: bool = False
    account: str | None = None


class StudioGenerateBody(BaseModel):
    notebook_id: str = Field(..., min_length=1)
    kind: str = Field(..., min_length=1)
    language: str | None = None
    instructions: str | None = None
    output_dir: str | None = None
    account: str | None = None


class DeviceIngestBody(BaseModel):
    """Compact payload tailored for ESP32 / Arduino / Raspberry Pi / microcontrollers."""

    nb: str = Field(..., min_length=1)
    title: str = "Device Note"
    text: str | None = None
    url: str | None = None
    ch: str | None = "auto"
    account: str | None = None


class DeviceAskBody(BaseModel):
    """Compact Q&A payload with response truncation for constrained IoT buffers."""

    nb: str = Field(..., min_length=1)
    q: str = Field(..., min_length=1)
    max_chars: int = Field(default=480, ge=40, le=8000)
    account: str | None = None


class ConfigUpdateBody(BaseModel):
    project_id: str | None = None
    default_account: str | None = None
    default_channel: str | None = None
    default_language: str | None = None
    proxy_url: str | None = None
    api_key: str | None = None
    github_repo: str | None = None
    auto_check_updates: bool | None = None


class ClientSecretBody(BaseModel):
    raw_json: str = Field(..., min_length=10)


class McpCallBody(BaseModel):
    tool_name: str = Field(..., min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)
    account: str | None = None


def _extract_source_id(data: Any) -> str | None:
    if isinstance(data, dict):
        return data.get("name") or data.get("id") or data.get("sourceId")
    return None


def create_notebooklm_router(
    *,
    prefix: str = "/v1",
    gateway: NotebookLMGateway | None = None,
    config: GatewayConfig | None = None,
) -> APIRouter:
    """Create a mountable FastAPI APIRouter for any Python web/hardware server."""
    cfg = config or (gateway.config if gateway is not None else load_config())
    gw = gateway or NotebookLMGateway(cfg)

    def _verify_api_key(
        x_api_key: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> None:
        expected = (gw.config.api_key or "").strip()
        if not expected:
            return
        candidate = (x_api_key or "").strip()
        if not candidate and authorization and authorization.lower().startswith("bearer "):
            candidate = authorization[7:].strip()
        if not candidate or not hmac.compare_digest(candidate, expected):
            raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")

    auth_dep = [Depends(_verify_api_key)]
    router = APIRouter(prefix=prefix, tags=["notebooklm-unified-api"])

    @router.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "service": "notebooklm-unified-api", "version": __version__}

    @router.get("/capabilities", dependencies=auth_dep)
    async def capabilities(account: str | None = Query(default=None)) -> dict[str, Any]:
        return gw.capabilities(account=account)

    @router.get("/probe", dependencies=auth_dep)
    async def probe() -> dict[str, Any]:
        return await gw.probe()

    @router.get("/config", dependencies=auth_dep)
    async def get_config() -> dict[str, Any]:
        return redact_config_dict(gw.config)

    @router.put("/config", dependencies=auth_dep)
    async def update_config(body: ConfigUpdateBody) -> dict[str, Any]:
        updates = body.model_dump(exclude_none=True)
        merged = gw.config.model_copy(update=updates)
        save_config(merged)
        gw.config = merged
        return redact_config_dict(merged)

    @router.post("/auth/client-secret", dependencies=auth_dep)
    async def save_client_secret(body: ClientSecretBody) -> dict[str, Any]:
        try:
            res = official_rest.save_client_secret_content(gw.config, body.raw_json)
            if (not gw.config.project_id.strip() or gw.config.project_id.strip() == DEFAULT_PROJECT_ID) and res.get("project_id"):
                merged = gw.config.model_copy(update={"project_id": str(res["project_id"]).strip()})
                save_config(merged)
                gw.config = merged
                res["project_id_autofilled"] = True
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/notebooks", dependencies=auth_dep)
    async def list_notebooks(
        account: str | None = Query(default=None),
        channel: str | None = Query(default=None),
    ) -> dict[str, Any]:
        try:
            return await gw.list_notebooks(account=account, channel=channel)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/notebooks", dependencies=auth_dep)
    async def create_notebook(body: NotebookCreateBody) -> dict[str, Any]:
        try:
            return await gw.create_notebook(body.title, account=body.account, channel=body.channel)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/notebooks/{notebook_id}/sources", dependencies=auth_dep)
    async def list_sources(
        notebook_id: str,
        account: str | None = Query(default=None),
        channel: str | None = Query(default=None),
    ) -> dict[str, Any]:
        try:
            return await gw.list_sources(notebook_id, account=account, channel=channel)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/sources/url", dependencies=auth_dep)
    async def add_url(body: SourceUrlBody) -> dict[str, Any]:
        try:
            return await gw.add_url(
                body.notebook_id, body.url, title=body.title, account=body.account, channel=body.channel
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/sources/text", dependencies=auth_dep)
    async def add_text(body: SourceTextBody) -> dict[str, Any]:
        try:
            return await gw.add_text(
                body.notebook_id,
                body.title,
                body.content,
                mime_type=body.mime_type,
                account=body.account,
                channel=body.channel,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/sources/upload-base64", dependencies=auth_dep)
    async def upload_base64(body: SourceBase64Body) -> dict[str, Any]:
        try:
            cleaned = "".join(body.content_base64.split())
            raw_bytes = base64.b64decode(cleaned.encode("ascii"), validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(status_code=400, detail=f"Invalid content_base64: {exc}") from exc
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Decoded binary payload is empty")
        try:
            return await gw.add_bytes(
                body.notebook_id,
                raw_bytes,
                body.filename,
                mime_type=body.mime_type,
                account=body.account,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/ask", dependencies=auth_dep)
    async def ask(body: AskBody) -> dict[str, Any]:
        try:
            return await gw.ask(
                body.notebook_id, body.question, account=body.account, save_as_note=body.save_as_note
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/studio/generate", dependencies=auth_dep)
    async def generate_studio(body: StudioGenerateBody) -> dict[str, Any]:
        out_dir = body.output_dir or str(gw.config.home_path() / "studio_outputs")
        try:
            return await gw.generate_studio(
                body.notebook_id,
                body.kind,
                out_dir,
                language=body.language,
                instructions=body.instructions,
                account=body.account,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/agents/openapi-chatgpt.json")
    async def agent_openapi_chatgpt(
        request: Request,
        server_url: str | None = Query(default=None),
    ) -> dict[str, Any]:
        resolved = (server_url or gw.config.public_base_url or str(request.base_url)).rstrip("/")
        return build_chatgpt_openapi(resolved)

    @router.get("/agents/manifests")
    async def agent_manifests(
        request: Request,
        server_url: str | None = Query(default=None),
    ) -> dict[str, Any]:
        resolved = (server_url or gw.config.public_base_url or str(request.base_url)).rstrip("/")
        return build_agent_manifests(resolved, api_key_configured=bool((gw.config.api_key or "").strip()))

    @router.post("/mcp/call", dependencies=auth_dep)
    async def call_mcp(body: McpCallBody) -> dict[str, Any]:
        try:
            return await gw.call_official_mcp(body.tool_name, body.arguments, account=body.account)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # --- Compact Hardware / IoT / Edge Endpoints ---

    @router.post("/device/ingest", dependencies=auth_dep)
    async def device_ingest(body: DeviceIngestBody) -> dict[str, Any]:
        try:
            if body.url:
                res = await gw.add_url(body.nb, body.url, title=body.title, account=body.account, channel=body.ch)
            elif body.text:
                res = await gw.add_text(
                    body.nb, body.title, body.text, mime_type="text/plain", account=body.account, channel=body.ch
                )
            else:
                raise ValueError("Provide either 'text' or 'url'")
            return {
                "ok": True,
                "nb_id": body.nb,
                "src_id": _extract_source_id(res.get("data")),
                "ch": res.get("channel"),
            }
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/device/upload-raw", dependencies=auth_dep)
    async def device_upload_raw(
        request: Request,
        nb: str = Query(..., min_length=1),
        name: str = Query(default="sensor_capture.bin"),
        mime_type: str | None = Query(default=None),
        account: str | None = Query(default=None),
    ) -> dict[str, Any]:
        raw = await request.body()
        if not raw:
            raise HTTPException(status_code=400, detail="Empty binary request body")
        try:
            res = await gw.add_bytes(nb, raw, name, mime_type=mime_type, account=account)
            return {
                "ok": True,
                "nb_id": nb,
                "bytes": len(raw),
                "src_id": _extract_source_id(res.get("data")),
                "ch": res.get("channel"),
            }
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/device/ask", dependencies=auth_dep)
    async def device_ask(body: DeviceAskBody) -> dict[str, Any]:
        try:
            res = await gw.ask(body.nb, body.q, account=body.account)
            full_ans = str((res.get("data") or {}).get("answer") or "")
            truncated = len(full_ans) > body.max_chars
            short_ans = full_ans[: body.max_chars]
            return {
                "ok": True,
                "a": short_ans,
                "truncated": truncated,
                "ch": res.get("channel"),
            }
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/system/check-update", dependencies=auth_dep)
    async def check_update() -> dict[str, Any]:
        upd = await check_github_update(
            __version__, repo=gw.config.github_repo, transport=gw.transport, proxy=gw.config.proxy_url
        )
        probe_res = await gw.probe()
        return {
            "package_update": upd,
            "mcp_schema_drift": probe_res.get("mcp_schema_drift"),
        }

    return router


def create_app(config: GatewayConfig | None = None, gateway: NotebookLMGateway | None = None) -> FastAPI:
    """Build standalone FastAPI application exposing Unified API, Remote MCP, CORS, and optional API-Key auth."""
    cfg = config or (gateway.config if gateway is not None else load_config())
    bootstrap_credentials_from_env(cfg)
    gw = gateway or NotebookLMGateway(cfg)

    app = FastAPI(title="NotebookLM Unified API", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins or ["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(create_notebooklm_router(prefix="/v1", gateway=gw, config=cfg))

    def _check_header_key(x_api_key: str | None, authorization: str | None) -> None:
        expected = (gw.config.api_key or "").strip()
        if not expected:
            return
        candidate = (x_api_key or "").strip()
        if not candidate and authorization and authorization.lower().startswith("bearer "):
            candidate = authorization[7:].strip()
        if not candidate or not hmac.compare_digest(candidate, expected):
            raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")

    def _check_secret_path(secret: str) -> None:
        expected = (gw.config.api_key or "").strip()
        if not expected:
            raise HTTPException(
                status_code=403,
                detail="Secret-path MCP requires NLM_API_KEY to be configured on the gateway.",
            )
        if not hmac.compare_digest(secret, expected):
            raise HTTPException(status_code=401, detail="Invalid secret path")

    async def _dispatch_mcp_request(request: Request) -> Response:
        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001
            return JSONResponse(
                status_code=400,
                content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
            )
        status_code, body = await handle_remote_mcp_rpc(gw, payload)
        if body is None:
            return Response(status_code=status_code)
        return JSONResponse(status_code=status_code, content=body)

    @app.head("/mcp")
    async def mcp_head() -> Response:
        return Response(status_code=200)

    @app.post("/mcp")
    async def mcp_post(
        request: Request,
        x_api_key: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> Response:
        _check_header_key(x_api_key, authorization)
        return await _dispatch_mcp_request(request)

    @app.head("/s/{secret}/mcp")
    async def mcp_secret_head(secret: str) -> Response:
        _check_secret_path(secret)
        return Response(status_code=200)

    @app.post("/s/{secret}/mcp")
    async def mcp_secret_post(secret: str, request: Request) -> Response:
        _check_secret_path(secret)
        return await _dispatch_mcp_request(request)

    @app.get("/.well-known/oauth-protected-resource")
    async def well_known_oauth_resource() -> Response:
        return Response(status_code=404)

    @app.get("/.well-known/oauth-authorization-server")
    async def well_known_oauth_server() -> Response:
        return Response(status_code=404)

    return app
