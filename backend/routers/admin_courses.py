import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from auth.auth import require_admin
from crud.key_utils import resolve_key, resolve_keys_batch, validate_key
from db import get_db
from models.course import Course, CourseCreate, CourseResponse, CourseUpdate
from models.lecture import Lecture
from models.user import User
from models.user_course import UserCourse

router = APIRouter(prefix="/admin/courses", tags=["Admin Courses"])


@router.get("", response_model=list[CourseResponse])
def get_all_courses(
    db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    results = (
        db.query(
            Course,
            func.count(UserCourse.user_id.distinct()).label("user_count"),
            func.count(Lecture.id.distinct()).label("lecture_count"),
        )
        .outerjoin(UserCourse, Course.id == UserCourse.course_id)
        .outerjoin(Lecture, Course.id == Lecture.course_id)
        .group_by(Course.id)
        .all()
    )

    # Collect all user IDs across all courses for batch resolution
    all_user_ids: set[int] = set()
    course_user_ids: dict[int, list[int]] = {}
    for course_obj, _, _ in results:
        user_courses = (
            db.query(UserCourse).filter(UserCourse.course_id == course_obj.id).all()
        )
        uids = [uc.user_id for uc in user_courses if uc.user_id is not None]
        course_user_ids[course_obj.id] = uids
        all_user_ids.update(uids)

    # Batch resolve user IDs to keys
    user_key_map = resolve_keys_batch(
        db, User, User.user_key, User.id, list(all_user_ids)
    )

    responses = []
    for course_obj, user_count, lecture_count in results:
        uids = course_user_ids[course_obj.id]
        user_keys = [user_key_map[uid] for uid in uids if uid in user_key_map]
        responses.append(
            CourseResponse(
                course_key=course_obj.course_key,
                title=course_obj.title,
                description=course_obj.description,
                created_date=course_obj.created_date,
                updated_date=course_obj.updated_date,
                sort_no=course_obj.sort_no,
                user_count=user_count,
                lecture_count=lecture_count,
                user_keys=user_keys,
            )
        )
    return responses


@router.get("/{course_key}", response_model=CourseResponse)
def read_course_by_id(
    course_key: str, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_course = resolve_key(db, Course, Course.course_key, course_key)

    # Get user IDs and counts for the specific course
    user_courses = (
        db.query(UserCourse).filter(UserCourse.course_id == db_course.id).all()
    )
    user_ids = [uc.user_id for uc in user_courses if uc.user_id is not None]
    user_count = len(user_ids)

    # Batch resolve user IDs to keys
    user_key_map = resolve_keys_batch(db, User, User.user_key, User.id, user_ids)
    user_keys = [user_key_map[uid] for uid in user_ids if uid in user_key_map]

    lecture_count = (
        db.query(func.count(Lecture.id.distinct()))
        .filter(Lecture.course_id == db_course.id)
        .scalar()
    )

    return CourseResponse(
        course_key=db_course.course_key,
        title=db_course.title,
        description=db_course.description,
        created_date=db_course.created_date,
        updated_date=db_course.updated_date,
        sort_no=db_course.sort_no,
        user_count=user_count,
        lecture_count=lecture_count,
        user_keys=user_keys,
    )


@router.post("", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(
    course: CourseCreate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_course = Course(
        title=course.title, description=course.description, sort_no=course.sort_no
    )
    db.add(db_course)
    db.flush()  # Get the course ID without committing

    # Resolve user keys to internal IDs and create relationships
    resolved_user_keys: list[str] = []
    if course.user_keys:
        for u_key in course.user_keys:
            user = resolve_key(db, User, User.user_key, u_key)
            user_course = UserCourse(user_id=user.id, course_id=db_course.id)
            db.add(user_course)
            resolved_user_keys.append(u_key)

    db.commit()
    db.refresh(db_course)

    user_count = len(resolved_user_keys)

    return CourseResponse(
        course_key=db_course.course_key,
        title=db_course.title,
        description=db_course.description,
        created_date=db_course.created_date,
        updated_date=db_course.updated_date,
        sort_no=db_course.sort_no,
        user_count=user_count,
        lecture_count=0,  # New course has no lectures
        user_keys=resolved_user_keys,
    )


@router.put("/{course_key}", response_model=CourseResponse)
def update_course(
    course_key: str,
    course_update: CourseUpdate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_course = resolve_key(db, Course, Course.course_key, course_key, for_update=True)

    update_data = course_update.model_dump(exclude_unset=True)
    user_keys = update_data.pop("user_keys", None)

    # Update course fields
    for field, value in update_data.items():
        setattr(db_course, field, value)  # Dirty flag set in SQLAlchemy session.

    # Update user course relationships if user_keys is provided
    if user_keys is not None:
        # Resolve all new user keys to IDs first (raises 404/422 on invalid keys)
        new_user_ids: set[int] = set()
        for u_key in user_keys:
            user = resolve_key(db, User, User.user_key, u_key)
            new_user_ids.add(user.id)

        # Get current enrolled user IDs
        existing_user_ids: set[int] = {
            uc.user_id
            for uc in db.query(UserCourse)
            .filter(UserCourse.course_id == db_course.id)
            .all()
            if uc.user_id is not None
        }

        # Remove only users no longer in the list
        to_remove = existing_user_ids - new_user_ids
        if to_remove:
            db.query(UserCourse).filter(
                UserCourse.course_id == db_course.id,
                UserCourse.user_id.in_(to_remove),
            ).delete(synchronize_session=False)

        # Add only newly enrolled users
        for user_id in new_user_ids - existing_user_ids:
            db.add(UserCourse(user_id=user_id, course_id=db_course.id))

    db.commit()  # UPDATE SQL issued
    db.refresh(db_course)

    # Get updated user keys and counts
    user_courses = (
        db.query(UserCourse).filter(UserCourse.course_id == db_course.id).all()
    )
    user_ids = [uc.user_id for uc in user_courses if uc.user_id is not None]
    user_count = len(user_ids)

    user_key_map = resolve_keys_batch(db, User, User.user_key, User.id, user_ids)
    resolved_user_keys = [user_key_map[uid] for uid in user_ids if uid in user_key_map]

    lecture_count = (
        db.query(func.count(Lecture.id.distinct()))
        .filter(Lecture.course_id == db_course.id)
        .scalar()
    )

    return CourseResponse(
        course_key=db_course.course_key,
        title=db_course.title,
        description=db_course.description,
        created_date=db_course.created_date,
        updated_date=db_course.updated_date,
        sort_no=db_course.sort_no,
        user_count=user_count,
        lecture_count=lecture_count,
        user_keys=resolved_user_keys,
    )


@router.delete("/{course_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(
    course_key: str, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_course = resolve_key(db, Course, Course.course_key, course_key)

    db.delete(db_course)
    db.commit()
