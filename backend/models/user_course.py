import uuid
from datetime import datetime
from typing import Optional

from db import Base
from sqlalchemy import BigInteger, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class UserCourse(Base):
    __tablename__ = "UserCourse"

    user_course_id: Mapped[int] = mapped_column(
        "UserCourseId", BigInteger, primary_key=True, autoincrement=True
    )
    user_course_key: Mapped[str] = mapped_column(
        "UserCourseKey",
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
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
    created_date: Mapped[datetime] = mapped_column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
