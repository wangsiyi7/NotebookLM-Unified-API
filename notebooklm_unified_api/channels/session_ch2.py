"""Optional Channel 2 adapter: `notebooklm-py` session engine + language normalization guards."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

_LANG_ALIASES: dict[str, str] = {
    "zh-hans": "zh_Hans",
    "zh_hans": "zh_Hans",
    "zh-cn": "zh_Hans",
    "zh_cn": "zh_Hans",
    "zh": "zh_Hans",
    "zh-hant": "zh_Hant",
    "zh_hant": "zh_Hant",
    "zh-tw": "zh_Hant",
    "zh_tw": "zh_Hant",
    "en-us": "en",
    "en-gb": "en",
    "en": "en",
    "ja-jp": "ja",
    "ja": "ja",
    "ko-kr": "ko",
    "ko": "ko",
}

_SUPPORTED_SIMPLE_CODES = frozenset(
    {"zh_Hans", "zh_Hant", "en", "ja", "ko", "fr", "de", "es", "pt", "it", "ru", "ar", "hi"}
)


def is_available() -> bool:
    """Return True when the optional `notebooklm` package is installed."""
    return importlib.util.find_spec("notebooklm") is not None


def normalize_studio_language(language: str | None) -> str:
    """Normalize BCP-47 hyphenated codes (e.g. `zh-Hans`) into Google Wire format (`zh_Hans`)."""
    raw = (language or "").strip()
    if not raw:
        return "zh_Hans"
    mapped = _LANG_ALIASES.get(raw.lower())
    if mapped:
        return mapped
    if is_available():
        from notebooklm._app.language import SUPPORTED_LANGUAGES  # type: ignore[import-not-found]

        if raw in SUPPORTED_LANGUAGES:
            return raw
        under = raw.replace("-", "_")
        if under in SUPPORTED_LANGUAGES:
            return under
    elif raw in _SUPPORTED_SIMPLE_CODES:
        return raw
    raise ValueError(f"Unsupported Studio language code: {language!r}")


def resolve_studio_language_for_kind(kind: str, language: str | None) -> tuple[str, str | None]:
    """Enforce protocol rules for Studio artifacts (cinematic_video requires `en`)."""
    norm = normalize_studio_language(language)
    if (kind or "").strip().lower() == "cinematic_video" and norm != "en":
        return "en", f"cinematic_video automatically switched language {norm} -> en"
    return norm, None


def _require_ch2() -> Any:
    if not is_available():
        raise RuntimeError(
            "Optional Channel 2 (`notebooklm-py`) is not installed. Run: pip install 'notebooklm-unified-api[ch2]'"
        )
    import notebooklm  # type: ignore[import-not-found]

    return notebooklm


def check_local_auth(profile: str = "default") -> dict[str, Any]:
    if not is_available():
        return {"installed": False, "exists": False, "status": "not_installed"}
    from notebooklm.paths import get_storage_path  # type: ignore[import-not-found]

    p = get_storage_path(profile=profile)
    return {"installed": True, "exists": p.exists(), "status": "ok" if p.exists() else "unauthenticated", "path": str(p)}


async def poll_usage(profile: str = "default") -> dict[str, Any]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        summary = await client.settings.get_usage()
        return {"status": str(summary.status), "is_exhausted": bool(summary.is_exhausted)}


async def list_notebooks(profile: str = "default") -> list[dict[str, Any]]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        nbs = await client.notebooks.list()
        return [{"id": nb.id, "title": nb.title, "sources_count": int(getattr(nb, "sources_count", 0) or 0)} for nb in nbs]


async def create_notebook(profile: str, title: str) -> dict[str, Any]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        nb = await client.notebooks.create(title)
        return {"id": nb.id, "title": nb.title}


async def add_url(profile: str, notebook_id: str, url: str) -> dict[str, Any]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        src = await client.sources.add_url(notebook_id, url, wait=True)
        return {"id": getattr(src, "id", None), "title": getattr(src, "title", url)}


async def add_text(profile: str, notebook_id: str, title: str, content: str) -> dict[str, Any]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        src = await client.sources.add_text(notebook_id, title, content, wait=True)
        return {"id": getattr(src, "id", None), "title": getattr(src, "title", title)}


async def add_file(profile: str, notebook_id: str, file_path: str | Path) -> dict[str, Any]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        src = await client.sources.add_file(notebook_id, str(file_path), wait=True)
        return {"id": getattr(src, "id", None), "title": getattr(src, "title", Path(file_path).name)}


async def ask_question(
    profile: str,
    notebook_id: str,
    question: str,
    *,
    save_as_note: bool = False,
) -> dict[str, Any]:
    nlm = _require_ch2()
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        res = await client.chat.ask(notebook_id, question)
        answer = str(getattr(res, "answer", "") or res)
        if save_as_note and answer:
            await client.notes.create(notebook_id, title=question[:80], content=answer)
        return {"answer": answer}


async def generate_studio(
    profile: str,
    notebook_id: str,
    kind: str,
    output_dir: str | Path,
    *,
    language: str = "zh_Hans",
    instructions: str | None = None,
) -> dict[str, Any]:
    nlm = _require_ch2()
    resolved_lang, note = resolve_studio_language_for_kind(kind, language)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    async with nlm.NotebookLMClient.from_storage(profile=profile) as client:
        gen_fn = getattr(client.artifacts, f"generate_{kind}", None)
        if gen_fn is None:
            raise ValueError(f"Unsupported Studio artifact kind: {kind}")
        kwargs: dict[str, Any] = {"language": resolved_lang}
        if instructions:
            kwargs["instructions"] = instructions
        status_obj = await gen_fn(notebook_id, **kwargs)
        task_id = getattr(status_obj, "task_id", None)
        if task_id:
            await client.artifacts.wait_for_completion(notebook_id, task_id)
        return {"status": "done", "kind": kind, "task_id": task_id, "language": resolved_lang, "note": note}
