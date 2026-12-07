FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLM_API_HOME=/data \
    PORT=8788

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY notebooklm_unified_api ./notebooklm_unified_api
COPY protocol_snapshots ./protocol_snapshots

RUN pip install --no-cache-dir ".[mcp]" \
    && useradd -m -u 10001 nlm \
    && mkdir -p /data \
    && chown -R nlm:nlm /data /app

USER nlm

EXPOSE 8788

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8788\")}/v1/health', timeout=4)"

CMD ["sh", "-c", "nlm-api serve --host 0.0.0.0 --port ${PORT:-8788}"]
