"""NotebookLM-Unified-API: lightweight standalone gateway for Official REST v1, Remote MCP, and Ch2."""

from __future__ import annotations

__version__ = "0.1.0"

from .agent_adapters import build_agent_manifests, build_chatgpt_openapi
from .config import GatewayConfig, bootstrap_credentials_from_env, load_config, save_config
from .gateway import NotebookLMGateway
from .server import create_app, create_notebooklm_router

__all__ = [
    "__version__",
    "GatewayConfig",
    "NotebookLMGateway",
    "bootstrap_credentials_from_env",
    "build_agent_manifests",
    "build_chatgpt_openapi",
    "create_app",
    "create_notebooklm_router",
    "load_config",
    "save_config",
]
