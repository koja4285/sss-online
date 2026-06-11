import enum
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from db import Base
from fastapi_camelcase import CamelModel
from models.lecture import LectureListWithProgressResponse, LectureResponse
from pydantic import Field
from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class UserLectureStatus(str, enum.Enum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class UserLectureStatusUpdate(CamelModel):
    status: UserLectureStatus


class LectureProgressUpdate(CamelModel):
    watch_time_seconds: int = Field(..., ge=0)
    progress_percentage: float = Field(..., ge=0, le=100)


class DocumentProgressUpdate(CamelModel):
    page_number: int = Field(..., ge=1)
    total_pages: int = Field(..., ge=1)


class LectureProgressResponse(CamelModel):
    watch_time_seconds: int = 0
    progress_percentage: float = 0.0
    review_count: int = 0
    last_reviewed_date: Optional[datetime] = None
    status: Optional[UserLectureStatus] = None
    total_watch_duration_seconds: int = 0


class LectureProgressUpdateResponse(CamelModel):
    status: UserLectureStatus
    is_auto_completed: bool = False


class LectureWatchProgress(CamelModel):
    """講義レスポンス組み立て時に渡す、直近の視聴位置情報。"""

    watch_time_seconds: int
    progress_percentage: float


class StudentLectureResponse(LectureResponse):
    status: Optional[UserLectureStatus] = None
    last_watched_position: Optional[int] = None
    last_watched_progress_percentage: Optional[float] = None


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
    __table_args__ = (
        UniqueConstraint("UserId", "LectureId", name="uq_userlecture_user_lecture"),
    )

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
    watch_time_seconds: Mapped[int] = mapped_column(
        "WatchTimeSeconds", Integer, nullable=False, default=0, server_default="0"
    )
    progress_percentage: Mapped[Decimal] = mapped_column(
        "ProgressPercentage",
        Numeric(5, 2),
        nullable=False,
        server_default="0.00",
    )
    review_count: Mapped[int] = mapped_column(
        "ReviewCount", Integer, nullable=False, default=0, server_default="0"
    )
    last_reviewed_date: Mapped[Optional[datetime]] = mapped_column(
        "LastReviewedDate", DateTime(timezone=True), nullable=True
    )
    total_watch_duration_seconds: Mapped[int] = mapped_column(
        "TotalWatchDurationSeconds",
        Integer,
        nullable=False,
        server_default="0",
    )
