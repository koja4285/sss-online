from typing import Any, Dict, List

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


class CompleteMultipartResponse(CamelModel):
    success: bool
    s3_key: str  # S3オブジェクトキー
    location: str
    etag: str
    file_size: int
    display_filename: str
    message: str


class AbortMultipartRequest(CamelModel):
    s3_key: str  # S3オブジェクトキー
    upload_id: str


class DocumentUploadResponse(CamelModel):
    success: bool
    filename: str
    s3_key: str
    s3_url: str
    file_size: int
    display_filename: str
    message: str


class LocalUploadResponse(CamelModel):
    filename: str  # アップロード時の元ファイル名
    url: str  # 保存ファイル名。lecture.url に保存し、storage_type を LOCAL にする
    file_size: int
    message: str


class MultipartUploadListResponse(CamelModel):
    success: bool
    uploads: List[Dict[str, Any]]
    count: int
    message: str
