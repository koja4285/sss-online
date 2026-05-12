"""
Unit tests for CloudFront Service (CloudFront signed URL generation)

Tests focus on initialization, URL construction, and error handling.
CloudFrontSigner is mocked to avoid needing real RSA keys.
"""

from unittest.mock import ANY, Mock, mock_open, patch

import pytest
import json

from services.cloudfront_service import CloudFrontService


class TestCloudFrontService:
    """Test cases for CloudFrontService class"""

    @pytest.fixture
    def cloudfront_service(self) -> CloudFrontService:
        """CloudFrontService instance with mocked settings (no signer)"""
        with patch("services.cloudfront_service.settings") as mock_settings:
            mock_settings.cloudfront_domain_name = "d123456.cloudfront.net"
            mock_settings.cloudfront_key_pair_id = "KTEST123"
            mock_settings.cloudfront_private_key = None
            mock_settings.cloudfront_private_key_path = None
            mock_settings.s3_output_prefix = "processed"

            service = CloudFrontService()
            return service

    @pytest.fixture
    def cloudfront_service_with_signer(
        self, cloudfront_service: CloudFrontService
    ) -> CloudFrontService:
        """CloudFrontService instance with a mocked signer for URL generation"""
        mock_signer = Mock()
        mock_signer.generate_presigned_url.return_value = (
            f"https://{cloudfront_service.cloudfront_domain}/processed/test.m3u8"
            f"?Policy=eyJ...&Signature=abc123&Key-Pair-Id={cloudfront_service.key_pair_id}"
        )
        cloudfront_service._signer = mock_signer
        return cloudfront_service

    def test_initialization_with_settings(self, cloudfront_service: CloudFrontService):
        """Test service initialization reads CloudFront config from settings"""
        assert cloudfront_service.cloudfront_domain == "d123456.cloudfront.net"
        assert cloudfront_service.key_pair_id == "KTEST123"

    def test_initialization_without_private_key(
        self, cloudfront_service: CloudFrontService
    ):
        """Test service handles missing private key gracefully"""
        assert cloudfront_service._private_key_pem is None
        assert cloudfront_service._signer is None

    def test_initialization_with_valid_private_key(self):
        """Test that _private_key_pem and _signer are correctly initialized when a valid key is provided"""
        fake_pem = b"-----BEGIN RSA PRIVATE KEY-----\nfake_key_data\n-----END RSA PRIVATE KEY-----"

        with patch("services.cloudfront_service.settings") as mock_settings:
            mock_settings.cloudfront_domain_name = "d123456.cloudfront.net"
            mock_settings.cloudfront_key_pair_id = "KTEST123"
            mock_settings.cloudfront_private_key = fake_pem.decode("utf-8")
            mock_settings.cloudfront_private_key_path = "/valid/path/key.pem"

            with patch("os.path.exists", return_value=True):
                with patch("builtins.open", mock_open(read_data=fake_pem)):
                    with patch(
                        "services.cloudfront_service.CloudFrontSigner"
                    ) as mock_cf_signer:
                        mock_cf_signer.return_value = Mock()

                        service = CloudFrontService()

                        assert service._private_key_pem == fake_pem
                        assert service._signer is not None
                        mock_cf_signer.assert_called_once_with("KTEST123", ANY)

    def test_generate_signed_url_without_signer_returns_none(
        self, cloudfront_service: CloudFrontService
    ):
        """Test that URL generation returns None when signer is not initialized"""
        result = cloudfront_service.generate_signed_url("processed/test.m3u8")
        assert result is None

    def test_generate_signed_url_without_domain_returns_none(
        self, cloudfront_service: CloudFrontService
    ):
        """Test that URL generation returns None when domain is not configured"""
        cloudfront_service.cloudfront_domain = None
        cloudfront_service._signer = Mock()
        result = cloudfront_service.generate_signed_url("processed/test.m3u8")
        assert result is None

    def test_generate_signed_url_success(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test successful signed URL generation"""
        result = cloudfront_service_with_signer.generate_signed_url(
            s3_key="processed/test.m3u8",
            expires_in_minutes=60,
        )

        assert result is not None
        assert "d123456.cloudfront.net" in result
        assert "Policy=" in result
        assert "Signature=" in result
        assert f"Key-Pair-Id={cloudfront_service_with_signer.key_pair_id}" in result

    def test_generate_signed_url_constructs_correct_url(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that the URL is constructed with CloudFront domain and S3 key"""
        cloudfront_service_with_signer.generate_signed_url(
            s3_key="processed/course_1/lecture_1/hls/master.m3u8",
            expires_in_minutes=30,
        )

        call_args = (
            cloudfront_service_with_signer._signer.generate_presigned_url.call_args
        )
        expected_url = f"https://{cloudfront_service_with_signer.cloudfront_domain}/processed/course_1/lecture_1/hls/master.m3u8"
        assert call_args[0][0] == expected_url

    def test_master_playlist_url_constructs_correct_key(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that master playlist URL uses correct S3 key path"""
        cloudfront_service_with_signer.generate_master_playlist_url(
            course_id=5,
            lecture_id=3,
            master_playlist_filename="video.m3u8",
            expires_in_minutes=60,
        )

        call_args = (
            cloudfront_service_with_signer._signer.generate_presigned_url.call_args
        )
        called_url = call_args[0][0]
        assert "processed/course_5/lecture_3/hls/video.m3u8" in called_url

    def test_thumbnail_url_constructs_correct_key(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that thumbnail URL uses correct S3 key path"""
        cloudfront_service_with_signer.generate_thumbnail_url(
            course_id=2,
            lecture_id=4,
            thumbnail_filename="thumbnail.jpg",
        )

        call_args = (
            cloudfront_service_with_signer._signer.generate_presigned_url.call_args
        )
        called_url = call_args[0][0]
        assert "processed/course_2/lecture_4/thumbnails/thumbnail.jpg" in called_url

    def test_thumbnail_default_expiration_24_hours(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that thumbnail URL default expiration is 24 hours (1440 minutes)"""
        cloudfront_service_with_signer.generate_thumbnail_url(
            course_id=1,
            lecture_id=1,
            thumbnail_filename="thumb.jpg",
        )

        call_args = (
            cloudfront_service_with_signer._signer.generate_presigned_url.call_args
        )
        assert "date_less_than" in call_args[1]

    def test_error_handling_returns_none(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that errors during URL generation return None"""
        cloudfront_service_with_signer._signer.generate_presigned_url.side_effect = (
            Exception("Signing error")
        )

        result = cloudfront_service_with_signer.generate_signed_url(
            s3_key="test/file.m3u8"
        )
        assert result is None

    def test_private_key_file_not_found(self):
        """Test handling when private key file does not exist"""
        with patch("services.cloudfront_service.settings") as mock_settings:
            mock_settings.cloudfront_domain_name = "d123456.cloudfront.net"
            mock_settings.cloudfront_key_pair_id = "KTEST123"
            mock_settings.cloudfront_private_key = None
            mock_settings.cloudfront_private_key_path = "/nonexistent/path/key.pem"

            service = CloudFrontService()
            assert service._private_key_pem is None
            assert service._signer is None

    # --- generate_hls_signing_params ---

    def test_generate_hls_signing_params_without_signer_returns_none(
        self, cloudfront_service: CloudFrontService
    ):
        """Test that signing params generation returns None when signer is not initialized"""
        result = cloudfront_service.generate_hls_signing_params(
            course_id=1,
            lecture_id=1,
            master_playlist_filename="master.m3u8",
        )
        assert result is None

    def test_generate_hls_signing_params_without_domain_returns_none(
        self, cloudfront_service: CloudFrontService
    ):
        """Test that signing params generation returns None when domain is not configured"""
        cloudfront_service.cloudfront_domain = None
        cloudfront_service._signer = Mock()

        result = cloudfront_service.generate_hls_signing_params(
            course_id=1,
            lecture_id=1,
            master_playlist_filename="master.m3u8",
        )
        assert result is None

    def test_generate_hls_signing_params_returns_dict_with_expected_keys(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that the result contains url and signing_query_string"""
        result = cloudfront_service_with_signer.generate_hls_signing_params(
            course_id=1,
            lecture_id=2,
            master_playlist_filename="master.m3u8",
        )

        assert result is not None
        assert "url" in result
        assert "signing_query_string" in result

    def test_generate_hls_signing_params_url_points_to_master_playlist(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that the returned url is the unsigned master playlist URL (no query params)"""
        result = cloudfront_service_with_signer.generate_hls_signing_params(
            course_id=3,
            lecture_id=7,
            master_playlist_filename="video.m3u8",
        )

        assert result is not None
        expected_url = (
            f"https://{cloudfront_service_with_signer.cloudfront_domain}"
            "/processed/course_3/lecture_7/hls/video.m3u8"
        )
        assert result["url"] == expected_url
        assert "?" not in result["url"]

    def test_generate_hls_signing_params_signing_query_string_is_extracted(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that signing_query_string contains only the query portion (no URL prefix)"""
        result = cloudfront_service_with_signer.generate_hls_signing_params(
            course_id=1,
            lecture_id=1,
            master_playlist_filename="master.m3u8",
        )

        assert result is not None
        qs = result["signing_query_string"]
        assert "https://" not in qs
        assert "Policy=" in qs
        assert "Signature=" in qs
        assert f"Key-Pair-Id={cloudfront_service_with_signer.key_pair_id}" in qs

    def test_generate_hls_signing_params_uses_custom_policy_with_wildcard(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that generate_presigned_url is called with a wildcard custom policy, not date_less_than"""
        cloudfront_service_with_signer.generate_hls_signing_params(
            course_id=2,
            lecture_id=5,
            master_playlist_filename="master.m3u8",
        )

        call_kwargs = (
            cloudfront_service_with_signer._signer.generate_presigned_url.call_args[1]
        )
        assert "policy" in call_kwargs
        assert "date_less_than" not in call_kwargs

        policy = json.loads(call_kwargs["policy"])
        resource = policy["Statement"][0]["Resource"]
        assert resource.endswith("/course_2/lecture_5/*")
        assert "DateLessThan" in policy["Statement"][0]["Condition"]

    def test_generate_hls_signing_params_error_handling_returns_none(
        self, cloudfront_service_with_signer: CloudFrontService
    ):
        """Test that exceptions during signing return None"""
        cloudfront_service_with_signer._signer.generate_presigned_url.side_effect = (
            Exception("Signing failed")
        )

        result = cloudfront_service_with_signer.generate_hls_signing_params(
            course_id=1,
            lecture_id=1,
            master_playlist_filename="master.m3u8",
        )
        assert result is None
