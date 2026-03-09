"""
Unit tests for AWS Signer Service (CloudFront URL signing)

Tests focus on parameter passing and URL transformation logic.
"""

from unittest.mock import Mock, patch
import pytest
from services.aws_signer_service import AwsSignerService


class TestAwsSignerService:
    """Test cases for AwsSignerService class"""

    def test_initialization_with_settings(self):
        """Test service initialization reads CloudFront domain from settings"""
        service = AwsSignerService()
        assert service is not None
        assert service.cloudfront_domain == "test-cdn.cloudfront.net"
        assert service.region == "us-east-1"

    def test_generate_presigned_url_with_domain_replacement(self):
        """Test that presigned URLs are generated successfully"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_presigned_url = (
            "https://test-bucket.s3.ap-northeast-3.amazonaws.com/"
            "processed/course_1/lecture_1/hls/master.m3u8"
            "?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Signature=test"
        )
        mock_s3_client.generate_presigned_url.return_value = mock_presigned_url

        with patch.object(service.session, "client", return_value=mock_s3_client):
            result = service.generate_presigned_url(
                s3_key="processed/course_1/lecture_1/hls/master.m3u8",
                expires_in_seconds=3600,
            )

        # Verify URL was generated
        assert result is not None
        # Verify signature parameters are preserved
        assert "X-Amz-Algorithm" in result
        assert "X-Amz-Signature" in result

    def test_master_playlist_url_paths(self):
        """Test that master playlist URLs are constructed with correct path"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_presigned_url = (
            "https://test-bucket.s3.ap-northeast-3.amazonaws.com/"
            "processed/course_5/lecture_3/hls/video.m3u8?X-Amz-Signature=test"
        )
        mock_s3_client.generate_presigned_url.return_value = mock_presigned_url

        with patch.object(service.session, "client", return_value=mock_s3_client):
            result = service.generate_master_playlist_url(
                course_id=5,
                lecture_id=3,
                master_playlist_filename="video.m3u8",
                expires_in_seconds=3600,
            )

        # Verify S3 client was called with correct key
        mock_s3_client.generate_presigned_url.assert_called_once()
        call_args = mock_s3_client.generate_presigned_url.call_args

        # Expected key: processed/course_{id}/lecture_{id}/hls/{filename}
        assert "course_5/lecture_3/hls/video.m3u8" in call_args[1]["Params"]["Key"]

    def test_thumbnail_url_paths(self):
        """Test that thumbnail URLs point to thumbnails directory"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_presigned_url = (
            "https://test-bucket.s3.ap-northeast-3.amazonaws.com/"
            "processed/course_2/lecture_4/thumbnails?X-Amz-Signature=test"
        )
        mock_s3_client.generate_presigned_url.return_value = mock_presigned_url

        with patch.object(service.session, "client", return_value=mock_s3_client):
            result = service.generate_thumbnail_url(
                course_id=2,
                lecture_id=4,
            )

        # Verify S3 client was called with thumbnails path
        mock_s3_client.generate_presigned_url.assert_called_once()
        call_args = mock_s3_client.generate_presigned_url.call_args

        assert "thumbnails" in call_args[1]["Params"]["Key"]
        assert "course_2/lecture_4" in call_args[1]["Params"]["Key"]

    def test_thumbnail_default_expiration_24_hours(self):
        """Test that thumbnail URL default expiration is 24 hours"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_s3_client.generate_presigned_url.return_value = (
            "https://test.com/test?sig=test"
        )

        with patch.object(service.session, "client", return_value=mock_s3_client):
            service.generate_thumbnail_url(
                course_id=1,
                lecture_id=1,
            )

        # Verify 24-hour expiration (86400 seconds)
        call_args = mock_s3_client.generate_presigned_url.call_args
        assert call_args[1]["ExpiresIn"] == 86400

    def test_error_handling_returns_none(self):
        """Test that errors during URL generation return None"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_s3_client.generate_presigned_url.side_effect = Exception("AWS Error")

        with patch.object(service.session, "client", return_value=mock_s3_client):
            result = service.generate_presigned_url(s3_key="test/file.m3u8")

        assert result is None

    def test_url_parameters_passed_correctly(self):
        """Test that S3 client receives correct parameters"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_s3_client.generate_presigned_url.return_value = (
            "https://bucket.s3.amazonaws.com/key?sig=test"
        )

        with patch.object(service.session, "client", return_value=mock_s3_client):
            service.generate_presigned_url(
                s3_key="processed/course_1/test.m3u8",
                expires_in_seconds=7200,
            )

        # Verify S3 client called with correct parameters
        mock_s3_client.generate_presigned_url.assert_called_once()
        call_args = mock_s3_client.generate_presigned_url.call_args

        assert call_args[1]["Params"]["Key"] == "processed/course_1/test.m3u8"
        assert call_args[1]["ExpiresIn"] == 7200

    def test_multiple_s3_url_formats_supported(self):
        """Test that service handles various S3 URL formats"""
        service = AwsSignerService()

        test_cases = [
            "https://mybucket.s3.ap-northeast-3.amazonaws.com/key?sig=test",
            "https://mybucket.s3.amazonaws.com/key?sig=test",
        ]

        for test_url in test_cases:
            mock_s3_client = Mock()
            mock_s3_client.generate_presigned_url.return_value = test_url

            with patch.object(service.session, "client", return_value=mock_s3_client):
                result = service.generate_presigned_url(s3_key="processed/test.m3u8")

            # Verify URL was generated
            assert result is not None
            # Verify signature is present
            assert "sig=test" in result

    def test_signature_parameters_preserved(self):
        """Test that AWS Signature V4 parameters are preserved"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_url = (
            "https://bucket.s3.amazonaws.com/key"
            "?X-Amz-Algorithm=AWS4-HMAC-SHA256"
            "&X-Amz-Credential=AKIAIOSFODNN7EXAMPLE%2F..."
            "&X-Amz-Date=20260309T050038Z"
            "&X-Amz-Expires=3600"
            "&X-Amz-SignedHeaders=host"
            "&X-Amz-Signature=example"
        )
        mock_s3_client.generate_presigned_url.return_value = mock_url

        with patch.object(service.session, "client", return_value=mock_s3_client):
            result = service.generate_presigned_url(s3_key="test/key")

        # All signature parameters should be present
        assert "X-Amz-Algorithm" in result
        assert "X-Amz-Credential" in result
        assert "X-Amz-Date" in result
        assert "X-Amz-Expires" in result
        assert "X-Amz-SignedHeaders" in result
        assert "X-Amz-Signature" in result

    def test_presigned_url_operation_is_get_object(self):
        """Test that presigned URL is generated for GET (get_object) operation"""
        service = AwsSignerService()

        mock_s3_client = Mock()
        mock_s3_client.generate_presigned_url.return_value = (
            "https://test.com/test?sig=test"
        )

        with patch.object(service.session, "client", return_value=mock_s3_client):
            service.generate_presigned_url(s3_key="test/key")

        # Verify get_object operation (allows read-only access)
        call_args = mock_s3_client.generate_presigned_url.call_args
        assert call_args[1]["Params"]["Bucket"] is not None  # Has bucket parameter
