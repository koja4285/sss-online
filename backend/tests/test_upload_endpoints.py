"""
Integration tests for upload API endpoints
"""

import pytest
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
from main import app


class TestUploadEndpoints:
    """Test cases for upload API endpoints"""

    @pytest.fixture
    def client(self):
        """FastAPI test client"""
        return TestClient(app)

    @pytest.fixture
    def mock_admin_auth(self):
        """Mock admin authentication"""
        with patch("routers.admin_upload.require_admin") as mock_auth:
            mock_auth.return_value = {
                "id": 1,
                "email": "admin@example.com",
                "is_admin": True,
            }
            yield mock_auth

    @pytest.fixture
    def mock_s3_service(self):
        """Mock S3 service"""
        with patch("routers.admin_upload.s3_service") as mock_service:
            yield mock_service

    def test_upload_video_success(self, client, mock_admin_auth, mock_s3_service):
        """Test successful video upload"""
        # Mock S3 service response
        mock_s3_service.upload_video.return_value = {
            "success": True,
            "s3_key": "videos/course_1/lecture_1/test_a1b2c3.mp4",
            "s3_url": "https://bucket.s3.us-east-1.amazonaws.com/videos/course_1/lecture_1/test_a1b2c3.mp4",
            "bucket_name": "test-bucket",
            "file_size": 1024,
            "display_filename": "test.mp4",
        }

        # Create test file
        test_file_content = b"fake video content"

        response = client.post(
            "/admin/upload/video",
            files={"file": ("test.mp4", test_file_content, "video/mp4")},
            data={"course_id": 1, "lecture_id": 1},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["filename"] == "test.mp4"
        assert data["display_filename"] == "test.mp4"
        assert "s3_key" in data
        assert "s3_url" in data

        # Verify S3 service was called
        mock_s3_service.upload_video.assert_called_once()

    def test_upload_video_invalid_file_type(self, client, mock_admin_auth):
        """Test upload with invalid file type"""
        response = client.post(
            "/admin/upload/video",
            files={"file": ("test.txt", b"text content", "text/plain")},
            data={"course_id": 1, "lecture_id": 1},
        )

        assert response.status_code == 400
        assert "File must be a video" in response.json()["detail"]

    def test_upload_video_file_too_large(self, client, mock_admin_auth):
        """Test upload with file too large"""
        # Create large file content (over 500MB)
        large_content = b"x" * (500 * 1024 * 1024 + 1)

        response = client.post(
            "/admin/upload/video",
            files={"file": ("large.mp4", large_content, "video/mp4")},
            data={"course_id": 1, "lecture_id": 1},
        )

        assert response.status_code == 400
        assert "File too large" in response.json()["detail"]

    def test_upload_video_s3_error(self, client, mock_admin_auth, mock_s3_service):
        """Test upload with S3 error"""
        mock_s3_service.upload_video.return_value = {
            "success": False,
            "error": "S3 upload failed: NoSuchBucket",
        }

        response = client.post(
            "/admin/upload/video",
            files={"file": ("test.mp4", b"content", "video/mp4")},
            data={"course_id": 1, "lecture_id": 1},
        )

        assert response.status_code == 500
        assert "S3 upload failed" in response.json()["detail"]

    def test_get_video_url_success(self, client, mock_admin_auth, mock_s3_service):
        """Test successful presigned URL generation"""
        mock_s3_service.generate_presigned_url.return_value = (
            "https://presigned-url.com"
        )

        response = client.get(
            "/admin/upload/video/videos/test.mp4/url", params={"expiration": 3600}
        )

        assert response.status_code == 200
        data = response.json()
        assert "presigned_url" in data
        assert data["expires_in"] == 3600

    def test_get_video_url_not_found(self, client, mock_admin_auth, mock_s3_service):
        """Test presigned URL generation for non-existent video"""
        mock_s3_service.generate_presigned_url.return_value = None

        response = client.get("/admin/upload/video/videos/nonexistent.mp4/url")

        assert response.status_code == 404
        assert "Video not found" in response.json()["detail"]

    def test_delete_video_success(self, client, mock_admin_auth, mock_s3_service):
        """Test successful video deletion"""
        mock_s3_service.delete_video.return_value = True

        response = client.delete("/admin/upload/video/videos/test.mp4")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted successfully" in data["message"]

    def test_delete_video_not_found(self, client, mock_admin_auth, mock_s3_service):
        """Test deletion of non-existent video"""
        mock_s3_service.delete_video.return_value = False

        response = client.delete("/admin/upload/video/videos/nonexistent.mp4")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_list_videos_success(self, client, mock_admin_auth, mock_s3_service):
        """Test successful video listing"""
        # Mock S3 list response
        mock_s3_service.s3_client.list_objects_v2.return_value = {
            "Contents": [
                {
                    "Key": "videos/course_1/lecture_1/test_a1b2c3.mp4",
                    "Size": 1024,
                    "LastModified": "2024-01-01T00:00:00Z",
                }
            ]
        }
        mock_s3_service.get_video_metadata.return_value = {
            "metadata": {"course_id": "1", "lecture_id": "1"}
        }
        mock_s3_service.get_display_filename.return_value = "test.mp4"

        response = client.get("/admin/upload/videos")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["count"] == 1
        assert len(data["videos"]) == 1
        assert data["videos"][0]["display_filename"] == "test.mp4"

    def test_list_videos_with_course_filter(
        self, client, mock_admin_auth, mock_s3_service
    ):
        """Test video listing with course filter"""
        mock_s3_service.s3_client.list_objects_v2.return_value = {"Contents": []}

        response = client.get("/admin/upload/videos", params={"course_id": 1})

        assert response.status_code == 200
        # Verify the correct prefix was used
        mock_s3_service.s3_client.list_objects_v2.assert_called_once()
        call_args = mock_s3_service.s3_client.list_objects_v2.call_args
        assert "videos/course_1/" in call_args[1]["Prefix"]

    def test_upload_video_unauthorized(self, client):
        """Test upload without authentication"""
        response = client.post(
            "/admin/upload/video",
            files={"file": ("test.mp4", b"content", "video/mp4")},
            data={"course_id": 1, "lecture_id": 1},
        )

        assert response.status_code == 401  # Unauthorized
