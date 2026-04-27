from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy import desc
from sqlalchemy.orm import Session
from auth.auth import require_admin
from auth.hash import hash_password
from config import settings
from crud.key_utils import resolve_key
from models.course import Course
from models.lecture import Lecture
from models.user_lecture import UserLecture, AdminUserLectureActivityResponse
from models.user import UserCreate, UserUpdate, User, UserResponse
from db import get_db

router = APIRouter(prefix="/admin/users", tags=["Admin Users"])


@router.get("", response_model=list[UserResponse], response_model_by_alias=True)
def get_all_users(db: Session = Depends(get_db), admin: dict = Depends(require_admin)):
    users = db.query(User).all()
    return users


@router.get(
    "/recent-activities",
    response_model=list[AdminUserLectureActivityResponse],
    response_model_by_alias=True,
)
def get_recent_user_lecture_activities(
    limit: int = Query(10, ge=1, le=10),
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    rows = (
        db.query(
            UserLecture,
            User.user_key,
            User.real_name,
            Course.course_key,
            Course.title,
            Lecture.lecture_key,
            Lecture.title,
        )
        .join(User, User.id == UserLecture.user_id)
        .join(Course, Course.id == UserLecture.course_id)
        .join(Lecture, Lecture.id == UserLecture.lecture_id)
        .order_by(desc(UserLecture.updated_date))
        .limit(limit)
        .all()
    )

    return [
        AdminUserLectureActivityResponse(
            user_key=user_key,
            student_name=real_name or "不明な学生",
            course_key=course_key,
            course_title=course_title or "不明なコース",
            lecture_key=lecture_key,
            lecture_title=lecture_title or "不明な講義",
            status=user_lecture.status,
            when=user_lecture.updated_date or user_lecture.created_date,
        )
        for user_lecture, user_key, real_name, course_key, course_title, lecture_key, lecture_title in rows
    ]


@router.get("/{user_key}", response_model=UserResponse, response_model_by_alias=True)
def read_user_by_id(
    user_key: str, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_user = resolve_key(db, User, User.user_key, user_key)
    return db_user


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_user = User(
        username=user.username,
        password=hash_password(
            user.password if user.password else settings.default_password
        ),
        real_name=user.real_name,
        role=user.role,
        school=user.school,
        grade=user.grade,
        email=user.email,
    )
    db.add(db_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ユーザー名は既に使用されています",
        )
    db.refresh(db_user)
    return db_user


@router.put("/{user_key}", response_model=UserResponse)
def update_user(
    user_key: str,
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_user = resolve_key(db, User, User.user_key, user_key)

    update_data = user_update.model_dump(exclude_unset=True)

    if "password" in update_data:
        update_data["password"] = hash_password(update_data["password"])

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user


@router.delete("/{user_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_key: str, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_user = resolve_key(db, User, User.user_key, user_key)

    db.delete(db_user)
    db.commit()
