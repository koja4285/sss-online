# ============================================
# FastAPI バックエンド Dockerfile
# マルチステージビルド (Python 3.13-slim)
# ============================================

# --- Stage 1: Base ---
FROM python:3.13-slim AS base

# セキュリティ: 非rootユーザー作成
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid 1000 --create-home appuser

# WORKDIR creates the directory if it doesn't exist
WORKDIR /app

# システム依存 (PyMySQLのみなのでビルドツール不要)
# curl is used for health check.
# var/lib/apt/lists/* is cache of apt-get update, which we remove to reduce image size.
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

# --- Stage 2: Dependencies ---
FROM base AS dependencies
# inherits from the "base" stage, so we still have the non-root user and basic setup
# Named as intermediate stage to be used by production stage

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# --- Stage 3: Production ---
FROM dependencies AS production

# アプリケーションコードをコピー
# Source: . - All files from your project directory
# Destination: . - Current WORKDIR (/app)
# --chown sets ownership in one step, avoiding an extra RUN layer
COPY --chown=appuser:appuser . .

# 非rootユーザーに切り替え
USER appuser

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

# Gunicorn + Uvicorn workers (本番用マルチワーカー)
# -w: number of worker processes (For web APIs with DB calls, use 2 * CPU_cores)
# -k: worker class (UvicornWorker adds async/ASGI support to Gunicorn)
# --bind: host:port to listen on
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000", "main:app"]
