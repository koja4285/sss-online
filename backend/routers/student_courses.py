from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth.auth import get_current_user
from crud.key_utils import resolve_key, resolve_keys_batch
from db import get_db
from models.course import Course, CourseResponse
from models.lecture import Lecture
from models.user import User
from models.user_course import UserCourse

router = APIRouter(prefix="/student/courses", tags=["Student Courses"])


@router.get("", response_model=list[CourseResponse])
def get_my_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """現在のユーザーが登録しているコース一覧を返す"""
    # Get course IDs the student is enrolled in
    results = (
        db.query(Course, func.count(Lecture.id.distinct()).label("lecture_count"))
        .join(UserCourse, Course.id == UserCourse.course_id)
        .outerjoin(Lecture, Course.id == Lecture.course_id)
        .filter(UserCourse.user_id == current_user.id)
        .group_by(Course.id)
        .order_by(Course.sort_no)
        .all()
    )

    responses = []
    for course_obj, lecture_count in results:
        responses.append(
            CourseResponse(
                course_key=course_obj.course_key,
                title=course_obj.title,
                description=course_obj.description,
                created_date=course_obj.created_date,
                updated_date=course_obj.updated_date,
                sort_no=course_obj.sort_no,
                user_count=None,
                lecture_count=lecture_count,
            )
        )
    return responses
