"""Self-update checker, Official MCP schema drift detector, and safe git/pip upgrader."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx

from .config import DEFAULT_GITHUB_REPO

_SEMVER_RX = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")


def parse_version(tag_or_ver: str) -> tuple[int, int, int]:
    m = _SEMVER_RX.search(str(tag_or_ver or ""))
    if not m:
        return (0, 0, 0)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def _default_baseline_path() -> Path:
    return Path(__file__).resolve().parent.parent / "protocol_snapshots" / "official_mcp_baseline.json"


def check_mcp_schema_drift(
    live_tools: list[dict[str, Any]],
    *,
    baseline_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compare live Google Official MCP tool names against stored baseline snapshot."""
    target = Path(baseline_path) if baseline_path else _default_baseline_path()
    baseline_names: list[str] = []
    if target.is_file():
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            baseline_names = [str(x) for x in (data.get("tools") or []) if x]
        except (OSError, json.JSONDecodeError):
            baseline_names = []

    live_names = sorted({str(t.get("name")) for t in live_tools if isinstance(t, dict) and t.get("name")})
    base_set = set(baseline_names)
    live_set = set(live_names)
    added = sorted(live_set - base_set)
    removed = sorted(base_set - live_set)
    return {
        "baseline_count": len(baseline_names),
        "live_count": len(live_names),
        "added_tools": added,
        "removed_tools": removed,
        "drift_detected": bool(added or removed),
        "live_tools": live_names,
    }


async def check_github_update(
    current_version: str,
    *,
    repo: str = DEFAULT_GITHUB_REPO,
    transport: httpx.AsyncBaseTransport | None = None,
    proxy: str | None = None,
) -> dict[str, Any]:
    """Check GitHub Releases (fallback to commits/main) for newer versions."""
    clean_repo = (repo or DEFAULT_GITHUB_REPO).strip().strip("/")
    rel_url = f"https://api.github.com/repos/{clean_repo}/releases/latest"
    commits_url = f"https://api.github.com/repos/{clean_repo}/commits/main"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "notebooklm-unified-api"}
    kwargs: dict[str, Any] = {"timeout": 12.0, "headers": headers}
    if transport is not None:
        kwargs["transport"] = transport
    elif (proxy or "").strip():
        kwargs["proxy"] = proxy.strip()

    async with httpx.AsyncClient(**kwargs) as client:
        resp = await client.get(rel_url)
        if resp.status_code == 200:
            data = resp.json()
            latest_tag = str(data.get("tag_name") or "").strip()
            latest_ver = latest_tag.lstrip("v") or current_version
            update_avail = parse_version(latest_ver) > parse_version(current_version)
            return {
                "repo": clean_repo,
                "source": "github_release",
                "current_version": current_version,
                "latest_version": latest_ver,
                "latest_tag": latest_tag,
                "update_available": update_avail,
                "release_url": data.get("html_url") or f"https://github.com/{clean_repo}/releases",
                "release_notes": str(data.get("body") or "")[:800],
            }

        c_resp = await client.get(commits_url)
        if c_resp.status_code == 200:
            cdata = c_resp.json()
            sha = str(cdata.get("sha") or "")[:7]
            msg = str(((cdata.get("commit") or {}).get("message") or "")).splitlines()[0][:120]
            return {
                "repo": clean_repo,
                "source": "github_main_commit",
                "current_version": current_version,
                "latest_version": current_version,
                "latest_commit": sha,
                "commit_message": msg,
                "update_available": False,
                "release_url": f"https://github.com/{clean_repo}",
            }

        return {
            "repo": clean_repo,
            "source": "unreachable",
            "current_version": current_version,
            "latest_version": current_version,
            "update_available": False,
            "status_code": resp.status_code,
            "error": resp.text[:300],
        }


def _find_git_repo_root(start_dir: Path | None = None) -> Path | None:
    cur = (start_dir or Path(__file__).resolve().parent.parent).resolve()
    if (cur / ".git").exists():
        return cur
    if (cur.parent / ".git").exists():
        return cur.parent
    return None


def perform_self_update(
    *,
    repo: str = DEFAULT_GITHUB_REPO,
    repo_dir: str | Path | None = None,
    apply: bool = False,
) -> dict[str, Any]:
    """Detect git clone vs pip install and either report the update command or execute it safely."""
    git_root = _find_git_repo_root(Path(repo_dir) if repo_dir else None)
    clean_repo = (repo or DEFAULT_GITHUB_REPO).strip().strip("/")
    if git_root is not None:
        cmd = ["git", "pull", "--ff-only", "origin", "main"]
        mode = "git_pull"
        cwd = str(git_root)
    else:
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", f"git+https://github.com/{clean_repo}.git"]
        mode = "pip_upgrade"
        cwd = None

    if not apply:
        return {
            "applied": False,
            "mode": mode,
            "cwd": cwd,
            "command": " ".join(cmd),
            "message": "Dry-run only. Re-run with --apply to upgrade cleanly.",
        }

    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    return {
        "applied": proc.returncode == 0,
        "returncode": proc.returncode,
        "mode": mode,
        "cwd": cwd,
        "command": " ".join(cmd),
        "stdout": proc.stdout[-1200:],
        "stderr": proc.stderr[-1200:],
    }
