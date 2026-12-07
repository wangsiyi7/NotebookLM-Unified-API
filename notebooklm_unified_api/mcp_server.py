"""Optional stdio FastMCP server (`nlm-api-mcp`) exposing 9 unified tools."""

from __future__ import annotations

import logging
import sys
from typing import Any

# Strict stdio MCP discipline: never log to stdout.
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

from . import __version__  # noqa: E402
from .config import load_config  # noqa: E402
from .gateway import NotebookLMGateway  # noqa: E402
from .updater import check_github_update  # noqa: E402


def build_mcp_server() -> Any:
    try:
        from fastmcp import FastMCP  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "fastmcp is not installed. Run: pip install 'notebooklm-unified-api[mcp]'"
        ) from exc

    mcp = FastMCP("notebooklm-unified-api")
    cfg = load_config()
    gw = NotebookLMGateway(cfg)

    @mcp.tool()
    def nlm_capabilities(account: str | None = None) -> dict[str, Any]:
        """Inspect Official REST/MCP OAuth health and optional Channel 2 availability."""
        return gw.capabilities(account=account)

    @mcp.tool()
    async def nlm_probe() -> dict[str, Any]:
        """Probe live Google Official REST & Remote MCP endpoints and check schema drift."""
        return await gw.probe()

    @mcp.tool()
    async def nlm_list_notebooks(account: str | None = None, channel: str | None = None) -> dict[str, Any]:
        """List NotebookLM notebooks using Official REST/MCP or Channel 2 fallback."""
        return await gw.list_notebooks(account=account, channel=channel)

    @mcp.tool()
    async def nlm_create_notebook(
        title: str, account: str | None = None, channel: str | None = None
    ) -> dict[str, Any]:
        """Create a new NotebookLM notebook."""
        return await gw.create_notebook(title, account=account, channel=channel)

    @mcp.tool()
    async def nlm_add_url(
        notebook_id: str, url: str, title: str | None = None, account: str | None = None, channel: str | None = None
    ) -> dict[str, Any]:
        """Import a webpage or YouTube URL into a notebook."""
        return await gw.add_url(notebook_id, url, title=title, account=account, channel=channel)

    @mcp.tool()
    async def nlm_add_text(
        notebook_id: str,
        title: str,
        content: str,
        mime_type: str = "text/markdown",
        account: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        """Import inline Markdown or plain text into a notebook."""
        return await gw.add_text(notebook_id, title, content, mime_type=mime_type, account=account, channel=channel)

    @mcp.tool()
    async def nlm_add_file(
        notebook_id: str, file_path: str, title: str | None = None, account: str | None = None
    ) -> dict[str, Any]:
        """Upload a local PDF/media/text file (<= 200 MiB via Official REST)."""
        return await gw.add_file(notebook_id, file_path, title=title, account=account)

    @mcp.tool()
    async def nlm_list_sources(
        notebook_id: str, account: str | None = None, channel: str | None = None
    ) -> dict[str, Any]:
        """List all sources inside a NotebookLM notebook."""
        return await gw.list_sources(notebook_id, account=account, channel=channel)

    @mcp.tool()
    async def nlm_ask(
        notebook_id: str, question: str, save_as_note: bool = False, account: str | None = None
    ) -> dict[str, Any]:
        """Ask a grounded question against a notebook (requires `[ch2]` extra)."""
        return await gw.ask(notebook_id, question, account=account, save_as_note=save_as_note)

    @mcp.tool()
    async def nlm_generate_studio(
        notebook_id: str,
        kind: str,
        language: str | None = None,
        instructions: str | None = None,
        account: str | None = None,
    ) -> dict[str, Any]:
        """Generate a Studio artifact (audio, video, slide_deck, study_guide, mind_map, quiz, flashcards) via `[ch2]`."""
        return await gw.generate_studio(
            notebook_id,
            kind,
            cfg.home_path() / "studio_outputs",
            language=language,
            instructions=instructions,
            account=account,
        )

    @mcp.tool()
    async def nlm_call_official_mcp(
        tool_name: str, arguments: dict[str, Any] | None = None, account: str | None = None
    ) -> dict[str, Any]:
        """Directly call any Google Official Personal Beta Remote MCP tool."""
        return await gw.call_official_mcp(tool_name, arguments, account=account)

    @mcp.tool()
    async def nlm_check_update() -> dict[str, Any]:
        """Check GitHub repository for newer versions and Official MCP tool drift."""
        return await check_github_update(__version__, repo=cfg.github_repo, proxy=cfg.proxy_url)

    return mcp


def main() -> None:
    server = build_mcp_server()
    server.run()


if __name__ == "__main__":
    main()
