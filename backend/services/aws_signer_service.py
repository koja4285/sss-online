"""
AWS Signature V4 Service for CloudFront CDN delivery

Uses AWS IAM credentials to sign requests for CloudFront with OAC (Origin Access Control).
More secure than CloudFront Key Pairs - ties to AWS account identity.
"""

import logging
from typing import Optional, Dict
from datetime import datetime, timedelta, timezone
import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from config import settings

logger = logging.getLogger(__name__)


class AwsSignerService:
    """
    AWS Signature V4 signing service for CloudFront URLs

    This service signs URLs using AWS IAM credentials (Access Key + Secret Key).
    The signature is placed in HTTP headers, making it suitable for:
    - CloudFront with OAC (Origin Access Control)
    - Secure, account-tied access
    - Time-limited access (signatures expire based on timestamp)
    """

    def __init__(self):
        """Initialize the signer with AWS credentials"""
        self.cloudfront_domain = settings.cloudfront_domain_name
        self.region = settings.aws_region

        # Create a boto3 session (uses credentials from config)
        self.session = boto3.Session(
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=self.region,
        )

        logger.info(f"AWS Signer Service initialized for region: {self.region}")

    def generate_signed_url(
        self,
        s3_key: str,
        expires_in_seconds: int = 3600,  # 1 hour default
    ) -> Optional[str]:
        """
        Generate a CloudFront URL signed with AWS Signature V4

        Args:
            s3_key: S3 object key (e.g., "processed/course_1/lecture_1/hls/master.m3u8")
            expires_in_seconds: URL validity duration in seconds (default 3600 = 1 hour)

        Returns:
            Signed CloudFront URL with authentication, or None if signing fails
        """
        if not self.cloudfront_domain:
            logger.error("CloudFront domain not configured")
            return None

        try:
            # Build CloudFront URL
            url = f"https://{self.cloudfront_domain}/{s3_key}"

            # Create request object (we're not actually sending it, just using it for signing)
            request = AWSRequest(method="GET", url=url)

            # Get credentials
            credentials = self.session.get_credentials()

            # Add authorization headers using Signature V4
            signer = SigV4Auth(credentials, "cloudfront", self.region)
            signer.add_auth(request)

            # Extract the signed headers
            # The signed URL includes the Authorization header and other auth headers
            auth_header = dict(request.headers).get("Authorization")
            amz_date = dict(request.headers).get("X-Amz-Date")

            if not auth_header or not amz_date:
                logger.error("Failed to generate authorization headers")
                return None

            # For CloudFront with Signature V4, we can:
            # Option 1: Return the headers separately (for programmatic use)
            # Option 2: Include auth headers in the URL as query parameters
            # We'll use Option 2 for simplicity (CloudFront supports both)

            # Extract individual components from Authorization header
            # Format: AWS4-HMAC-SHA256 Credential=..., SignedHeaders=..., Signature=...

            # Build URL with query parameters (alternative to headers)
            signed_url = self._build_signed_url_with_headers(
                url, request.headers, expires_in_seconds
            )

            logger.info(f"Signed URL generated for {s3_key}")
            return signed_url

        except Exception as e:
            logger.error(f"Failed to generate signed URL: {e}")
            return None

    def _build_signed_url_with_headers(
        self, url: str, headers: Dict, expires_in_seconds: int
    ) -> str:
        """
        Build a signed URL including auth headers as query parameters

        This is an alternative approach for CloudFront Signature V4.
        Instead of using headers, we include them as query parameters.
        """
        # For Signature V4, the recommended approach is to use HTTP headers
        # However, for URL-based sharing, we can use presigned URLs

        # Extract the authorization header
        auth_header = headers.get("Authorization", "")
        amz_date = headers.get("X-Amz-Date", "")

        # Build query string with auth parameters
        query_params = []

        if auth_header:
            query_params.append(f"X-Amz-Authorization={auth_header}")

        if amz_date:
            query_params.append(f"X-Amz-Date={amz_date}")

        # Add expiration (must be in signature, so we use the X-Amz-Date timestamp)
        query_params.append(f"X-Amz-Expires={expires_in_seconds}")

        # Join parameters
        query_string = "&".join(query_params)

        return f"{url}?{query_string}" if query_string else url

    def generate_presigned_url(
        self,
        s3_key: str,
        expires_in_seconds: int = 3600,
    ) -> Optional[str]:
        """
        Generate a presigned URL using boto3's built-in presigning.

        This is the recommended approach for CloudFront + S3 with OAC.
        Creates a URL that expires after the specified time.

        Args:
            s3_key: S3 object key
            expires_in_seconds: URL validity duration

        Returns:
            Presigned URL valid for the specified duration
        """
        try:
            # Create S3 client
            s3_client = self.session.client("s3", region_name=self.region)

            # Generate presigned URL for S3 (not for CloudFront directly)
            # CloudFront will forward this to S3
            presigned_url = s3_client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": settings.aws_s3_bucket_name,
                    "Key": s3_key,
                },
                ExpiresIn=expires_in_seconds,
            )

            # Replace S3 domain with CloudFront domain
            # The presigned URL from boto3 uses various S3 domain formats:
            #   - https://bucket.s3.amazonaws.com/key
            #   - https://bucket.s3.region.amazonaws.com/key
            #   - https://s3.region.amazonaws.com/bucket/key

            # Replace with CloudFront domain
            presigned_url = presigned_url.replace(
                f"{settings.aws_s3_bucket_name}.s3.{self.region}.amazonaws.com",
                self.cloudfront_domain,
            )

            # Also try the alternative format (without region)
            presigned_url = presigned_url.replace(
                f"{settings.aws_s3_bucket_name}.s3.amazonaws.com",
                self.cloudfront_domain,
            )

            logger.info(
                f"Presigned URL generated for {s3_key} (expires in {expires_in_seconds}s)"
            )
            return presigned_url

        except Exception as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            return None

    def generate_master_playlist_url(
        self,
        course_id: int,
        lecture_id: int,
        master_playlist_filename: str,
        expires_in_seconds: int = 3600,
    ) -> Optional[str]:
        """
        Generate signed URL for HLS master playlist

        Args:
            course_id: Course ID
            lecture_id: Lecture ID
            master_playlist_filename: Master playlist filename
            expires_in_seconds: URL validity duration

        Returns:
            Signed CloudFront URL for the master playlist
        """
        s3_key = f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/hls/{master_playlist_filename}"
        return self.generate_presigned_url(s3_key, expires_in_seconds)

    def generate_thumbnail_url(
        self,
        course_id: int,
        lecture_id: int,
        expires_in_seconds: int = 86400,  # 24 hours
    ) -> Optional[str]:
        """
        Generate signed URL for thumbnail

        Args:
            course_id: Course ID
            lecture_id: Lecture ID
            expires_in_seconds: URL validity duration (default 24 hours)

        Returns:
            Signed CloudFront URL for the thumbnail directory
        """
        s3_key = f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/thumbnails"
        return self.generate_presigned_url(s3_key, expires_in_seconds)


# Singleton instance
aws_signer_service = AwsSignerService()
