"""
E2E service tests for /admin/courses endpoints.

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

import uuid
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient

from models.course import Course
from models.user import User
from tests.e2e.conftest import (
    ADMIN_USER_KEY,
    SEED_COURSE_KEY,
    SEED_COURSE_WITH_LECTURES_KEY,
    SEED_LECTURE_KEYS,
    STUDENT_USER_KEYS,
)

pytestmark = pytest.mark.integration

BASE_URL = "/admin/courses"


# ===================================================================
# GET /admin/courses
# ===================================================================


class TestGetAllCourses:
    def test_get_all_courses_empty(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_get_all_courses_returns_courses(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course: Course,
        seed_course_with_lectures: Course,
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 2

        keys = {c["courseKey"] for c in data}
        assert SEED_COURSE_KEY in keys
        assert SEED_COURSE_WITH_LECTURES_KEY in keys

        # Verify camelCase fields present
        first = data[0]
        for field in (
            "courseKey",
            "title",
            "description",
            "createdDate",
            "sortNo",
            "userCount",
            "lectureCount",
            "userKeys",
        ):
            assert field in first

    def test_get_all_courses_includes_user_count(
        self, test_client: TestClient, seed_course_with_users: Course
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        course = next(c for c in data if c["courseKey"] == SEED_COURSE_KEY)
        assert course["userCount"] == 2
        assert len(course["userKeys"]) == 2
        assert set(course["userKeys"]) == set(STUDENT_USER_KEYS[:2])

    def test_get_all_courses_includes_lecture_count(
        self,
        test_client: TestClient,
        seed_admin_user: User,
        seed_course_with_lectures: Course,
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        course = next(
            c for c in data if c["courseKey"] == SEED_COURSE_WITH_LECTURES_KEY
        )
        assert course["lectureCount"] == 2


# ===================================================================
# GET /admin/courses/{course_key}
# ===================================================================


class TestGetCourseByKey:
    def test_get_course_by_key(
        self, test_client: TestClient, seed_admin_user: User, seed_course: Course
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_COURSE_KEY}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["courseKey"] == SEED_COURSE_KEY
        assert data["title"] == "テストコース"
        assert data["description"] == "テスト用の説明文"
        assert data["sortNo"] == 1
        assert data["userCount"] == 0
        assert data["lectureCount"] == 0
        assert data["userKeys"] == []
        # createdDate should be set by the server
        assert data["createdDate"] is not None

    def test_get_course_by_key_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        nonexistent = str(uuid.uuid4())
        resp = test_client.get(f"{BASE_URL}/{nonexistent}")
        assert resp.status_code == 404

    def test_get_course_by_key_invalid_uuid(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/not-a-valid-uuid")
        assert resp.status_code == 422

    def test_get_course_by_key_with_users(
        self, test_client: TestClient, seed_course_with_users: Course
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_COURSE_KEY}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["userCount"] == 2
        assert set(data["userKeys"]) == set(STUDENT_USER_KEYS[:2])


# ===================================================================
# POST /admin/courses
# ===================================================================


class TestCreateCourse:
    def test_create_course_minimal(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {"title": "最小コース"}
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["title"] == "最小コース"
        assert data["description"] is None
        assert data["sortNo"] == 0
        assert data["userCount"] == 0
        assert data["lectureCount"] == 0
        assert data["userKeys"] == []
        # courseKey should be a valid UUID
        uuid.UUID(data["courseKey"])

    def test_create_course_full(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {
            "title": "フルコース",
            "description": "すべてのフィールドを設定",
            "sortNo": 5,
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["title"] == "フルコース"
        assert data["description"] == "すべてのフィールドを設定"
        assert data["sortNo"] == 5

    def test_create_course_with_user_keys(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        keys_to_assign = STUDENT_USER_KEYS[:2]
        payload = {"title": "ユーザー付きコース", "userKeys": keys_to_assign}
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["userCount"] == 2
        assert set(data["userKeys"]) == set(keys_to_assign)

    def test_create_course_with_invalid_user_key(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {
            "title": "失敗コース",
            "userKeys": [str(uuid.uuid4())],  # valid UUID but doesn't exist
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 404

    def test_create_course_verify_persistence(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {"title": "永続化テスト", "sortNo": 3}
        create_resp = test_client.post(BASE_URL, json=payload)
        assert create_resp.status_code == 201

        course_key = create_resp.json()["courseKey"]

        get_resp = test_client.get(f"{BASE_URL}/{course_key}")
        assert get_resp.status_code == 200

        data = get_resp.json()
        assert data["title"] == "永続化テスト"
        assert data["sortNo"] == 3


# ===================================================================
# PUT /admin/courses/{course_key}
# ===================================================================


class TestUpdateCourse:
    def test_update_course_title(
        self, test_client: TestClient, seed_admin_user: User, seed_course: Course
    ) -> None:
        payload = {"title": "更新タイトル"}
        resp = test_client.put(f"{BASE_URL}/{SEED_COURSE_KEY}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["title"] == "更新タイトル"
        # Other fields should remain
        assert data["courseKey"] == SEED_COURSE_KEY
        assert data["description"] == "テスト用の説明文"

    def test_update_course_user_keys(
        self,
        test_client: TestClient,
        seed_course_with_users: Course,
        seed_users: List[User],
    ) -> None:
        # Initially has 2 users (seed_users[:2]).  Replace with only the 3rd user.
        new_keys = [STUDENT_USER_KEYS[2]]
        payload = {"title": "テストコース", "userKeys": new_keys}
        resp = test_client.put(f"{BASE_URL}/{SEED_COURSE_KEY}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["userCount"] == 1
        assert data["userKeys"] == new_keys

    def test_update_course_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        nonexistent = str(uuid.uuid4())
        payload = {"title": "ゴースト"}
        resp = test_client.put(f"{BASE_URL}/{nonexistent}", json=payload)
        assert resp.status_code == 404


# ===================================================================
# DELETE /admin/courses/{course_key}
# ===================================================================


class TestDeleteCourse:
    def test_delete_course(
        self, test_client: TestClient, seed_admin_user: User, seed_course: Course
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_COURSE_KEY}")
        assert resp.status_code == 204

    def test_delete_course_verify_gone(
        self, test_client: TestClient, seed_admin_user: User, seed_course: Course
    ) -> None:
        del_resp = test_client.delete(f"{BASE_URL}/{SEED_COURSE_KEY}")
        assert del_resp.status_code == 204

        get_resp = test_client.get(f"{BASE_URL}/{SEED_COURSE_KEY}")
        assert get_resp.status_code == 404

    def test_delete_course_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        nonexistent = str(uuid.uuid4())
        resp = test_client.delete(f"{BASE_URL}/{nonexistent}")
        assert resp.status_code == 404


# ===================================================================
# Full CRUD lifecycle
# ===================================================================


class TestFullCrudLifecycle:
    def test_full_crud_lifecycle(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        # 1. Create
        create_payload = {
            "title": "ライフサイクルコース",
            "description": "E2Eテスト",
            "sortNo": 10,
            "userKeys": [STUDENT_USER_KEYS[0]],
        }
        create_resp = test_client.post(BASE_URL, json=create_payload)
        assert create_resp.status_code == 201

        created = create_resp.json()
        course_key = created["courseKey"]
        uuid.UUID(course_key)  # valid UUID

        assert created["title"] == "ライフサイクルコース"
        assert created["userCount"] == 1

        # 2. Read
        get_resp = test_client.get(f"{BASE_URL}/{course_key}")
        assert get_resp.status_code == 200
        fetched = get_resp.json()
        assert fetched["title"] == "ライフサイクルコース"
        assert fetched["description"] == "E2Eテスト"
        assert fetched["sortNo"] == 10
        assert fetched["userKeys"] == [STUDENT_USER_KEYS[0]]

        # 3. Update
        update_payload = {
            "title": "更新ライフサイクル",
            "sortNo": 20,
            "userKeys": STUDENT_USER_KEYS[:3],
        }
        update_resp = test_client.put(f"{BASE_URL}/{course_key}", json=update_payload)
        assert update_resp.status_code == 200
        updated = update_resp.json()
        assert updated["title"] == "更新ライフサイクル"
        assert updated["sortNo"] == 20
        assert updated["userCount"] == 3
        assert set(updated["userKeys"]) == set(STUDENT_USER_KEYS[:3])

        # 4. Read again — confirm update persisted
        get2_resp = test_client.get(f"{BASE_URL}/{course_key}")
        assert get2_resp.status_code == 200
        fetched2 = get2_resp.json()
        assert fetched2["title"] == "更新ライフサイクル"
        assert fetched2["userCount"] == 3

        # 5. Delete
        del_resp = test_client.delete(f"{BASE_URL}/{course_key}")
        assert del_resp.status_code == 204

        # 6. Verify gone
        gone_resp = test_client.get(f"{BASE_URL}/{course_key}")
        assert gone_resp.status_code == 404
