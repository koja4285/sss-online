from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_host: str
    db_port: int
    database_url: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: str
    default_password: str

    # Required AWS credentials
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_s3_bucket_name: str

    # Optional AWS configuration with sensible defaults
    aws_region: str = "us-east-1"
    s3_video_prefix: str = "videos"
    supported_video_extensions: str  # カンマ区切りで対応拡張子を指定

    # Document upload settings
    supported_document_extensions: (
        str  # カンマ区切りで対応拡張子を指定 (例: pdf,docx,pptx,xlsx)
    )
    s3_document_prefix: str  # S3のドキュメント保存先プレフィックス (例: documents)
    max_document_file_size_mb: int  # ドキュメントの最大ファイルサイズ (MB)

    # Upload limits
    max_upload_file_size_gb: int  # マルチパートアップロードの最大ファイルサイズ (GB)

    # Multipart upload limits
    multipart_min_part_size_mb: int  # S3の最小値は5MB (5未満は無効)
    multipart_max_parts: int  # S3の上限は10,000

    # Optional AWS MediaConvert configuration (can be None if not using video processing)
    mediaconvert_role_arn: Optional[str] = None  # IAM role for MediaConvert
    mediaconvert_queue_arn: Optional[str] = (
        None  # MediaConvert queue ARN (optional, uses default if not specified)
    )
    s3_output_bucket: Optional[str] = (
        None  # Output bucket for processed videos (can use main bucket if not specified)
    )
    s3_output_prefix: str = "processed"  # Prefix for processed videos
    s3_thumbnail_prefix: str = "thumbnails"  # Prefix for thumbnails

    # Local video streaming
    local_upload_dir: str  # ローカルアップロード保存先ディレクトリ (例: uploads)
    local_stream_token_expire_minutes: (
        int  # ストリーミングセッショントークンの有効期間 (分)
    )
    local_stream_chunk_size_kb: int  # 配信時の1回あたりの読み出しサイズ (KB)

    # CORS
    cors_origins: str = "http://localhost:5173"  # カンマ区切りで複数指定可

    # Logging
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL

    # Optional AWS CloudFront configuration (Week 3)
    cloudfront_domain_name: Optional[str] = (
        None  # CloudFront domain (e.g., d123456.cloudfront.net)
    )
    cloudfront_key_pair_id: Optional[str] = None  # CloudFront Key Pair ID
    cloudfront_private_key: Optional[str] = None  # PEM key content
    cloudfront_private_key_path: Optional[str] = (
        None  # Path to CloudFront private key file
    )

    model_config = SettingsConfigDict(env_file=".env", extra="allow")


settings = Settings()  # pyright: ignore[reportCallIssue]
