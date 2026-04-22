"""
E2E service tests for /users endpoints (student-facing).

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
The `as_student` fixture overrides get_current_user to act as a student.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from auth.hash import hash_password
from models.user import User, Role
from tests.e2e.conftest import STUDENT_USER_KEYS

pytestmark = pytest.mark.integration

BASE_URL = "/users"

KNOWN_PASSWORD = "correcthorsebatterystaple"


@pytest.fixture()
def student_with_password(db_session: Session) -> User:
    """Seed a student whose password is a real bcrypt hash so password-change tests work."""
    from main import app
    from auth.auth import get_current_user
    from unittest.mock import Mock

    user = User(
        user_key=STUDENT_USER_KEYS[0],
        username="student1",
        password=hash_password(KNOWN_PASSWORD).decode("utf-8"),
        real_name="生徒１",
        role=Role.student.value,
        school="テスト校",
        grade=1,
        email="student1@example.com",
    )
    db_session.add(user)
    db_session.flush()

    original = app.dependency_overrides.get(get_current_user)

    def mock_user():
        m = Mock(spec=User)
        m.id = user.id
        m.user_key = user.user_key
        m.email = user.email
        m.role = Role.student.value
        return m

    app.dependency_overrides[get_current_user] = mock_user
    yield user

    if original:
        app.dependency_overrides[get_current_user] = original
    else:
        app.dependency_overrides.pop(get_current_user, None)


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
    def test_update_me_password_without_current_password_returns_error(
        self, test_client: TestClient, as_student: User
    ) -> None:
        """Sending a new password without currentPassword must return 200 with passwordError."""
        payload = {"password": "newpassword123"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["passwordError"] is not None
        assert data["passwordError"] != ""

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

    def test_update_me_username(
        self, test_client: TestClient, as_student: User
    ) -> None:
        payload = {"username": "newusername"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["username"] == "newusername"


# ===================================================================
# PUT /users/me — password change validation
# ===================================================================


class TestUpdateMePassword:
    def test_wrong_current_password_returns_200_with_error(
        self, test_client: TestClient, student_with_password: User
    ) -> None:
        """Wrong currentPassword must return 200 with passwordError (not 401, to avoid logout)."""
        payload = {
            "password": "newpassword123",
            "currentPassword": "wrongpassword",
        }
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["passwordError"] == "現在のパスワードが正しくありません"

    def test_wrong_current_password_does_not_change_password(
        self, test_client: TestClient, student_with_password: User, db_session: Session
    ) -> None:
        """A failed password update must not modify the stored password."""
        from auth.hash import verify_password

        payload = {
            "password": "newpassword123",
            "currentPassword": "wrongpassword",
        }
        test_client.put(f"{BASE_URL}/me", json=payload)

        db_session.refresh(student_with_password)
        assert verify_password(KNOWN_PASSWORD, student_with_password.password)

    def test_missing_current_password_returns_200_with_error(
        self, test_client: TestClient, student_with_password: User
    ) -> None:
        """Omitting currentPassword entirely must return 200 with passwordError."""
        payload = {"password": "newpassword123"}
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["passwordError"] is not None
        assert data["passwordError"] != ""

    def test_correct_current_password_succeeds(
        self, test_client: TestClient, student_with_password: User, db_session: Session
    ) -> None:
        """Correct currentPassword must update the password and return no passwordError."""
        from auth.hash import verify_password

        new_pw = "newpassword123"
        payload = {
            "password": new_pw,
            "currentPassword": KNOWN_PASSWORD,
        }
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data.get("passwordError") is None

        db_session.refresh(student_with_password)
        assert verify_password(new_pw, student_with_password.password)

    def test_correct_current_password_no_other_fields_changed(
        self, test_client: TestClient, student_with_password: User
    ) -> None:
        """A successful password change must not alter username or other profile fields."""
        payload = {
            "password": "newpassword123",
            "currentPassword": KNOWN_PASSWORD,
        }
        resp = test_client.put(f"{BASE_URL}/me", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        assert data["username"] == "student1"
        assert data["realName"] == "生徒１"
        assert data["school"] == "テスト校"
        assert data["grade"] == 1
