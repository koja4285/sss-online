from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_host: str
    db_port: int
    database_url: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: str
    default_password: str

    # Required AWS credentials
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_s3_bucket_name: str

    # Optional AWS configuration with sensible defaults
    aws_region: str = "us-east-1"
    s3_video_prefix: str = "videos"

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

    # Optional AWS CloudFront configuration (Week 3)
    cloudfront_domain_name: Optional[str] = (
        None  # CloudFront domain (e.g., d123456.cloudfront.net)
    )
    cloudfront_key_pair_id: Optional[str] = None  # CloudFront Key Pair ID
    cloudfront_private_key_path: Optional[str] = (
        None  # Path to CloudFront private key file
    )

    class Config:
        env_file = ".env"
        extra = "allow"  # 追加のフィールドを許可


settings = Settings()  # pyright: ignore[reportCallIssue]
