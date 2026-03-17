"""
Unit tests for S3MultipartService
"""

from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError
from services.s3_multipart_service import S3MultipartService


class TestS3MultipartService:
    """Test cases for S3MultipartService class"""

    @pytest.fixture
    def mock_s3_client(self) -> Mock:
        """Mock S3 client"""
        mock_client = Mock()
        return mock_client

    @pytest.fixture
    def multipart_service(self, mock_s3_client) -> S3MultipartService:
        """S3MultipartService instance with mocked client"""
        with patch(
            "services.s3_multipart_service.boto3.client", return_value=mock_s3_client
        ):
            with patch("services.s3_multipart_service.settings") as mock_settings:
                mock_settings.aws_access_key_id = "test-key"
                mock_settings.aws_secret_access_key = "test-secret"
                mock_settings.aws_region = "us-east-1"
                mock_settings.aws_s3_bucket_name = "test-bucket"
                mock_settings.multipart_min_part_size_mb = 5
                mock_settings.multipart_max_parts = 1000

                service = S3MultipartService()
                service.s3_client = mock_s3_client
                service.bucket_name = "test-bucket"
                return service

    def test_create_multipart_upload_success(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test successful multipart upload initialization"""
        expected_upload_id = "UPLOAD123ABC"
        mock_s3_client.create_multipart_upload.return_value = {
            "UploadId": expected_upload_id
        }

        result = multipart_service.create_multipart_upload(
            key="videos/test.mp4", content_type="video/mp4"
        )

        assert result["upload_id"] == expected_upload_id
        assert result["key"] == "videos/test.mp4"
        mock_s3_client.create_multipart_upload.assert_called_once_with(
            Bucket="test-bucket", Key="videos/test.mp4", ContentType="video/mp4"
        )

    def test_create_multipart_upload_error(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test multipart upload initialization with error"""
        mock_s3_client.create_multipart_upload.side_effect = ClientError(
            error_response={"Error": {"Code": "NoSuchBucket"}},
            operation_name="CreateMultipartUpload",
        )

        with pytest.raises(Exception) as exc_info:
            multipart_service.create_multipart_upload("videos/test.mp4")

        assert "マルチパートアップロードの開始に失敗" in str(exc_info.value)

    def test_generate_presigned_upload_part_urls_success(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test successful presigned URL generation for upload parts"""
        mock_s3_client.generate_presigned_url.side_effect = [
            "https://bucket.s3.amazonaws.com/part1?signature=abc",
            "https://bucket.s3.amazonaws.com/part2?signature=def",
            "https://bucket.s3.amazonaws.com/part3?signature=ghi",
        ]

        result = multipart_service.generate_presigned_upload_part_urls(
            s3_object_key="videos/test.mp4",
            upload_id="UPLOAD123",
            num_parts=3,
            expires_in=3600,
        )

        assert len(result) == 3
        assert result[0]["part_number"] == 1
        assert result[1]["part_number"] == 2
        assert result[2]["part_number"] == 3
        assert "signature=abc" in result[0]["url"]
        assert mock_s3_client.generate_presigned_url.call_count == 3

    def test_generate_presigned_upload_part_urls_single_part(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test presigned URL generation for single part"""
        mock_s3_client.generate_presigned_url.return_value = "https://presigned-url.com"

        result = multipart_service.generate_presigned_upload_part_urls(
            s3_object_key="videos/small.mp4", upload_id="UPLOAD456", num_parts=1
        )

        assert len(result) == 1
        assert result[0]["part_number"] == 1
        mock_s3_client.generate_presigned_url.assert_called_once()

    def test_generate_presigned_upload_part_urls_error(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test presigned URL generation with error"""
        mock_s3_client.generate_presigned_url.side_effect = ClientError(
            error_response={"Error": {"Code": "InvalidRequest"}},
            operation_name="GeneratePresignedUrl",
        )

        with pytest.raises(Exception) as exc_info:
            multipart_service.generate_presigned_upload_part_urls(
                s3_object_key="videos/test.mp4", upload_id="UPLOAD123", num_parts=2
            )

        assert "マルチパートアップロードの署名付きURLの生成に失敗" in str(
            exc_info.value
        )

    def test_complete_multipart_upload_success(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test successful multipart upload completion"""
        parts = [
            {"PartNumber": 1, "ETag": "abc123"},
            {"PartNumber": 2, "ETag": "def456"},
        ]

        mock_s3_client.complete_multipart_upload.return_value = {
            "Location": "https://bucket.s3.amazonaws.com/videos/test.mp4",
            "ETag": '"final-etag"',
        }

        result = multipart_service.complete_multipart_upload(
            s3_object_key="videos/test.mp4", upload_id="UPLOAD123", parts=parts
        )

        assert result["key"] == "videos/test.mp4"
        assert result["location"] == "https://bucket.s3.amazonaws.com/videos/test.mp4"
        assert result["etag"] == '"final-etag"'
        mock_s3_client.complete_multipart_upload.assert_called_once()

    def test_complete_multipart_upload_etag_formatting(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test ETag formatting in multipart upload completion"""
        # Test with ETags missing quotes
        parts = [
            {"PartNumber": 1, "ETag": "abc123"},  # No quotes
            {"PartNumber": 2, "ETag": '"def456"'},  # Already quoted
        ]

        mock_s3_client.complete_multipart_upload.return_value = {
            "Location": "https://bucket.s3.amazonaws.com/videos/test.mp4",
            "ETag": '"final-etag"',
        }

        multipart_service.complete_multipart_upload(
            s3_object_key="videos/test.mp4", upload_id="UPLOAD123", parts=parts
        )

        # Verify the call was made with properly formatted ETags
        call_args = mock_s3_client.complete_multipart_upload.call_args
        formatted_parts = call_args[1]["MultipartUpload"]["Parts"]

        # All ETags should be properly quoted
        for part in formatted_parts:
            assert part["ETag"].startswith('"')
            assert part["ETag"].endswith('"')

    def test_complete_multipart_upload_error(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test multipart upload completion with error"""
        mock_s3_client.complete_multipart_upload.side_effect = ClientError(
            error_response={"Error": {"Code": "InvalidPart"}},
            operation_name="CompleteMultipartUpload",
        )

        parts = [{"PartNumber": 1, "ETag": "abc123"}]

        with pytest.raises(Exception) as exc_info:
            multipart_service.complete_multipart_upload(
                s3_object_key="videos/test.mp4", upload_id="UPLOAD123", parts=parts
            )

        assert "マルチパートアップロードの完了に失敗" in str(exc_info.value)

    def test_abort_multipart_upload_success(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test successful multipart upload abortion"""
        mock_s3_client.abort_multipart_upload.return_value = {}

        result = multipart_service.abort_multipart_upload(
            s3_object_key="videos/test.mp4", upload_id="UPLOAD123"
        )

        assert "message" in result
        assert "中断しました" in result["message"]
        mock_s3_client.abort_multipart_upload.assert_called_once_with(
            Bucket="test-bucket", Key="videos/test.mp4", UploadId="UPLOAD123"
        )

    def test_abort_multipart_upload_error(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test multipart upload abortion with error"""
        mock_s3_client.abort_multipart_upload.side_effect = ClientError(
            error_response={"Error": {"Code": "NoSuchUpload"}},
            operation_name="AbortMultipartUpload",
        )

        with pytest.raises(Exception) as exc_info:
            multipart_service.abort_multipart_upload(
                s3_object_key="videos/test.mp4", upload_id="INVALID"
            )

        assert "マルチパートアップロードの中断に失敗" in str(exc_info.value)

    def test_list_multipart_uploads_success(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test successful listing of multipart uploads"""
        from datetime import datetime

        mock_s3_client.list_multipart_uploads.return_value = {
            "Uploads": [
                {
                    "Key": "videos/test1.mp4",
                    "UploadId": "UPLOAD123",
                    "Initiated": datetime(2025, 12, 30, 10, 0, 0),
                },
                {
                    "Key": "videos/test2.mp4",
                    "UploadId": "UPLOAD456",
                    "Initiated": datetime(2025, 12, 30, 11, 0, 0),
                },
            ]
        }

        result = multipart_service.list_multipart_uploads(prefix="videos/")

        assert len(result) == 2
        assert result[0]["key"] == "videos/test1.mp4"
        assert result[0]["upload_id"] == "UPLOAD123"
        assert result[1]["key"] == "videos/test2.mp4"
        assert result[1]["upload_id"] == "UPLOAD456"
        mock_s3_client.list_multipart_uploads.assert_called_once_with(
            Bucket="test-bucket", Prefix="videos/"
        )

    def test_list_multipart_uploads_empty(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test listing multipart uploads with no results"""
        mock_s3_client.list_multipart_uploads.return_value = {}

        result = multipart_service.list_multipart_uploads()

        assert len(result) == 0

    def test_list_multipart_uploads_error(
        self, multipart_service: S3MultipartService, mock_s3_client: Mock
    ):
        """Test listing multipart uploads with error"""
        mock_s3_client.list_multipart_uploads.side_effect = ClientError(
            error_response={"Error": {"Code": "AccessDenied"}},
            operation_name="ListMultipartUploads",
        )

        with pytest.raises(Exception) as exc_info:
            multipart_service.list_multipart_uploads()

        assert "マルチパートアップロード一覧の取得に失敗" in str(exc_info.value)

    def test_calculate_part_size_small_file(
        self, multipart_service: S3MultipartService
    ):
        """Test part size calculation for small file (< 500MB)"""
        file_size = 100 * 1024 * 1024  # 100MB

        result = multipart_service.calculate_part_size(file_size)

        assert result["part_size"] == 10 * 1024 * 1024  # 10MB
        assert result["num_parts"] == 10
        assert result["last_part_size"] > 0

    def test_calculate_part_size_medium_file(
        self, multipart_service: S3MultipartService
    ):
        """Test part size calculation for medium file (500MB - 2GB)"""
        file_size = 1 * 1024 * 1024 * 1024  # 1GB

        result = multipart_service.calculate_part_size(file_size)

        assert result["part_size"] == 50 * 1024 * 1024  # 50MB
        assert result["num_parts"] > 0
        assert result["last_part_size"] > 0

    def test_calculate_part_size_large_file(
        self, multipart_service: S3MultipartService
    ):
        """Test part size calculation for large file (2GB - 5GB)"""
        file_size = 3 * 1024 * 1024 * 1024  # 3GB

        result = multipart_service.calculate_part_size(file_size)

        assert result["part_size"] == 100 * 1024 * 1024  # 100MB
        assert result["num_parts"] > 0
        assert result["last_part_size"] > 0

    def test_calculate_part_size_very_large_file(
        self, multipart_service: S3MultipartService
    ):
        """Test part size calculation for very large file (> 5GB)"""
        file_size = 10 * 1024 * 1024 * 1024  # 10GB

        result = multipart_service.calculate_part_size(file_size)

        assert result["part_size"] == 200 * 1024 * 1024  # 200MB
        assert result["num_parts"] > 0
        assert result["num_parts"] <= 1000  # Configured max parts limit
        assert result["last_part_size"] > 0

    def test_calculate_part_size_minimum_part_size(
        self, multipart_service: S3MultipartService
    ):
        """Test that minimum part size (5MB) is enforced"""
        file_size = 10 * 1024 * 1024  # 10MB

        result = multipart_service.calculate_part_size(file_size)

        assert result["part_size"] >= 5 * 1024 * 1024  # Minimum 5MB

    def test_calculate_part_size_max_parts_limit(
        self, multipart_service: S3MultipartService
    ):
        """Test that maximum parts limit (1000) from config is respected"""
        # Very large file that would exceed default 1000 parts
        file_size = 100 * 1024 * 1024 * 1024  # 100GB

        result = multipart_service.calculate_part_size(file_size)

        assert result["num_parts"] <= 1000  # Configured limit (not S3's 10,000)

    def test_calculate_part_size_last_part_calculation(
        self, multipart_service: S3MultipartService
    ):
        """Test correct calculation of last part size"""
        file_size = 155 * 1024 * 1024  # 155MB

        result = multipart_service.calculate_part_size(file_size)

        # Verify: (part_size * (num_parts - 1)) + last_part_size == file_size
        calculated_size = (
            result["part_size"] * (result["num_parts"] - 1) + result["last_part_size"]
        )
        assert calculated_size == file_size

    def test_calculate_part_size_exact_multiple(
        self, multipart_service: S3MultipartService
    ):
        """Test part size calculation when file size is exact multiple of part size"""
        file_size = 100 * 1024 * 1024  # 100MB (exact multiple of 10MB)

        result = multipart_service.calculate_part_size(file_size)

        assert result["num_parts"] == 10
        assert result["last_part_size"] == 10 * 1024 * 1024  # Same as part_size
