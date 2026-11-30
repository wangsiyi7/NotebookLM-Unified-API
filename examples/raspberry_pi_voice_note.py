"""Raspberry Pi example: stream raw WAV/PDF sensor bytes straight to NotebookLM."""

from __future__ import annotations

import pathlib
import sys

import httpx

API_BASE = "http://127.0.0.1:8788/v1"
API_KEY = "YOUR_NLM_API_KEY"
NOTEBOOK_ID = "YOUR_NOTEBOOK_ID"


def push_raw_file(path_str: str) -> None:
    src = pathlib.Path(path_str)
    data = src.read_bytes()
    resp = httpx.post(
        f"{API_BASE}/device/upload-raw",
        params={"nb": NOTEBOOK_ID, "name": src.name},
        headers={"X-API-Key": API_KEY, "Content-Type": "application/octet-stream"},
        content=data,
        timeout=60.0,
    )
    resp.raise_for_status()
    print("Uploaded:", resp.json())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python raspberry_pi_voice_note.py <path-to-file>")
        raise SystemExit(2)
    push_raw_file(sys.argv[1])
