"""
Admin API endpoints for video processing management.
Handles starting transcoding jobs, checking status, and managing processing workflows.
"""

import json
import logging
from typing import List, Optional

from auth.auth import require_admin
from config import settings
from crud import video_processing_crud
from crud.key_utils import resolve_key
from db import get_db
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from models.lecture import Lecture
from models.video_processing import (
    ProcessingStatus,
    VideoProcessing,
    VideoProcessingCreate,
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
        thumbnail_url=processing.thumbnail_url,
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
    url_value = lecture.url
    if url_value is None or url_value == "":
        raise HTTPException(
            status_code=400, detail="講義に動画ファイルが設定されていません"
        )

    # Check if there's already a processing job
    existing_processing = video_processing_crud.get_video_processing_by_lecture(
        db, lecture.id
    )
    if existing_processing and existing_processing.status in [
        ProcessingStatus.PENDING,
        ProcessingStatus.PROCESSING,
    ]:
        raise HTTPException(
            status_code=400,
            detail=f"この講義は既に処理中です（ステータス: {existing_processing.status}）",
        )

    # Create video processing record
    processing_create = VideoProcessingCreate(
        lecture_id=lecture.id, status=ProcessingStatus.PENDING
    )
    db_processing = video_processing_crud.create_video_processing(db, processing_create)

    # Start MediaConvert job in background
    background_tasks.add_task(
        _start_mediaconvert_job,
        db_processing.id,
        url_value,
        lecture.id,
        lecture.course_id,
    )

    return _build_processing_response(db, db_processing)


def _start_mediaconvert_job(
    processing_id: int, video_url: str, lecture_id: int, course_id: int
):
    """Background task to start MediaConvert job."""
    from db import SessionLocal

    db = SessionLocal()
    try:
        # Construct S3 URIs
        input_s3_uri = f"s3://{settings.aws_s3_bucket_name}/{video_url}"
        output_s3_path = f"s3://{settings.s3_output_bucket or settings.aws_s3_bucket_name}/{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}"

        # Update status to processing
        video_processing_crud.update_video_processing_status(
            db, processing_id, ProcessingStatus.PROCESSING
        )

        # Create MediaConvert job
        job_info = mediaconvert_service.create_hls_job(
            input_s3_uri=input_s3_uri,
            output_s3_path=output_s3_path,
            lecture_id=lecture_id,
        )

        # Update with job ID
        video_processing_crud.update_video_processing_status(
            db, processing_id, ProcessingStatus.PROCESSING, job_id=job_info["job_id"]
        )

        logger.info(
            f"MediaConvert job started for lecture {lecture_id}: {job_info['job_id']}"
        )

    except Exception as e:
        logger.error(f"Failed to start MediaConvert job: {e}")
        # Sanitize error message
        error_msg = "動画処理の開始に失敗しました"
        if "MediaConvert" in str(e) or "S3" in str(e):
            error_msg = "動画ファイルの処理中にエラーが発生しました"
        video_processing_crud.update_video_processing_status(
            db,
            processing_id,
            ProcessingStatus.FAILED,
            error_message=error_msg,
        )
    finally:
        db.close()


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
    if processing.job_id is not None and processing.status in [
        ProcessingStatus.PROCESSING,
        ProcessingStatus.PENDING,
        ProcessingStatus.COMPLETED,
    ]:
        try:
            job_status = mediaconvert_service.get_job_status(processing.job_id)
            response_data["progress"] = job_status.get("progress", 0)

            # Update database if status changed
            if job_status["status"] == "COMPLETE":
                outputs = job_status.get("outputs", {})
                video_processing_crud.update_video_processing_outputs(
                    db,
                    processing.id,
                    outputs,
                    outputs.get("thumbnail_url"),
                )
                response_data["status"] = ProcessingStatus.COMPLETED
                response_data["progress"] = 100

                # Generate presigned URLs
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

            elif job_status["status"] == "ERROR":
                video_processing_crud.update_video_processing_status(
                    db,
                    processing.id,
                    ProcessingStatus.FAILED,
                    error_message=job_status.get("error_message"),
                )
                response_data["status"] = ProcessingStatus.FAILED
                response_data["error_message"] = job_status.get("error_message")

        except Exception as e:
            logger.error(f"Failed to get MediaConvert job status: {e}")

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

    if str(processing.status.value) != ProcessingStatus.FAILED.value:
        raise HTTPException(status_code=400, detail="失敗した処理のみリトライできます")

    # Get lecture
    lecture = db.query(Lecture).filter(Lecture.id == processing.lecture_id).first()
    url_value = lecture.url if lecture else None
    if not lecture or url_value is None or url_value == "":
        raise HTTPException(
            status_code=400, detail="講義または動画ファイルが見つかりません"
        )

    # Reset status to pending
    video_processing_crud.update_video_processing_status(
        db, processing.id, ProcessingStatus.PENDING, error_message=None
    )

    # Start job in background
    background_tasks.add_task(
        _start_mediaconvert_job, processing.id, url_value, lecture.id, lecture.course_id
    )

    db.refresh(processing)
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
