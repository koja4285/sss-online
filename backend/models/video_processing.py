import enum
import uuid
from datetime import datetime
from typing import Optional

from db import Base
from fastapi_camelcase import CamelModel
from pydantic import field_validator
from sqlalchemy import BigInteger, DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class ProcessingStatus(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

    @classmethod
    def _missing_(cls, value):
        """ケースインセンシティブな値の検索"""
        if isinstance(value, str):
            value = value.upper()
            for member in cls:
                if member.value == value:
                    return member
        return None


class VideoProcessing(Base):
    __tablename__ = "VideoProcessing"

    id: Mapped[int] = mapped_column(
        "VideoProcessingId", BigInteger, primary_key=True, autoincrement=True
    )
    video_processing_key: Mapped[str] = mapped_column(
        "VideoProcessingKey",
        String(36),
        unique=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )
    lecture_id: Mapped[int] = mapped_column("LectureId", BigInteger, nullable=False)
    status: Mapped[ProcessingStatus] = mapped_column(
        "Status",
        Enum(ProcessingStatus),
        nullable=False,
        default=ProcessingStatus.PENDING,
    )
    job_id: Mapped[Optional[str]] = mapped_column("JobId", String(200), nullable=True)
    output_urls: Mapped[Optional[str]] = mapped_column(
        "OutputUrls", Text, nullable=True
    )  # JSON string
    master_playlist_name: Mapped[Optional[str]] = mapped_column(
        "MasterPlaylistName", String(500), nullable=True
    )  # Master playlist filename (e.g., uploadTestFile_177114.m3u8)
    thumbnail_name: Mapped[Optional[str]] = mapped_column(
        "ThumbnailName", String(500), nullable=True
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        "ErrorMessage", Text, nullable=True
    )
    created_date: Mapped[datetime] = mapped_column(
        "CreatedDate", DateTime(timezone=True), server_default=func.now()
    )
    updated_date: Mapped[Optional[datetime]] = mapped_column(
        "UpdatedDate",
        DateTime(timezone=True),
        onupdate=func.now(),
        server_default=func.now(),
    )


class VideoProcessingBase(CamelModel):
    lecture_key: str
    status: ProcessingStatus = ProcessingStatus.PENDING

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, v):
        """ケースインセンシティブなステータス変換"""
        if isinstance(v, str):
            return v.upper()
        return v


class VideoProcessingCreate(CamelModel):
    """Internal schema for CRUD layer — uses internal lecture_id."""

    lecture_id: int
    status: ProcessingStatus = ProcessingStatus.PENDING


class VideoProcessingUpdate(CamelModel):
    status: Optional[ProcessingStatus] = None
    job_id: Optional[str] = None
    output_urls: Optional[str] = None  # JSON string
    master_playlist_name: Optional[str] = None  # Master playlist filename
    thumbnail_name: Optional[str] = None
    error_message: Optional[str] = None

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, v):
        """ケースインセンシティブなステータス変換"""
        if v is not None and isinstance(v, str):
            return v.upper()
        return v


class VideoProcessingResponse(CamelModel):
    video_processing_key: str
    lecture_key: str
    status: ProcessingStatus
    job_id: Optional[str] = None
    output_urls: Optional[str] = None
    thumbnail_name: Optional[str] = None
    error_message: Optional[str] = None
    created_date: datetime
    updated_date: Optional[datetime] = None


class VideoProcessingDetailResponse(CamelModel):
    video_processing_key: str
    lecture_key: str
    status: ProcessingStatus
    job_id: Optional[str] = None
    hls_url: Optional[str] = None  # HLS master playlist URL (presigned)
    thumbnail_url: Optional[str] = None  # Thumbnail image URL (presigned)
    error_message: Optional[str] = None
    created_date: datetime
    updated_date: Optional[datetime] = None
    progress: Optional[int] = None  # 0-100
