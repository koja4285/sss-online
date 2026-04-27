import enum
from datetime import datetime
from typing import List, Optional

from db import Base
from fastapi_camelcase import CamelModel
from models.lecture import LectureListWithProgressResponse, LectureResponse
from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class UserLectureStatus(str, enum.Enum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class UserLectureStatusUpdate(CamelModel):
    status: UserLectureStatus


class StudentLectureResponse(LectureResponse):
    status: Optional[UserLectureStatus] = None


class StudentLectureListWithProgressResponse(LectureListWithProgressResponse):
    lectures: List[StudentLectureResponse]


class AdminUserLectureActivityResponse(CamelModel):
    user_key: Optional[str] = None
    student_name: str
    course_key: Optional[str] = None
    course_title: str
    lecture_key: Optional[str] = None
    lecture_title: str
    status: UserLectureStatus
    when: datetime


class UserLecture(Base):
    __tablename__ = "UserLecture"

    user_lecture_id: Mapped[int] = mapped_column(
        "UserLectureId", BigInteger, primary_key=True, autoincrement=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        "UserId", BigInteger, ForeignKey("User.Id", ondelete="SET NULL"), nullable=True
    )
    course_id: Mapped[Optional[int]] = mapped_column(
        "CourseId",
        BigInteger,
        ForeignKey("Course.CourseId", ondelete="SET NULL"),
        nullable=True,
    )
    lecture_id: Mapped[Optional[int]] = mapped_column(
        "LectureId",
        BigInteger,
        ForeignKey("Lecture.LectureId", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[UserLectureStatus] = mapped_column(
        "Status",
        Enum(UserLectureStatus),
        nullable=False,
    )
    created_date: Mapped[datetime] = mapped_column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date: Mapped[Optional[datetime]] = mapped_column(
        "UpdatedDate",
        DateTime(timezone=True),
        onupdate=func.now(),
        server_default=func.now(),
        nullable=True,
    )
