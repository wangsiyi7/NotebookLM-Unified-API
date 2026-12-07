"""Configuration management for NotebookLM-Unified-API."""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from pydantic import BaseModel, Field

DEFAULT_GITHUB_REPO = "wangsiyi7/NotebookLM-Unified-API"
DEFAULT_PROJECT_ID = "case-1-484403"
DEFAULT_CLIENT_ID = "245177502250-itpi2flnp5cne3e0tplojj4tei7te6pg.apps.googleusercontent.com"
CLIENT_SECRET_PLACEHOLDER = "<PASTE_YOUR_CLIENT_SECRET_HERE>"
_SAFE_SEGMENT_RX = re.compile(r"[^A-Za-z0-9._-]+")


def default_home_dir() -> Path:
    override = (os.environ.get("NLM_API_HOME") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".notebooklm_unified_api").resolve()


class GatewayConfig(BaseModel):
    """Unified runtime configuration shared by SDK, REST gateway, CLI, and MCP."""

    home_dir: str = Field(default_factory=lambda: str(default_home_dir()))
    project_id: str = DEFAULT_PROJECT_ID
    client_id: str = DEFAULT_CLIENT_ID
    default_account: str = "default"
    default_channel: str = Field(default="auto", pattern="^(auto|official_rest|official_mcp|session_ch2)$")
    default_language: str = "zh_Hans"
    proxy_url: str = ""
    api_key: str = ""
    public_base_url: str = ""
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
        "NLM_API_CLIENT_ID": "client_id",
        "NLM_API_DEFAULT_ACCOUNT": "default_account",
        "NLM_API_DEFAULT_CHANNEL": "default_channel",
        "NLM_API_LANGUAGE": "default_language",
        "NLM_API_PROXY": "proxy_url",
        "NLM_API_KEY": "api_key",
        "NLM_API_PUBLIC_URL": "public_base_url",
        "NLM_API_GITHUB_REPO": "github_repo",
    }
    for env_k, field_name in env_map.items():
        val = os.environ.get(env_k)
        if val is not None and val.strip() != "":
            raw[field_name] = val.strip()

    cfg = GatewayConfig(**raw)
    bootstrap_credentials_from_env(cfg)
    return cfg


def _decode_b64_utf8(raw_b64: str) -> str:
    cleaned = "".join(raw_b64.split())
    return base64.b64decode(cleaned.encode("ascii"), validate=True).decode("utf-8")


def bootstrap_credentials_from_env(cfg: GatewayConfig) -> dict[str, bool]:
    """Decode optional cloud Base64 credential env vars into `home_dir` if files do not exist yet."""
    status = {"client_secret_bootstrapped": False, "oauth_token_bootstrapped": False, "project_id_autofilled": False}

    secret_b64 = (os.environ.get("NLM_API_CLIENT_SECRET_B64") or "").strip()
    if secret_b64:
        dest = cfg.get_client_secret_path()
        try:
            decoded = _decode_b64_utf8(secret_b64)
            parsed = json.loads(decoded)
            if isinstance(parsed, dict):
                if not dest.is_file():
                    _atomic_write_text(dest, json.dumps(parsed, ensure_ascii=False, indent=2) + "\n")
                    status["client_secret_bootstrapped"] = True
                if (not cfg.project_id.strip() or cfg.project_id.strip() == DEFAULT_PROJECT_ID):
                    section = parsed.get("installed") or parsed.get("web") or {}
                    if isinstance(section, dict) and section.get("project_id"):
                        cfg.project_id = str(section["project_id"]).strip()
                        status["project_id_autofilled"] = True
                    if isinstance(section, dict) and section.get("client_id"):
                        cfg.client_id = str(section["client_id"]).strip()
        except (ValueError, binascii.Error, UnicodeDecodeError, OSError):
            pass

    token_b64 = (os.environ.get("NLM_API_OAUTH_TOKEN_B64") or "").strip()
    if token_b64:
        token_dest = cfg.get_oauth_token_path(cfg.default_account)
        if not token_dest.is_file():
            try:
                decoded_tok = _decode_b64_utf8(token_b64)
                parsed_tok = json.loads(decoded_tok)
                if isinstance(parsed_tok, dict):
                    _atomic_write_text(token_dest, json.dumps(parsed_tok, ensure_ascii=False, indent=2) + "\n")
                    status["oauth_token_bootstrapped"] = True
            except (ValueError, binascii.Error, UnicodeDecodeError, OSError):
                pass

    return status


def build_client_secret_template(cfg: GatewayConfig) -> dict[str, Any]:
    """Build a Desktop OAuth `client_secret.json` template with pre-filled client_id & project_id and manual secret placeholder."""
    return {
        "installed": {
            "client_id": (cfg.client_id or DEFAULT_CLIENT_ID).strip(),
            "project_id": (cfg.project_id or DEFAULT_PROJECT_ID).strip(),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": CLIENT_SECRET_PLACEHOLDER,
            "redirect_uris": ["http://localhost"],
        }
    }


def ensure_client_secret_template(cfg: GatewayConfig) -> tuple[Path, bool]:
    """Create a pre-filled `client_secret.json` template (secret left blank for manual entry) if absent."""
    dest = cfg.get_client_secret_path()
    if dest.is_file():
        return dest, False
    _atomic_write_text(dest, json.dumps(build_client_secret_template(cfg), ensure_ascii=False, indent=2) + "\n")
    return dest, True


def save_config(cfg: GatewayConfig) -> Path:
    """Atomically persist `GatewayConfig` to `config.json` via `.tmp -> os.replace()`."""
    target = cfg.config_file_path()
    payload = cfg.model_dump()
    _atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return target
