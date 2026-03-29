"""
Unit tests for auth/auth.py

Covers: authenticate_user, create_access_token, get_current_user_from_token,
        get_current_user, require_admin — all using mocks, no real DB or network.
"""

from datetime import timedelta
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException
from jose import jwt

from auth.auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    get_current_user_from_token,
    require_admin,
)
from config import settings
from models.user import Role, User


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
USER_KEY = "00000000-0000-4000-a000-000000000001"


def _make_user(role: str = Role.admin.value) -> Mock:
    user = Mock(spec=User)
    user.username = "testuser"
    user.user_key = USER_KEY
    user.password = "$2b$12$fakehash"
    user.role = role
    return user


# ---------------------------------------------------------------------------
# authenticate_user
# ---------------------------------------------------------------------------
class TestAuthenticateUser:
    def test_returns_user_on_valid_credentials(self) -> None:
        user = _make_user()
        with (
            patch("auth.auth.get_user_by_username", return_value=user),
            patch("auth.auth.verify_password", return_value=True),
        ):
            result = authenticate_user("testuser", "correct_password", db=Mock())
        assert result is user

    def test_returns_none_when_user_not_found(self) -> None:
        with patch("auth.auth.get_user_by_username", return_value=None):
            result = authenticate_user("ghost", "any_password", db=Mock())
        assert result is None

    def test_returns_none_on_wrong_password(self) -> None:
        user = _make_user()
        with (
            patch("auth.auth.get_user_by_username", return_value=user),
            patch("auth.auth.verify_password", return_value=False),
        ):
            result = authenticate_user("testuser", "wrong_password", db=Mock())
        assert result is None


# ---------------------------------------------------------------------------
# create_access_token
# ---------------------------------------------------------------------------
class TestCreateAccessToken:
    def test_token_contains_subject(self) -> None:
        token = create_access_token({"sub": "alice"})
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        assert payload["sub"] == "alice"

    def test_token_uses_default_expiry_when_none_given(self) -> None:
        token = create_access_token({"sub": "alice"})
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        assert "exp" in payload

    def test_token_is_decodable_with_correct_key(self) -> None:
        data = {"sub": "bob", "extra": "value"}
        token = create_access_token(data)
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        assert payload["extra"] == "value"


# ---------------------------------------------------------------------------
# get_current_user_from_token
# ---------------------------------------------------------------------------
class TestGetCurrentUserFromToken:
    def _valid_token(self, user_key: str = USER_KEY) -> str:
        return create_access_token({"sub": "testuser", "user_key": user_key})

    def test_returns_user_for_valid_token(self) -> None:
        user = _make_user()
        token = self._valid_token()
        with patch("auth.auth.resolve_key", return_value=user):
            result = get_current_user_from_token(token, db=Mock())
        assert result is user

    def test_raises_401_when_user_key_missing(self) -> None:
        token = create_access_token({"sub": "testuser"})  # no user_key
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db=Mock())
        assert exc_info.value.status_code == 401

    def test_raises_401_when_user_not_found(self) -> None:
        token = self._valid_token()
        with patch("auth.auth.resolve_key", side_effect=HTTPException(status_code=404)):
            with pytest.raises(HTTPException) as exc_info:
                get_current_user_from_token(token, db=Mock())
        assert exc_info.value.status_code == 401

    def test_raises_401_for_expired_token(self) -> None:
        token = create_access_token(
            {"sub": "testuser", "user_key": USER_KEY},
            expires_delta=timedelta(seconds=-1),
        )
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db=Mock())
        assert exc_info.value.status_code == 401
        assert "expired" in exc_info.value.detail.lower()

    def test_raises_401_for_tampered_token(self) -> None:
        token = self._valid_token() + "tampered"
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db=Mock())
        assert exc_info.value.status_code == 401

    def test_raises_401_for_wrong_secret(self) -> None:
        token = jwt.encode(
            {"sub": "testuser", "user_key": USER_KEY}, "wrong-secret", algorithm="HS256"
        )
        with pytest.raises(HTTPException) as exc_info:
            get_current_user_from_token(token, db=Mock())
        assert exc_info.value.status_code == 401


# ---------------------------------------------------------------------------
# get_current_user (FastAPI dependency)
# ---------------------------------------------------------------------------
class TestGetCurrentUser:
    def test_delegates_to_get_current_user_from_token(self) -> None:
        user = _make_user()
        token = create_access_token({"sub": "testuser", "user_key": USER_KEY})
        with patch("auth.auth.resolve_key", return_value=user):
            result = get_current_user(token=token, db=Mock())
        assert result is user


# ---------------------------------------------------------------------------
# require_admin
# ---------------------------------------------------------------------------
class TestRequireAdmin:
    def test_returns_user_when_admin(self) -> None:
        user = _make_user(role=Role.admin.value)
        result = require_admin(user=user)
        assert result is user

    def test_raises_403_when_not_admin(self) -> None:
        user = _make_user(role=Role.student.value)
        with pytest.raises(HTTPException) as exc_info:
            require_admin(user=user)
        assert exc_info.value.status_code == 403
        assert "Admins only" in exc_info.value.detail
