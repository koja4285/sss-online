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
from db import get_db
from services.cloudfront_service import cloudfront_service
from crud.video_processing_crud import get_latest_by_lecture_id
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
    "/{course_id}/lectures/{lecture_id}/stream", response_model=SignedUrlResponse
)
def get_hls_stream_url(
    course_id: int,
    lecture_id: int,
    expires_in_minutes: int = 60,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    HLSストリーミングの署名付きURLを取得

    レクチャーへのアクセス権を確認した上で、署名付きURLを発行します。

    Path Parameters:
        course_id: コースID
        lecture_id: レクチャーID

    Query Parameters:
        expires_in_minutes: URL有効期限（分単位、デフォルト60分）

    Returns:
        SignedUrlResponse: CloudFrontの署名付きURL

    Raises:
        404: 講義または処理済み動画が見つかりません
        400: 動画処理がまだ完了していません
        500: 署名付きURLの生成に失敗しました
    """
    try:
        # レクチャーの存在確認
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            raise HTTPException(status_code=404, detail="講義が見つかりません")

        # 処理済み動画の確認
        video_processing = get_latest_by_lecture_id(db, lecture_id)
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
            course_id=course_id,
            lecture_id=lecture_id,
            master_playlist_filename=video_processing.master_playlist_name,
            expires_in_minutes=expires_in_minutes,
        )

        if not signed_url:
            raise HTTPException(
                status_code=500, detail="署名付きURLの生成に失敗しました"
            )

        logger.info(
            f"Signed streaming URL generated for course {course_id} lecture {lecture_id} "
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
    "/{course_id}/lectures/{lecture_id}/thumbnail", response_model=SignedUrlResponse
)
def get_thumbnail_url(
    course_id: int,
    lecture_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    サムネイルの署名付きURLを取得

    Path Parameters:
        course_id: コースID
        lecture_id: レクチャーID

    Returns:
        SignedUrlResponse: CloudFrontの署名付きサムネイルURL（24時間有効）

    Raises:
        404: 講義が見つかりません
        500: サムネイルURLの生成に失敗しました
    """
    try:
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            raise HTTPException(status_code=404, detail="講義が見つかりません")

        # 24時間有効のサムネイルURL
        signed_url = cloudfront_service.generate_thumbnail_url(
            course_id=course_id,
            lecture_id=lecture_id,
            thumbnail_filename="thumbnail.jpg",
            expires_in_minutes=1440,  # 24時間
        )

        if not signed_url:
            raise HTTPException(
                status_code=500, detail="サムネイルURLの生成に失敗しました"
            )

        logger.info(
            f"Signed thumbnail URL generated for course {course_id} lecture {lecture_id} "
            f"by user {current_user.get('id')}"
        )

        return SignedUrlResponse(url=signed_url, expires_in_minutes=1440)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating thumbnail URL: {e}")
        raise HTTPException(status_code=500, detail="内部サーバーエラー")
