from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from auth.auth import require_admin
from db import get_db
from models.lecture import Lecture, LectureCreate, LectureUpdate, LectureResponse
from typing import List

router = APIRouter(
    prefix="/admin/lectures",
    tags=["admin", "lectures"],
)


@router.get("", response_model=List[LectureResponse])
def list_lectures(
    course_id: int = Query(..., alias="courseId"),
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    lectures = (
        db.query(Lecture)
        .filter(Lecture.course_id == course_id)
        .order_by(Lecture.sort_no)
        .all()
    )
    return lectures


@router.get("/{lecture_id}", response_model=LectureResponse)
def get_lecture(
    lecture_id: int,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    return lecture


@router.post("", response_model=LectureResponse, status_code=status.HTTP_201_CREATED)
def create_lecture(
    lecture: LectureCreate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    max_sort_no = (
        db.query(func.max(Lecture.sort_no))
        .filter(Lecture.course_id == lecture.course_id)
        .scalar()
        or 0
    )
    lecture_data = lecture.dict()
    lecture_data["sort_no"] = max_sort_no + 1
    db_lecture = Lecture(
        **lecture_data,
        course_id=lecture.course_id,
    )
    db.add(db_lecture)
    db.commit()
    db.refresh(db_lecture)
    return db_lecture


@router.put("/{lecture_id}", response_model=LectureResponse)
def update_lecture(
    lecture_id: int,
    lecture_update: LectureUpdate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not db_lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")

    update_data = lecture_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_lecture, field, value)

    db.commit()
    db.refresh(db_lecture)
    return db_lecture


@router.delete("/{lecture_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecture(
    lecture_id: int,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
    if not db_lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")

    db.delete(db_lecture)
    db.commit()
