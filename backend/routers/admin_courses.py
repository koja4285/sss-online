from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from auth.auth import require_admin
from db import get_db
from models.course import Course, CourseCreate, CourseResponse, CourseUpdate
from models.lecture import Lecture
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

    responses = []
    for course, user_count, lecture_count in results:
        user_courses = (
            db.query(UserCourse).filter(UserCourse.course_id == course.id).all()
        )
        user_ids = [uc.user_id for uc in user_courses if uc.user_id is not None]
        responses.append(
            CourseResponse(
                id=course.id,
                title=course.title,
                description=course.description,
                created_date=course.created_date,
                updated_date=course.updated_date,
                sort_no=course.sort_no,
                user_count=user_count,
                lecture_count=lecture_count,
                user_ids=user_ids,
            )
        )
    return responses


@router.get("/{course_id}", response_model=CourseResponse)
def read_course_by_id(
    course_id: int, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_course = db.query(Course).filter(Course.id == course_id).first()
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Get user IDs and counts for the specific course
    user_courses = db.query(UserCourse).filter(UserCourse.course_id == course_id).all()
    user_ids = [uc.user_id for uc in user_courses if uc.user_id is not None]
    user_count = len(user_ids)

    lecture_count = (
        db.query(func.count(Lecture.id.distinct()))
        .filter(Lecture.course_id == course_id)
        .scalar()
    )

    return CourseResponse(
        id=db_course.id,
        title=db_course.title,
        description=db_course.description,
        created_date=db_course.created_date,
        updated_date=db_course.updated_date,
        sort_no=db_course.sort_no,
        user_count=user_count,
        lecture_count=lecture_count,
        user_ids=user_ids,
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

    # Add user course relationships if users are specified
    if course.user_ids:
        for user_id in course.user_ids:
            user_course = UserCourse(user_id=user_id, course_id=db_course.id)
            db.add(user_course)

    db.commit()
    db.refresh(db_course)

    # Get counts for the new course
    user_count = len(course.user_ids) if course.user_ids else 0

    return CourseResponse(
        id=db_course.id,
        title=db_course.title,
        description=db_course.description,
        created_date=db_course.created_date,
        updated_date=db_course.updated_date,
        sort_no=db_course.sort_no,
        user_count=user_count,
        lecture_count=0,  # New course has no lectures
        user_ids=course.user_ids or [],
    )


@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: int,
    course_update: CourseUpdate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_course = db.query(Course).filter(Course.id == course_id).first()
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")

    update_data = course_update.dict(exclude_unset=True)
    user_ids = update_data.pop("user_ids", None)

    # Update course fields
    for field, value in update_data.items():
        setattr(db_course, field, value)

    # Update user course relationships if user_ids is provided
    if user_ids is not None:
        # Remove existing relationships
        db.query(UserCourse).filter(UserCourse.course_id == course_id).delete()

        # Add new relationships
        for user_id in user_ids:
            user_course = UserCourse(user_id=user_id, course_id=course_id)
            db.add(user_course)

    db.commit()
    db.refresh(db_course)

    # Get updated user IDs and counts
    user_courses = db.query(UserCourse).filter(UserCourse.course_id == course_id).all()
    user_ids = [uc.user_id for uc in user_courses if uc.user_id is not None]
    user_count = len(user_ids)

    lecture_count = (
        db.query(func.count(Lecture.id.distinct()))
        .filter(Lecture.course_id == course_id)
        .scalar()
    )

    return CourseResponse(
        id=db_course.id,
        title=db_course.title,
        description=db_course.description,
        created_date=db_course.created_date,
        updated_date=db_course.updated_date,
        sort_no=db_course.sort_no,
        user_count=user_count,
        lecture_count=lecture_count,
        user_ids=user_ids,
    )


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(
    course_id: int, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_course = db.query(Course).filter(Course.id == course_id).first()
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")

    db.delete(db_course)
    db.commit()
