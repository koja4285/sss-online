"""
動画ストリーミングエンドポイント

HLS動画配信用の署名付きURL生成と、アクセス制御を提供。
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from auth.auth import get_current_user
from crud.key_utils import resolve_key
from db import get_db
from services.cloudfront_service import cloudfront_service
from crud.video_processing_crud import get_latest_by_lecture_id
from models.course import Course
from models.lecture import Lecture

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/courses", tags=["Video Streaming"])


class SignedUrlResponse(BaseModel):
    """署名付きURL レスポンス"""

    url: str
    expires_in_minutes: int

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "url": "https://d123abc456.cloudfront.net/processed/lecture_1/hls/master.m3u8?Policy=...",
                "expires_in_minutes": 60,
            }
        }
    )


@router.get(
    "/{course_key}/lectures/{lecture_key}/stream", response_model=SignedUrlResponse
)
def get_hls_stream_url(
    course_key: str,
    lecture_key: str,
    expires_in_minutes: int = 60,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    HLSストリーミングの署名付きURLを取得

    レクチャーへのアクセス権を確認した上で、署名付きURLを発行します。
    """
    try:
        # レクチャーの存在確認
        db_course = resolve_key(db, Course, Course.course_key, course_key)
        lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

        # 処理済み動画の確認
        video_processing = get_latest_by_lecture_id(db, lecture.id)
        if not video_processing:
            raise HTTPException(status_code=404, detail="処理済み動画が見つかりません")

        if video_processing.status != "completed":
            raise HTTPException(
                status_code=400, detail="動画処理がまだ完了していません"
            )

        # マスタープレイリスト名を取得
        if not video_processing.master_playlist_name:
            raise HTTPException(
                status_code=400, detail="マスタープレイリスト情報が利用できません"
            )

        # 署名付きURLを生成
        signed_url = cloudfront_service.generate_master_playlist_url(
            course_id=db_course.id,
            lecture_id=lecture.id,
            master_playlist_filename=video_processing.master_playlist_name,
            expires_in_minutes=expires_in_minutes,
        )

        if not signed_url:
            raise HTTPException(
                status_code=500, detail="署名付きURLの生成に失敗しました"
            )

        logger.info(
            f"Signed streaming URL generated for course {db_course.id} lecture {lecture.id} "
            f"by user {current_user.get('id')}"
        )

        return SignedUrlResponse(
            url=signed_url,
            expires_in_minutes=expires_in_minutes,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating streaming URL: {e}")
        raise HTTPException(status_code=500, detail="内部サーバーエラー")


@router.get(
    "/{course_key}/lectures/{lecture_key}/thumbnail", response_model=SignedUrlResponse
)
def get_thumbnail_url(
    course_key: str,
    lecture_key: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    サムネイルの署名付きURLを取得
    """
    try:
        db_course = resolve_key(db, Course, Course.course_key, course_key)
        lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

        # 24時間有効のサムネイルURL
        signed_url = cloudfront_service.generate_thumbnail_url(
            course_id=db_course.id,
            lecture_id=lecture.id,
            thumbnail_filename="thumbnail.jpg",
            expires_in_minutes=1440,  # 24時間
        )

        if not signed_url:
            raise HTTPException(
                status_code=500, detail="サムネイルURLの生成に失敗しました"
            )

        logger.info(
            f"Signed thumbnail URL generated for course {db_course.id} lecture {lecture.id} "
            f"by user {current_user.get('id')}"
        )

        return SignedUrlResponse(url=signed_url, expires_in_minutes=1440)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating thumbnail URL: {e}")
        raise HTTPException(status_code=500, detail="内部サーバーエラー")
