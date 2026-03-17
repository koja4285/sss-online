from datetime import datetime
from enum import Enum
from typing import Optional

from db import Base
from fastapi_camelcase import CamelModel
from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String
from sqlalchemy.sql import func


class Role(Enum):
    admin = 1
    student = 2


class User(Base):
    __tablename__ = "User"

    id = Column("Id", BigInteger, primary_key=True, autoincrement=True)
    username = Column("Username", String(50), unique=True, nullable=False)
    password = Column("Password", String(200), nullable=False, default="")
    real_name = Column("RealName", String(50), nullable=False, default="")
    role = Column("Role", SmallInteger, nullable=False, default=Role.student.value)
    school = Column("School", String(10), nullable=False, default="")
    grade = Column("Grade", SmallInteger, nullable=False)
    email = Column("Email", String(50), nullable=True)
    created_date = Column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date = Column("UpdatedDate", DateTime(timezone=True), nullable=True)
    last_login_date = Column("LastLoginDate", DateTime(timezone=True), nullable=True)


class UserResponse(CamelModel):
    id: int
    username: str
    real_name: str
    role: int
    school: str
    grade: int
    email: Optional[str] = None
    created_date: datetime
    last_login_date: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    username: str
    password: str
    real_name: str
    role: Optional[int] = Role.student.value
    school: Optional[str] = ""
    grade: int
    email: Optional[str] = None
    birthday: Optional[str] = None


class UserUpdate(BaseModel):
    password: Optional[str] = None
    real_name: Optional[str] = None
    school: Optional[str] = None
    grade: Optional[int] = None
    email: Optional[str] = None
    birthday: Optional[str] = None
