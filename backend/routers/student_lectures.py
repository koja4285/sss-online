from typing import List, Optional

from auth.auth import get_current_user
from crud import user_lecture_crud, video_processing_crud
from crud.key_utils import resolve_key, resolve_keys_batch
from db import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from models.course import Course
from models.lecture import Lecture
from models.user_lecture import (
    DocumentProgressUpdate,
    LectureProgressResponse,
    LectureProgressUpdate,
    LectureProgressUpdateResponse,
    LectureWatchProgress,
    StudentLectureListWithProgressResponse,
    StudentLectureResponse,
    UserLecture,
    UserLectureStatus,
    UserLectureStatusUpdate,
)
from models.user import User
from models.video_processing import ProcessingStatus
from sqlalchemy import desc
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/student/lectures",
    tags=["student", "lectures"],
)


def _build_lecture_response(
    db: Session,
    lecture: Lecture,
    course_key_map: dict[int, str] | None = None,
    lecture_key_map: dict[int, str] | None = None,
    lecture_status_map: dict[int, UserLectureStatus] | None = None,
    processing_status_map: dict[int, ProcessingStatus] | None = None,
    lecture_progress_map: dict[int, LectureWatchProgress] | None = None,
) -> StudentLectureResponse:
    if course_key_map and lecture.course_id in course_key_map:
        course_key = course_key_map[lecture.course_id]
    else:
        course = db.query(Course).filter(Course.id == lecture.course_id).first()
        course_key = course.course_key if course else ""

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

    last_watched_position: Optional[int] = None
    last_watched_progress_percentage: Optional[float] = None
    if lecture_progress_map and lecture.id in lecture_progress_map:
        progress = lecture_progress_map[lecture.id]
        last_watched_position = progress.watch_time_seconds
        last_watched_progress_percentage = progress.progress_percentage

    return StudentLectureResponse(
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
        status=lecture_status_map.get(lecture.id) if lecture_status_map else None,
        video_processing_status=processing_status_map.get(lecture.id)
        if processing_status_map
        else None,
        last_watched_position=last_watched_position,
        last_watched_progress_percentage=last_watched_progress_percentage,
    )


@router.get("", response_model=StudentLectureListWithProgressResponse)
def list_student_lectures(
    course_key: str = Query(..., alias="courseKey"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """コースに属する講義一覧と進捗率を取得（学生用）"""
    db_course = resolve_key(db, Course, Course.course_key, course_key)
    lectures = (
        db.query(Lecture)
        .filter(Lecture.course_id == db_course.id)
        .order_by(Lecture.sort_no)
        .all()
    )

    parent_ids = [
        lecture.parent_lecture_id
        for lecture in lectures
        if lecture.parent_lecture_id is not None
    ]
    lecture_key_map = resolve_keys_batch(
        db, Lecture, Lecture.lecture_key, Lecture.id, parent_ids
    )
    course_key_map = {db_course.id: db_course.course_key}
    lecture_ids = [lecture.id for lecture in lectures]

    lecture_status_map: dict[int, UserLectureStatus] = {}
    lecture_progress_map: dict[int, LectureWatchProgress] = {}
    if lecture_ids:
        user_lecture_rows = (
            db.query(UserLecture)
            .filter(
                UserLecture.user_id == current_user.id,
                UserLecture.lecture_id.in_(lecture_ids),
            )
            .all()
        )
        lecture_status_map = {
            row.lecture_id: row.status
            for row in user_lecture_rows
            if row.lecture_id is not None
        }
        lecture_progress_map = {
            row.lecture_id: LectureWatchProgress(
                watch_time_seconds=row.watch_time_seconds or 0,
                progress_percentage=float(row.progress_percentage or 0),
            )
            for row in user_lecture_rows
            if row.lecture_id is not None
        }

    # Batch fetch latest video processing status for video lectures
    video_lecture_ids = [lecture.id for lecture in lectures if lecture.kind == 1]
    processing_status_map = (
        video_processing_crud.get_latest_processing_status_by_lecture_ids(
            db, video_lecture_ids
        )
    )

    completed_count = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == current_user.id,
            UserLecture.course_id == db_course.id,
            UserLecture.status == UserLectureStatus.COMPLETED,
        )
        .count()
    )
    total_count = len(lectures)
    progress_percentage = (
        int((completed_count * 100) / total_count) if total_count else 0
    )

    lecture_responses = [
        _build_lecture_response(
            db,
            lecture,
            course_key_map,
            lecture_key_map,
            lecture_status_map,
            processing_status_map,
            lecture_progress_map,
        )
        for lecture in lectures
    ]

    return StudentLectureListWithProgressResponse(
        progress_percentage=progress_percentage,
        lectures=lecture_responses,
    )


@router.patch("/{lecture_key}", response_model=StudentLectureResponse)
def mark_student_lecture_status(
    lecture_key: str,
    payload: UserLectureStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """講義の閲覧状態を更新する（COMPLETED は IN_PROGRESS へ降格させない）"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    db_user_lecture = _update_user_lecture_status(
        db, current_user, lecture, payload.status
    )
    return _build_lecture_response(
        db,
        lecture,
        lecture_status_map={lecture.id: db_user_lecture.status},
    )


@router.get("/in-progress", response_model=List[StudentLectureResponse])
def list_in_progress_lectures(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """現在のユーザーで IN_PROGRESS の講義一覧を全コース横断で取得する"""
    user_lecture_rows = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == current_user.id,
            UserLecture.status == UserLectureStatus.IN_PROGRESS,
        )
        .order_by(desc(UserLecture.updated_date))
        .all()
    )

    lecture_ids = [
        row.lecture_id for row in user_lecture_rows if row.lecture_id is not None
    ]
    if not lecture_ids:
        return []

    lectures = db.query(Lecture).filter(Lecture.id.in_(lecture_ids)).all()
    lecture_map = {lecture.id: lecture for lecture in lectures}
    ordered_lectures = [
        lecture_map[row.lecture_id]
        for row in user_lecture_rows
        if row.lecture_id in lecture_map
    ]

    parent_ids = [
        lecture.parent_lecture_id
        for lecture in ordered_lectures
        if lecture.parent_lecture_id is not None
    ]
    course_ids = [lecture.course_id for lecture in ordered_lectures]

    lecture_key_map = resolve_keys_batch(
        db, Lecture, Lecture.lecture_key, Lecture.id, parent_ids
    )
    course_key_map = resolve_keys_batch(
        db, Course, Course.course_key, Course.id, course_ids
    )
    lecture_status_map = {
        row.lecture_id: row.status
        for row in user_lecture_rows
        if row.lecture_id is not None
    }
    lecture_progress_map = {
        row.lecture_id: LectureWatchProgress(
            watch_time_seconds=row.watch_time_seconds or 0,
            progress_percentage=float(row.progress_percentage or 0),
        )
        for row in user_lecture_rows
        if row.lecture_id is not None
    }

    # Batch fetch latest video processing status for video lectures
    video_lecture_ids_ip = [
        lecture.id for lecture in ordered_lectures if lecture.kind == 1
    ]
    processing_status_map_ip = (
        video_processing_crud.get_latest_processing_status_by_lecture_ids(
            db, video_lecture_ids_ip
        )
    )

    return [
        _build_lecture_response(
            db,
            lecture,
            course_key_map,
            lecture_key_map,
            lecture_status_map,
            processing_status_map_ip,
            lecture_progress_map,
        )
        for lecture in ordered_lectures
    ]


@router.get("/{lecture_key}", response_model=StudentLectureResponse)
def get_student_lecture(
    lecture_key: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """単一の講義を取得（学生用・読み取り専用）"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    user_lecture_row = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == current_user.id,
            UserLecture.lecture_id == lecture.id,
        )
        .first()
    )
    lecture_status_map = (
        {lecture.id: user_lecture_row.status} if user_lecture_row is not None else None
    )
    lecture_progress_map: dict[int, LectureWatchProgress] = {}
    if user_lecture_row is not None:
        lecture_progress_map[lecture.id] = LectureWatchProgress(
            watch_time_seconds=user_lecture_row.watch_time_seconds or 0,
            progress_percentage=float(user_lecture_row.progress_percentage or 0),
        )
    processing_status_map: dict[int, ProcessingStatus] = {}
    if lecture.kind == 1:
        processing = video_processing_crud.get_video_processing_by_lecture(
            db, lecture.id
        )
        if processing:
            processing_status_map[lecture.id] = processing.status
    return _build_lecture_response(
        db,
        lecture,
        lecture_status_map=lecture_status_map,
        processing_status_map=processing_status_map,
        lecture_progress_map=lecture_progress_map or None,
    )


@router.get(
    "/{lecture_key}/progress",
    response_model=LectureProgressResponse,
)
def get_lecture_progress(
    lecture_key: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """進捗情報を取得（初期ロード用）"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    user_lecture = user_lecture_crud.get_user_lecture(db, current_user.id, lecture.id)

    if user_lecture is None:
        return LectureProgressResponse()

    return LectureProgressResponse(
        watch_time_seconds=user_lecture.watch_time_seconds or 0,
        progress_percentage=float(user_lecture.progress_percentage or 0),
        review_count=user_lecture.review_count or 0,
        last_reviewed_date=user_lecture.last_reviewed_date,
        status=user_lecture.status,
        total_watch_duration_seconds=user_lecture.total_watch_duration_seconds or 0,
    )


_LECTURE_KIND_VIDEO = 1
_LECTURE_KIND_DOCUMENT = 2


@router.post(
    "/{lecture_key}/progress",
    response_model=LectureProgressUpdateResponse,
)
def update_lecture_progress(
    lecture_key: str,
    payload: LectureProgressUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """動画再生進捗を記録し、90% 到達で自動完了する"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    if lecture.course_id is None:
        raise HTTPException(status_code=400, detail="講義にコース情報がありません")
    if lecture.kind != _LECTURE_KIND_VIDEO:
        raise HTTPException(
            status_code=400,
            detail="このエンドポイントは動画講義専用です",
        )

    user_lecture, is_auto_completed = user_lecture_crud.update_user_lecture_progress(
        db=db,
        user_id=current_user.id,
        course_id=lecture.course_id,
        lecture_id=lecture.id,
        watch_time_seconds=payload.watch_time_seconds,
        progress_percentage=payload.progress_percentage,
    )

    return LectureProgressUpdateResponse(
        status=user_lecture.status,
        is_auto_completed=is_auto_completed,
    )


@router.post(
    "/{lecture_key}/document-progress",
    response_model=LectureProgressUpdateResponse,
)
def update_document_progress(
    lecture_key: str,
    payload: DocumentProgressUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """ドキュメント最終ページ到達で自動完了"""
    if payload.page_number > payload.total_pages:
        raise HTTPException(
            status_code=400,
            detail="pageNumber は totalPages 以下である必要があります",
        )

    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    if lecture.course_id is None:
        raise HTTPException(status_code=400, detail="講義にコース情報がありません")
    if lecture.kind != _LECTURE_KIND_DOCUMENT:
        raise HTTPException(
            status_code=400,
            detail="このエンドポイントはドキュメント講義専用です",
        )

    reached_last_page = payload.page_number >= payload.total_pages
    progress_percentage = (
        100.0
        if reached_last_page
        else min((payload.page_number / payload.total_pages) * 100.0, 100.0)
    )

    user_lecture, is_auto_completed = user_lecture_crud.update_user_lecture_progress(
        db=db,
        user_id=current_user.id,
        course_id=lecture.course_id,
        lecture_id=lecture.id,
        watch_time_seconds=0,
        progress_percentage=progress_percentage,
    )

    return LectureProgressUpdateResponse(
        status=user_lecture.status,
        is_auto_completed=is_auto_completed,
    )


def _update_user_lecture_status(
    db: Session,
    current_user: User,
    lecture: Lecture,
    requested_status: UserLectureStatus,
) -> UserLecture:
    if current_user.id is None:
        raise HTTPException(status_code=401, detail="認証ユーザー情報が不正です")

    db_user_lecture = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == current_user.id,
            UserLecture.lecture_id == lecture.id,
        )
        .first()
    )

    if db_user_lecture is None:
        db_user_lecture = UserLecture(
            user_id=current_user.id,
            course_id=lecture.course_id,
            lecture_id=lecture.id,
            status=requested_status,
        )
        db.add(db_user_lecture)
    elif not (
        # Do not allow updating COMPLETED -> IN_PROGRESS
        db_user_lecture.status == UserLectureStatus.COMPLETED
        and requested_status == UserLectureStatus.IN_PROGRESS
    ):
        db_user_lecture.status = requested_status

    db.commit()
    db.refresh(db_user_lecture)
    return db_user_lecture
