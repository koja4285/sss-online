"""
E2E service tests for /admin/video-processing endpoints.

These tests hit real FastAPI endpoints backed by a real MySQL database.
MediaConvert and S3 services are patched at the module level — these tests
validate endpoint logic (routing, request validation, auth, DB key resolution,
response structure), not AWS correctness.
BackgroundTasks.add_task is patched so background jobs never execute.

Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

import uuid
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from models.lecture import Lecture
from models.user import User
from models.video_processing import ProcessingStatus, VideoProcessing
from tests.e2e.conftest import (
    SEED_LECTURE_NO_VIDEO_KEY,
    SEED_LECTURE_WITH_VIDEO_KEY,
    SEED_VP_PROCESSING_KEY,
    SEED_VP_COMPLETED_KEY,
    SEED_VP_FAILED_KEY,
    SEED_VP_PENDING_KEY,
)

pytestmark = pytest.mark.integration

BASE_URL = "/admin/video-processing"


# ---------------------------------------------------------------------------
# Shared mock fixtures
# ---------------------------------------------------------------------------
@pytest.fixture()
def mock_mediaconvert():
    """Patch mediaconvert_service used by admin_video_processing endpoints."""
    with patch("routers.admin_video_processing.mediaconvert_service") as m:
        m.create_hls_job.return_value = {"job_id": "JOB-TEST-001"}
        m.sync_job_status.return_value = {"progress": 50}
        yield m


@pytest.fixture()
def mock_s3():
    """Patch s3_service used by admin_video_processing endpoints."""
    with patch("routers.admin_video_processing.s3_service") as m:
        m.generate_presigned_url.return_value = "https://presigned-url.example.com"
        yield m


@pytest.fixture()
def mock_bg_tasks():
    """Patch BackgroundTasks.add_task so background jobs never execute."""
    with patch("fastapi.BackgroundTasks.add_task") as m:
        yield m


# ===================================================================
# POST /admin/video-processing/start/{lecture_key}
# ===================================================================
class TestStartVideoProcessing:
    def test_start_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lecture_with_video: Lecture,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/start/{SEED_LECTURE_WITH_VIDEO_KEY}",
        )
        assert resp.status_code == 201
        data = resp.json()
        uuid.UUID(data["videoProcessingKey"])  # valid UUID
        assert data["status"] == "PENDING"
        assert data["lectureKey"] == SEED_LECTURE_WITH_VIDEO_KEY
        mock_bg_tasks.assert_called_once()
        # First positional arg to add_task is the callable
        assert mock_bg_tasks.call_args[0][0].__name__ == "_start_mediaconvert_job"

    def test_start_lecture_not_found(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_bg_tasks: Mock,
    ) -> None:
        fake_key = "00000000-0000-4000-c000-999999999999"
        resp = test_client.post(f"{BASE_URL}/start/{fake_key}")
        assert resp.status_code == 404

    def test_start_invalid_lecture_key(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(f"{BASE_URL}/start/not-a-uuid")
        assert resp.status_code == 422

    def test_start_lecture_no_video(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lecture_no_video: Lecture,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/start/{SEED_LECTURE_NO_VIDEO_KEY}",
        )
        assert resp.status_code == 400
        assert "動画ファイルが設定されていません" in resp.json()["detail"]

    def test_start_already_pending(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_pending: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/start/{SEED_LECTURE_WITH_VIDEO_KEY}",
        )
        assert resp.status_code == 400
        assert "既に処理中です" in resp.json()["detail"]

    def test_start_already_processing(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_active: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/start/{SEED_LECTURE_WITH_VIDEO_KEY}",
        )
        assert resp.status_code == 400
        assert "既に処理中です" in resp.json()["detail"]


# ===================================================================
# GET /admin/video-processing/{video_processing_key}
# ===================================================================
class TestGetVideoProcessingStatus:
    def test_get_completed_returns_detail(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_VP_COMPLETED_KEY}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["videoProcessingKey"] == SEED_VP_COMPLETED_KEY
        assert data["lectureKey"] == SEED_LECTURE_WITH_VIDEO_KEY
        # Completed record has output_urls stored, so presigned URL should appear
        assert data["hlsUrl"] is not None
        assert data["thumbnailUrl"] is not None
        assert data["jobId"] == "JOB-DONE-001"

    def test_get_processing_mediaconvert_complete(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_active: VideoProcessing,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        """When MediaConvert reports COMPLETE, response status should be COMPLETED."""
        mock_mediaconvert.sync_job_status.return_value = {
            "status": ProcessingStatus.COMPLETED,
            "progress": 100,
            "outputs": {
                "hls_master_url": "s3://test-bucket/processed/master.m3u8",
                "thumbnail_url": "s3://test-bucket/thumbnails/thumb.jpg",
            },
        }
        resp = test_client.get(f"{BASE_URL}/{SEED_VP_PROCESSING_KEY}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "COMPLETED"
        assert data["progress"] == 100
        assert data["hlsUrl"] is not None
        assert data["thumbnailUrl"] is not None

    def test_get_processing_mediaconvert_error(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_active: VideoProcessing,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        """When MediaConvert reports ERROR, response status should be FAILED."""
        mock_mediaconvert.sync_job_status.return_value = {
            "status": ProcessingStatus.FAILED,
            "error_message": "変換エラーが発生しました",
        }
        resp = test_client.get(f"{BASE_URL}/{SEED_VP_PROCESSING_KEY}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "FAILED"
        assert data["errorMessage"] is not None

    def test_get_progressing_returns_progress(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_active: VideoProcessing,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        mock_mediaconvert.get_job_status.return_value = {
            "status": "PROGRESSING",
            "progress": 50,
        }
        resp = test_client.get(f"{BASE_URL}/{SEED_VP_PROCESSING_KEY}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["progress"] == 50

    def test_get_not_found(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        fake_key = "00000000-0000-4000-d000-999999999999"
        resp = test_client.get(f"{BASE_URL}/{fake_key}")
        assert resp.status_code == 404

    def test_get_invalid_key(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/not-a-uuid")
        assert resp.status_code == 422


# ===================================================================
# GET /admin/video-processing/lecture/{lecture_key}
# ===================================================================
class TestGetLectureProcessingStatus:
    def test_get_by_lecture_key_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        resp = test_client.get(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}",
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["lectureKey"] == SEED_LECTURE_WITH_VIDEO_KEY

    def test_get_lecture_not_found(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        fake_key = "00000000-0000-4000-c000-999999999999"
        resp = test_client.get(f"{BASE_URL}/lecture/{fake_key}")
        assert resp.status_code == 404

    def test_get_no_processing_record(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lecture_with_video: Lecture,
        mock_mediaconvert: Mock,
        mock_s3: Mock,
    ) -> None:
        """Lecture exists but has no processing record → 404."""
        resp = test_client.get(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}",
        )
        assert resp.status_code == 404
        assert "処理記録が見つかりません" in resp.json()["detail"]


# ===================================================================
# GET /admin/video-processing
# ===================================================================
class TestListVideoProcessing:
    def test_list_empty(
        self,
        test_client: TestClient,
        seed_admin_user: User,
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_returns_records(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        seed_vp_failed: VideoProcessing,
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2
        keys = {item["videoProcessingKey"] for item in data}
        assert SEED_VP_COMPLETED_KEY in keys
        assert SEED_VP_FAILED_KEY in keys

    def test_list_filter_by_status(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        seed_vp_failed: VideoProcessing,
    ) -> None:
        resp = test_client.get(BASE_URL, params={"filter_status": "completed"})
        assert resp.status_code == 200
        data = resp.json()
        assert all(item["status"] == "COMPLETED" for item in data)
        keys = {item["videoProcessingKey"] for item in data}
        assert SEED_VP_COMPLETED_KEY in keys
        assert SEED_VP_FAILED_KEY not in keys


# ===================================================================
# POST /admin/video-processing/lecture/{lecture_key}/retry
# ===================================================================
class TestRetryLectureVideoProcessing:
    def test_retry_lecture_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_failed: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry processing for a failed lecture by lecture_key."""
        resp = test_client.post(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}/retry"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["lectureKey"] == SEED_LECTURE_WITH_VIDEO_KEY
        assert data["status"] == "PENDING"
        mock_bg_tasks.assert_called_once()
        assert mock_bg_tasks.call_args[0][0].__name__ == "_start_mediaconvert_job"

    def test_retry_lecture_no_processing_record(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lecture_with_video: Lecture,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry when lecture exists but has no processing record → 404."""
        resp = test_client.post(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}/retry"
        )
        assert resp.status_code == 404
        assert "この講義の処理記録が見つかりません" in resp.json()["detail"]

    def test_retry_lecture_already_pending(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_pending: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry when processing is already PENDING → 400."""
        resp = test_client.post(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}/retry"
        )
        assert resp.status_code == 400
        assert "処理は既に進行中です" in resp.json()["detail"]

    def test_retry_lecture_already_processing(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_active: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry when processing is already PROCESSING → 400."""
        resp = test_client.post(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}/retry"
        )
        assert resp.status_code == 400
        assert "処理は既に進行中です" in resp.json()["detail"]

    def test_retry_lecture_already_completed(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry when processing is already COMPLETED → 400."""
        resp = test_client.post(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}/retry"
        )
        assert resp.status_code == 400
        assert "動画は既に処理済みです" in resp.json()["detail"]

    def test_retry_lecture_no_video_file(
        self,
        test_client: TestClient,
        seed_vp_failed: VideoProcessing,
        db_session: Session,
    ) -> None:
        """Retry when lecture has no video URL → 400.

        This test manually updates the lecture URL to None to simulate the error case.
        """
        # Find the lecture associated with seed_vp_failed and clear its URL
        lecture = (
            db_session.query(Lecture)
            .filter(Lecture.id == seed_vp_failed.lecture_id)
            .first()
        )
        if lecture:
            lecture.url = None
            db_session.commit()
        db_session.close()

        resp = test_client.post(
            f"{BASE_URL}/lecture/{SEED_LECTURE_WITH_VIDEO_KEY}/retry"
        )
        assert resp.status_code == 400
        assert "講義または動画ファイルが見つかりません" in resp.json()["detail"]

    def test_retry_lecture_not_found(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry with non-existent lecture_key → 404."""
        fake_key = "00000000-0000-4000-c000-999999999999"
        resp = test_client.post(f"{BASE_URL}/lecture/{fake_key}/retry")
        assert resp.status_code == 404

    def test_retry_lecture_invalid_key(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_bg_tasks: Mock,
    ) -> None:
        """Retry with invalid lecture_key format → 422."""
        resp = test_client.post(f"{BASE_URL}/lecture/not-a-uuid/retry")
        assert resp.status_code == 422


# ===================================================================
# POST /admin/video-processing/{video_processing_key}/retry
# ===================================================================
class TestRetryFailedProcessing:
    def test_retry_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_failed: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(f"{BASE_URL}/{SEED_VP_FAILED_KEY}/retry")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "PENDING"
        mock_bg_tasks.assert_called_once()
        assert mock_bg_tasks.call_args[0][0].__name__ == "_start_mediaconvert_job"

    def test_retry_not_failed_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        mock_bg_tasks: Mock,
    ) -> None:
        resp = test_client.post(f"{BASE_URL}/{SEED_VP_COMPLETED_KEY}/retry")
        assert resp.status_code == 400
        assert "失敗した処理のみリトライできます" in resp.json()["detail"]

    def test_retry_not_found(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        mock_bg_tasks: Mock,
    ) -> None:
        fake_key = "00000000-0000-4000-d000-999999999999"
        resp = test_client.post(f"{BASE_URL}/{fake_key}/retry")
        assert resp.status_code == 404


# ===================================================================
# GET /admin/video-processing/stats/overview
# ===================================================================
class TestGetProcessingStats:
    def test_stats_returns_dict(
        self,
        test_client: TestClient,
        seed_admin_user: User,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/stats/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, dict)
        # Verify expected keys from get_processing_stats()
        for key in ("pending", "processing", "completed", "failed"):
            assert key in data
            assert isinstance(data[key], int)

    def test_stats_reflects_seeded_data(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
        seed_vp_failed: VideoProcessing,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/stats/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert data["completed"] >= 1
        assert data["failed"] >= 1


# ===================================================================
# DELETE /admin/video-processing/{video_processing_key}
# ===================================================================
class TestDeleteProcessingRecord:
    def test_delete_completed_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_completed: VideoProcessing,
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_VP_COMPLETED_KEY}")
        assert resp.status_code == 204

    def test_delete_failed_success(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_failed: VideoProcessing,
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_VP_FAILED_KEY}")
        assert resp.status_code == 204

    def test_delete_active_job_blocked(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_pending: VideoProcessing,
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_VP_PENDING_KEY}")
        assert resp.status_code == 400
        assert "処理中のジョブは削除できません" in resp.json()["detail"]

    def test_delete_processing_job_blocked(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_vp_active: VideoProcessing,
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_VP_PROCESSING_KEY}")
        assert resp.status_code == 400
        assert "処理中のジョブは削除できません" in resp.json()["detail"]

    def test_delete_not_found(
        self,
        test_client: TestClient,
        seed_admin_user: User,
    ) -> None:
        fake_key = "00000000-0000-4000-d000-999999999999"
        resp = test_client.delete(f"{BASE_URL}/{fake_key}")
        assert resp.status_code == 404
