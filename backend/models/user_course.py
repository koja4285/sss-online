from sqlalchemy import Column, BigInteger, DateTime, ForeignKey
from sqlalchemy.sql import func
from db import Base


class UserCourse(Base):
    __tablename__ = "UserCourse"

    user_course_id = Column(
        "UserCourseId", BigInteger, primary_key=True, autoincrement=True
    )
    user_id = Column(
        "UserId", BigInteger, ForeignKey("User.Id", ondelete="SET NULL"), nullable=True
    )
    course_id = Column(
        "CourseId",
        BigInteger,
        ForeignKey("Course.CourseId", ondelete="SET NULL"),
        nullable=True,
    )
    created_date = Column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
