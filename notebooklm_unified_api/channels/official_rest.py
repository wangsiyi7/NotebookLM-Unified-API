"""Official Google Gemini Notebook REST API v1 & /upload/v1 client (Channel 1a)."""

from __future__ import annotations

import asyncio
import html
import json
import mimetypes
import random
import threading
import time
import wsgiref.simple_server
import wsgiref.util
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
import requests
from google.auth.exceptions import TransportError as GoogleAuthTransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import (
    InstalledAppFlow,
    _ExclusiveWSGIServer,
    _WSGIRequestHandler,
)

from ..config import CLIENT_SECRET_PLACEHOLDER, GatewayConfig

BASE_URL = "https://notebook.googleapis.com/v1"
UPLOAD_BASE_URL = "https://notebook.googleapis.com/upload/v1"
SCOPES = ["https://www.googleapis.com/auth/notebook"]
MAX_UPLOAD_BYTES = 200 * 1024 * 1024


def is_placeholder_secret(value: str | None) -> bool:
    raw = (value or "").strip()
    return (not raw) or raw == CLIENT_SECRET_PLACEHOLDER or raw.startswith("<PASTE_")


def has_client_secret(config: GatewayConfig) -> bool:
    p = config.get_client_secret_path()
    if not (p.exists() and p.is_file()):
        return False
    try:
        parsed = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(parsed, dict):
            return False
        section = parsed.get("installed") or parsed.get("web")
        if not isinstance(section, dict):
            return False
        return bool(str(section.get("client_id") or "").strip()) and not is_placeholder_secret(
            str(section.get("client_secret") or "")
        )
    except (OSError, json.JSONDecodeError):
        return False


def save_client_secret_content(config: GatewayConfig, raw_json: str) -> dict[str, Any]:
    """Validate and save Google Cloud OAuth `client_secret.json`."""
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("client_secret.json must be a JSON object")

    kind = "installed" if "installed" in parsed else ("web" if "web" in parsed else None)
    if kind is None or not isinstance(parsed[kind], dict):
        raise ValueError("Missing 'installed' (Desktop app) or 'web' OAuth configuration key")

    section = parsed[kind]
    client_id = str(section.get("client_id") or "").strip()
    client_secret = str(section.get("client_secret") or "").strip()
    if not client_id or is_placeholder_secret(client_secret):
        raise ValueError("Missing or placeholder client_secret in OAuth configuration; please fill in your real client_secret manually")

    dest = config.get_client_secret_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    preview = f"{client_id[:16]}...{client_id[-12:]}" if len(client_id) > 32 else client_id
    return {
        "saved": True,
        "type": kind,
        "project_id": str(section.get("project_id") or "").strip(),
        "client_id_preview": preview,
        "path": str(dest),
    }


def check_oauth_status(config: GatewayConfig, account: str | None = None) -> str:
    """Return 'ok' | 'expired' | 'not_configured' | 'error' without making network calls."""
    if not has_client_secret(config):
        return "not_configured"
    token_path = config.get_oauth_token_path(account)
    if not token_path.exists():
        return "not_configured"
    try:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    except (OSError, ValueError):
        return "error"
    if creds.valid or creds.refresh_token:
        return "ok"
    return "expired"


_OAUTH_LOCK = threading.Lock()
_PENDING_OAUTH_SERVERS: dict[str, Any] = {}


def _close_pending_server(account: str) -> None:
    with _OAUTH_LOCK:
        srv = _PENDING_OAUTH_SERVERS.pop(account, None)
    if srv is not None:
        try:
            srv.server_close()
        except Exception:  # noqa: BLE001
            pass


class _OAuthCallbackWSGIApp:
    def __init__(self, account: str) -> None:
        self.account = account
        self.last_request_uri: str | None = None

    def __call__(self, environ: dict[str, Any], start_response: Any) -> list[bytes]:
        req_uri = wsgiref.util.request_uri(environ)
        if str(environ.get("PATH_INFO") or "") == "/favicon.ico":
            start_response("204 No Content", [])
            return [b""]
        self.last_request_uri = req_uri
        safe_acct = html.escape(self.account)
        if "error=" in req_uri:
            body = (
                "<!DOCTYPE html><meta charset='utf-8'>"
                "<body style='font-family:sans-serif;padding:36px;background:#f5f3ee;color:#1f2320'>"
                "<h2>OAuth Authorization Cancelled</h2>"
                f"<p>Account <b>{safe_acct}</b> did not complete consent. You may close this tab.</p>"
                "</body>"
            )
        else:
            body = (
                "<!DOCTYPE html><meta charset='utf-8'>"
                "<body style='font-family:sans-serif;padding:36px;background:#f5f3ee;color:#1f2320'>"
                "<h2>NotebookLM Unified API Authorized</h2>"
                f"<p>OAuth credentials saved for account <b>{safe_acct}</b>. You may close this window.</p>"
                "</body>"
            )
        start_response("200 OK", [("Content-Type", "text/html; charset=utf-8")])
        return [body.encode("utf-8")]


def start_oauth_flow(
    config: GatewayConfig,
    account: str | None = None,
    *,
    timeout_seconds: int = 1800,
) -> tuple[str, int, Callable[[], dict[str, Any]]]:
    """Bind a loopback HTTP server and return `(auth_url, port, finish_fn)`."""
    acct = (account or config.default_account or "default").strip()
    secret_path = config.get_client_secret_path()
    if not has_client_secret(config):
        raise FileNotFoundError(
            f"Missing valid client_secret in {secret_path}. Please manually fill in `client_secret` (keep pre-filled client_id/project_id) before running OAuth."
        )

    _close_pending_server(acct)
    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    clean_proxy = (config.proxy_url or "").strip()
    if clean_proxy:
        flow.oauth2session.proxies = {"http": clean_proxy, "https": clean_proxy}

    wsgi_app = _OAuthCallbackWSGIApp(acct)
    local_server = wsgiref.simple_server.make_server(
        "localhost",
        0,
        wsgi_app,
        server_class=_ExclusiveWSGIServer,
        handler_class=_WSGIRequestHandler,
    )
    port = int(local_server.server_port)
    with _OAUTH_LOCK:
        _PENDING_OAUTH_SERVERS[acct] = local_server

    flow.redirect_uri = f"http://localhost:{port}/"
    auth_url, _ = flow.authorization_url(prompt="select_account consent", access_type="offline")

    def finish_flow() -> dict[str, Any]:
        deadline = time.monotonic() + timeout_seconds
        try:
            while time.monotonic() < deadline:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                local_server.timeout = min(remaining, 30.0)
                local_server.handle_request()
                if wsgi_app.last_request_uri and (
                    "code=" in wsgi_app.last_request_uri or "error=" in wsgi_app.last_request_uri
                ):
                    break
            if not wsgi_app.last_request_uri:
                raise TimeoutError("Timed out waiting for Google OAuth browser callback")
            auth_resp = wsgi_app.last_request_uri
            if auth_resp.startswith("http://"):
                auth_resp = "https://" + auth_resp[len("http://") :]
            flow.fetch_token(authorization_response=auth_resp)
            token_path = config.get_oauth_token_path(acct)
            token_path.parent.mkdir(parents=True, exist_ok=True)
            token_path.write_text(flow.credentials.to_json(), encoding="utf-8")
            return {"status": "ok", "account": acct, "token_path": str(token_path)}
        finally:
            with _OAUTH_LOCK:
                if _PENDING_OAUTH_SERVERS.get(acct) is local_server:
                    _PENDING_OAUTH_SERVERS.pop(acct, None)
            try:
                local_server.server_close()
            except Exception:  # noqa: BLE001
                pass

    return auth_url, port, finish_flow


def run_oauth_local_server(config: GatewayConfig, account: str | None = None) -> dict[str, Any]:
    """Open local browser for interactive OAuth 2.0 consent and save token."""
    acct = (account or config.default_account or "default").strip()
    secret_path = config.get_client_secret_path()
    if not has_client_secret(config):
        raise FileNotFoundError(
            f"Missing valid client_secret in {secret_path}. Please manually fill in `client_secret` (keep pre-filled client_id/project_id) before running OAuth."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    clean_proxy = (config.proxy_url or "").strip()
    if clean_proxy:
        flow.oauth2session.proxies = {"http": clean_proxy, "https": clean_proxy}
    creds = flow.run_local_server(port=0, prompt="select_account consent")
    token_path = config.get_oauth_token_path(acct)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json(), encoding="utf-8")
    return {"status": "ok", "account": acct, "token_path": str(token_path)}


def load_and_refresh_token(config: GatewayConfig, account: str | None = None) -> str:
    acct = (account or config.default_account or "default").strip()
    token_path = config.get_oauth_token_path(acct)
    if not token_path.exists():
        raise RuntimeError(f"Account '{acct}' has no OAuth token at {token_path}")
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            clean_proxy = (config.proxy_url or "").strip()
            last_exc: Exception | None = None
            for attempt in range(3):
                session = requests.Session()
                try:
                    if clean_proxy:
                        session.proxies = {"http": clean_proxy, "https": clean_proxy}
                    creds.refresh(Request(session=session))
                    last_exc = None
                    break
                except (GoogleAuthTransportError, requests.RequestException, TimeoutError, OSError) as exc:
                    last_exc = exc
                    if attempt < 2:
                        time.sleep(0.5 * (attempt + 1))
                finally:
                    session.close()
            if last_exc is not None:
                raise RuntimeError(f"OAuth token refresh failed: {format_exception(last_exc)}") from last_exc
            token_path.write_text(creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError(f"OAuth token for '{acct}' expired without refresh_token")
    if not creds.token:
        raise RuntimeError(f"Empty OAuth access_token for '{acct}'")
    return creds.token


def format_exception(exc: Exception) -> str:
    msg = str(exc).strip()
    base = f"{type(exc).__name__}: {msg}" if msg else type(exc).__name__
    if isinstance(exc, httpx.TransportError):
        return f"{base} (transport error contacting notebook.googleapis.com)"
    return base


def _format_http_error(resp: httpx.Response) -> str:
    body = resp.text[:500]
    hint = ""
    if resp.status_code == 404:
        hint = " | Hint: visit https://notebooklm.google.com/ once with this Google account before calling the API."
    elif resp.status_code == 403:
        hint = " | Hint: ensure notebook.googleapis.com is enabled, account is added to OAuth Test users, and account is a consumer Gmail."
    return f"Official REST HTTP {resp.status_code}: {body}{hint}"


def make_async_client(
    timeout_sec: float = 20.0,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
    proxy: str | None = None,
) -> httpx.AsyncClient:
    kwargs: dict[str, Any] = {
        "timeout": httpx.Timeout(
            timeout_sec,
            connect=min(15.0, timeout_sec),
            read=timeout_sec,
            write=timeout_sec,
            pool=10.0,
        ),
        "transport": transport,
    }
    clean_proxy = (proxy or "").strip()
    if clean_proxy and transport is None:
        kwargs["proxy"] = clean_proxy
    return httpx.AsyncClient(**kwargs)


async def probe_rest_reachability(
    *,
    transport: httpx.AsyncBaseTransport | None = None,
    proxy: str | None = None,
) -> dict[str, Any]:
    """Probe reachability of `https://notebook.googleapis.com/v1/notebooks`."""
    t0 = time.perf_counter()
    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            async with make_async_client(15.0, transport=transport, proxy=proxy) as client:
                resp = await client.get(f"{BASE_URL}/notebooks")
            ms = round((time.perf_counter() - t0) * 1000, 1)
            return {
                "reachable": resp.status_code in (200, 401, 403),
                "status_code": resp.status_code,
                "latency_ms": ms,
                "endpoint": f"{BASE_URL}/notebooks",
                "detail": "Endpoint reachable (401 auth required as expected)" if resp.status_code == 401 else resp.text[:240],
            }
        except httpx.TransportError as exc:
            last_exc = exc
            if attempt == 0:
                await asyncio.sleep(0.5)
                continue
        except Exception as exc:  # noqa: BLE001
            return {
                "reachable": False,
                "status_code": None,
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
                "endpoint": f"{BASE_URL}/notebooks",
                "detail": format_exception(exc),
            }
    return {
        "reachable": False,
        "status_code": None,
        "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        "endpoint": f"{BASE_URL}/notebooks",
        "detail": format_exception(last_exc) if last_exc else "Unknown transport error",
    }


def _normalize_notebook_path(notebook_id_or_name: str) -> str:
    s = notebook_id_or_name.strip()
    return s if s.startswith("notebooks/") else f"notebooks/{s}"


async def _request(
    config: GatewayConfig,
    method: str,
    path: str,
    *,
    account: str | None = None,
    json_body: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    max_retries: int = 3,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    project_id = (config.project_id or "").strip()
    if not project_id:
        raise ValueError("Missing Google Cloud project_id in GatewayConfig / NLM_API_PROJECT_ID")
    token = access_token or await asyncio.to_thread(load_and_refresh_token, config, account)
    url = f"{BASE_URL}/{path.lstrip('/')}"
    headers = {
        "Authorization": f"Bearer {token}",
        "x-goog-user-project": project_id,
        "Content-Type": "application/json",
    }
    for attempt in range(max_retries + 1):
        try:
            async with make_async_client(30.0, transport=transport, proxy=config.proxy_url) as client:
                resp = await client.request(method, url, headers=headers, json=json_body, params=params)
        except httpx.TransportError as exc:
            is_connect = isinstance(exc, (httpx.ConnectTimeout, httpx.ConnectError))
            if (is_connect and attempt < 1) or (method.upper() == "GET" and attempt < min(max_retries, 2)):
                await asyncio.sleep(0.5 * (attempt + 1))
                continue
            raise RuntimeError(format_exception(exc)) from exc
        if resp.status_code == 429 and attempt < max_retries:
            await asyncio.sleep((2**attempt) + random.uniform(0.05, 0.3))
            continue
        if resp.status_code >= 400:
            raise RuntimeError(_format_http_error(resp))
        return resp.json() if resp.content else {}
    raise RuntimeError("Official REST API retries exhausted")


async def list_notebooks(
    config: GatewayConfig,
    *,
    account: str | None = None,
    filter_expr: str | None = None,
    page_size: int = 50,
    page_token: str | None = None,
    fetch_all: bool = True,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    cur_token: str | None = page_token
    for _ in range(10 if fetch_all else 1):
        params: dict[str, Any] = {"pageSize": min(max(1, page_size), 100)}
        if filter_expr:
            params["filter"] = filter_expr
        if cur_token:
            params["pageToken"] = cur_token
        data = await _request(
            config,
            "GET",
            "notebooks",
            account=account,
            params=params,
            transport=transport,
            access_token=access_token,
        )
        for nb in data.get("notebooks") or []:
            name = nb.get("name", "")
            nb_id = name.split("/")[-1] if "/" in name else name
            result.append(
                {
                    "id": nb_id,
                    "resource_name": name,
                    "title": nb.get("displayName") or nb.get("display_name") or nb_id,
                    "create_time": nb.get("createTime"),
                }
            )
        cur_token = data.get("nextPageToken")
        if not fetch_all or not cur_token:
            break
    return result


async def create_notebook(
    config: GatewayConfig,
    title: str,
    *,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    data = await _request(
        config,
        "POST",
        "notebooks",
        account=account,
        json_body={"displayName": title[:500]},
        transport=transport,
        access_token=access_token,
    )
    name = data.get("name", "")
    nb_id = name.split("/")[-1] if "/" in name else name
    return {
        "id": nb_id,
        "resource_name": name,
        "title": data.get("displayName") or data.get("display_name") or title,
        "create_time": data.get("createTime"),
    }


async def get_notebook(
    config: GatewayConfig,
    notebook_id: str,
    *,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    path = _normalize_notebook_path(notebook_id)
    return await _request(
        config,
        "GET",
        path,
        account=account,
        transport=transport,
        access_token=access_token,
    )


async def update_notebook(
    config: GatewayConfig,
    notebook_id: str,
    title: str,
    *,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    path = _normalize_notebook_path(notebook_id)
    return await _request(
        config,
        "PATCH",
        path,
        account=account,
        params={"updateMask": "display_name"},
        json_body={"name": path, "displayName": title[:500]},
        transport=transport,
        access_token=access_token,
    )


async def get_source(
    config: GatewayConfig,
    source_name: str,
    *,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    clean = source_name.strip().lstrip("/")
    return await _request(
        config,
        "GET",
        clean,
        account=account,
        transport=transport,
        access_token=access_token,
    )


async def wait_source_active(
    config: GatewayConfig,
    source_name: str,
    *,
    timeout_sec: float = 60.0,
    poll_interval: float = 2.0,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """Poll GET source until state reaches ACTIVE, FAILED, or timeout expires."""
    deadline = time.monotonic() + max(1.0, float(timeout_sec))
    last: dict[str, Any] = {}
    while True:
        last = await get_source(
            config,
            source_name,
            account=account,
            transport=transport,
            access_token=access_token,
        )
        state = str(last.get("state") or "").upper()
        if state in {"ACTIVE", "FAILED", "DELETING"}:
            return last
        if time.monotonic() >= deadline:
            return last
        await asyncio.sleep(max(0.2, float(poll_interval)))


async def list_sources(
    config: GatewayConfig,
    notebook_id: str,
    *,
    account: str | None = None,
    page_size: int = 50,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    path = _normalize_notebook_path(notebook_id)
    data = await _request(
        config,
        "GET",
        f"{path}/sources",
        account=account,
        params={"pageSize": min(max(1, page_size), 100)},
        transport=transport,
        access_token=access_token,
    )
    return data.get("sources") or []


async def create_source_url(
    config: GatewayConfig,
    notebook_id: str,
    url: str,
    *,
    display_name: str | None = None,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    path = _normalize_notebook_path(notebook_id)
    payload: dict[str, Any] = {"webContent": {"url": url}}
    if display_name:
        payload["displayName"] = display_name[:500]
    return await _request(
        config,
        "POST",
        f"{path}/sources",
        account=account,
        json_body=payload,
        transport=transport,
        access_token=access_token,
    )


async def create_source_text(
    config: GatewayConfig,
    notebook_id: str,
    title: str,
    content: str,
    *,
    mime_type: str = "text/markdown",
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    path = _normalize_notebook_path(notebook_id)
    safe_mime = "text/markdown" if mime_type == "text/markdown" else "text/plain"
    payload = {
        "displayName": (title or "Note")[:500],
        "mimeType": safe_mime,
        "textContent": {"content": content},
    }
    return await _request(
        config,
        "POST",
        f"{path}/sources",
        account=account,
        json_body=payload,
        transport=transport,
        access_token=access_token,
    )


async def upload_source_bytes(
    config: GatewayConfig,
    notebook_id: str,
    raw_bytes: bytes,
    filename: str,
    *,
    mime_type: str | None = None,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """Upload raw binary/text bytes (<= 200 MiB) via `/upload/v1` — ideal for hardware & edge streams."""
    project_id = (config.project_id or "").strip()
    if not project_id:
        raise ValueError("Missing Google Cloud project_id in GatewayConfig / NLM_API_PROJECT_ID")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Payload exceeds Official REST 200 MiB upload limit")

    token = access_token or await asyncio.to_thread(load_and_refresh_token, config, account)
    parent = _normalize_notebook_path(notebook_id)
    label = (filename or "upload.bin")[:500]
    guessed_mime = mime_type or mimetypes.guess_type(label)[0] or "application/octet-stream"
    url = f"{UPLOAD_BASE_URL}/{parent}/sources:upload?uploadType=media&source.displayName={quote(label)}"
    headers = {
        "Authorization": f"Bearer {token}",
        "x-goog-user-project": project_id,
        "Content-Type": guessed_mime,
    }
    try:
        async with make_async_client(120.0, transport=transport, proxy=config.proxy_url) as client:
            resp = await client.post(url, headers=headers, content=raw_bytes)
    except httpx.TransportError as exc:
        raise RuntimeError(format_exception(exc)) from exc
    if resp.status_code >= 400:
        raise RuntimeError(_format_http_error(resp))
    return resp.json() if resp.content else {}


async def upload_source_file(
    config: GatewayConfig,
    notebook_id: str,
    file_path: str | Path,
    *,
    display_name: str | None = None,
    mime_type: str | None = None,
    account: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    src = Path(file_path)
    if not await asyncio.to_thread(src.exists) or not await asyncio.to_thread(src.is_file):
        raise FileNotFoundError(f"Source file not found: {src}")
    size = (await asyncio.to_thread(src.stat)).st_size
    if size > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds Official REST 200 MiB upload limit")
    raw_bytes = await asyncio.to_thread(src.read_bytes)
    return await upload_source_bytes(
        config,
        notebook_id,
        raw_bytes,
        display_name or src.name,
        mime_type=mime_type or mimetypes.guess_type(src.name)[0],
        account=account,
        transport=transport,
        access_token=access_token,
    )
