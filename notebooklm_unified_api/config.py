"""Configuration management for NotebookLM-Unified-API."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from pydantic import BaseModel, Field

DEFAULT_GITHUB_REPO = "wangsiyi7/NotebookLM-Unified-API"
_SAFE_SEGMENT_RX = re.compile(r"[^A-Za-z0-9._-]+")


def default_home_dir() -> Path:
    override = (os.environ.get("NLM_API_HOME") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".notebooklm_unified_api").resolve()


class GatewayConfig(BaseModel):
    """Unified runtime configuration shared by SDK, REST gateway, CLI, and MCP."""

    home_dir: str = Field(default_factory=lambda: str(default_home_dir()))
    project_id: str = ""
    default_account: str = "default"
    default_channel: str = Field(default="auto", pattern="^(auto|official_rest|official_mcp|session_ch2)$")
    default_language: str = "zh_Hans"
    proxy_url: str = ""
    api_key: str = ""
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    github_repo: str = DEFAULT_GITHUB_REPO
    auto_check_updates: bool = True

    def home_path(self) -> Path:
        return Path(self.home_dir).expanduser().resolve()

    def config_file_path(self) -> Path:
        return self.home_path() / "config.json"

    def get_client_secret_path(self) -> Path:
        return self.home_path() / "client_secret.json"

    def get_oauth_token_path(self, account: str | None = None) -> Path:
        raw = (account or self.default_account or "default").strip()
        safe = _SAFE_SEGMENT_RX.sub("_", raw).strip("._") or "default"
        tokens_dir = self.home_path() / "tokens"
        candidate = (tokens_dir / f"oauth_{safe}.json").resolve()
        if not candidate.is_relative_to(tokens_dir.resolve()):
            raise ValueError("Invalid account alias for token path")
        return candidate


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.tmp.{os.getpid()}"
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def strip_proxy_credentials(url: str) -> str:
    """Remove username/password from proxy URLs before exposing via public/diagnostic endpoints."""
    raw = (url or "").strip()
    if not raw:
        return ""
    try:
        parts = urlsplit(raw)
        if parts.username is None and parts.password is None:
            return raw
        host = parts.hostname or ""
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        netloc = f"{host}:{parts.port}" if parts.port else host
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except ValueError:
        return "<REDACTED>"


def redact_config_dict(cfg: GatewayConfig) -> dict[str, Any]:
    """Return a sanitized config summary safe for HTTP responses and telemetry."""
    data = cfg.model_dump()
    if data.get("api_key"):
        data["api_key"] = "<REDACTED>"
    if data.get("proxy_url"):
        data["proxy_url"] = strip_proxy_credentials(str(data["proxy_url"]))
    data["client_secret_present"] = cfg.get_client_secret_path().is_file()
    return data


def load_config(home_dir: str | Path | None = None) -> GatewayConfig:
    """Load `config.json` from `home_dir` (or `NLM_API_HOME`) overlaid by environment variables."""
    resolved_home = Path(home_dir).expanduser().resolve() if home_dir else default_home_dir()
    cfg_path = resolved_home / "config.json"
    raw: dict[str, Any] = {"home_dir": str(resolved_home)}
    if cfg_path.is_file():
        try:
            loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                raw.update(loaded)
                raw["home_dir"] = str(resolved_home)
        except (OSError, json.JSONDecodeError):
            pass

    env_map = {
        "NLM_API_PROJECT_ID": "project_id",
        "NLM_API_DEFAULT_ACCOUNT": "default_account",
        "NLM_API_DEFAULT_CHANNEL": "default_channel",
        "NLM_API_LANGUAGE": "default_language",
        "NLM_API_PROXY": "proxy_url",
        "NLM_API_KEY": "api_key",
        "NLM_API_GITHUB_REPO": "github_repo",
    }
    for env_k, field_name in env_map.items():
        val = os.environ.get(env_k)
        if val is not None and val.strip() != "":
            raw[field_name] = val.strip()

    return GatewayConfig(**raw)


def save_config(cfg: GatewayConfig) -> Path:
    """Atomically persist `GatewayConfig` to `config.json` via `.tmp -> os.replace()`."""
    target = cfg.config_file_path()
    payload = cfg.model_dump()
    _atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return target
