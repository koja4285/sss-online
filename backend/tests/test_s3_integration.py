"""
End-to-end integration tests with real S3 (requires AWS credentials)
These tests are optional and should only run when AWS credentials are available
"""

import os
from typing import Any, Tuple

import boto3
import pytest
from moto import mock_aws
from services.s3_service import S3Service


@pytest.mark.integration
class TestS3Integration:
    """Integration tests with real S3 (mocked)"""

    @pytest.fixture
    def s3_integration_setup(self) -> Tuple[S3Service, Any, str]:
        """Set up S3 integration test environment"""
        with mock_aws():
            # Create S3 client and bucket
            s3_client = boto3.client("s3", region_name="us-east-1")
            bucket_name = "test-education-platform-bucket"
            s3_client.create_bucket(Bucket=bucket_name)

            # Mock settings for integration test
            with pytest.MonkeyPatch().context() as m:
                m.setattr(
                    "services.s3_service.settings",
                    type(
                        "Settings",
                        (),
                        {
                            "aws_s3_bucket_name": bucket_name,
                            "aws_region": "us-east-1",
                            "aws_access_key_id": "test-key",
                            "aws_secret_access_key": "test-secret",
                            "s3_video_prefix": "videos",
                            "supported_video_extensions": "mp4",
                        },
                    )(),
                )

                service = S3Service()
                service.s3_client = s3_client
                service.bucket_name = bucket_name

                yield service, s3_client, bucket_name

    @pytest.mark.asyncio
    async def test_full_upload_workflow(self, s3_integration_setup):
        """Test complete upload workflow"""
        service, s3_client, bucket_name = s3_integration_setup

        # Test upload
        result = await service.upload_video(
            file_content=b"test video content",
            original_filename="lecture_intro.mp4",
            course_id=1,
            lecture_id=1,
        )

        assert result["success"] is True
        s3_key = result["s3_key"]

        # Verify file exists in S3
        response = s3_client.head_object(Bucket=bucket_name, Key=s3_key)
        assert response["ContentLength"] == len(b"test video content")

        # Test presigned URL
        presigned_url = service.generate_presigned_url(s3_key)
        assert presigned_url is not None
        assert bucket_name in presigned_url

        # Test metadata retrieval
        metadata = service.get_video_metadata(s3_key)
        assert metadata is not None
        assert metadata["content_length"] == len(b"test video content")

        # Test display filename
        display_name = service.get_display_filename(s3_key)
        assert "lecture_intro" in display_name

        # Test deletion
        delete_result = service.delete_video(s3_key)
        assert delete_result is True

        # Verify file is deleted
        from botocore.exceptions import ClientError

        with pytest.raises(ClientError) as exc_info:
            s3_client.head_object(Bucket=bucket_name, Key=s3_key)
        assert exc_info.value.response["Error"]["Code"] == "404"

    def test_filename_collision_prevention(self, s3_integration_setup):
        """Test that multiple uploads with same name don't collide"""
        service, s3_client, bucket_name = s3_integration_setup

        # Generate multiple filenames with same original name
        filename1 = service.generate_unique_filename("test.mp4", 1, 1)
        filename2 = service.generate_unique_filename("test.mp4", 1, 1)
        filename3 = service.generate_unique_filename("test.mp4", 1, 1)

        # All should be different
        assert filename1 != filename2
        assert filename2 != filename3
        assert filename1 != filename3

        # All should have the same base name
        assert "test_" in filename1
        assert "test_" in filename2
        assert "test_" in filename3

    def test_display_filename_extraction(self, s3_integration_setup):
        """Test display filename extraction from various S3 keys"""
        service, _, _ = s3_integration_setup

        test_cases = [
            ("videos/course_1/lecture_1/lecture_intro_a1b2c3.mp4", "lecture_intro.mp4"),
            (
                "videos/course_2/lecture_3/advanced_topics_d4e5f6.mp4",
                "advanced_topics.mp4",
            ),
            ("videos/course_1/lecture_1/simple_g7h8i9.mp4", "simple.mp4"),
            ("videos/course_1/lecture_1/no_suffix_a1b2c3.mp4", "no_suffix.mp4"),
        ]

        for s3_key, expected_display in test_cases:
            display_name = service.get_display_filename(s3_key)
            assert display_name == expected_display

    @pytest.mark.asyncio
    async def test_large_file_upload(
        self, s3_integration_setup: Tuple[S3Service, Any, str]
    ):
        """Test upload of larger file"""
        service, s3_client, bucket_name = s3_integration_setup

        # Create larger content (1MB)
        large_content = b"x" * (1024 * 1024)

        result = await service.upload_video(
            file_content=large_content,
            original_filename="large_lecture.mp4",
            course_id=1,
            lecture_id=1,
        )

        assert result["success"] is True
        assert result["file_size"] == len(large_content)

        # Verify in S3
        response = s3_client.head_object(Bucket=bucket_name, Key=result["s3_key"])
        assert response["ContentLength"] == len(large_content)
