import uuid
from datetime import datetime
from typing import List, Optional

from db import Base
from fastapi_camelcase import CamelModel
from pydantic import ConfigDict
from sqlalchemy import BigInteger, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from models import course
from models.video_processing import ProcessingStatus


class Lecture(Base):
    __tablename__ = "Lecture"

    id: Mapped[int] = mapped_column(
        "LectureId", BigInteger, primary_key=True, autoincrement=True
    )
    lecture_key: Mapped[str] = mapped_column(
        "LectureKey",
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )
    title: Mapped[str] = mapped_column("Title", String(100), nullable=False, default="")
    kind: Mapped[Optional[int]] = mapped_column("Kind", Integer, nullable=True)
    course_id: Mapped[int] = mapped_column(
        "CourseId", BigInteger, nullable=False, default=0
    )
    parent_lecture_id: Mapped[Optional[int]] = mapped_column(
        "ParentLectureId", BigInteger, nullable=True
    )
    url: Mapped[Optional[str]] = mapped_column("Url", String(200), nullable=True)
    file_name: Mapped[Optional[str]] = mapped_column(
        "FileName", String(200), nullable=True
    )
    left: Mapped[Optional[int]] = mapped_column("Left", Integer, nullable=True)
    right: Mapped[Optional[int]] = mapped_column("Right", Integer, nullable=True)
    sort_no: Mapped[int] = mapped_column("SortNo", Integer, nullable=False, default=0)
    created_date: Mapped[datetime] = mapped_column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date: Mapped[Optional[datetime]] = mapped_column(
        "UpdatedDate", DateTime(timezone=True), nullable=True
    )


class LectureBase(CamelModel):
    title: str
    course_key: str
    kind: Optional[int] = None
    url: Optional[str] = None
    file_name: Optional[str] = None
    sort_no: int = 0
    parent_lecture_key: Optional[str] = None


class LectureCreate(LectureBase):
    pass


class LectureUpdate(LectureBase):
    title: Optional[str] = None
    course_key: Optional[str] = None
    sort_no: Optional[int] = None


class LectureResponse(CamelModel):
    lecture_key: str
    title: str
    kind: Optional[int]
    course_key: str
    parent_lecture_key: Optional[str]
    url: Optional[str]
    file_name: Optional[str]
    left: Optional[int]
    right: Optional[int]
    sort_no: int
    created_date: datetime
    updated_date: Optional[datetime]
    video_processing_status: Optional[ProcessingStatus] = None

    model_config = ConfigDict(from_attributes=True)


class LectureListWithProgressResponse(CamelModel):
    progress_percentage: int
    lectures: List[LectureResponse]
