"""Comprehensive tests for NotebookLM-Unified-API."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from notebooklm_unified_api import (
    GatewayConfig,
    NotebookLMGateway,
    __version__,
    create_app,
    create_notebooklm_router,
    load_config,
    save_config,
)
from notebooklm_unified_api.channels import official_mcp, official_rest, session_ch2
from notebooklm_unified_api.cli import main as cli_main
from notebooklm_unified_api.config import redact_config_dict
from notebooklm_unified_api.updater import check_github_update, check_mcp_schema_drift, parse_version, perform_self_update


def _make_mock_transport() -> tuple[httpx.MockTransport, list[dict[str, Any]]]:
    calls: list[dict[str, Any]] = []
    retries = {"rate_limit_once": True}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        body_text = request.content.decode("utf-8", errors="replace")
        calls.append({"method": request.method, "url": url, "body": body_text[:300]})

        if url.startswith("https://api.github.com/repos/") and url.endswith("/releases/latest"):
            return httpx.Response(
                200,
                json={
                    "tag_name": "v9.9.9",
                    "html_url": "https://github.com/example/NotebookLM-Unified-API/releases/tag/v9.9.9",
                    "body": "Mock newer release",
                },
            )

        if url == official_mcp.OFFICIAL_MCP_URL:
            req_json = json.loads(body_text or "{}")
            method = req_json.get("method")
            if method == "initialize":
                return httpx.Response(
                    200,
                    headers={"mcp-session-id": "sess-123", "content-type": "application/json"},
                    json={"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05"}},
                )
            if method == "notifications/initialized":
                return httpx.Response(202)
            if method == "tools/list":
                sse = (
                    "event: message\n"
                    + 'data: {"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"list_notebooks"},{"name":"create_notebook"},{"name":"get_notebook"},{"name":"update_notebook"},{"name":"list_sources"},{"name":"get_source"},{"name":"create_source"}]}}\n\n'
                )
                return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=sse.encode("utf-8"))
            if method == "tools/call":
                params = req_json.get("params") or {}
                tname = params.get("name")
                return httpx.Response(
                    200,
                    headers={"content-type": "application/json"},
                    json={
                        "jsonrpc": "2.0",
                        "id": 2,
                        "result": {
                            "structuredContent": {
                                "called": tname,
                                "notebooks": [{"name": "notebooks/nb-mcp-1", "displayName": "MCP NB"}],
                            }
                        },
                    },
                )

        if "/sources:upload" in url:
            return httpx.Response(
                200,
                json={"name": "notebooks/nb-1/sources/src-raw-1", "displayName": "mic.wav", "bytes": len(request.content)},
            )

        if request.url.path.endswith("/v1/notebooks") and request.method == "GET":
            if "Authorization" not in request.headers:
                return httpx.Response(401, json={"error": {"message": "Auth required"}})
            if retries["rate_limit_once"]:
                retries["rate_limit_once"] = False
                return httpx.Response(429, json={"error": {"message": "Rate limit"}})
            return httpx.Response(200, json={"notebooks": [{"name": "notebooks/nb-1", "displayName": "Rest NB"}]})

        if request.url.path.endswith("/v1/notebooks") and request.method == "POST":
            payload = json.loads(body_text or "{}")
            return httpx.Response(200, json={"name": "notebooks/nb-created", "displayName": payload.get("displayName")})

        if request.url.path.endswith("/sources") and request.method == "POST":
            payload = json.loads(body_text or "{}")
            return httpx.Response(200, json={"name": "notebooks/nb-1/sources/src-1", **payload})

        return httpx.Response(404, json={"error": "unhandled mock url"})

    return httpx.MockTransport(handler), calls


def test_config_persistence_env_overlay_and_redaction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "nlm_home"
    monkeypatch.setenv("NLM_API_HOME", str(home))
    cfg = GatewayConfig(
        home_dir=str(home),
        project_id="proj-123",
        api_key="super-secret-key",
        proxy_url="http://alice:hunter2@127.0.0.1:7890",
    )
    saved_path = save_config(cfg)
    assert saved_path.is_file()

    monkeypatch.setenv("NLM_API_PROJECT_ID", "proj-env-override")
    loaded = load_config()
    assert loaded.project_id == "proj-env-override"

    redacted = redact_config_dict(loaded)
    assert redacted["api_key"] == "<REDACTED>"
    assert redacted["proxy_url"] == "http://127.0.0.1:7890"
    assert "hunter2" not in json.dumps(redacted)


def test_official_rest_mcp_gateway_and_fallback(tmp_path: Path) -> None:
    transport, _calls = _make_mock_transport()
    cfg = GatewayConfig(home_dir=str(tmp_path), project_id="proj-demo")
    gw = NotebookLMGateway(cfg, transport=transport, access_token="fake-access-token")

    probe = asyncio.run(gw.probe())
    assert probe["official_rest"]["reachable"] is True
    assert probe["official_mcp"]["reachable"] is True
    assert probe["official_mcp"]["tool_count"] == 7
    assert probe["mcp_schema_drift"]["drift_detected"] is False

    nbs = asyncio.run(gw.list_notebooks())
    assert nbs["channel"] == "official_rest"
    assert nbs["data"]["notebooks"][0]["id"] == "nb-1"

    created = asyncio.run(gw.create_notebook("Hardware Study"))
    assert created["data"]["id"] == "nb-created"

    mcp_res = asyncio.run(gw.call_official_mcp("list_notebooks", {"pageSize": 10}))
    assert mcp_res["ok"] is True
    assert mcp_res["result"]["called"] == "list_notebooks"

    # Language guards work cleanly even without notebooklm-py installed
    assert session_ch2.normalize_studio_language("zh-Hans") == "zh_Hans"
    assert session_ch2.resolve_studio_language_for_kind("cinematic_video", "zh-Hans")[0] == "en"

    # Gateway falls back cleanly to Ch2 stub for Q&A and Studio
    class _FakeCh2:
        @staticmethod
        def is_available() -> bool:
            return True

        @staticmethod
        def check_local_auth(_p: str = "default") -> dict[str, Any]:
            return {"installed": True, "exists": True, "status": "ok"}

        @staticmethod
        async def ask_question(_p: str, _nb: str, q: str, *, save_as_note: bool = False) -> dict[str, Any]:
            return {"answer": f"Grounded answer for: {q}", "saved": save_as_note}

    gw_ch2 = NotebookLMGateway(cfg, transport=transport, ch2_backend=_FakeCh2(), access_token="fake-access-token")
    ans = asyncio.run(gw_ch2.ask("nb-1", "Summarize data"))
    assert ans["channel"] == "session_ch2"
    assert "Grounded answer" in ans["data"]["answer"]


def test_fastapi_server_api_key_iot_devices_and_dropin_router(tmp_path: Path) -> None:
    transport, _ = _make_mock_transport()
    cfg = GatewayConfig(home_dir=str(tmp_path), project_id="proj-iot", api_key="iot-secret")

    class _FakeCh2:
        @staticmethod
        def is_available() -> bool:
            return True

        @staticmethod
        def check_local_auth(_p: str = "default") -> dict[str, Any]:
            return {"installed": True, "exists": True, "status": "ok"}

        @staticmethod
        async def ask_question(_p: str, _nb: str, _q: str, *, save_as_note: bool = False) -> dict[str, Any]:
            return {"answer": "A" * 100}

    gw = NotebookLMGateway(cfg, transport=transport, ch2_backend=_FakeCh2(), access_token="tok")
    app = create_app(config=cfg, gateway=gw)

    with TestClient(app) as client:
        # /v1/health stays open; protected routes enforce X-API-Key
        assert client.get("/v1/health").status_code == 200
        assert client.get("/v1/config").status_code == 401
        headers = {"X-API-Key": "iot-secret"}

        r_cfg = client.get("/v1/config", headers=headers)
        assert r_cfg.status_code == 200
        assert r_cfg.json()["api_key"] == "<REDACTED>"

        # IoT device ingest (text)
        r_ing = client.post(
            "/v1/device/ingest",
            headers=headers,
            json={"nb": "nb-1", "title": "ESP32", "text": "Temp=25C"},
        )
        assert r_ing.status_code == 200
        assert r_ing.json()["ok"] is True
        assert r_ing.json()["src_id"] == "notebooks/nb-1/sources/src-1"

        # IoT raw binary upload
        r_raw = client.post(
            "/v1/device/upload-raw?nb=nb-1&name=mic.wav",
            headers=headers,
            content=b"RIFF\x00\x00WAVEfmt ",
        )
        assert r_raw.status_code == 200
        assert r_raw.json()["bytes"] == 14
        assert r_raw.json()["src_id"] == "notebooks/nb-1/sources/src-raw-1"

        # IoT ask truncates long answer cleanly
        r_ask = client.post(
            "/v1/device/ask",
            headers=headers,
            json={"nb": "nb-1", "q": "status?", "max_chars": 40},
        )
        assert r_ask.status_code == 200
        assert r_ask.json()["truncated"] is True
        assert len(r_ask.json()["a"]) == 40

        # Check-update route returns both package update and MCP drift
        r_upd = client.get("/v1/system/check-update", headers=headers)
        assert r_upd.status_code == 200
        assert r_upd.json()["package_update"]["update_available"] is True

    # Drop-in APIRouter mounts inside any external FastAPI app
    host_app = FastAPI()
    host_app.include_router(create_notebooklm_router(prefix="/custom/nlm", gateway=gw, config=cfg))
    with TestClient(host_app) as hc:
        assert hc.get("/custom/nlm/health").status_code == 200


def test_updater_schema_drift_and_cli_smoke(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert parse_version("v0.2.0") > parse_version(__version__)
    transport, _ = _make_mock_transport()
    upd = asyncio.run(check_github_update(__version__, transport=transport))
    assert upd["update_available"] is True
    assert upd["latest_version"] == "9.9.9"

    drift = check_mcp_schema_drift(
        [{"name": "list_notebooks"}, {"name": "delete_notebook"}],
    )
    assert drift["drift_detected"] is True
    assert "delete_notebook" in drift["added_tools"]
    assert "create_notebook" in drift["removed_tools"]

    dry = perform_self_update(apply=False)
    assert dry["applied"] is False
    assert dry["mode"] in ("git_pull", "pip_upgrade")

    home = tmp_path / "cli_home"
    monkeypatch.setenv("NLM_API_HOME", str(home))
    assert cli_main(["init", "--project-id", "cli-proj"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["initialized"] is True
    assert out["config"]["project_id"] == "cli-proj"


def test_client_secret_cli_and_server_autofill_project_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    secret_payload = {
        "installed": {
            "client_id": "1234567890-demo.apps.googleusercontent.com",
            "project_id": "autofilled-beta-proj",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_secret": "GOCSPX-demo-placeholder-secret",
            "redirect_uris": ["http://localhost"],
        }
    }
    secret_file = tmp_path / "client_secret.json"
    secret_file.write_text(json.dumps(secret_payload), encoding="utf-8")

    # 1. CLI init --client-secret auto-populates project_id
    cli_home = tmp_path / "cli_secret_home"
    monkeypatch.setenv("NLM_API_HOME", str(cli_home))
    monkeypatch.delenv("NLM_API_PROJECT_ID", raising=False)
    assert cli_main(["init", "--client-secret", str(secret_file)]) == 0
    cli_out = json.loads(capsys.readouterr().out)
    assert cli_out["config"]["project_id"] == "autofilled-beta-proj"
    assert cli_out["client_secret"]["project_id_autofilled"] is True
    assert (cli_home / "client_secret.json").is_file()

    # 2. Server POST /v1/auth/client-secret auto-populates project_id when empty
    srv_home = tmp_path / "srv_secret_home"
    cfg = GatewayConfig(home_dir=str(srv_home))
    app = create_app(config=cfg)
    with TestClient(app) as client:
        resp = client.post("/v1/auth/client-secret", json={"raw_json": json.dumps(secret_payload)})
        assert resp.status_code == 200
        body = resp.json()
        assert body["saved"] is True
        assert body["project_id_autofilled"] is True
        cfg_resp = client.get("/v1/config")
        assert cfg_resp.status_code == 200
        assert cfg_resp.json()["project_id"] == "autofilled-beta-proj"


def test_upstream_rest_and_mcp_patched_methods(tmp_path: Path) -> None:
    from notebooklm_unified_api.channels import official_mcp, official_rest

    poll_n = {"cnt": 0}

    def rest_handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/notebooks" and req.method == "GET":
            assert req.url.params.get("pageToken") == "tok-2"
            return httpx.Response(200, json={"notebooks": [{"name": "notebooks/nb-2", "displayName": "P2"}]})
        if req.url.path == "/v1/notebooks/nb-2" and req.method == "GET":
            return httpx.Response(200, json={"name": "notebooks/nb-2", "displayName": "P2"})
        if req.url.path == "/v1/notebooks/nb-2" and req.method == "PATCH":
            body = json.loads(req.content.decode("utf-8"))
            assert body["name"] == "notebooks/nb-2"
            assert body["displayName"] == "Renamed"
            return httpx.Response(200, json=body)
        if req.url.path == "/v1/notebooks/nb-2/sources/s-9" and req.method == "GET":
            poll_n["cnt"] += 1
            st = "PROCESSING" if poll_n["cnt"] == 1 else "ACTIVE"
            return httpx.Response(200, json={"name": "notebooks/nb-2/sources/s-9", "state": st})
        return httpx.Response(404)

    def mcp_handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        m = body.get("method")
        if m == "initialize":
            return httpx.Response(
                200,
                headers={"Content-Type": "application/json", "Mcp-Session-Id": "s-up"},
                json={"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05"}},
            )
        if m == "notifications/initialized":
            return httpx.Response(202)
        if m == "tools/call":
            tname = body["params"]["name"]
            targs = body["params"]["arguments"]
            if tname == "create_source":
                return httpx.Response(200, json={"jsonrpc": "2.0", "id": 2, "result": {"structuredContent": {"name": f"{targs['parent']}/sources/s-new", "state": "ACTIVE"}}})
            if tname == "list_sources":
                return httpx.Response(200, json={"jsonrpc": "2.0", "id": 2, "result": {"structuredContent": {"sources": [{"name": "notebooks/nb-2/sources/s-new"}]}}})
            if tname == "get_source":
                return httpx.Response(200, json={"jsonrpc": "2.0", "id": 2, "result": {"structuredContent": {"name": targs["name"], "state": "ACTIVE"}}})
        return httpx.Response(404)

    cfg = GatewayConfig(home_dir=str(tmp_path / "up_home"), project_id="proj-up")

    async def _run() -> None:
        rt = httpx.MockTransport(rest_handler)
        nbs = await official_rest.list_notebooks(cfg, page_token="tok-2", fetch_all=False, transport=rt, access_token="t")
        assert len(nbs) == 1 and nbs[0]["id"] == "nb-2"
        got = await official_rest.get_notebook(cfg, "nb-2", transport=rt, access_token="t")
        assert got["displayName"] == "P2"
        upd = await official_rest.update_notebook(cfg, "nb-2", "Renamed", transport=rt, access_token="t")
        assert upd["displayName"] == "Renamed"
        waited = await official_rest.wait_source_active(cfg, "notebooks/nb-2/sources/s-9", poll_interval=0.01, transport=rt, access_token="t")
        assert waited["state"] == "ACTIVE" and poll_n["cnt"] == 2

        mt = httpx.MockTransport(mcp_handler)
        su = await official_mcp.create_source_url(cfg, "nb-2", "https://example.com", "Demo", transport=mt, access_token="t")
        assert su["state"] == "ACTIVE"
        st = await official_mcp.create_source_text(cfg, "nb-2", "Note", "# Hi", transport=mt, access_token="t")
        assert st["name"].endswith("/sources/s-new")
        ls = await official_mcp.list_sources(cfg, "nb-2", transport=mt, access_token="t")
        assert len(ls) == 1
        gs = await official_mcp.get_source(cfg, "notebooks/nb-2/sources/s-new", transport=mt, access_token="t")
        assert gs["state"] == "ACTIVE"

    asyncio.run(_run())
