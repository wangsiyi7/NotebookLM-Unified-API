"""Embed NotebookLM Unified API inside any existing FastAPI project in 3 lines."""

from fastapi import FastAPI
from notebooklm_unified_api import GatewayConfig, create_notebooklm_router

app = FastAPI(title="Host Application")
cfg = GatewayConfig(project_id="your-gcp-project-id", api_key="shared-secret")
app.include_router(create_notebooklm_router(prefix="/api/nlm", config=cfg))
