"""Unified NotebookLMGateway routing across Official REST v1, Remote MCP, and Channel 2."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import httpx

from . import __version__
from .channels import official_mcp, official_rest, session_ch2
from .config import GatewayConfig, load_config
from .updater import check_mcp_schema_drift


class NotebookLMGateway:
    """Single-entry async SDK unifying Official Gemini Notebook APIs and Channel 2."""

    def __init__(
        self,
        config: GatewayConfig | None = None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        ch2_backend: Any = None,
        access_token: str | None = None,
    ) -> None:
        self.config = config or load_config()
        self.transport = transport
        self.ch2 = ch2_backend or session_ch2
        self._access_token = access_token

    def can_use_official(self, account: str | None = None) -> bool:
        if not (self.config.project_id or "").strip():
            return False
        if self._access_token:
            return True
        return official_rest.check_oauth_status(self.config, account) == "ok"

    def capabilities(self, account: str | None = None) -> dict[str, Any]:
        acct = account or self.config.default_account
        return {
            "version": __version__,
            "default_channel": self.config.default_channel,
            "official_rest": {
                "project_configured": bool((self.config.project_id or "").strip()),
                "client_secret_present": official_rest.has_client_secret(self.config),
                "oauth_status": official_rest.check_oauth_status(self.config, acct),
                "max_upload_mb": 200,
            },
            "official_mcp": {
                "endpoint": official_mcp.OFFICIAL_MCP_URL,
                "protocol_version": official_mcp.MCP_PROTOCOL_VERSION,
            },
            "session_ch2": self.ch2.check_local_auth(acct),
        }

    async def probe(self) -> dict[str, Any]:
        rest_res, mcp_res = await asyncio.gather(
            official_rest.probe_rest_reachability(transport=self.transport, proxy=self.config.proxy_url),
            official_mcp.probe_official_mcp(transport=self.transport, proxy=self.config.proxy_url),
        )
        drift = check_mcp_schema_drift(mcp_res.get("tools") or []) if mcp_res.get("reachable") else {"drift_detected": False}
        return {
            "version": __version__,
            "official_rest": rest_res,
            "official_mcp": mcp_res,
            "mcp_schema_drift": drift,
        }

    def _resolve_channel(self, requested: str | None, *, account: str | None, allow_mcp: bool = True) -> list[str]:
        ch = (requested or self.config.default_channel or "auto").strip()
        if ch in ("official_rest", "official_mcp", "session_ch2"):
            return [ch]
        order: list[str] = []
        if self.can_use_official(account):
            order.append("official_rest")
            if allow_mcp:
                order.append("official_mcp")
        if self.ch2.is_available():
            order.append("session_ch2")
        if not order:
            order.append("official_rest")
        return order

    async def list_notebooks(self, *, account: str | None = None, channel: str | None = None) -> dict[str, Any]:
        acct = account or self.config.default_account
        errors: list[str] = []
        for ch in self._resolve_channel(channel, account=acct):
            try:
                if ch == "official_rest":
                    items = await official_rest.list_notebooks(
                        self.config, account=acct, transport=self.transport, access_token=self._access_token
                    )
                elif ch == "official_mcp":
                    items = await official_mcp.list_notebooks(
                        self.config, account=acct, transport=self.transport, access_token=self._access_token
                    )
                else:
                    items = await self.ch2.list_notebooks(acct)
                return {"ok": True, "channel": ch, "data": {"notebooks": items, "count": len(items)}}
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{ch}: {exc}")
        raise RuntimeError("; ".join(errors) or "No usable channel for list_notebooks")

    async def create_notebook(self, title: str, *, account: str | None = None, channel: str | None = None) -> dict[str, Any]:
        acct = account or self.config.default_account
        errors: list[str] = []
        for ch in self._resolve_channel(channel, account=acct):
            try:
                if ch == "official_rest":
                    nb = await official_rest.create_notebook(
                        self.config, title, account=acct, transport=self.transport, access_token=self._access_token
                    )
                elif ch == "official_mcp":
                    nb = await official_mcp.create_notebook(
                        self.config, title, account=acct, transport=self.transport, access_token=self._access_token
                    )
                else:
                    nb = await self.ch2.create_notebook(acct, title)
                return {"ok": True, "channel": ch, "data": nb}
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{ch}: {exc}")
        raise RuntimeError("; ".join(errors) or "No usable channel for create_notebook")

    async def add_url(
        self,
        notebook_id: str,
        url: str,
        *,
        title: str | None = None,
        account: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        errors: list[str] = []
        for ch in self._resolve_channel(channel, account=acct):
            try:
                if ch == "official_rest":
                    res = await official_rest.create_source_url(
                        self.config,
                        notebook_id,
                        url,
                        display_name=title,
                        account=acct,
                        transport=self.transport,
                        access_token=self._access_token,
                    )
                elif ch == "official_mcp":
                    src_obj: dict[str, Any] = {"webContent": {"url": url}}
                    if title:
                        src_obj["displayName"] = title[:500]
                    parent = notebook_id if notebook_id.startswith("notebooks/") else f"notebooks/{notebook_id}"
                    mcp_res = await official_mcp.call_official_mcp_tool(
                        self.config,
                        "create_source",
                        {"parent": parent, "source": src_obj},
                        account=acct,
                        transport=self.transport,
                        access_token=self._access_token,
                    )
                    if not mcp_res["ok"]:
                        raise RuntimeError(mcp_res.get("error") or "create_source(url) failed")
                    res = mcp_res["result"]
                else:
                    res = await self.ch2.add_url(acct, notebook_id, url)
                return {"ok": True, "channel": ch, "data": res}
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{ch}: {exc}")
        raise RuntimeError("; ".join(errors) or "No usable channel for add_url")

    async def add_text(
        self,
        notebook_id: str,
        title: str,
        content: str,
        *,
        mime_type: str = "text/markdown",
        account: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        errors: list[str] = []
        for ch in self._resolve_channel(channel, account=acct):
            try:
                if ch == "official_rest":
                    res = await official_rest.create_source_text(
                        self.config,
                        notebook_id,
                        title,
                        content,
                        mime_type=mime_type,
                        account=acct,
                        transport=self.transport,
                        access_token=self._access_token,
                    )
                elif ch == "official_mcp":
                    safe_mime = "text/markdown" if mime_type == "text/markdown" else "text/plain"
                    parent = notebook_id if notebook_id.startswith("notebooks/") else f"notebooks/{notebook_id}"
                    mcp_res = await official_mcp.call_official_mcp_tool(
                        self.config,
                        "create_source",
                        {
                            "parent": parent,
                            "source": {"displayName": title[:500], "mimeType": safe_mime, "textContent": {"content": content}},
                        },
                        account=acct,
                        transport=self.transport,
                        access_token=self._access_token,
                    )
                    if not mcp_res["ok"]:
                        raise RuntimeError(mcp_res.get("error") or "create_source(text) failed")
                    res = mcp_res["result"]
                else:
                    res = await self.ch2.add_text(acct, notebook_id, title, content)
                return {"ok": True, "channel": ch, "data": res}
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{ch}: {exc}")
        raise RuntimeError("; ".join(errors) or "No usable channel for add_text")

    async def add_bytes(
        self,
        notebook_id: str,
        raw_bytes: bytes,
        filename: str,
        *,
        mime_type: str | None = None,
        account: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        res = await official_rest.upload_source_bytes(
            self.config,
            notebook_id,
            raw_bytes,
            filename,
            mime_type=mime_type,
            account=acct,
            transport=self.transport,
            access_token=self._access_token,
        )
        return {"ok": True, "channel": "official_rest", "data": res}

    async def add_file(
        self,
        notebook_id: str,
        file_path: str | Path,
        *,
        title: str | None = None,
        account: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        errors: list[str] = []
        for ch in self._resolve_channel(channel, account=acct, allow_mcp=False):
            try:
                if ch == "official_rest":
                    res = await official_rest.upload_source_file(
                        self.config,
                        notebook_id,
                        file_path,
                        display_name=title,
                        account=acct,
                        transport=self.transport,
                        access_token=self._access_token,
                    )
                else:
                    res = await self.ch2.add_file(acct, notebook_id, file_path)
                return {"ok": True, "channel": ch, "data": res}
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{ch}: {exc}")
        raise RuntimeError("; ".join(errors) or "No usable channel for add_file")

    async def list_sources(
        self,
        notebook_id: str,
        *,
        account: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        ch = (channel or "official_rest") if self.can_use_official(acct) else "official_mcp"
        if ch == "official_mcp":
            parent = notebook_id if notebook_id.startswith("notebooks/") else f"notebooks/{notebook_id}"
            mcp_res = await official_mcp.call_official_mcp_tool(
                self.config,
                "list_sources",
                {"parent": parent, "pageSize": 50},
                account=acct,
                transport=self.transport,
                access_token=self._access_token,
            )
            if not mcp_res["ok"]:
                raise RuntimeError(mcp_res.get("error") or "list_sources failed")
            sources = (mcp_res["result"] or {}).get("sources") or [] if isinstance(mcp_res["result"], dict) else []
            return {"ok": True, "channel": "official_mcp", "data": {"sources": sources}}
        sources = await official_rest.list_sources(
            self.config, notebook_id, account=acct, transport=self.transport, access_token=self._access_token
        )
        return {"ok": True, "channel": "official_rest", "data": {"sources": sources}}

    async def ask(
        self,
        notebook_id: str,
        question: str,
        *,
        account: str | None = None,
        save_as_note: bool = False,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        res = await self.ch2.ask_question(acct, notebook_id, question, save_as_note=save_as_note)
        return {"ok": True, "channel": "session_ch2", "data": res}

    async def generate_studio(
        self,
        notebook_id: str,
        kind: str,
        output_dir: str | Path,
        *,
        language: str | None = None,
        instructions: str | None = None,
        account: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        res = await self.ch2.generate_studio(
            acct,
            notebook_id,
            kind,
            output_dir,
            language=language or self.config.default_language,
            instructions=instructions,
        )
        return {"ok": True, "channel": "session_ch2", "data": res}

    async def call_official_mcp(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        account: str | None = None,
    ) -> dict[str, Any]:
        acct = account or self.config.default_account
        return await official_mcp.call_official_mcp_tool(
            self.config,
            tool_name,
            arguments,
            account=acct,
            transport=self.transport,
            access_token=self._access_token,
        )
