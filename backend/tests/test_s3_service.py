"""
Unit tests for S3Service
"""

from datetime import datetime
from unittest.mock import MagicMock, Mock, patch

import pytest
from botocore.exceptions import ClientError, NoCredentialsError
from services.s3_service import S3Service


class TestS3Service:
    """Test cases for S3Service class"""

    @pytest.fixture
    def mock_s3_client(self) -> Mock:
        """Mock S3 client"""
        mock_client = Mock()
        return mock_client

    @pytest.fixture
    def s3_service(self, mock_s3_client) -> S3Service:
        """S3Service instance with mocked client"""
        with patch("services.s3_service.boto3.client", return_value=mock_s3_client):
            with patch("services.s3_service.settings") as mock_settings:
                mock_settings.aws_s3_bucket_name = "test-bucket"
                mock_settings.aws_region = "us-east-1"
                mock_settings.aws_access_key_id = "test-key"
                mock_settings.aws_secret_access_key = "test-secret"
                mock_settings.s3_video_prefix = "videos"

                service = S3Service()
                service.s3_client = mock_s3_client
                return service

    def test_generate_s3_key(self, s3_service: S3Service):
        """Test S3 key generation (deterministic, no UUID)"""
        # Test basic filename
        key = s3_service.generate_s3_key("lecture_intro.mp4", 1, "videos")
        assert key == "videos/course_1/lecture_intro.mp4"

        # Test filename with spaces
        key = s3_service.generate_s3_key("Introduction to Python.mp4", 2, "videos")
        assert key == "videos/course_2/Introduction_to_Python.mp4"

        # Test with different prefix
        key = s3_service.generate_s3_key("report.pdf", 1, "documents")
        assert key == "documents/course_1/report.pdf"

    def test_generate_s3_key_deterministic(self, s3_service: S3Service):
        """Test that same inputs always produce the same key"""
        key1 = s3_service.generate_s3_key("test.mp4", 1, "videos")
        key2 = s3_service.generate_s3_key("test.mp4", 1, "videos")

        assert key1 == key2

    @pytest.mark.asyncio
    async def test_upload_file_success(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test successful file upload"""
        # Mock successful S3 upload
        mock_s3_client.put_object.return_value = {}
        # Mock head_object to raise 404 (file does not exist yet)
        mock_s3_client.head_object.side_effect = ClientError(
            error_response={"Error": {"Code": "404"}},
            operation_name="HeadObject",
        )

        result = await s3_service.upload_file(
            file_content=b"test content",
            original_filename="test.mp4",
            course_id=1,
            prefix="videos",
        )

        assert result["success"] is True
        assert "s3_key" in result
        assert "s3_url" in result
        assert result["file_size"] == 12  # len(b"test content")

        # Verify S3 client was called correctly
        mock_s3_client.put_object.assert_called_once()
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]["Bucket"] == "test-bucket"
        assert call_args[1]["Key"].startswith("videos/course_1/")
        assert call_args[1]["Body"] == b"test content"

    @pytest.mark.asyncio
    async def test_upload_file_already_exists(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test upload returns already_exists when file is in S3"""
        mock_s3_client.head_object.return_value = {}  # file exists

        result = await s3_service.upload_file(
            file_content=b"test content",
            original_filename="test.mp4",
            course_id=1,
            prefix="videos",
        )

        assert result["success"] is True
        assert result["already_exists"] is True
        mock_s3_client.put_object.assert_not_called()

    @pytest.mark.asyncio
    async def test_upload_file_s3_error(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test file upload with S3 error"""
        # Mock head_object to raise 404 (file does not exist)
        mock_s3_client.head_object.side_effect = ClientError(
            error_response={"Error": {"Code": "404"}},
            operation_name="HeadObject",
        )
        # Mock S3 error on put
        mock_s3_client.put_object.side_effect = ClientError(
            error_response={"Error": {"Code": "NoSuchBucket"}},
            operation_name="PutObject",
        )

        result = await s3_service.upload_file(
            file_content=b"test content",
            original_filename="test.mp4",
            course_id=1,
            prefix="videos",
        )

        assert result["success"] is False
        assert "error" in result
        assert "S3 upload failed" in result["error"]

    @pytest.mark.asyncio
    async def test_upload_file_dynamic_content_type(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test that upload_file detects content type dynamically"""
        mock_s3_client.put_object.return_value = {}
        mock_s3_client.head_object.side_effect = ClientError(
            error_response={"Error": {"Code": "404"}},
            operation_name="HeadObject",
        )

        # Upload a PDF file
        result = await s3_service.upload_file(
            file_content=b"pdf content",
            original_filename="report.pdf",
            course_id=1,
            prefix="documents",
        )

        assert result["success"] is True
        call_args = mock_s3_client.put_object.call_args
        assert call_args[1]["ContentType"] == "application/pdf"
        assert call_args[1]["Key"].startswith("documents/course_1/")

    def test_generate_presigned_url_success(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test successful presigned URL generation"""
        expected_url = "https://test-bucket.s3.us-east-1.amazonaws.com/videos/test.mp4?signature=abc123"
        mock_s3_client.generate_presigned_url.return_value = expected_url

        result = s3_service.generate_presigned_url("videos/test.mp4", 3600)

        assert result == expected_url
        mock_s3_client.generate_presigned_url.assert_called_once_with(
            "get_object",
            Params={"Bucket": "test-bucket", "Key": "videos/test.mp4"},
            ExpiresIn=3600,
        )

    def test_generate_presigned_url_error(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test presigned URL generation with error"""
        mock_s3_client.generate_presigned_url.side_effect = ClientError(
            error_response={"Error": {"Code": "NoSuchKey"}},
            operation_name="GeneratePresignedUrl",
        )

        result = s3_service.generate_presigned_url("videos/nonexistent.mp4")

        assert result is None

    def test_delete_file_success(self, s3_service: S3Service, mock_s3_client: Mock):
        """Test successful file deletion"""
        mock_s3_client.delete_object.return_value = {}

        result = s3_service.delete_file("videos/test.mp4")

        assert result is True
        mock_s3_client.delete_object.assert_called_once_with(
            Bucket="test-bucket", Key="videos/test.mp4"
        )

    def test_delete_file_error(self, s3_service: S3Service, mock_s3_client: Mock):
        """Test file deletion with error"""
        mock_s3_client.delete_object.side_effect = ClientError(
            error_response={"Error": {"Code": "NoSuchKey"}},
            operation_name="DeleteObject",
        )

        result = s3_service.delete_file("videos/nonexistent.mp4")

        assert result is False

    def test_get_file_metadata_success(
        self, s3_service: S3Service, mock_s3_client: Mock
    ):
        """Test successful metadata retrieval"""
        mock_response = {
            "ContentLength": 1024,
            "ContentType": "video/mp4",
            "LastModified": datetime.now(),
            "Metadata": {"course_id": "1", "lecture_id": "1"},
        }
        mock_s3_client.head_object.return_value = mock_response

        result = s3_service.get_file_metadata("videos/test.mp4")

        assert result is not None
        assert result["content_length"] == 1024
        assert result["content_type"] == "video/mp4"
        assert result["metadata"]["course_id"] == "1"

    def test_get_file_metadata_error(self, s3_service: S3Service, mock_s3_client: Mock):
        """Test metadata retrieval with error"""
        mock_s3_client.head_object.side_effect = ClientError(
            error_response={"Error": {"Code": "NoSuchKey"}}, operation_name="HeadObject"
        )

        result = s3_service.get_file_metadata("videos/nonexistent.mp4")

        assert result is None

    def test_get_display_filename(self, s3_service: S3Service):
        """Test display filename extraction"""
        # Test standard key
        s3_key = "videos/course_1/lecture_intro.mp4"
        display_name = s3_service.get_display_filename(s3_key)
        assert display_name == "lecture_intro.mp4"

        # Test with underscores in name
        s3_key = "videos/course_1/my_lecture_video.mp4"
        display_name = s3_service.get_display_filename(s3_key)
        assert display_name == "my_lecture_video.mp4"

        # Test simple name
        s3_key = "videos/course_1/lecture.mp4"
        display_name = s3_service.get_display_filename(s3_key)
        assert display_name == "lecture.mp4"

    def test_s3_service_initialization_error(self):
        """Test S3Service initialization with credentials error"""
        with patch("services.s3_service.boto3.client") as mock_boto3:
            mock_boto3.side_effect = NoCredentialsError()

            with pytest.raises(NoCredentialsError):
                S3Service()

    def test_generate_s3_key_no_extension(self, s3_service: S3Service):
        """Test that files without extension raise ValueError"""
        with pytest.raises(ValueError, match="ファイル拡張子がありません"):
            s3_service.generate_s3_key("video", 1, "videos")
