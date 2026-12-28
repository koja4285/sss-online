"""
E2E service tests for /courses/.../document, /courses/.../local-stream-session
and /local-stream/{lecture_key} endpoints (video_streaming router).

These tests hit real FastAPI endpoints backed by a real MySQL database.
CloudFront service is patched at the module level — document tests validate
endpoint logic (routing, request validation, auth, DB resolution, response
structure), not CloudFront signing correctness.

Local streaming tests use a temporary uploads directory and validate the
session token flow (issue -> stream), Range handling, and access control.

Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from config import settings
from models.course import Course
from models.lecture import Lecture
from models.user import User
from services.local_stream_service import local_stream_service
from tests.e2e.conftest import (
    ADMIN_USER_KEY,
    LOCAL_VIDEO_BYTES,
    SEED_COURSE_KEY,
    SEED_COURSE_WITH_LECTURES_KEY,
    SEED_DOCUMENT_LECTURE_KEY,
    SEED_DOCUMENT_NO_URL_LECTURE_KEY,
    SEED_LOCAL_VIDEO_LECTURE_KEY,
    SEED_LOCAL_VIDEO_MISSING_FILE_LECTURE_KEY,
    SEED_LOCAL_VIDEO_NO_URL_LECTURE_KEY,
    SEED_LOCAL_VIDEO_OTHER_LECTURE_KEY,
    SEED_LOCAL_VIDEO_TRAVERSAL_LECTURE_KEY,
    SEED_VIDEO_LECTURE_KEY,
)

pytestmark = pytest.mark.integration

BASE_URL = "/courses"
LOCAL_STREAM_URL = "/local-stream"

NONEXISTENT_COURSE_KEY = "00000000-0000-4000-b000-999999999999"
NONEXISTENT_LECTURE_KEY = "00000000-0000-4000-c000-999999999999"
NONEXISTENT_USER_KEY = "00000000-0000-4000-a000-999999999999"


# ---------------------------------------------------------------------------
# Local fixtures / helpers
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_cloudfront():
    """Patch cloudfront_service used by video_streaming endpoints."""
    with patch("routers.video_streaming.cloudfront_service") as m:
        m.generate_signed_url.return_value = (
            "https://cdn.example.com/documents/course_1/lecture_21/doc.pdf"
            "?Policy=xxx&Signature=yyy&Key-Pair-Id=zzz"
        )
        yield m


def _document_url(course_key: str, lecture_key: str) -> str:
    return f"{BASE_URL}/{course_key}/lectures/{lecture_key}/document"


def _session_url(course_key: str, lecture_key: str) -> str:
    return f"{BASE_URL}/{course_key}/lectures/{lecture_key}/local-stream-session"


def _stream_url(lecture_key: str, token: str) -> str:
    return f"{LOCAL_STREAM_URL}/{lecture_key}?token={token}"


def _make_token(lecture_key: str, **overrides) -> str:
    """Build a stream token with overridable claims (for negative tests)."""
    claims = {
        "purpose": local_stream_service.TOKEN_PURPOSE,
        "user_key": ADMIN_USER_KEY,
        "lecture_key": lecture_key,
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    claims.update(overrides)
    return jwt.encode(claims, settings.secret_key, algorithm=settings.algorithm)


def _issue_stream_url(client: TestClient) -> str:
    """Issue a session for the seeded local video via the real endpoint."""
    resp = client.post(_session_url(SEED_COURSE_KEY, SEED_LOCAL_VIDEO_LECTURE_KEY))
    assert resp.status_code == 200
    return resp.json()["url"]


# ===================================================================
# GET /courses/{course_key}/lectures/{lecture_key}/document
# ===================================================================


class TestGetDocumentUrl:
    def test_get_document_url_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_document_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(
            _document_url(SEED_COURSE_KEY, SEED_DOCUMENT_LECTURE_KEY)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "url" in data
        assert data["expiresInMinutes"] == 60
        mock_cloudfront.generate_signed_url.assert_called_once_with(
            s3_key="documents/course_1/lecture_21/doc.pdf",
            expires_in_minutes=60,
        )

    def test_get_document_url_non_document_lecture_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_video_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_document_url(SEED_COURSE_KEY, SEED_VIDEO_LECTURE_KEY))
        assert resp.status_code == 400
        assert "ドキュメントタイプではありません" in resp.json()["detail"]
        mock_cloudfront.generate_signed_url.assert_not_called()

    def test_get_document_url_no_url_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_document_lecture_no_url: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(
            _document_url(SEED_COURSE_KEY, SEED_DOCUMENT_NO_URL_LECTURE_KEY)
        )
        assert resp.status_code == 404
        assert "ドキュメントURL" in resp.json()["detail"]
        mock_cloudfront.generate_signed_url.assert_not_called()

    def test_get_document_url_nonexistent_course_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(
            _document_url(NONEXISTENT_COURSE_KEY, SEED_DOCUMENT_LECTURE_KEY)
        )
        assert resp.status_code == 404

    def test_get_document_url_nonexistent_lecture_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_document_url(SEED_COURSE_KEY, NONEXISTENT_LECTURE_KEY))
        assert resp.status_code == 404

    def test_get_document_url_invalid_course_key_returns_422(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_document_url("not-a-uuid", SEED_DOCUMENT_LECTURE_KEY))
        assert resp.status_code == 422

    def test_get_document_url_invalid_lecture_key_returns_422(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_document_url(SEED_COURSE_KEY, "not-a-uuid"))
        assert resp.status_code == 422

    def test_get_document_url_cloudfront_failure_returns_500(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_document_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        mock_cloudfront.generate_signed_url.return_value = None
        resp = test_client.get(
            _document_url(SEED_COURSE_KEY, SEED_DOCUMENT_LECTURE_KEY)
        )
        assert resp.status_code == 500
        assert "署名付きURL" in resp.json()["detail"]

    def test_get_document_url_student_can_access(
        self,
        test_client: TestClient,
        as_student: User,
        seed_course: Course,
        seed_document_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        """Students should also be able to fetch document URLs."""
        resp = test_client.get(
            _document_url(SEED_COURSE_KEY, SEED_DOCUMENT_LECTURE_KEY)
        )
        assert resp.status_code == 200
        assert "url" in resp.json()


# ===================================================================
# POST /courses/{course_key}/lectures/{lecture_key}/local-stream-session
# ===================================================================


class TestCreateLocalStreamSession:
    def test_create_local_stream_session_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(SEED_COURSE_KEY, SEED_LOCAL_VIDEO_LECTURE_KEY)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["expiresInMinutes"] == settings.local_stream_token_expire_minutes
        assert data["url"].startswith(
            f"{LOCAL_STREAM_URL}/{SEED_LOCAL_VIDEO_LECTURE_KEY}?token="
        )

    def test_create_local_stream_session_token_claims(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        """Token is bound to the requesting user, the lecture and the purpose."""
        url = _issue_stream_url(test_client)
        token = url.split("?token=", 1)[1]
        claims = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        assert claims["purpose"] == local_stream_service.TOKEN_PURPOSE
        assert claims["user_key"] == ADMIN_USER_KEY
        assert claims["lecture_key"] == SEED_LOCAL_VIDEO_LECTURE_KEY
        assert "exp" in claims

    def test_create_local_stream_session_student_can_create(
        self,
        test_client: TestClient,
        as_student: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(SEED_COURSE_KEY, SEED_LOCAL_VIDEO_LECTURE_KEY)
        )
        assert resp.status_code == 200

    def test_create_local_stream_session_non_video_lecture_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_document_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(SEED_COURSE_KEY, SEED_DOCUMENT_LECTURE_KEY)
        )
        assert resp.status_code == 400
        assert "動画タイプではありません" in resp.json()["detail"]

    def test_create_local_stream_session_s3_lecture_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_video_lecture: Lecture,
    ) -> None:
        """A video lecture stored on S3 must go through the CloudFront/HLS flow."""
        resp = test_client.post(_session_url(SEED_COURSE_KEY, SEED_VIDEO_LECTURE_KEY))
        assert resp.status_code == 400
        assert "ローカル保存ではありません" in resp.json()["detail"]

    def test_create_local_stream_session_no_url_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_no_url_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(SEED_COURSE_KEY, SEED_LOCAL_VIDEO_NO_URL_LECTURE_KEY)
        )
        assert resp.status_code == 404

    def test_create_local_stream_session_missing_file_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_missing_file_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(SEED_COURSE_KEY, SEED_LOCAL_VIDEO_MISSING_FILE_LECTURE_KEY)
        )
        assert resp.status_code == 404
        assert "動画ファイルが見つかりません" in resp.json()["detail"]

    def test_create_local_stream_session_nonexistent_course_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(NONEXISTENT_COURSE_KEY, SEED_LOCAL_VIDEO_LECTURE_KEY)
        )
        assert resp.status_code == 404

    def test_create_local_stream_session_nonexistent_lecture_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        resp = test_client.post(_session_url(SEED_COURSE_KEY, NONEXISTENT_LECTURE_KEY))
        assert resp.status_code == 404

    def test_create_local_stream_session_invalid_keys_return_422(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        assert (
            test_client.post(
                _session_url("not-a-uuid", SEED_LOCAL_VIDEO_LECTURE_KEY)
            ).status_code
            == 422
        )
        assert (
            test_client.post(_session_url(SEED_COURSE_KEY, "not-a-uuid")).status_code
            == 422
        )

    def test_create_local_stream_session_lecture_in_other_course_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_course_with_lectures: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            _session_url(SEED_COURSE_WITH_LECTURES_KEY, SEED_LOCAL_VIDEO_LECTURE_KEY)
        )
        assert resp.status_code == 404


# ===================================================================
# GET /local-stream/{lecture_key}?token=...
# ===================================================================


class TestStreamLocalVideo:
    def test_stream_local_video_full_content(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(_issue_stream_url(test_client))
        assert resp.status_code == 200
        assert resp.content == LOCAL_VIDEO_BYTES
        assert resp.headers["content-type"] == "video/mp4"
        assert resp.headers["accept-ranges"] == "bytes"
        assert resp.headers["content-length"] == str(len(LOCAL_VIDEO_BYTES))

    def test_stream_local_video_multiple_chunks(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Content is identical when read in several chunks (chunk size is configurable)."""
        monkeypatch.setattr(settings, "local_stream_chunk_size_kb", 1)
        resp = test_client.get(_issue_stream_url(test_client))
        assert resp.status_code == 200
        assert resp.content == LOCAL_VIDEO_BYTES

    def test_stream_local_video_student_can_stream(
        self,
        test_client: TestClient,
        as_student: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(_issue_stream_url(test_client))
        assert resp.status_code == 200
        assert resp.content == LOCAL_VIDEO_BYTES

    def test_stream_local_video_range_returns_206(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(
            _issue_stream_url(test_client), headers={"Range": "bytes=10-19"}
        )
        assert resp.status_code == 206
        assert resp.content == LOCAL_VIDEO_BYTES[10:20]
        assert resp.headers["content-range"] == f"bytes 10-19/{len(LOCAL_VIDEO_BYTES)}"
        assert resp.headers["content-length"] == "10"

    def test_stream_local_video_open_ended_range(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(
            _issue_stream_url(test_client), headers={"Range": "bytes=4000-"}
        )
        assert resp.status_code == 206
        assert resp.content == LOCAL_VIDEO_BYTES[4000:]

    def test_stream_local_video_suffix_range(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(
            _issue_stream_url(test_client), headers={"Range": "bytes=-16"}
        )
        assert resp.status_code == 206
        assert resp.content == LOCAL_VIDEO_BYTES[-16:]

    def test_stream_local_video_unsatisfiable_range_returns_416(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(
            _issue_stream_url(test_client), headers={"Range": "bytes=9000-9999"}
        )
        assert resp.status_code == 416
        assert resp.headers["content-range"] == f"bytes */{len(LOCAL_VIDEO_BYTES)}"

    def test_stream_local_video_malformed_range_returns_416(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(
            _issue_stream_url(test_client), headers={"Range": "bytes=abc-def"}
        )
        assert resp.status_code == 416

    def test_stream_local_video_missing_token_returns_422(
        self,
        test_client: TestClient,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(f"{LOCAL_STREAM_URL}/{SEED_LOCAL_VIDEO_LECTURE_KEY}")
        assert resp.status_code == 422

    def test_stream_local_video_invalid_token_returns_401(
        self,
        test_client: TestClient,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(_stream_url(SEED_LOCAL_VIDEO_LECTURE_KEY, "not-a-jwt"))
        assert resp.status_code == 401

    def test_stream_local_video_token_signed_with_wrong_secret_returns_401(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        token = jwt.encode(
            {
                "purpose": local_stream_service.TOKEN_PURPOSE,
                "user_key": ADMIN_USER_KEY,
                "lecture_key": SEED_LOCAL_VIDEO_LECTURE_KEY,
                "exp": datetime.now(UTC) + timedelta(minutes=5),
            },
            "another-secret",
            algorithm=settings.algorithm,
        )
        resp = test_client.get(_stream_url(SEED_LOCAL_VIDEO_LECTURE_KEY, token))
        assert resp.status_code == 401

    def test_stream_local_video_expired_token_returns_401(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        token = _make_token(
            SEED_LOCAL_VIDEO_LECTURE_KEY,
            exp=datetime.now(UTC) - timedelta(minutes=1),
        )
        resp = test_client.get(_stream_url(SEED_LOCAL_VIDEO_LECTURE_KEY, token))
        assert resp.status_code == 401
        assert "有効期限" in resp.json()["detail"]

    def test_stream_local_video_token_for_other_lecture_returns_403(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
        seed_local_video_other_lecture: Lecture,
    ) -> None:
        token = _make_token(SEED_LOCAL_VIDEO_LECTURE_KEY)
        resp = test_client.get(_stream_url(SEED_LOCAL_VIDEO_OTHER_LECTURE_KEY, token))
        assert resp.status_code == 403

    def test_stream_local_video_login_jwt_returns_403(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        """Regular access tokens (no purpose claim) must not be accepted."""
        token = jwt.encode(
            {
                "user_key": ADMIN_USER_KEY,
                "exp": datetime.now(UTC) + timedelta(minutes=5),
            },
            settings.secret_key,
            algorithm=settings.algorithm,
        )
        resp = test_client.get(_stream_url(SEED_LOCAL_VIDEO_LECTURE_KEY, token))
        assert resp.status_code == 403

    def test_stream_local_video_nonexistent_user_returns_401(
        self,
        test_client: TestClient,
        seed_local_video_lecture: Lecture,
    ) -> None:
        """A validly signed token whose user does not exist is rejected."""
        token = _make_token(SEED_LOCAL_VIDEO_LECTURE_KEY, user_key=NONEXISTENT_USER_KEY)
        resp = test_client.get(_stream_url(SEED_LOCAL_VIDEO_LECTURE_KEY, token))
        assert resp.status_code == 401

    def test_stream_local_video_s3_lecture_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_video_lecture: Lecture,
    ) -> None:
        """Even with a valid token, an S3 lecture cannot be read from the local directory."""
        token = _make_token(SEED_VIDEO_LECTURE_KEY)
        resp = test_client.get(_stream_url(SEED_VIDEO_LECTURE_KEY, token))
        assert resp.status_code == 400

    def test_stream_local_video_nonexistent_lecture_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
    ) -> None:
        token = _make_token(NONEXISTENT_LECTURE_KEY)
        resp = test_client.get(_stream_url(NONEXISTENT_LECTURE_KEY, token))
        assert resp.status_code == 404

    def test_stream_local_video_file_removed_after_session_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_local_video_lecture: Lecture,
        local_upload_dir: Path,
    ) -> None:
        url = _issue_stream_url(test_client)
        (local_upload_dir / "sample.mp4").unlink()
        resp = test_client.get(url)
        assert resp.status_code == 404

    def test_stream_local_video_path_traversal_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_traversal_lecture: Lecture,
    ) -> None:
        """lecture.url containing ../ must not escape the upload directory."""
        token = _make_token(SEED_LOCAL_VIDEO_TRAVERSAL_LECTURE_KEY)
        resp = test_client.get(
            _stream_url(SEED_LOCAL_VIDEO_TRAVERSAL_LECTURE_KEY, token)
        )
        assert resp.status_code == 404
        assert b"secret" not in resp.content
