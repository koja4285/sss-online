"""
E2E service tests for /admin/lectures endpoints.

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

import string
import uuid
from typing import List
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from models.course import Course
from models.lecture import Lecture
from models.user import User
from tests.e2e.conftest import (
    SEED_COURSE_KEY,
    SEED_COURSE_WITH_LECTURES_KEY,
    SEED_LECTURE_KEYS,
)

pytestmark = pytest.mark.integration

BASE_URL = "/admin/lectures"


# ===================================================================
# GET /admin/lectures?courseKey=xxx
# ===================================================================


class TestListLectures:
    def test_list_lectures_empty(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        resp = test_client.get(BASE_URL, params={"courseKey": SEED_COURSE_KEY})
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_lectures_returns_lectures(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.get(
            BASE_URL, params={"courseKey": SEED_COURSE_WITH_LECTURES_KEY}
        )
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 2
        keys = {lec["lectureKey"] for lec in data}
        assert keys == set(SEED_LECTURE_KEYS)

    def test_list_lectures_missing_course_key(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 422
        assert resp.json()["detail"][0]["msg"] == "Field required"

    def test_list_lectures_nonexistent_course(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(BASE_URL, params={"courseKey": str(uuid.uuid4())})
        assert resp.status_code == 404
        assert resp.json()["detail"] == "リソースが見つかりません"


# ===================================================================
# GET /admin/lectures/{lecture_key}
# ===================================================================


class TestGetLecture:
    def test_get_lecture_by_key(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["lectureKey"] == SEED_LECTURE_KEYS[0]
        assert data["title"] == "テスト講義"
        assert data["courseKey"] == SEED_COURSE_WITH_LECTURES_KEY
        assert data["createdDate"] is not None

    def test_get_lecture_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_get_lecture_invalid_uuid(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/not-a-valid-uuid")
        assert resp.status_code == 422


# ===================================================================
# POST /admin/lectures
# ===================================================================


class TestCreateLecture:
    def test_create_lecture_minimal(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        payload = {"title": "最小講義", "courseKey": SEED_COURSE_KEY}
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["title"] == "最小講義"
        assert data["courseKey"] == SEED_COURSE_KEY
        assert data["kind"] is None
        assert data["url"] is None
        assert data["fileName"] is None
        assert data["parentLectureKey"] is None
        uuid.UUID(data["lectureKey"])  # valid UUID

    def test_create_lecture_full(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        payload = {
            "title": "フル講義",
            "courseKey": SEED_COURSE_KEY,
            "kind": 1,
            "url": "https://example.com/video.mp4",
            "fileName": "video.mp4",
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["title"] == "フル講義"
        assert data["kind"] == 1
        assert data["url"] == "https://example.com/video.mp4"
        assert data["fileName"] == "video.mp4"

    def test_create_lecture_with_parent(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        payload = {
            "title": "子講義",
            "courseKey": SEED_COURSE_WITH_LECTURES_KEY,
            "parentLectureKey": SEED_LECTURE_KEYS[0],
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["parentLectureKey"] == SEED_LECTURE_KEYS[0]

    def test_create_lecture_invalid_course_key(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {"title": "失敗講義", "courseKey": str(uuid.uuid4())}
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 404

    def test_create_lecture_auto_sort_no(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        """New lecture in a course with existing lectures gets sort_no = max + 1."""
        payload = {
            "title": "自動ソート講義",
            "courseKey": SEED_COURSE_WITH_LECTURES_KEY,
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        # Seed lectures have sort_no=0, so new one should be 1
        assert data["sortNo"] == 1

    def test_create_lecture_verify_persistence(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        payload = {"title": "永続化テスト講義", "courseKey": SEED_COURSE_KEY}
        create_resp = test_client.post(BASE_URL, json=payload)
        assert create_resp.status_code == 201

        lecture_key = create_resp.json()["lectureKey"]

        get_resp = test_client.get(f"{BASE_URL}/{lecture_key}")
        assert get_resp.status_code == 200
        assert get_resp.json()["title"] == "永続化テスト講義"


# ===================================================================
# PUT /admin/lectures/{lecture_key}
# ===================================================================


class TestUpdateLecture:
    def test_update_lecture_title(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        payload = {"title": "更新タイトル"}
        resp = test_client.put(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["title"] == "更新タイトル"
        assert data["lectureKey"] == SEED_LECTURE_KEYS[0]
        assert data["courseKey"] == SEED_COURSE_WITH_LECTURES_KEY

    def test_update_lecture_move_to_different_course(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
        seed_course: Course,
    ) -> None:
        payload = {"courseKey": SEED_COURSE_KEY}
        resp = test_client.put(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["courseKey"] == SEED_COURSE_KEY

    def test_update_lecture_set_parent(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        payload = {"parentLectureKey": SEED_LECTURE_KEYS[0]}
        resp = test_client.put(f"{BASE_URL}/{SEED_LECTURE_KEYS[1]}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["parentLectureKey"] == SEED_LECTURE_KEYS[0]

    def test_update_lecture_remove_parent(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        # First set a parent
        set_payload = {"parentLectureKey": SEED_LECTURE_KEYS[0]}
        test_client.put(f"{BASE_URL}/{SEED_LECTURE_KEYS[1]}", json=set_payload)

        # Then remove it
        remove_payload = {"parentLectureKey": None}
        resp = test_client.put(
            f"{BASE_URL}/{SEED_LECTURE_KEYS[1]}", json=remove_payload
        )
        assert resp.status_code == 200

        data = resp.json()
        assert data["parentLectureKey"] is None

    def test_update_lecture_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {"title": "ゴースト"}
        resp = test_client.put(f"{BASE_URL}/{uuid.uuid4()}", json=payload)
        assert resp.status_code == 404


# ===================================================================
# DELETE /admin/lectures/{lecture_key}
# ===================================================================


class TestDeleteLecture:
    def test_delete_lecture(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert resp.status_code == 204

    def test_delete_lecture_verify_gone(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        del_resp = test_client.delete(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert del_resp.status_code == 204

        get_resp = test_client.get(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert get_resp.status_code == 404

    def test_delete_lecture_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{uuid.uuid4()}")
        assert resp.status_code == 404


# ===================================================================
# Full CRUD lifecycle
# ===================================================================


class TestFullCrudLifecycle:
    def test_full_crud_lifecycle(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        # 1. Create
        create_payload = {
            "title": "ライフサイクル講義",
            "courseKey": SEED_COURSE_KEY,
            "kind": 2,
            "url": "https://example.com/lc.mp4",
        }
        create_resp = test_client.post(BASE_URL, json=create_payload)
        assert create_resp.status_code == 201

        created = create_resp.json()
        lecture_key = created["lectureKey"]
        uuid.UUID(lecture_key)

        assert created["title"] == "ライフサイクル講義"
        assert created["kind"] == 2
        assert created["courseKey"] == SEED_COURSE_KEY

        # 2. Read
        get_resp = test_client.get(f"{BASE_URL}/{lecture_key}")
        assert get_resp.status_code == 200
        fetched = get_resp.json()
        assert fetched["title"] == "ライフサイクル講義"
        assert fetched["url"] == "https://example.com/lc.mp4"

        # 3. Update
        update_payload = {"title": "更新ライフサイクル", "kind": 3}
        update_resp = test_client.put(f"{BASE_URL}/{lecture_key}", json=update_payload)
        assert update_resp.status_code == 200
        updated = update_resp.json()
        assert updated["title"] == "更新ライフサイクル"
        assert updated["kind"] == 3
        # courseKey should remain unchanged
        assert updated["courseKey"] == SEED_COURSE_KEY

        # 4. Read again — confirm update persisted
        get2_resp = test_client.get(f"{BASE_URL}/{lecture_key}")
        assert get2_resp.status_code == 200
        fetched2 = get2_resp.json()
        assert fetched2["title"] == "更新ライフサイクル"
        assert fetched2["kind"] == 3

        # 5. Delete
        del_resp = test_client.delete(f"{BASE_URL}/{lecture_key}")
        assert del_resp.status_code == 204

        # 6. Verify gone
        gone_resp = test_client.get(f"{BASE_URL}/{lecture_key}")
        assert gone_resp.status_code == 404


# ===================================================================
# Storage type (S3 / LOCAL) and HLS conversion trigger
# ===================================================================


def _lecture_payload(**overrides) -> dict:
    payload = {
        "title": "保存先テスト",
        "courseKey": SEED_COURSE_KEY,
        "kind": 1,
        "url": "videos/course_1/video.mp4",
    }
    payload.update(overrides)
    return payload


class TestLectureStorageType:
    def test_create_lecture_defaults_to_s3(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        with patch("routers.admin_lectures.mediaconvert_service"):
            resp = test_client.post(BASE_URL, json=_lecture_payload())
        assert resp.status_code == 201
        assert resp.json()["storageType"] == "S3"

    def test_create_s3_video_lecture_starts_processing(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        with patch("routers.admin_lectures.mediaconvert_service") as mock_mc:
            resp = test_client.post(BASE_URL, json=_lecture_payload(storageType="S3"))
        assert resp.status_code == 201
        mock_mc.start_processing_background.assert_called_once()

    def test_create_local_video_lecture_skips_processing(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        with patch("routers.admin_lectures.mediaconvert_service") as mock_mc:
            resp = test_client.post(
                BASE_URL,
                json=_lecture_payload(
                    storageType="LOCAL", url="abc_video.mp4", fileName="video.mp4"
                ),
            )
        assert resp.status_code == 201
        data = resp.json()
        assert data["storageType"] == "LOCAL"
        assert data["url"] == "abc_video.mp4"
        mock_mc.start_processing_background.assert_not_called()

    def test_create_local_non_video_lecture_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        resp = test_client.post(
            BASE_URL,
            json=_lecture_payload(kind=2, storageType="LOCAL", url="report.pdf"),
        )
        assert resp.status_code == 400
        assert "ローカル保存は動画講義のみ" in resp.json()["detail"]

    def test_create_lecture_invalid_storage_type_returns_422(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
    ) -> None:
        resp = test_client.post(BASE_URL, json=_lecture_payload(storageType="FTP"))
        assert resp.status_code == 422

    def test_update_to_local_skips_processing(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_lectures: List[Lecture],
    ) -> None:
        with patch("routers.admin_lectures.mediaconvert_service") as mock_mc:
            resp = test_client.put(
                f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}",
                json={"kind": 1, "storageType": "LOCAL", "url": "abc_video.mp4"},
            )
        assert resp.status_code == 200
        assert resp.json()["storageType"] == "LOCAL"
        mock_mc.start_processing_background.assert_not_called()

    def test_update_local_lecture_to_non_video_returns_400(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.put(
            f"{BASE_URL}/{seed_local_video_lecture.lecture_key}", json={"kind": 2}
        )
        assert resp.status_code == 400

    def test_update_switch_local_to_s3_starts_processing(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        """Switching to S3 with a new key triggers HLS conversion."""
        with patch("routers.admin_lectures.mediaconvert_service") as mock_mc:
            resp = test_client.put(
                f"{BASE_URL}/{seed_local_video_lecture.lecture_key}",
                json={"storageType": "S3", "url": "videos/course_1/new.mp4"},
            )
        assert resp.status_code == 200
        assert resp.json()["storageType"] == "S3"
        mock_mc.start_processing_background.assert_called_once()

    def test_update_without_storage_type_keeps_it(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.put(
            f"{BASE_URL}/{seed_local_video_lecture.lecture_key}",
            json={"title": "タイトルだけ変更"},
        )
        assert resp.status_code == 200
        assert resp.json()["storageType"] == "LOCAL"

    def test_get_lecture_returns_storage_type(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_local_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{seed_local_video_lecture.lecture_key}")
        assert resp.status_code == 200
        assert resp.json()["storageType"] == "LOCAL"
