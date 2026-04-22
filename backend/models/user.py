import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from db import Base
from fastapi_camelcase import CamelModel
from pydantic import ConfigDict
from sqlalchemy import BigInteger, DateTime, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class Role(Enum):
    admin = 1
    student = 2


class User(Base):
    __tablename__ = "User"

    id: Mapped[int] = mapped_column(
        "Id", BigInteger, primary_key=True, autoincrement=True
    )
    user_key: Mapped[str] = mapped_column(
        "UserKey",
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )
    username: Mapped[str] = mapped_column(
        "Username", String(50), unique=True, nullable=False
    )
    password: Mapped[str] = mapped_column(
        "Password", String(200), nullable=False, default=""
    )
    real_name: Mapped[str] = mapped_column(
        "RealName", String(50), nullable=False, default=""
    )
    role: Mapped[int] = mapped_column(
        "Role", SmallInteger, nullable=False, default=Role.student.value
    )
    school: Mapped[str] = mapped_column(
        "School", String(10), nullable=False, default=""
    )
    grade: Mapped[int] = mapped_column("Grade", SmallInteger, nullable=False)
    email: Mapped[Optional[str]] = mapped_column("Email", String(50), nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date: Mapped[Optional[datetime]] = mapped_column(
        "UpdatedDate", DateTime(timezone=True), nullable=True
    )
    last_login_date: Mapped[Optional[datetime]] = mapped_column(
        "LastLoginDate", DateTime(timezone=True), nullable=True
    )


class UserResponse(CamelModel):
    user_key: str
    username: str
    real_name: str
    role: int
    school: str
    grade: int
    email: Optional[str] = None
    created_date: datetime
    last_login_date: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class UserBase(CamelModel):
    real_name: str
    school: Optional[str] = ""
    grade: int
    email: Optional[str] = None
    birthday: Optional[str] = None


class UserCreate(UserBase):
    username: str
    password: Optional[str] = None
    role: Optional[int] = Role.student.value


class UserUpdate(UserBase):
    real_name: Optional[str] = None
    school: Optional[str] = None
    grade: Optional[int] = None
    password: Optional[str] = None


class ProfileUpdate(CamelModel):
    username: Optional[str] = None
    password: Optional[str] = None
    current_password: Optional[str] = None


class ProfileUpdateResponse(UserResponse):
    password_error: Optional[str] = None
