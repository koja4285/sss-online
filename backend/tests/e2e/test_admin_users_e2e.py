"""
E2E service tests for /admin/users endpoints.

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
"""

import uuid
from datetime import datetime, timezone
from typing import List

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from models.course import Course
from models.lecture import Lecture
from models.user_lecture import UserLecture, UserLectureStatus
from models.user import User
from tests.e2e.conftest import (
    ADMIN_USER_KEY,
    STUDENT_USER_KEYS,
)

pytestmark = pytest.mark.integration

BASE_URL = "/admin/users"
RECENT_ACTIVITIES_URL = f"{BASE_URL}/recent-activities"


@pytest.fixture()
def seed_recent_activities(
    db_session: Session, seed_users: List[User]
) -> List[UserLecture]:
    """Insert two user-lecture activities with deterministic ordering."""
    course = Course(
        title="活動確認コース",
        description="recent-activities endpoint用のテストコース",
        sort_no=1,
    )
    db_session.add(course)
    db_session.flush()

    lecture_1 = Lecture(
        title="講義1",
        course_id=course.id,
        sort_no=1,
    )
    lecture_2 = Lecture(
        title="講義2",
        course_id=course.id,
        sort_no=2,
    )
    db_session.add_all([lecture_1, lecture_2])
    db_session.flush()

    older = UserLecture(
        user_id=seed_users[0].id,
        course_id=course.id,
        lecture_id=lecture_1.id,
        status=UserLectureStatus.IN_PROGRESS,
        created_date=datetime(2025, 1, 1, 9, 0, tzinfo=timezone.utc),
        updated_date=datetime(2025, 1, 1, 9, 10, tzinfo=timezone.utc),
    )
    newer = UserLecture(
        user_id=seed_users[1].id,
        course_id=course.id,
        lecture_id=lecture_2.id,
        status=UserLectureStatus.COMPLETED,
        created_date=datetime(2025, 1, 1, 10, 0, tzinfo=timezone.utc),
        updated_date=datetime(2025, 1, 1, 10, 20, tzinfo=timezone.utc),
    )
    db_session.add_all([older, newer])
    db_session.flush()
    return [older, newer]


# ===================================================================
# GET /admin/users
# ===================================================================


class TestGetAllUsers:
    def test_get_all_users_only_admin(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 1
        assert data[0]["userKey"] == ADMIN_USER_KEY

    def test_get_all_users_returns_all(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        # seed_users fixture depends on seed_admin_user → (1 admin) + (3 students) = 4
        assert len(data) == 4

        keys = {u["userKey"] for u in data}
        assert ADMIN_USER_KEY in keys
        for sk in STUDENT_USER_KEYS:
            assert sk in keys


# ===================================================================
# GET /admin/users/recent-activities
# ===================================================================


class TestGetRecentActivities:
    def test_get_recent_activities_empty(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(RECENT_ACTIVITIES_URL)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_get_recent_activities_returns_latest_first(
        self,
        test_client: TestClient,
        seed_recent_activities: List[UserLecture],
    ) -> None:
        resp = test_client.get(RECENT_ACTIVITIES_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 2

        # Ordered by updatedDate DESC from the endpoint query
        assert data[0]["status"] == "COMPLETED"
        assert data[0]["studentName"] == "生徒2"
        assert data[0]["lectureTitle"] == "講義2"
        assert data[0]["userKey"] == STUDENT_USER_KEYS[1]

        assert data[1]["status"] == "IN_PROGRESS"
        assert data[1]["studentName"] == "生徒1"
        assert data[1]["lectureTitle"] == "講義1"
        assert data[1]["userKey"] == STUDENT_USER_KEYS[0]

        uuid.UUID(data[0]["courseKey"])
        uuid.UUID(data[0]["lectureKey"])
        assert data[0]["when"] is not None

    def test_get_recent_activities_respects_limit(
        self,
        test_client: TestClient,
        seed_recent_activities: List[UserLecture],
    ) -> None:
        resp = test_client.get(RECENT_ACTIVITIES_URL, params={"limit": 1})
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 1
        assert data[0]["status"] == "COMPLETED"
        assert data[0]["studentName"] == "生徒2"

    @pytest.mark.parametrize("invalid_limit", [0, 11])
    def test_get_recent_activities_invalid_limit(
        self,
        invalid_limit: int,
        test_client: TestClient,
        seed_admin_user: User,
    ) -> None:
        resp = test_client.get(RECENT_ACTIVITIES_URL, params={"limit": invalid_limit})
        assert resp.status_code == 422


# ===================================================================
# GET /admin/users/{user_key}
# ===================================================================


class TestGetUserByKey:
    def test_get_user_by_key(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["userKey"] == STUDENT_USER_KEYS[0]
        assert data["username"] == "student1"
        assert data["realName"] == "生徒1"
        assert data["role"] == 2
        assert data["school"] == "テスト校"
        assert data["grade"] == 1
        assert data["email"] == "student1@example.com"
        assert data["createdDate"] is not None

    def test_get_user_by_key_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        nonexistent = str(uuid.uuid4())
        resp = test_client.get(f"{BASE_URL}/{nonexistent}")
        assert resp.status_code == 404

    def test_get_user_by_key_invalid_uuid(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/not-a-valid-uuid")
        assert resp.status_code == 422


# ===================================================================
# POST /admin/users
# ===================================================================


class TestCreateUser:
    def test_create_user_minimal(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        # No password — should fall back to the default password
        payload = {
            "username": "newuser",
            "realName": "新規ユーザー",
            "grade": 2,
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        uuid.UUID(data["userKey"])  # valid UUID
        assert data["username"] == "newuser"
        assert data["realName"] == "新規ユーザー"
        assert data["role"] == 2  # default student
        assert data["school"] == ""  # default empty
        assert data["grade"] == 2

    def test_create_user_with_explicit_password(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        # Explicit password — should be used instead of the default
        payload = {
            "username": "userpassword",
            "realName": "パスワードテスト",
            "grade": 1,
            "password": "mySecretPass",
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201
        assert resp.json()["username"] == "userpassword"

    def test_create_user_full(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {
            "username": "fulluser",
            "realName": "フルユーザー",
            "role": 2,
            "school": "テスト校",
            "grade": 3,
            "email": "full@example.com",
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201

        data = resp.json()
        assert data["username"] == "fulluser"
        assert data["realName"] == "フルユーザー"
        assert data["role"] == 2
        assert data["school"] == "テスト校"
        assert data["grade"] == 3
        assert data["email"] == "full@example.com"

    def test_create_user_admin_role(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {
            "username": "newadmin",
            "realName": "新管理者",
            "role": 1,
            "grade": 1,
        }
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 201
        assert resp.json()["role"] == 1

    def test_create_user_duplicate_username(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {
            "username": "dupuser",
            "realName": "重複テスト",
            "grade": 1,
        }
        resp1 = test_client.post(BASE_URL, json=payload)
        assert resp1.status_code == 201

        resp2 = test_client.post(BASE_URL, json=payload)
        assert resp2.status_code == 409
        assert resp2.json()["detail"] == "ユーザー名は既に使用されています"

    def test_create_user_verify_persistence(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        payload = {
            "username": "persistuser",
            "realName": "永続化テスト",
            "grade": 2,
            "email": "persist@example.com",
        }
        create_resp = test_client.post(BASE_URL, json=payload)
        assert create_resp.status_code == 201

        user_key = create_resp.json()["userKey"]

        get_resp = test_client.get(f"{BASE_URL}/{user_key}")
        assert get_resp.status_code == 200

        data = get_resp.json()
        assert data["username"] == "persistuser"
        assert data["realName"] == "永続化テスト"
        assert data["email"] == "persist@example.com"

    def test_create_user_missing_required_fields(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        resp = test_client.post(BASE_URL, json={})
        assert resp.status_code == 422


# ===================================================================
# PUT /admin/users/{user_key}
# ===================================================================


class TestUpdateUser:
    def test_update_user_single_field(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        payload = {"realName": "更新された名前"}
        resp = test_client.put(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["realName"] == "更新された名前"
        # Other fields unchanged
        assert data["userKey"] == STUDENT_USER_KEYS[0]
        assert data["username"] == "student1"
        assert data["school"] == "テスト校"

    def test_update_user_multiple_fields(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        payload = {"school": "新しい学校", "grade": 6}
        resp = test_client.put(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["school"] == "新しい学校"
        assert data["grade"] == 6

    def test_update_user_password(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        payload = {"password": "newpassword123"}
        resp = test_client.put(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}", json=payload)
        assert resp.status_code == 200
        # Password is not in UserResponse — just verify 200

    def test_update_user_not_found(
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        nonexistent = str(uuid.uuid4())
        payload = {"realName": "ゴースト"}
        resp = test_client.put(f"{BASE_URL}/{nonexistent}", json=payload)
        assert resp.status_code == 404

    def test_update_user_partial_no_side_effects(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        # Read original state
        original = test_client.get(f"{BASE_URL}/{STUDENT_USER_KEYS[1]}").json()

        # Update only email
        payload = {"email": "newemail@example.com"}
        resp = test_client.put(f"{BASE_URL}/{STUDENT_USER_KEYS[1]}", json=payload)
        assert resp.status_code == 200

        # Re-read and verify only email changed
        updated = test_client.get(f"{BASE_URL}/{STUDENT_USER_KEYS[1]}").json()
        assert updated["email"] == "newemail@example.com"
        assert updated["realName"] == original["realName"]
        assert updated["school"] == original["school"]
        assert updated["grade"] == original["grade"]
        assert updated["role"] == original["role"]


# ===================================================================
# DELETE /admin/users/{user_key}
# ===================================================================


class TestDeleteUser:
    def test_delete_user(self, test_client: TestClient, seed_users: List[User]) -> None:
        resp = test_client.delete(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}")
        assert resp.status_code == 204

    def test_delete_user_verify_gone(
        self, test_client: TestClient, seed_users: List[User]
    ) -> None:
        del_resp = test_client.delete(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}")
        assert del_resp.status_code == 204

        get_resp = test_client.get(f"{BASE_URL}/{STUDENT_USER_KEYS[0]}")
        assert get_resp.status_code == 404

    def test_delete_user_not_found(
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
        self, test_client: TestClient, seed_admin_user: User
    ) -> None:
        # 1. Create
        create_payload = {
            "username": "lifecycle_user",
            "realName": "ライフサイクルユーザー",
            "role": 2,
            "school": "テスト校",
            "grade": 3,
            "email": "lifecycle@example.com",
        }
        create_resp = test_client.post(BASE_URL, json=create_payload)
        assert create_resp.status_code == 201

        created = create_resp.json()
        user_key = created["userKey"]
        uuid.UUID(user_key)  # valid UUID

        assert created["username"] == "lifecycle_user"
        assert created["realName"] == "ライフサイクルユーザー"
        assert created["role"] == 2
        assert created["school"] == "テスト校"
        assert created["grade"] == 3

        # 2. Read
        get_resp = test_client.get(f"{BASE_URL}/{user_key}")
        assert get_resp.status_code == 200
        fetched = get_resp.json()
        assert fetched["username"] == "lifecycle_user"
        assert fetched["email"] == "lifecycle@example.com"

        # 3. Update
        update_payload = {
            "realName": "更新ライフサイクル",
            "school": "新学校",
            "grade": 5,
        }
        update_resp = test_client.put(f"{BASE_URL}/{user_key}", json=update_payload)
        assert update_resp.status_code == 200
        updated = update_resp.json()
        assert updated["realName"] == "更新ライフサイクル"
        assert updated["school"] == "新学校"
        assert updated["grade"] == 5
        # username should remain unchanged
        assert updated["username"] == "lifecycle_user"

        # 4. Read again — confirm update persisted
        get2_resp = test_client.get(f"{BASE_URL}/{user_key}")
        assert get2_resp.status_code == 200
        fetched2 = get2_resp.json()
        assert fetched2["realName"] == "更新ライフサイクル"
        assert fetched2["school"] == "新学校"

        # 5. Delete
        del_resp = test_client.delete(f"{BASE_URL}/{user_key}")
        assert del_resp.status_code == 204

        # 6. Verify gone
        gone_resp = test_client.get(f"{BASE_URL}/{user_key}")
        assert gone_resp.status_code == 404
