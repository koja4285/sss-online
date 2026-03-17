import logging
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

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
            self.supported_extensions = [
                ext.strip().lower()
                for ext in settings.supported_video_extensions.split(",")
            ]
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise
        except Exception as e:
            logger.error(f"Error initializing S3 service: {e}")
            raise

    def validate_file_extension(self, filename: str) -> str:
        """ファイル拡張子を検証し、対応する拡張子を返す。未対応の場合はValueErrorを発生させる"""
        if "." not in filename:
            raise ValueError(
                f"ファイル拡張子がありません: {filename} "
                f"(対応形式: {', '.join('.' + ext for ext in self.supported_extensions)})"
            )

        file_extension = filename.rsplit(".", 1)[-1].lower()
        if file_extension not in self.supported_extensions:
            raise ValueError(
                f"未対応のファイル形式です: .{file_extension} "
                f"(対応形式: {', '.join('.' + ext for ext in self.supported_extensions)})"
            )
        return file_extension

    def generate_unique_filename(
        self, original_filename: str, course_id: int, lecture_id: int
    ) -> str:
        """Generate a unique filename for the video file using original name + collision prevention"""
        file_extension = self.validate_file_extension(original_filename)

        # Extract filename without extension
        if "." in original_filename:
            name_part = ".".join(original_filename.split(".")[:-1])
        else:
            name_part = original_filename

        # Clean the filename (remove special characters, spaces)
        clean_name = "".join(
            c for c in name_part if c.isalnum() or c in (" ", "-", "_")
        ).rstrip()
        clean_name = clean_name.replace(" ", "_")

        # Add a short unique suffix to prevent collisions
        unique_suffix = str(uuid.uuid4())[:6]

        # Final filename: original_name_unique_suffix.extension
        final_filename = f"{clean_name}_{unique_suffix}.{file_extension}"

        return f"{self.video_prefix}/course_{course_id}/lecture_{lecture_id}/{final_filename}"

    async def upload_video(
        self,
        file_content: bytes,
        original_filename: str,
        course_id: int,
        lecture_id: int,
    ) -> Dict[str, Any]:
        """Upload video file to S3"""
        try:
            s3_key = self.generate_unique_filename(
                original_filename, course_id, lecture_id
            )

            # Upload file to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=file_content,
                ContentType="video/mp4",  # You might want to detect this dynamically
                Metadata={
                    "original_filename": original_filename,
                    "course_id": str(course_id),
                    "lecture_id": str(lecture_id),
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
        except ValueError as e:
            logger.warning(f"Invalid file extension: {e}")
            return {"success": False, "error": str(e)}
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

    def delete_video(self, s3_key: str) -> bool:
        """Delete a video file from S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError as e:
            logger.error(f"Error deleting from S3: {e}")
            return False

    def get_video_metadata(self, s3_key: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a video file"""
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
            # Extract just the filename from the S3 key
            filename = s3_key.split("/")[-1]

            # Remove the unique suffix to get the original name
            if "_" in filename and "." in filename:
                name_part, extension = filename.rsplit(".", 1)
                parts = name_part.split("_")
                # Remove the last part only if it's exactly 6 characters (our unique suffix)
                if len(parts) > 1 and len(parts[-1]) == 6:
                    original_name = "_".join(parts[:-1])
                    return f"{original_name}.{extension}"

            return filename
        except Exception:
            return s3_key.split("/")[-1]  # Fallback to full filename


# Global instance
s3_service = S3Service()
