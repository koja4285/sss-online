"""
Admin API endpoints for video processing management.
Handles starting transcoding jobs, checking status, and managing processing workflows.
"""

import json
import logging
from typing import List, Optional

from auth.auth import require_admin
from crud import video_processing_crud
from crud.key_utils import resolve_key
from db import get_db
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from models.lecture import Lecture
from models.video_processing import (
    ProcessingStatus,
    VideoProcessing,
    VideoProcessingDetailResponse,
    VideoProcessingResponse,
)
from services.mediaconvert_service import mediaconvert_service
from services.s3_service import s3_service
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin/video-processing",
    tags=["admin", "video-processing"],
)


def _build_processing_response(
    db: Session, processing: VideoProcessing
) -> VideoProcessingResponse:
    """Build a VideoProcessingResponse, resolving lecture_id → lecture_key."""
    lecture = db.query(Lecture).filter(Lecture.id == processing.lecture_id).first()
    return VideoProcessingResponse(
        video_processing_key=processing.video_processing_key,
        lecture_key=lecture.lecture_key if lecture else "",
        status=processing.status,
        job_id=processing.job_id,
        output_urls=processing.output_urls,
        thumbnail_name=processing.thumbnail_name,
        error_message=processing.error_message,
        created_date=processing.created_date,
        updated_date=processing.updated_date,
    )


@router.post(
    "/start/{lecture_key}",
    response_model=VideoProcessingResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_video_processing(
    lecture_key: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """
    Start video processing for a lecture.
    Creates a MediaConvert job to transcode video to HLS format with multiple qualities.
    """
    # Resolve lecture key to internal entity
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

    # Check if lecture has a video file
    if not lecture.url:
        raise HTTPException(
            status_code=400, detail="講義に動画ファイルが設定されていません"
        )

    db_processing = mediaconvert_service.start_processing(db, lecture, background_tasks)
    return _build_processing_response(db, db_processing)


@router.get("/{video_processing_key}", response_model=VideoProcessingDetailResponse)
def get_video_processing_status(
    video_processing_key: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """
    Get detailed status of a video processing job.
    Queries MediaConvert for real-time status if job is in progress.
    """
    processing = resolve_key(
        db, VideoProcessing, VideoProcessing.video_processing_key, video_processing_key
    )

    # Resolve lecture_id → lecture_key
    lecture = db.query(Lecture).filter(Lecture.id == processing.lecture_id).first()
    lecture_key_val = lecture.lecture_key if lecture else ""

    # Build response
    # Sanitize error message to avoid exposing internal details
    sanitized_error = None
    if processing.error_message:
        # Hide SQLAlchemy and other internal error details
        if (
            "sqlalchemy" in processing.error_message.lower()
            or "instance" in processing.error_message.lower()
        ):
            sanitized_error = "動画処理でエラーが発生しました"
        else:
            sanitized_error = processing.error_message

    response_data = {
        "video_processing_key": processing.video_processing_key,
        "lecture_key": lecture_key_val,
        "status": processing.status,
        "job_id": processing.job_id,
        "hls_url": None,
        "thumbnail_url": None,
        "error_message": sanitized_error,
        "created_date": processing.created_date,
        "updated_date": processing.updated_date,
        "progress": 100 if processing.status == ProcessingStatus.COMPLETED else 0,
    }

    # Parse output URLs if available and generate presigned URLs
    if processing.output_urls is not None:
        try:
            parsed_outputs = json.loads(processing.output_urls)

            # Generate presigned URLs from S3 URIs
            hls_s3_uri = parsed_outputs.get("hls_master_url")
            thumb_s3_uri = parsed_outputs.get("thumbnail_url")

            if hls_s3_uri and hls_s3_uri.startswith("s3://"):
                # Extract S3 key from s3://bucket/key format
                s3_key = "/".join(hls_s3_uri.replace("s3://", "").split("/")[1:])
                response_data["hls_url"] = s3_service.generate_presigned_url(
                    s3_key, expiration=3600
                )

            if thumb_s3_uri and thumb_s3_uri.startswith("s3://"):
                s3_key = "/".join(thumb_s3_uri.replace("s3://", "").split("/")[1:])
                response_data["thumbnail_url"] = s3_service.generate_presigned_url(
                    s3_key, expiration=3600
                )

        except json.JSONDecodeError:
            pass

    # Query MediaConvert for current status if processing
    job_update = mediaconvert_service.sync_job_status(db, processing)
    if job_update:
        response_data["progress"] = job_update.get(
            "progress", response_data["progress"]
        )
        if "status" in job_update:
            response_data["status"] = job_update["status"]
        if "error_message" in job_update:
            response_data["error_message"] = job_update["error_message"]
        if "outputs" in job_update:
            outputs = job_update["outputs"]
            hls_s3_uri = outputs.get("hls_master_url")
            thumb_s3_uri = outputs.get("thumbnail_url")

            if hls_s3_uri and hls_s3_uri.startswith("s3://"):
                s3_key = "/".join(hls_s3_uri.replace("s3://", "").split("/")[1:])
                response_data["hls_url"] = s3_service.generate_presigned_url(
                    s3_key, expiration=3600
                )

            if thumb_s3_uri and thumb_s3_uri.startswith("s3://"):
                s3_key = "/".join(thumb_s3_uri.replace("s3://", "").split("/")[1:])
                response_data["thumbnail_url"] = s3_service.generate_presigned_url(
                    s3_key, expiration=3600
                )

    return response_data


@router.get("/lecture/{lecture_key}", response_model=VideoProcessingDetailResponse)
def get_lecture_processing_status(
    lecture_key: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Get the most recent processing status for a lecture."""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    processing = video_processing_crud.get_video_processing_by_lecture(db, lecture.id)
    if not processing:
        raise HTTPException(
            status_code=404, detail="この講義の処理記録が見つかりません"
        )

    # Reuse the get status logic
    return get_video_processing_status(processing.video_processing_key, db, admin)


@router.get("", response_model=List[VideoProcessingResponse])
def list_video_processing(
    filter_status: Optional[ProcessingStatus] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """List video processing jobs with optional status filter."""
    if filter_status:
        processing_list = video_processing_crud.get_video_processing_by_status(
            db, filter_status, skip, limit
        )
    else:
        processing_list = video_processing_crud.get_video_processing_list(
            db, skip, limit
        )

    return [_build_processing_response(db, p) for p in processing_list]


@router.post("/lecture/{lecture_key}/retry", response_model=VideoProcessingResponse)
def retry_processing_by_lecture(
    lecture_key: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Retry the latest failed video processing job for a lecture by lecture key."""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    processing = video_processing_crud.get_video_processing_by_lecture(db, lecture.id)

    if not processing:
        raise HTTPException(
            status_code=404, detail="この講義の処理記録が見つかりません"
        )
    if processing.status in [ProcessingStatus.PENDING, ProcessingStatus.PROCESSING]:
        raise HTTPException(status_code=400, detail="処理は既に進行中です")
    if processing.status == ProcessingStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="動画は既に処理済みです")

    if not lecture.url:
        raise HTTPException(
            status_code=400, detail="講義または動画ファイルが見つかりません"
        )

    processing = mediaconvert_service.retry_processing(
        db, processing, lecture, background_tasks
    )
    return _build_processing_response(db, processing)


@router.post("/{video_processing_key}/retry", response_model=VideoProcessingResponse)
def retry_failed_processing(
    video_processing_key: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Retry a failed video processing job."""
    processing = resolve_key(
        db, VideoProcessing, VideoProcessing.video_processing_key, video_processing_key
    )

    # Get lecture
    lecture = db.query(Lecture).filter(Lecture.id == processing.lecture_id).first()
    if not lecture or not lecture.url:
        raise HTTPException(
            status_code=400, detail="講義または動画ファイルが見つかりません"
        )

    processing = mediaconvert_service.retry_processing(
        db, processing, lecture, background_tasks
    )
    return _build_processing_response(db, processing)


@router.get("/stats/overview")
def get_processing_stats(
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Get statistics about video processing."""
    stats = video_processing_crud.get_processing_stats(db)
    return stats


@router.delete("/{video_processing_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_processing_record(
    video_processing_key: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    """Delete a video processing record."""
    processing = resolve_key(
        db, VideoProcessing, VideoProcessing.video_processing_key, video_processing_key
    )

    # Don't allow deletion of active jobs
    if processing.status in [ProcessingStatus.PENDING, ProcessingStatus.PROCESSING]:
        raise HTTPException(status_code=400, detail="処理中のジョブは削除できません")

    video_processing_crud.delete_video_processing(db, processing.id)
    return None
