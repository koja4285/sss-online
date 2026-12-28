"""
動画ストリーミングエンドポイント

HLS動画配信用の署名付きURL生成と、アクセス制御を提供。
"""

import logging
import mimetypes
import os

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from auth.auth import get_current_user
from config import settings
from models.video_processing import ProcessingStatus
from crud.key_utils import resolve_key
from db import get_db
from services.cloudfront_service import cloudfront_service
from services.local_stream_service import local_stream_service
from crud.video_processing_crud import get_latest_by_lecture_id
from models.course import Course
from models.lecture import Lecture, StorageType
from models.user import User
from models.video_streaming import (
    HlsStreamResponse,
    LocalStreamSessionResponse,
    SignedUrlResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/courses", tags=["Video Streaming"])

# セッショントークンで配信するローカル動画用ルーター
local_stream_router = APIRouter(prefix="/local-stream", tags=["Local Video Streaming"])


@router.get(
    "/{course_key}/lectures/{lecture_key}/stream", response_model=HlsStreamResponse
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

        if video_processing.status != ProcessingStatus.COMPLETED:
            raise HTTPException(
                status_code=400, detail="動画処理がまだ完了していません"
            )

        # マスタープレイリスト名を取得
        if not video_processing.master_playlist_name:
            raise HTTPException(
                status_code=400, detail="マスタープレイリスト情報が利用できません"
            )

        # ワイルドカードカスタムポリシーで署名パラメータを生成
        result = cloudfront_service.generate_hls_signing_params(
            course_id=db_course.id,
            lecture_id=lecture.id,
            master_playlist_filename=video_processing.master_playlist_name,
            expires_in_minutes=expires_in_minutes,
        )

        if not result:
            raise HTTPException(
                status_code=500, detail="署名付きURLの生成に失敗しました"
            )

        logger.info(
            f"HLS signing params generated for course {db_course.id} lecture {lecture.id} "
            f"by user {current_user.user_key}"
        )

        return HlsStreamResponse(
            url=result["url"],
            expires_in_minutes=expires_in_minutes,
            signing_query_string=result["signing_query_string"],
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

        # 処理済み動画の確認
        video_processing = get_latest_by_lecture_id(db, lecture.id)
        if not video_processing:
            raise HTTPException(status_code=404, detail="処理済み動画が見つかりません")

        if not video_processing.thumbnail_name:
            raise HTTPException(
                status_code=400, detail="サムネイル情報が利用できません"
            )

        # 24時間有効のサムネイルURL
        signed_url = cloudfront_service.generate_thumbnail_url(
            course_id=db_course.id,
            lecture_id=lecture.id,
            thumbnail_filename=video_processing.thumbnail_name,
            expires_in_minutes=1440,  # 24時間
        )

        if not signed_url:
            raise HTTPException(
                status_code=500, detail="サムネイルURLの生成に失敗しました"
            )

        logger.info(
            f"Signed thumbnail URL generated for course {db_course.id} lecture {lecture.id} "
            f"by user {current_user.user_key}"
        )

        return SignedUrlResponse(url=signed_url, expires_in_minutes=1440)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating thumbnail URL: {e}")
        raise HTTPException(status_code=500, detail="内部サーバーエラー")


@router.get(
    "/{course_key}/lectures/{lecture_key}/document", response_model=SignedUrlResponse
)
def get_document_url(
    course_key: str,
    lecture_key: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    ドキュメント（PDF等）の署名付きURLを取得
    """
    try:
        resolve_key(db, Course, Course.course_key, course_key)
        lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

        if lecture.kind != 2:
            raise HTTPException(
                status_code=400, detail="この講義はドキュメントタイプではありません"
            )

        if not lecture.url:
            raise HTTPException(
                status_code=404, detail="ドキュメントURLが設定されていません"
            )

        # lecture.url stores the S3 key directly
        signed_url = cloudfront_service.generate_signed_url(
            s3_key=lecture.url,
            expires_in_minutes=60,
        )

        if not signed_url:
            raise HTTPException(
                status_code=500, detail="署名付きURLの生成に失敗しました"
            )

        logger.info(
            f"Signed document URL generated for lecture {lecture.id} "
            f"by user {current_user.user_key}"
        )

        return SignedUrlResponse(url=signed_url, expires_in_minutes=60)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating document URL: {e}")
        raise HTTPException(status_code=500, detail="内部サーバーエラー")


# ============================================================
# ローカル（uploadsディレクトリ）動画ストリーミング
# ============================================================


@router.post(
    "/{course_key}/lectures/{lecture_key}/local-stream-session",
    response_model=LocalStreamSessionResponse,
)
def create_local_stream_session(
    course_key: str,
    lecture_key: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    ローカル動画のストリーミングセッションを発行

    認証済みユーザーに対し、期限付きトークンを含むストリーミングURLを返します。
    トークンは特定のレクチャー・ユーザーに紐づき、期限切れ後は再生できません。
    """
    db_course = resolve_key(db, Course, Course.course_key, course_key)
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

    if lecture.course_id != db_course.id:
        raise HTTPException(status_code=404, detail="レクチャーが見つかりません")

    if lecture.kind != 1:
        raise HTTPException(
            status_code=400, detail="この講義は動画タイプではありません"
        )

    if lecture.storage_type != StorageType.LOCAL:
        raise HTTPException(
            status_code=400, detail="この講義はローカル保存ではありません"
        )

    # ファイルの存在を事前確認（無効なセッションを発行しない）
    local_stream_service.resolve_path(lecture.url)

    token = local_stream_service.create_token(current_user.user_key, lecture_key)

    logger.info(
        f"Local stream session created for lecture {lecture.id} "
        f"by user {current_user.user_key}"
    )

    return LocalStreamSessionResponse(
        url=f"/local-stream/{lecture_key}?token={token}",
        expires_in_minutes=settings.local_stream_token_expire_minutes,
    )


@local_stream_router.get("/{lecture_key}")
def stream_local_video(
    lecture_key: str,
    request: Request,
    token: str,
    db: Session = Depends(get_db),
):
    """
    ローカル動画をストリーミング（Rangeリクエスト対応）

    <video> タグは Authorization ヘッダーを送れないため、
    クエリのセッショントークンで認証します。
    """
    current_user = local_stream_service.authenticate(db, token, lecture_key)
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    if lecture.storage_type != StorageType.LOCAL:
        raise HTTPException(
            status_code=400, detail="この講義はローカル保存ではありません"
        )
    path = local_stream_service.resolve_path(lecture.url)

    file_size = os.path.getsize(path)
    content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "private, no-store"}

    range_header = request.headers.get("range")
    if range_header:
        start, end = local_stream_service.parse_range(range_header, file_size)
        status_code = 206
        headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
    else:
        start, end = 0, file_size - 1
        status_code = 200

    headers["Content-Length"] = str(end - start + 1)

    logger.info(
        f"Local video streamed for lecture {lecture.id} by user {current_user.user_key}"
    )

    return StreamingResponse(
        local_stream_service.iter_file(path, start, end),
        status_code=status_code,
        media_type=content_type,
        headers=headers,
    )
