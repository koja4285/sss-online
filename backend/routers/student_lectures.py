from typing import List, Optional

from auth.auth import get_current_user
from crud.key_utils import resolve_key, resolve_keys_batch
from db import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from models.course import Course
from models.lecture import Lecture, LectureResponse
from models.user import User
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
) -> LectureResponse:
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

    return LectureResponse(
        lecture_key=lecture.lecture_key,
        title=lecture.title,
        kind=lecture.kind,
        course_key=course_key,
        parent_lecture_key=parent_lecture_key,
        url=lecture.url,
        file_name=lecture.file_name,
        left=lecture.left,
        right=lecture.right,
        sort_no=lecture.sort_no,
        created_date=lecture.created_date,
        updated_date=lecture.updated_date,
    )


@router.get("", response_model=List[LectureResponse])
def list_student_lectures(
    course_key: str = Query(..., alias="courseKey"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """コースに属する講義一覧を取得（学生用・読み取り専用）"""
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

    return [
        _build_lecture_response(db, lecture, course_key_map, lecture_key_map)
        for lecture in lectures
    ]


@router.get("/{lecture_key}", response_model=LectureResponse)
def get_student_lecture(
    lecture_key: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """単一の講義を取得（学生用・読み取り専用）"""
    lecture = resolve_key(db, Lecture, Lecture.lecture_key, lecture_key)
    return _build_lecture_response(db, lecture)
