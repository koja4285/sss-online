from typing import List, Optional
import uuid

from auth.auth import require_admin
from crud import video_processing_crud
from crud.key_utils import resolve_key, resolve_keys_batch
from db import get_db
from services.mediaconvert_service import mediaconvert_service
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from models.course import Course
from models.lecture import (
    Lecture,
    LectureCreate,
    LectureResponse,
    LectureUpdate,
    StorageType,
)
from models.video_processing import ProcessingStatus
from sqlalchemy import func
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/admin/lectures",
    tags=["admin", "lectures"],
)


def _validate_storage_type(kind: Optional[int], storage_type: StorageType) -> None:
    """LOCAL 保存は動画(kind=1)のみ対応。"""
    if storage_type == StorageType.LOCAL and kind != 1:
        raise HTTPException(
            status_code=400,
            detail="ローカル保存は動画講義のみ対応しています",
        )


def _build_lecture_response(
    db: Session,
    lecture: Lecture,
    course_key_map: dict[int, str] | None = None,
    lecture_key_map: dict[int, str] | None = None,
    processing_status_map: dict[int, ProcessingStatus] | None = None,
) -> LectureResponse:
    """Build a LectureResponse from a Lecture model, resolving FK keys."""
    # Resolve course key
    if course_key_map and lecture.course_id in course_key_map:
        course_key = course_key_map[lecture.course_id]
    else:
        course = db.query(Course).filter(Course.id == lecture.course_id).first()
        course_key = course.course_key if course else ""

    # Resolve parent lecture key
    parent_lecture_key: Optional[str] = None
    if lecture.parent_lecture_id is not None:
        if lecture_key_map and lecture.parent_lecture_id in lecture_key_map:
            parent_lecture_key = lecture_key_map[lecture.parent_lecture_id]
        else:
            parent = (
                db.query(Lecture)
                .filter(Lecture.id == lecture.parent_lecture_id)
                .first()
            )
            parent_lecture_key = parent.lecture_key if parent else None

    return LectureResponse(
        lecture_key=lecture.lecture_key,
        title=lecture.title,
        kind=lecture.kind,
        course_key=course_key,
        parent_lecture_key=parent_lecture_key,
        url=lecture.url,
        storage_type=lecture.storage_type,
        file_name=lecture.file_name,
        left=lecture.left,
        right=lecture.right,
        sort_no=lecture.sort_no,
        created_date=lecture.created_date,
        updated_date=lecture.updated_date,
        video_processing_status=processing_status_map.get(lecture.id)
        if processing_status_map
        else None,
    )


@router.get("", response_model=List[LectureResponse])
def list_lectures(
    course_key: str = Query(..., alias="courseKey"),
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_course = resolve_key(db, Course, Course.course_key, course_key)
    lectures = (
        db.query(Lecture)
        .filter(Lecture.course_id == db_course.id)
        .order_by(Lecture.sort_no)
        .all()
    )

    # Batch resolve parent lecture keys
    parent_ids = [
        lecture.parent_lecture_id
        for lecture in lectures
        if lecture.parent_lecture_id is not None
    ]
    lecture_key_map = resolve_keys_batch(
        db, Lecture, Lecture.lecture_key, Lecture.id, parent_ids
    )
    course_key_map = {db_course.id: db_course.course_key}

    # Batch fetch latest video processing status for video lectures
    video_lecture_ids = [lecture.id for lecture in lectures if lecture.kind == 1]
    processing_status_map = (
        video_processing_crud.get_latest_processing_status_by_lecture_ids(
            db, video_lecture_ids
        )
    )

    # Sync status from MediaConvert for in-progress jobs (status update on read)
    active_statuses = {ProcessingStatus.PENDING, ProcessingStatus.PROCESSING}
    for lecture_id, proc_status in list(processing_status_map.items()):
        if proc_status in active_statuses:
            processing = video_processing_crud.get_video_processing_by_lecture(
                db, lecture_id
            )
            if processing:
                result = mediaconvert_service.sync_job_status(db, processing)
                if "status" in result:
                    processing_status_map[lecture_id] = result["status"]

    return [
        _build_lecture_response(
            db, lecture, course_key_map, lecture_key_map, processing_status_map
        )
        for lecture in lectures
    ]


@router.get("/{lecture_key}", response_model=LectureResponse)
def get_lecture(
    lecture_key: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    processing_status_map: dict[int, ProcessingStatus] = {}
    if lecture.kind == 1:
        processing = video_processing_crud.get_video_processing_by_lecture(
            db, lecture.id
        )
        if processing:
            processing_status_map[lecture.id] = processing.status
    return _build_lecture_response(
        db, lecture, processing_status_map=processing_status_map
    )


@router.post("", response_model=LectureResponse, status_code=status.HTTP_201_CREATED)
def create_lecture(
    lecture: LectureCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    # Resolve course key to internal ID
    db_course = resolve_key(db, Course, Course.course_key, lecture.course_key)
    _validate_storage_type(lecture.kind, lecture.storage_type)

    # Resolve parent lecture key if provided
    parent_id = None
    if lecture.parent_lecture_key and uuid.UUID(lecture.parent_lecture_key, version=4):
        parent = resolve_key(
            db, Lecture, Lecture.lecture_key, lecture.parent_lecture_key
        )
        parent_id = parent.id

    max_sort_no = (
        db.query(func.max(Lecture.sort_no))
        .filter(Lecture.course_id == db_course.id)
        .scalar()
        or 0
    )

    db_lecture = Lecture(
        title=lecture.title,
        course_id=db_course.id,
        kind=lecture.kind,
        url=lecture.url,
        storage_type=lecture.storage_type,
        file_name=lecture.file_name,
        sort_no=max_sort_no + 1,
        parent_lecture_id=parent_id,
    )
    db.add(db_lecture)
    db.commit()
    db.refresh(db_lecture)

    # 動画レクチャー (kind=1) でURLが設定されている場合、HLS変換を自動開始
    # (LOCAL 保存の動画はそのまま配信するため変換対象外)
    if (
        db_lecture.kind == 1
        and db_lecture.url
        and db_lecture.storage_type == StorageType.S3
    ):
        background_tasks.add_task(
            mediaconvert_service.start_processing_background,
            db_lecture.id,
            db_lecture.url,
        )

    return _build_lecture_response(db, db_lecture)


@router.put("/{lecture_key}", response_model=LectureResponse)
def update_lecture(
    lecture_key: str,
    lecture_update: LectureUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

    old_url = db_lecture.url
    old_storage_type = db_lecture.storage_type
    update_data = lecture_update.model_dump(exclude_unset=True)

    # storage_type は NOT NULL。null が送られた場合は変更しない
    if update_data.get("storage_type") is None:
        update_data.pop("storage_type", None)
    _validate_storage_type(
        update_data.get("kind", db_lecture.kind),
        update_data.get("storage_type", db_lecture.storage_type),
    )

    # Resolve course_key to internal course_id if provided
    if "course_key" in update_data:
        c_key = update_data.pop("course_key")
        db_course = resolve_key(db, Course, Course.course_key, c_key)
        update_data["course_id"] = db_course.id

    # Resolve parent_lecture_key to internal parent_lecture_id if provided
    if "parent_lecture_key" in update_data:
        p_key = update_data.pop("parent_lecture_key")
        if p_key is not None:
            parent = resolve_key(db, Lecture, Lecture.lecture_key, p_key)
            update_data["parent_lecture_id"] = parent.id
        else:
            update_data["parent_lecture_id"] = None

    for field, value in update_data.items():
        setattr(db_lecture, field, value)

    db.commit()
    db.refresh(db_lecture)

    # 動画ファイルまたは保存先が変更された場合、HLS変換を自動開始 (LOCAL 保存の動画は対象外)
    if (
        db_lecture.kind == 1
        and db_lecture.url
        and db_lecture.storage_type == StorageType.S3
        and (db_lecture.url != old_url or old_storage_type != StorageType.S3)
    ):
        background_tasks.add_task(
            mediaconvert_service.start_processing_background,
            db_lecture.id,
            db_lecture.url,
        )

    return _build_lecture_response(db, db_lecture)


@router.delete("/{lecture_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecture(
    lecture_key: str,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)

    db.delete(db_lecture)
    db.commit()
