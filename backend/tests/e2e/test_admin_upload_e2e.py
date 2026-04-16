"""
E2E service tests for /admin/upload endpoints.

These tests hit real FastAPI endpoints backed by a real MySQL database.
S3 services are patched at the module level — these tests validate endpoint
logic (routing, request validation, auth, DB key resolution, response structure),
not boto3 correctness.  boto3 interaction is covered by unit tests in
test_s3_service.py and test_s3_multipart_service.py.

Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest
from fastapi.testclient import TestClient

from models.course import Course
from models.user import User
from tests.e2e.conftest import (
    SEED_COURSE_WITH_LECTURES_KEY,
)

pytestmark = pytest.mark.integration

BASE_URL = "/admin/upload"


# ---------------------------------------------------------------------------
# Shared S3 mock fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_s3():
    """Patch s3_service methods used by admin_upload endpoints."""
    with patch("routers.admin_upload.s3_service") as m:
        m.video_prefix = "videos"
        m.bucket_name = "test-bucket"
        m.generate_presigned_url.return_value = "https://presigned-url.example.com"
        m.delete_file.return_value = True
        m.get_display_filename.return_value = "test_video.mp4"
        m.generate_s3_key.return_value = "videos/course_1/test.mp4"
        m.check_file_exists.return_value = False
        m.get_file_metadata.return_value = {
            "content_length": 1024,
            "content_type": "video/mp4",
            "metadata": {},
        }
        m.upload_file = AsyncMock(
            return_value={
                "success": True,
                "s3_key": "videos/course_1/test.mp4",
                "s3_url": "https://test-bucket.s3.amazonaws.com/videos/course_1/test.mp4",
                "file_size": 1024,
                "display_filename": "test_video.mp4",
            }
        )
        # list_objects_v2 lives on s3_client
        m.s3_client = MagicMock()
        m.s3_client.list_objects_v2.return_value = {}
        yield m


@pytest.fixture()
def mock_s3_multipart():
    """Patch s3_multipart_service methods used by admin_upload endpoints."""
    with patch("routers.admin_upload.s3_multipart_service") as m:
        m.create_multipart_upload.return_value = {
            "upload_id": "UPLOAD123ABC",
            "key": "videos/course_1/test.mp4",
        }
        m.calculate_part_size.return_value = {
            "part_size": 10 * 1024 * 1024,
            "num_parts": 10,
            "last_part_size": 10 * 1024 * 1024,
        }
        m.generate_presigned_upload_part_urls.return_value = [
            {"part_number": 1, "url": "https://presigned-1.example.com"},
            {"part_number": 2, "url": "https://presigned-2.example.com"},
        ]
        m.complete_multipart_upload.return_value = {
            "key": "videos/course_1/test.mp4",
            "location": "https://test-bucket.s3.amazonaws.com/videos/course_1/test.mp4",
            "etag": '"final-etag-123"',
        }
        m.abort_multipart_upload.return_value = {
            "message": "マルチパートアップロードを中断しました",
        }
        m.list_multipart_uploads.return_value = []
        yield m


# ===================================================================
# POST /admin/upload/ (legacy local upload)
# ===================================================================


class TestLocalUpload:
    def test_upload_file_success(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        with (
            patch("routers.admin_upload.os.path.exists", return_value=False),
            patch("builtins.open", create=True) as mock_open,
        ):
            mock_open.return_value.__enter__ = Mock(return_value=BytesIO())
            mock_open.return_value.__exit__ = Mock(return_value=False)

            resp = test_client.post(
                f"{BASE_URL}/",
                files={"file": ("test.txt", b"hello world", "text/plain")},
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["filename"] == "test.txt"
        assert data["url"] == "/uploads/test.txt"

    def test_upload_no_filename(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/",
            files={"file": ("", b"hello world", "text/plain")},
        )
        # FastAPI/Starlette validates UploadFile before reaching the handler
        assert resp.status_code in (400, 422)

    def test_upload_duplicate_file(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        with patch("routers.admin_upload.os.path.exists", return_value=True):
            resp = test_client.post(
                f"{BASE_URL}/",
                files={"file": ("existing.txt", b"data", "text/plain")},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["filename"] == "existing.txt"
        assert data["url"] == "/uploads/existing.txt"


# ===================================================================
# POST /admin/upload/video
# ===================================================================


class TestVideoUpload:
    def test_upload_video_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/video",
            files={"file": ("clip.mp4", b"fake-video-bytes", "video/mp4")},
            data={
                "course_key": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["s3_key"] == "videos/course_1/test.mp4"
        assert data["filename"] == "clip.mp4"
        mock_s3.upload_file.assert_called_once()

    def test_upload_invalid_course_key(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/video",
            files={"file": ("clip.mp4", b"video", "video/mp4")},
            data={"course_key": "not-a-uuid"},
        )
        assert resp.status_code == 422

    def test_upload_nonexistent_course(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/video",
            files={"file": ("clip.mp4", b"video", "video/mp4")},
            data={
                "course_key": "00000000-0000-4000-b000-999999999999",
            },
        )
        assert resp.status_code == 404

    def test_upload_no_filename(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/video",
            files={"file": ("", b"video", "video/mp4")},
            data={
                "course_key": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        # FastAPI/Starlette validates UploadFile before reaching the handler
        assert resp.status_code in (400, 422)

    def test_upload_non_video_content_type(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/video",
            files={"file": ("doc.pdf", b"data", "application/pdf")},
            data={
                "course_key": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 400
        assert "File must be a video" in resp.json()["detail"]

    def test_upload_s3_failure(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        mock_s3.upload_file = AsyncMock(
            return_value={"success": False, "error": "S3 upload failed"}
        )
        resp = test_client.post(
            f"{BASE_URL}/video",
            files={"file": ("clip.mp4", b"video", "video/mp4")},
            data={
                "course_key": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 500


# ===================================================================
# GET /admin/upload/video/{s3_key}/url
# ===================================================================


class TestGetVideoUrl:
    def test_get_presigned_url_success(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/video/videos/course_1/test.mp4/url")
        assert resp.status_code == 200
        data = resp.json()
        assert data["presigned_url"] == "https://presigned-url.example.com"
        assert data["expires_in"] == 3600

    def test_get_presigned_url_not_found(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        mock_s3.generate_presigned_url.return_value = None
        resp = test_client.get(f"{BASE_URL}/video/videos/missing.mp4/url")
        assert resp.status_code == 404


# ===================================================================
# DELETE /admin/upload/video/{s3_key}
# ===================================================================


class TestDeleteVideo:
    def test_delete_video_success(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/video/videos/course_1/test.mp4")
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    def test_delete_video_not_found(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        mock_s3.delete_file.return_value = False
        resp = test_client.delete(f"{BASE_URL}/video/videos/missing.mp4")
        assert resp.status_code == 404


# ===================================================================
# GET /admin/upload/videos
# ===================================================================


class TestListVideos:
    def test_list_videos_success(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        from datetime import datetime, timezone

        mock_s3.s3_client.list_objects_v2.return_value = {
            "Contents": [
                {
                    "Key": "videos/course_1/lecture_1/clip.mp4",
                    "Size": 2048,
                    "LastModified": datetime(
                        2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc
                    ),
                },
            ]
        }

        resp = test_client.get(f"{BASE_URL}/videos")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["count"] == 1
        assert data["videos"][0]["s3_key"] == "videos/course_1/lecture_1/clip.mp4"

    def test_list_videos_with_course_filter(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.get(
            f"{BASE_URL}/videos",
            params={"course_key": SEED_COURSE_WITH_LECTURES_KEY},
        )
        assert resp.status_code == 200
        mock_s3.s3_client.list_objects_v2.assert_called_once()
        call_args = mock_s3.s3_client.list_objects_v2.call_args
        # Prefix should include course_id
        assert "course_" in call_args[1]["Prefix"]

    def test_list_videos_empty(
        self, test_client: TestClient, seed_admin_user: User, mock_s3: Mock
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/videos")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 0
        assert data["videos"] == []


# ===================================================================
# POST /admin/upload/document
# ===================================================================


class TestDocumentUpload:
    def test_upload_document_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        mock_s3.upload_file = AsyncMock(
            return_value={
                "success": True,
                "s3_key": "documents/course_1/report.pdf",
                "s3_url": "https://test-bucket.s3.amazonaws.com/documents/course_1/report.pdf",
                "file_size": 2048,
                "display_filename": "report.pdf",
            }
        )
        resp = test_client.post(
            f"{BASE_URL}/document",
            files={"file": ("report.pdf", b"fake-pdf-bytes", "application/pdf")},
            data={"course_key": SEED_COURSE_WITH_LECTURES_KEY},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["s3_key"] == "documents/course_1/report.pdf"
        assert data["filename"] == "report.pdf"
        mock_s3.upload_file.assert_called_once()

    def test_upload_document_invalid_extension(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/document",
            files={"file": ("malware.exe", b"data", "application/octet-stream")},
            data={"course_key": SEED_COURSE_WITH_LECTURES_KEY},
        )
        assert resp.status_code == 400
        assert "サポートされていないファイル形式" in resp.json()["detail"]

    def test_upload_document_nonexistent_course(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/document",
            files={"file": ("report.pdf", b"data", "application/pdf")},
            data={"course_key": "00000000-0000-4000-b000-999999999999"},
        )
        assert resp.status_code == 404

    def test_upload_document_s3_failure(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
    ) -> None:
        mock_s3.upload_file = AsyncMock(
            return_value={"success": False, "error": "S3 upload failed"}
        )
        resp = test_client.post(
            f"{BASE_URL}/document",
            files={"file": ("report.pdf", b"data", "application/pdf")},
            data={"course_key": SEED_COURSE_WITH_LECTURES_KEY},
        )
        assert resp.status_code == 500


# ===================================================================
# POST /admin/upload/multipart/init
# ===================================================================


class TestMultipartInit:
    def test_init_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/init",
            json={
                "filename": "lecture.mp4",
                "fileSize": 100 * 1024 * 1024,
                "courseKey": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["uploadId"] == "UPLOAD123ABC"
        assert data["numParts"] == 10
        assert data["alreadyExists"] is False
        mock_s3.generate_s3_key.assert_called_once()
        mock_s3_multipart.create_multipart_upload.assert_called_once()

    def test_init_already_exists(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        mock_s3.check_file_exists.return_value = True
        resp = test_client.post(
            f"{BASE_URL}/multipart/init",
            json={
                "filename": "lecture.mp4",
                "fileSize": 100 * 1024 * 1024,
                "courseKey": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["alreadyExists"] is True
        assert data["uploadId"] == ""
        assert data["numParts"] == 0
        mock_s3_multipart.create_multipart_upload.assert_not_called()

    def test_init_file_too_large(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        from config import settings

        over_limit = settings.max_upload_file_size_gb * 1024**3 + 1
        resp = test_client.post(
            f"{BASE_URL}/multipart/init",
            json={
                "filename": "huge.mp4",
                "fileSize": over_limit,
                "courseKey": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 413

    def test_init_unsupported_extension(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/init",
            json={
                "filename": "audio.mp3",
                "fileSize": 1024,
                "courseKey": SEED_COURSE_WITH_LECTURES_KEY,
            },
        )
        assert resp.status_code == 400

    def test_init_invalid_course_key(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/init",
            json={
                "filename": "clip.mp4",
                "fileSize": 1024,
                "courseKey": "bad-uuid",
            },
        )
        assert resp.status_code == 422


# ===================================================================
# POST /admin/upload/multipart/urls
# ===================================================================


class TestMultipartUrls:
    def test_get_urls_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/urls",
            json={
                "s3Key": "videos/course_1/lecture_1/test.mp4",
                "uploadId": "UPLOAD123",
                "numParts": 2,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert len(data["urls"]) == 2
        assert data["urls"][0]["partNumber"] == 1
        assert data["urls"][0]["url"] == "https://presigned-1.example.com"
        assert data["urls"][1]["partNumber"] == 2
        assert data["urls"][1]["url"] == "https://presigned-2.example.com"

    def test_get_urls_zero_parts(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/urls",
            json={
                "s3Key": "videos/test.mp4",
                "uploadId": "UPLOAD123",
                "numParts": 0,
            },
        )
        assert resp.status_code == 400

    def test_get_urls_too_many_parts(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/urls",
            json={
                "s3Key": "videos/test.mp4",
                "uploadId": "UPLOAD123",
                "numParts": 10001,
            },
        )
        assert resp.status_code == 400


# ===================================================================
# POST /admin/upload/multipart/complete
# ===================================================================


class TestMultipartComplete:
    def test_complete_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/complete",
            json={
                "s3Key": "videos/course_1/clip.mp4",
                "uploadId": "UPLOAD123",
                "parts": [
                    {"PartNumber": 1, "ETag": "abc123"},
                    {"PartNumber": 2, "ETag": "def456"},
                ],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["s3Key"] == "videos/course_1/test.mp4"
        assert "etag" in data
        mock_s3_multipart.complete_multipart_upload.assert_called_once()

    def test_complete_empty_parts(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/complete",
            json={
                "s3Key": "videos/test.mp4",
                "uploadId": "UPLOAD123",
                "parts": [],
            },
        )
        assert resp.status_code == 400

    def test_complete_non_sequential_parts(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/complete",
            json={
                "s3Key": "videos/test.mp4",
                "uploadId": "UPLOAD123",
                "parts": [
                    {"PartNumber": 1, "ETag": "abc"},
                    {"PartNumber": 3, "ETag": "def"},
                ],
            },
        )
        assert resp.status_code == 400

    def test_complete_without_lecture_key(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
        seed_lectures: list,
        mock_s3: Mock,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/complete",
            json={
                "s3Key": "videos/course_1/lecture_1/clip.mp4",
                "uploadId": "UPLOAD123",
                "parts": [{"PartNumber": 1, "ETag": "abc123"}],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "videoProcessingStarted" not in data


# ===================================================================
# POST /admin/upload/multipart/abort
# ===================================================================


class TestMultipartAbort:
    def test_abort_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/multipart/abort",
            json={
                "s3Key": "videos/course_1/lecture_1/clip.mp4",
                "uploadId": "UPLOAD123",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["success"] is True
        mock_s3_multipart.abort_multipart_upload.assert_called_once()


# ===================================================================
# GET /admin/upload/multipart/list
# ===================================================================


class TestMultipartList:
    def test_list_uploads_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_s3_multipart: Mock,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/multipart/list")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["count"] == 0
        assert data["uploads"] == []
