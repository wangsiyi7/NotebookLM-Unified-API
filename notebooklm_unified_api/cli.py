"""CLI entrypoint (`nlm-api`) for NotebookLM-Unified-API."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

import uvicorn

from . import __version__
from .channels import official_rest
from .config import load_config, redact_config_dict, save_config
from .gateway import NotebookLMGateway
from .server import create_app
from .updater import check_github_update, perform_self_update


def _print_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="nlm-api", description="NotebookLM Unified API CLI")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize ~/.notebooklm_unified_api/config.json")
    p_init.add_argument("--project-id", default=None)
    p_init.add_argument("--api-key", default=None)
    p_init.add_argument("--proxy", default=None)
    p_init.add_argument("--channel", choices=["auto", "official_rest", "official_mcp", "session_ch2"], default=None)

    sub.add_parser("doctor", help="Inspect local config, credentials, and live reachability")
    sub.add_parser("probe", help="Probe Google Official REST + Remote MCP + schema drift")

    p_auth = sub.add_parser("auth-oauth", help="Run interactive Google OAuth 2.0 browser login")
    p_auth.add_argument("--account", default=None)

    p_serve = sub.add_parser("serve", help="Start standalone REST & IoT gateway HTTP server")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8788)
    p_serve.add_argument("--api-key", default=None)

    sub.add_parser("check-update", help="Check GitHub Releases & Official MCP schema drift")

    p_upd = sub.add_parser("update", help="Self-update via git pull or pip upgrade")
    p_upd.add_argument("--apply", action="store_true", help="Actually run the upgrade command (dry-run by default)")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = load_config()

    if args.command == "init":
        if args.project_id is not None:
            cfg.project_id = args.project_id
        if args.api_key is not None:
            cfg.api_key = args.api_key
        if args.proxy is not None:
            cfg.proxy_url = args.proxy
        if args.channel is not None:
            cfg.default_channel = args.channel
        saved_path = save_config(cfg)
        _print_json({"initialized": True, "config_path": str(saved_path), "config": redact_config_dict(cfg)})
        return 0

    gw = NotebookLMGateway(cfg)

    if args.command == "doctor":
        probe_res = asyncio.run(gw.probe())
        _print_json({"config": redact_config_dict(cfg), "capabilities": gw.capabilities(), "probe": probe_res})
        return 0

    if args.command == "probe":
        _print_json(asyncio.run(gw.probe()))
        return 0

    if args.command == "auth-oauth":
        res = official_rest.run_oauth_local_server(cfg, account=args.account)
        _print_json(res)
        return 0

    if args.command == "serve":
        if args.api_key is not None:
            cfg.api_key = args.api_key
        app = create_app(config=cfg)
        uvicorn.run(app, host=args.host, port=args.port)
        return 0

    if args.command == "check-update":
        upd = asyncio.run(check_github_update(__version__, repo=cfg.github_repo, proxy=cfg.proxy_url))
        probe_res = asyncio.run(gw.probe())
        _print_json({"package_update": upd, "mcp_schema_drift": probe_res.get("mcp_schema_drift")})
        return 0

    if args.command == "update":
        res = perform_self_update(repo=cfg.github_repo, apply=bool(args.apply))
        _print_json(res)
        return 0 if (not args.apply or res.get("applied")) else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
