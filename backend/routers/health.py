"""
ヘルスチェックエンドポイント
ALB/ECSヘルスチェック用および詳細診断用
"""

import logging
from datetime import datetime, timezone

import boto3
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from config import settings
from db import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    """
    軽量ヘルスチェック（ALB/ECS用）
    DB接続なしで即座にレスポンスを返す
    """
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/health/detailed")
def health_check_detailed(db: Session = Depends(get_db)):
    """
    詳細ヘルスチェック（管理者向け）
    DB接続・S3接続・CloudFront設定を確認
    """
    checks = {}
    overall_status = "ok"

    # DB接続チェック
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = {"status": "ok", "message": "接続成功"}
    except Exception as e:
        checks["database"] = {"status": "error", "message": str(e)}
        overall_status = "degraded"
        logger.error(f"ヘルスチェック: DB接続エラー - {e}")

    # S3接続チェック
    try:
        s3_client = boto3.client(
            "s3",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        s3_client.head_bucket(Bucket=settings.aws_s3_bucket_name)
        checks["s3"] = {
            "status": "ok",
            "bucket": settings.aws_s3_bucket_name,
            "message": "接続成功",
        }
    except Exception as e:
        checks["s3"] = {"status": "error", "message": str(e)}
        overall_status = "degraded"
        logger.error(f"ヘルスチェック: S3接続エラー - {e}")

    # CloudFront設定チェック
    if settings.cloudfront_domain_name:
        checks["cloudfront"] = {
            "status": "ok",
            "domain": settings.cloudfront_domain_name,
            "key_pair_configured": settings.cloudfront_key_pair_id is not None,
        }
    else:
        checks["cloudfront"] = {
            "status": "not_configured",
            "message": "CloudFront未設定",
        }

    return {
        "status": overall_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
    }
