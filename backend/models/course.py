from fastapi_camelcase import CamelModel
from pydantic import ConfigDict
from sqlalchemy import Column, BigInteger, String, Text, DateTime, Integer
from sqlalchemy.sql import func
from db import Base
from typing import Optional, List
from datetime import datetime


class Course(Base):
    __tablename__ = "Course"

    id = Column("CourseId", BigInteger, primary_key=True, autoincrement=True)
    title = Column("Title", String(100), nullable=False, default="")
    description = Column("Description", Text, nullable=True)
    created_date = Column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date = Column("UpdatedDate", DateTime(timezone=True), nullable=True)
    sort_no = Column("SortNo", Integer, nullable=False, default=0)


class CourseBase(CamelModel):
    title: str
    description: Optional[str] = None
    sort_no: int = 0


class CourseCreate(CourseBase):
    user_ids: Optional[List[int]] = []


class CourseUpdate(CourseBase):
    title: Optional[str] = None
    sort_no: Optional[int] = None
    user_ids: Optional[List[int]] = None


class CourseResponse(CamelModel):
    id: int
    title: str
    description: Optional[str]
    created_date: datetime
    updated_date: Optional[datetime]
    sort_no: int
    user_count: Optional[int] = 0
    lecture_count: Optional[int] = 0
    user_ids: Optional[List[int]] = []

    model_config = ConfigDict(from_attributes=True)
