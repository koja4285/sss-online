from typing import Any, Dict, List, Optional

from fastapi_camelcase import CamelModel
from pydantic import BaseModel


class MultipartUploadInitRequest(CamelModel):
    filename: str
    file_size: int
    course_key: str


class MultipartUploadInitResponse(CamelModel):
    upload_id: str
    s3_key: str  # S3オブジェクトキー
    part_size: int
    num_parts: int
    last_part_size: int
    already_exists: bool = False


class PartUrlRequest(CamelModel):
    s3_key: str  # S3オブジェクトキー
    upload_id: str
    num_parts: int


class PresignedPartUrl(CamelModel):
    part_number: int
    url: str


class PartUrlResponse(CamelModel):
    success: bool
    urls: List[PresignedPartUrl]
    expires_in: int
    message: str


class UploadPart(BaseModel):
    """S3マルチパートのパーツ情報（AWS命名規則に準拠）"""

    PartNumber: int
    ETag: str


class CompleteMultipartRequest(CamelModel):
    s3_key: str  # S3オブジェクトキー
    upload_id: str
    parts: List[UploadPart]
    lecture_key: Optional[str] = None  # 自動HLS変換用


class CompleteMultipartResponse(CamelModel):
    success: bool
    s3_key: str  # S3オブジェクトキー
    location: str
    etag: str
    file_size: int
    display_filename: str
    message: str
    video_processing_started: Optional[bool] = None


class AbortMultipartRequest(CamelModel):
    s3_key: str  # S3オブジェクトキー
    upload_id: str


class MultipartUploadListResponse(CamelModel):
    success: bool
    uploads: List[Dict[str, Any]]
    count: int
    message: str
