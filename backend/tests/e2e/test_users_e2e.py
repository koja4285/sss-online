"""
E2E service tests for /users endpoints (student-facing).

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
The `as_student` fixture overrides get_current_user to act as a student.
"""

import pytest
from fastapi.testclient import TestClient

from models.user import User
from tests.e2e.conftest import STUDENT_USER_KEYS

pytestmark = pytest.mark.integration

BASE_URL = "/users"


# ===================================================================
# GET /users/me
# ===================================================================


class TestGetMe:
    def test_get_me_returns_student(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/me")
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

    def test_get_me_camel_case_fields(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/me")
        assert resp.status_code == 200

        data = resp.json()
        for field in (
            "userKey",
            "username",
            "realName",
            "role",
            "school",
            "grade",
            "email",
            "createdDate",
            "lastLoginDate",
        ):
            assert field in data


# ===================================================================
# PUT /users/me
# ===================================================================


class TestUpdateMe:
    def test_update_me_single_field(
        self, test_client: TestClient, as_student: User
    ) -> None:
        payload = {"realName": "更新された名前"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["realName"] == "更新された名前"
        # Other fields unchanged
        assert data["username"] == "student1"
        assert data["school"] == "テスト校"
        assert data["grade"] == 1

    def test_update_me_multiple_fields(
        self, test_client: TestClient, as_student: User
    ) -> None:
        payload = {"school": "新しい学校", "grade": 6}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["school"] == "新しい学校"
        assert data["grade"] == 6

    def test_update_me_email(self, test_client: TestClient, as_student: User) -> None:
        # Read original state
        original = test_client.get(f"{BASE_URL}/me").json()

        # Update only email
        payload = {"email": "newemail@example.com"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["email"] == "newemail@example.com"
        # Other fields unchanged
        assert data["realName"] == original["realName"]
        assert data["school"] == original["school"]
        assert data["grade"] == original["grade"]

    def test_update_me_password(
        self, test_client: TestClient, as_student: User
    ) -> None:
        payload = {"password": "newpassword123"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200
        # Password is not in UserResponse — just verify 200

    def test_update_me_no_changes(
        self, test_client: TestClient, as_student: User
    ) -> None:
        original = test_client.get(f"{BASE_URL}/me").json()

        resp = test_client.put(f"{BASE_URL}/me", json={})
        assert resp.status_code == 200

        data = resp.json()
        assert data["realName"] == original["realName"]
        assert data["school"] == original["school"]
        assert data["grade"] == original["grade"]
        assert data["email"] == original["email"]

    def test_update_me_verify_persistence(
        self, test_client: TestClient, as_student: User
    ) -> None:
        payload = {"realName": "永続化テスト", "school": "永続化校"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        # Re-read via GET to confirm persistence
        get_resp = test_client.get(f"{BASE_URL}/me")
        assert get_resp.status_code == 200

        data = get_resp.json()
        assert data["realName"] == "永続化テスト"
        assert data["school"] == "永続化校"
