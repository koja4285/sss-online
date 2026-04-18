"""
E2E service tests for /api/v1/courses/.../document endpoint (video_streaming router).

These tests hit real FastAPI endpoints backed by a real MySQL database.
CloudFront service is patched at the module level — these tests validate
endpoint logic (routing, request validation, auth, DB resolution, response
structure), not CloudFront signing correctness.

Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from models.course import Course
from models.lecture import Lecture
from models.user import User
from tests.e2e.conftest import (
    SEED_COURSE_KEY,
)

pytestmark = pytest.mark.integration

# Deterministic keys for this test module
SEED_DOC_LECTURE_KEY = "00000000-0000-4000-c000-000000000020"
SEED_DOC_LECTURE_NO_URL_KEY = "00000000-0000-4000-c000-000000000021"
SEED_VIDEO_LECTURE_KEY = "00000000-0000-4000-c000-000000000022"


# ---------------------------------------------------------------------------
# Local fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def seed_doc_lecture(db_session: Session, seed_course: Course) -> Lecture:
    """Insert a document lecture (kind=2) with a URL."""
    lec = Lecture(
        lecture_key=SEED_DOC_LECTURE_KEY,
        title="PDF講義",
        course_id=seed_course.id,
        kind=2,
        url="documents/course_1/report.pdf",
        file_name="report.pdf",
        sort_no=20,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_doc_lecture_no_url(db_session: Session, seed_course: Course) -> Lecture:
    """Insert a document lecture (kind=2) without a URL."""
    lec = Lecture(
        lecture_key=SEED_DOC_LECTURE_NO_URL_KEY,
        title="URL未設定講義",
        course_id=seed_course.id,
        kind=2,
        url=None,
        sort_no=21,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_video_lecture(db_session: Session, seed_course: Course) -> Lecture:
    """Insert a video lecture (kind=1) for negative testing."""
    lec = Lecture(
        lecture_key=SEED_VIDEO_LECTURE_KEY,
        title="動画講義",
        course_id=seed_course.id,
        kind=1,
        url="videos/course_1/clip.mp4",
        sort_no=22,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def mock_cloudfront():
    """Patch cloudfront_service used by video_streaming endpoints."""
    with patch("routers.video_streaming.cloudfront_service") as m:
        m.generate_signed_url.return_value = (
            "https://cdn.example.com/documents/course_1/report.pdf"
            "?Policy=xxx&Signature=yyy&Key-Pair-Id=zzz"
        )
        yield m


def _url(course_key: str, lecture_key: str) -> str:
    return f"/api/v1/courses/{course_key}/lectures/{lecture_key}/document"


# ===================================================================
# GET /api/v1/courses/{course_key}/lectures/{lecture_key}/document
# ===================================================================


class TestGetDocumentUrl:
    def test_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_doc_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_url(SEED_COURSE_KEY, SEED_DOC_LECTURE_KEY))
        assert resp.status_code == 200
        data = resp.json()
        assert "url" in data
        assert data["expiresInMinutes"] == 60
        mock_cloudfront.generate_signed_url.assert_called_once_with(
            s3_key="documents/course_1/report.pdf",
            expires_in_minutes=60,
        )

    def test_non_document_lecture_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_video_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_url(SEED_COURSE_KEY, SEED_VIDEO_LECTURE_KEY))
        assert resp.status_code == 400
        assert "ドキュメントタイプではありません" in resp.json()["detail"]
        mock_cloudfront.generate_signed_url.assert_not_called()

    def test_no_url_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_doc_lecture_no_url: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        resp = test_client.get(_url(SEED_COURSE_KEY, SEED_DOC_LECTURE_NO_URL_KEY))
        assert resp.status_code == 404
        assert "ドキュメントURL" in resp.json()["detail"]
        mock_cloudfront.generate_signed_url.assert_not_called()

    def test_nonexistent_course_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_cloudfront: Mock,
    ) -> None:
        fake_course = "00000000-0000-4000-b000-999999999999"
        resp = test_client.get(_url(fake_course, SEED_DOC_LECTURE_KEY))
        assert resp.status_code == 404

    def test_nonexistent_lecture_returns_404(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        mock_cloudfront: Mock,
    ) -> None:
        fake_lecture = "00000000-0000-4000-c000-999999999999"
        resp = test_client.get(_url(SEED_COURSE_KEY, fake_lecture))
        assert resp.status_code == 404

    def test_cloudfront_failure_returns_500(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_doc_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        mock_cloudfront.generate_signed_url.return_value = None
        resp = test_client.get(_url(SEED_COURSE_KEY, SEED_DOC_LECTURE_KEY))
        assert resp.status_code == 500
        assert "署名付きURL" in resp.json()["detail"]

    def test_student_can_access(
        self,
        test_client: TestClient,
        as_student: User,
        seed_course: Course,
        seed_doc_lecture: Lecture,
        mock_cloudfront: Mock,
    ) -> None:
        """Students should also be able to fetch document URLs."""
        resp = test_client.get(_url(SEED_COURSE_KEY, SEED_DOC_LECTURE_KEY))
        assert resp.status_code == 200
        assert "url" in resp.json()
