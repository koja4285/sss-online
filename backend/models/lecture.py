from sqlalchemy import Column, BigInteger, String, DateTime, Integer
from sqlalchemy.sql import func
from models import course
from db import Base
from typing import Optional
from fastapi_camelcase import CamelModel
from datetime import datetime


class Lecture(Base):
    __tablename__ = "Lecture"

    id = Column("LectureId", BigInteger, primary_key=True, autoincrement=True)
    title = Column("Title", String(100), nullable=False, default="")
    kind = Column("Kind", Integer, nullable=True)
    course_id = Column("CourseId", BigInteger, nullable=False, default=0)
    parent_lecture_id = Column("ParentLectureId", BigInteger, nullable=True)
    url = Column("Url", String(200), nullable=True)
    file_name = Column("FileName", String(200), nullable=True)
    left = Column("Left", Integer, nullable=True)
    right = Column("Right", Integer, nullable=True)
    sort_no = Column("SortNo", Integer, nullable=False, default=0)
    created_date = Column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date = Column("UpdatedDate", DateTime(timezone=True), nullable=True)


class LectureBase(CamelModel):
    title: str
    course_id: int
    kind: Optional[int] = None
    url: Optional[str] = None
    file_name: Optional[str] = None
    sort_no: int = 0
    parent_lecture_id: Optional[int] = None


class LectureCreate(LectureBase):
    pass


class LectureUpdate(LectureBase):
    title: Optional[str] = None
    sort_no: Optional[int] = None


class LectureResponse(CamelModel):
    id: int
    title: str
    kind: Optional[int]
    course_id: int
    parent_lecture_id: Optional[int]
    url: Optional[str]
    file_name: Optional[str]
    left: Optional[int]
    right: Optional[int]
    sort_no: int
    created_date: datetime
    updated_date: Optional[datetime]

    class Config:
        from_attributes = True
