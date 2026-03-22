import uuid
from datetime import datetime
from typing import List, Optional

from db import Base
from fastapi_camelcase import CamelModel
from pydantic import ConfigDict
from sqlalchemy import BigInteger, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class Course(Base):
    __tablename__ = "Course"

    id: Mapped[int] = mapped_column(
        "CourseId", BigInteger, primary_key=True, autoincrement=True
    )
    course_key: Mapped[str] = mapped_column(
        "CourseKey",
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )
    title: Mapped[str] = mapped_column("Title", String(100), nullable=False, default="")
    description: Mapped[Optional[str]] = mapped_column(
        "Description", Text, nullable=True
    )
    created_date: Mapped[datetime] = mapped_column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date: Mapped[Optional[datetime]] = mapped_column(
        "UpdatedDate", DateTime(timezone=True), nullable=True
    )
    sort_no: Mapped[int] = mapped_column("SortNo", Integer, nullable=False, default=0)


class CourseBase(CamelModel):
    title: str
    description: Optional[str] = None
    sort_no: int = 0


class CourseCreate(CourseBase):
    user_keys: Optional[List[str]] = []


class CourseUpdate(CourseBase):
    title: Optional[str] = None
    sort_no: Optional[int] = None
    user_keys: Optional[List[str]] = None


class CourseResponse(CamelModel):
    course_key: str
    title: str
    description: Optional[str]
    created_date: datetime
    updated_date: Optional[datetime]
    sort_no: int
    user_count: Optional[int] = 0
    lecture_count: Optional[int] = 0
    user_keys: Optional[List[str]] = []

    model_config = ConfigDict(from_attributes=True)
