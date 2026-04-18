import logging
import mimetypes
from datetime import datetime
from typing import Any, Dict, Optional
from urllib.parse import quote

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from config import settings

logger = logging.getLogger(__name__)


class S3Service:
    def __init__(self):
        try:
            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
            self.bucket_name = settings.aws_s3_bucket_name
            self.video_prefix = settings.s3_video_prefix
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise
        except Exception as e:
            logger.error(f"Error initializing S3 service: {e}")
            raise

    def generate_s3_key(
        self, original_filename: str, course_id: int, prefix: str
    ) -> str:
        """S3オブジェクトキーを生成する"""
        if "." not in original_filename:
            raise ValueError(f"ファイル拡張子がありません: {original_filename}")

        file_extension = original_filename.rsplit(".", 1)[-1].lower()

        # Extract filename without extension
        name_part = ".".join(original_filename.split(".")[:-1])

        # Clean the filename (remove special characters, spaces)
        clean_name = "".join(
            c for c in name_part if c.isalnum() or c in (" ", "-", "_")
        ).rstrip()
        clean_name = clean_name.replace(" ", "_")

        return f"{prefix}/course_{course_id}/{clean_name}.{file_extension}"

    def check_file_exists(self, s3_key: str) -> bool:
        """S3上に同名ファイルが存在するか確認する（重複アップロード防止用）"""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise

    async def upload_file(
        self,
        file_content: bytes,
        original_filename: str,
        course_id: int,
        prefix: str,
    ) -> Dict[str, Any]:
        """Upload file to S3"""
        try:
            s3_key = self.generate_s3_key(original_filename, course_id, prefix)

            # 重複チェック
            if self.check_file_exists(s3_key):
                s3_url = f"https://{self.bucket_name}.s3.{settings.aws_region}.amazonaws.com/{s3_key}"
                return {
                    "success": True,
                    "s3_key": s3_key,
                    "s3_url": s3_url,
                    "bucket_name": self.bucket_name,
                    "file_size": len(file_content),
                    "display_filename": self.get_display_filename(s3_key),
                    "already_exists": True,
                }

            # Content-Typeをファイル名から推定
            content_type, _ = mimetypes.guess_type(original_filename)
            if not content_type:
                content_type = "application/octet-stream"

            # Upload file to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content,
                ContentType=content_type,
                Metadata={
                    "original_filename": quote(original_filename),
                    "course_id": str(course_id),
                    "upload_date": datetime.now().isoformat(),
                },
            )

            # Generate the S3 URL
            s3_url = f"https://{self.bucket_name}.s3.{settings.aws_region}.amazonaws.com/{s3_key}"

            return {
                "success": True,
                "s3_key": s3_key,
                "s3_url": s3_url,
                "bucket_name": self.bucket_name,
                "file_size": len(file_content),
                "display_filename": self.get_display_filename(s3_key),
            }

        except ClientError as e:
            logger.error(f"Error uploading to S3: {e}")
            return {"success": False, "error": f"S3 upload failed: {str(e)}"}
        except Exception as e:
            logger.error(f"Unexpected error during S3 upload: {e}")
            return {"success": False, "error": f"Upload failed: {str(e)}"}

    def generate_presigned_url(
        self, s3_key: str, expiration: int = 3600
    ) -> Optional[str]:
        """Generate a presigned URL for secure video access"""
        try:
            response = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket_name, "Key": s3_key},
                ExpiresIn=expiration,
            )
            return response
        except ClientError as e:
            logger.error(f"Error generating presigned URL: {e}")
            return None

    def delete_file(self, s3_key: str) -> bool:
        """S3上のファイルを削除する"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError as e:
            logger.error(f"Error deleting from S3: {e}")
            return False

    def get_file_metadata(self, s3_key: str) -> Optional[Dict[str, Any]]:
        """ファイルのメタデータを取得する"""
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return {
                "content_length": response.get("ContentLength"),
                "content_type": response.get("ContentType"),
                "last_modified": response.get("LastModified"),
                "metadata": response.get("Metadata", {}),
            }
        except ClientError as e:
            logger.error(f"Error getting video metadata: {e}")
            return None

    def get_display_filename(self, s3_key: str) -> str:
        """Get a human-readable filename from S3 key for display purposes"""
        try:
            return s3_key.split("/")[-1]
        except Exception:
            return s3_key


# Global instance
s3_service = S3Service()
