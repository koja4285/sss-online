# ============================================
# FastAPI バックエンド Dockerfile
# マルチステージビルド (Python 3.13-slim)
# ============================================

# --- Stage 1: Base ---
FROM python:3.13-slim AS base

# セキュリティ: 非rootユーザー作成
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid 1000 --create-home appuser

WORKDIR /app

# システム依存 (PyMySQLのみなのでビルドツール不要)
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

# --- Stage 2: Dependencies ---
FROM base AS dependencies

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# --- Stage 3: Production ---
FROM dependencies AS production

# アプリケーションコードをコピー
COPY . .

# アップロードディレクトリ作成
RUN mkdir -p /app/uploads && chown -R appuser:appuser /app

# 非rootユーザーに切り替え
USER appuser

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

# Gunicorn + Uvicorn worker (本番用マルチワーカー)
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
