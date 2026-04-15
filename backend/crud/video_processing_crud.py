"""
CRUD operations for VideoProcessing model.
"""

import json
import logging

from typing import List, Optional

from models.video_processing import (
    ProcessingStatus,
    VideoProcessing,
    VideoProcessingCreate,
    VideoProcessingUpdate,
)
from sqlalchemy import desc
from sqlalchemy.orm import Session
from services.mediaconvert_service import mediaconvert_service
from db import SessionLocal
from models.lecture import Lecture


def create_video_processing(
    db: Session, video_processing: VideoProcessingCreate
) -> VideoProcessing:
    """Create a new video processing record."""
    db_processing = VideoProcessing(
        lecture_id=video_processing.lecture_id,
        status=video_processing.status,
    )
    db.add(db_processing)
    db.commit()
    db.refresh(db_processing)
    return db_processing


def get_video_processing(db: Session, processing_id: int) -> Optional[VideoProcessing]:
    """Get a video processing record by ID."""
    return db.query(VideoProcessing).filter(VideoProcessing.id == processing_id).first()


def get_video_processing_by_lecture(
    db: Session, lecture_id: int
) -> Optional[VideoProcessing]:
    """Get the most recent video processing record for a lecture."""
    return (
        db.query(VideoProcessing)
        .filter(VideoProcessing.lecture_id == lecture_id)
        .order_by(desc(VideoProcessing.created_date))
        .first()
    )


def get_all_video_processing_by_lecture(
    db: Session, lecture_id: int
) -> List[VideoProcessing]:
    """Get all video processing records for a lecture."""
    return (
        db.query(VideoProcessing)
        .filter(VideoProcessing.lecture_id == lecture_id)
        .order_by(desc(VideoProcessing.created_date))
        .all()
    )


def get_video_processing_by_status(
    db: Session, status: ProcessingStatus, skip: int = 0, limit: int = 100
) -> List[VideoProcessing]:
    """Get video processing records by status."""
    return (
        db.query(VideoProcessing)
        .filter(VideoProcessing.status == status)
        .order_by(desc(VideoProcessing.created_date))
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_video_processing_list(
    db: Session, skip: int = 0, limit: int = 100
) -> List[VideoProcessing]:
    """Get all video processing records."""
    return (
        db.query(VideoProcessing)
        .order_by(desc(VideoProcessing.created_date))
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_video_processing(
    db: Session, processing_id: int, update_data: VideoProcessingUpdate
) -> Optional[VideoProcessing]:
    """Update a video processing record."""
    processing = (
        db.query(VideoProcessing).filter(VideoProcessing.id == processing_id).first()
    )
    if processing:
        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(processing, key, value)
        db.commit()
        db.refresh(processing)
    return processing


def update_video_processing_status(
    db: Session,
    processing_id: int,
    status: ProcessingStatus,
    job_id: Optional[str] = None,
    error_message: Optional[str] = None,
) -> Optional[VideoProcessing]:
    """Update video processing status."""
    processing = (
        db.query(VideoProcessing).filter(VideoProcessing.id == processing_id).first()
    )
    if processing:
        processing.status = status
        if job_id:
            processing.job_id = job_id
        if error_message:
            processing.error_message = error_message
        db.commit()
        db.refresh(processing)
    return processing


def update_video_processing_outputs(
    db: Session,
    processing_id: int,
    output_urls: dict,
    thumbnail_url: Optional[str] = None,
) -> Optional[VideoProcessing]:
    """Update video processing outputs after completion."""
    processing = (
        db.query(VideoProcessing).filter(VideoProcessing.id == processing_id).first()
    )
    if processing:
        processing.output_urls = json.dumps(output_urls)
        if thumbnail_url:
            processing.thumbnail_url = thumbnail_url

        # Extract master playlist name from HLS master URL
        hls_master_url = output_urls.get("hls_master_url", "")
        if hls_master_url:
            # e.g., s3://bucket/path/master.m3u8 → master.m3u8
            master_name = hls_master_url.split("/")[-1]
            if master_name.endswith(".m3u8"):
                processing.master_playlist_name = master_name

        processing.status = ProcessingStatus.COMPLETED
        db.commit()
        db.refresh(processing)
    return processing


def delete_video_processing(db: Session, processing_id: int) -> bool:
    """Delete a video processing record."""
    processing = (
        db.query(VideoProcessing).filter(VideoProcessing.id == processing_id).first()
    )
    if processing:
        db.delete(processing)
        db.commit()
        return True
    return False


def start_video_processing_for_lecture(lecture_id: int, s3_key: str):
    """
    レクチャー作成後にHLS変換を自動的に開始するバックグラウンドタスク

    Args:
        lecture_id: レクチャーID
        s3_key: S3のキー（動画ファイルパス）
    """
    logger = logging.getLogger(__name__)
    db = SessionLocal()
    try:
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            logger.error(f"Lecture {lecture_id} not found")
            return

        # 既存の処理中ジョブをチェック
        existing_processing = get_video_processing_by_lecture(db, lecture_id)
        if existing_processing and existing_processing.status in [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
        ]:
            logger.warning(
                f"Lecture {lecture_id} already has a processing job in progress. Skipping auto-start."
            )
            return

        # HLS変換済みファイルが既に存在する場合はスキップ
        if mediaconvert_service.check_hls_output_exists(lecture.course_id, lecture_id):
            logger.info(
                f"HLS output already exists for lecture {lecture_id}. Skipping conversion."
            )
            return

        # VideoProcessingレコードを作成
        processing_create = VideoProcessingCreate(
            lecture_id=lecture_id, status=ProcessingStatus.PENDING
        )
        db_processing = create_video_processing(db, processing_create)

        logger.info(
            f"Created video processing record {db_processing.id} for lecture {lecture_id}"
        )

        # MediaConvertジョブを開始
        mediaconvert_service._start_mediaconvert_job(
            db_processing.id, s3_key, lecture.id, lecture.course_id
        )

    except Exception as e:
        logger.error(
            f"Failed to auto-start video processing for lecture {lecture_id}: {e}"
        )
    finally:
        db.close()


def get_pending_processing_count(db: Session) -> int:
    """Get count of pending processing jobs."""
    return (
        db.query(VideoProcessing)
        .filter(VideoProcessing.status == ProcessingStatus.PENDING)
        .count()
    )


def get_processing_stats(db: Session) -> dict:
    """Get statistics about video processing."""
    return {
        "pending": db.query(VideoProcessing)
        .filter(VideoProcessing.status == ProcessingStatus.PENDING)
        .count(),
        "processing": db.query(VideoProcessing)
        .filter(VideoProcessing.status == ProcessingStatus.PROCESSING)
        .count(),
        "completed": db.query(VideoProcessing)
        .filter(VideoProcessing.status == ProcessingStatus.COMPLETED)
        .count(),
        "failed": db.query(VideoProcessing)
        .filter(VideoProcessing.status == ProcessingStatus.FAILED)
        .count(),
    }


def get_latest_by_lecture_id(db: Session, lecture_id: int) -> Optional[VideoProcessing]:
    """Get the latest completed video processing record for a lecture."""
    return (
        db.query(VideoProcessing)
        .filter(
            VideoProcessing.lecture_id == lecture_id,
            VideoProcessing.status == ProcessingStatus.COMPLETED,
        )
        .order_by(desc(VideoProcessing.updated_date))
        .first()
    )
