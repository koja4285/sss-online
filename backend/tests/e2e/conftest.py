"""
E2E test fixtures — real MySQL database with per-test savepoint isolation.

Tables are created once per session via Base.metadata.create_all().
Each test runs inside a nested transaction (savepoint) that is rolled back
after the test, so tests never see each other's data.
"""

import os
from pathlib import Path
from typing import Generator, List
from unittest.mock import Mock

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from db import Base, get_db
from main import app
from models.course import Course
from models.lecture import Lecture
from models.user import User

# Ensure all models are registered on Base.metadata
import models  # noqa: F401

# ---------------------------------------------------------------------------
# Resolve the real DATABASE_URL.
# Locally: root conftest poisons os.environ with a dummy default, so read
#          the actual value from the backend .env file.
# CI:      the GitHub Actions workflow sets DATABASE_URL correctly in env
#          before pytest runs, so os.environ has the right value.
# ---------------------------------------------------------------------------
_backend_dir = Path(__file__).resolve().parent.parent.parent
_env_values = dotenv_values(_backend_dir / ".env")
_DATABASE_URL = _env_values.get("DATABASE_URL") or os.environ.get("DATABASE_URL")


# ---------------------------------------------------------------------------
# Deterministic UUIDs used across fixtures and tests
# ---------------------------------------------------------------------------
ADMIN_USER_KEY = "00000000-0000-4000-a000-000000000001"
STUDENT_USER_KEYS = [
    "00000000-0000-4000-a000-000000000010",
    "00000000-0000-4000-a000-000000000011",
    "00000000-0000-4000-a000-000000000012",
]
SEED_COURSE_KEY = "00000000-0000-4000-b000-000000000001"
SEED_COURSE_WITH_LECTURES_KEY = "00000000-0000-4000-b000-000000000002"
SEED_LECTURE_KEYS = [
    "00000000-0000-4000-c000-000000000001",
    "00000000-0000-4000-c000-000000000002",
]
NEW_USER_KEY = "00000000-0000-4000-a000-000000000020"


# ---------------------------------------------------------------------------
# Session-scoped engine — tables created once, dropped at end
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def test_engine() -> Generator[Engine, None, None]:
    engine = create_engine(
        _DATABASE_URL,
        pool_pre_ping=True,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


# ---------------------------------------------------------------------------
# Per-test savepoint isolation
# ---------------------------------------------------------------------------
@pytest.fixture()
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    """Provide a transactional DB session that rolls back after each test."""
    connection = test_engine.connect()
    transaction = connection.begin()

    # Bind a session to the connection so all ORM work uses this txn
    session = Session(bind=connection)

    # Whenever the application code calls session.commit() / session.rollback(),
    # SQLAlchemy ends the inner (savepoint) transaction.  We restart it
    # automatically so subsequent operations still participate in the outer txn.
    nested = connection.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def restart_savepoint(sess, trans):
        nonlocal nested
        if trans.nested and not trans._parent.nested:
            nested = connection.begin_nested()

    # Override the FastAPI dependency so endpoints use *this* session
    def override_get_db():
        try:
            yield session
        finally:
            pass  # we manage the lifecycle ourselves

    app.dependency_overrides[get_db] = override_get_db

    yield session

    # Teardown — rollback everything, close connection
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def _bypass_auth_middleware() -> Generator[None, None, None]:
    """Bypass AuthMiddleware for e2e tests.

    The middleware uses its own SessionLocal() which is outside the savepoint
    transaction, so it cannot see test-seeded users. Route-level auth is
    still provided by the dependency overrides set in the root conftest.
    """
    from middleware.auth_middleware import AuthMiddleware

    original_dispatch = AuthMiddleware.dispatch

    async def passthrough(self, request, call_next):
        return await call_next(request)

    AuthMiddleware.dispatch = passthrough
    yield
    AuthMiddleware.dispatch = original_dispatch


@pytest.fixture()
def test_client(db_session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient that shares the db_session (auth already mocked by root conftest)."""
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Seed-data fixtures
# ---------------------------------------------------------------------------
@pytest.fixture()
def seed_admin_user(db_session: Session) -> User:
    """Insert an admin user matching the mock auth identity."""
    from models.user import User, Role

    user = User(
        user_key=ADMIN_USER_KEY,
        username="admin",
        password="hashed_not_used",
        real_name="管理者",
        role=Role.admin.value,
        school="テスト校",
        grade=1,
        email="admin@example.com",
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture()
def seed_users(db_session: Session, seed_admin_user: User) -> List[User]:
    """Insert 3 student users and return them as a list."""
    from models.user import User, Role

    users = []
    for i, key in enumerate(STUDENT_USER_KEYS):
        u = User(
            user_key=key,
            username=f"student{i + 1}",
            password="hashed_not_used",
            real_name=f"生徒{i + 1}",
            role=Role.student.value,
            school="テスト校",
            grade=i + 1,
            email=f"student{i + 1}@example.com",
        )
        db_session.add(u)
        users.append(u)
    db_session.flush()
    return users


@pytest.fixture()
def seed_course(db_session: Session) -> Course:
    """Insert a single course with a known course_key."""
    from models.course import Course

    course = Course(
        course_key=SEED_COURSE_KEY,
        title="テストコース",
        description="テスト用の説明文",
        sort_no=1,
    )
    db_session.add(course)
    db_session.flush()
    return course


@pytest.fixture()
def seed_course_with_users(
    db_session: Session, seed_course: Course, seed_users: List[User]
) -> Course:
    """Attach two of the seeded users to the seeded course."""
    from models.user_course import UserCourse

    for user in seed_users[:2]:
        uc = UserCourse(user_id=user.id, course_id=seed_course.id)
        db_session.add(uc)
    db_session.flush()
    return seed_course


@pytest.fixture()
def seed_course_with_lectures(db_session: Session) -> Course:
    """Insert a course with 2 lectures for lecture_count testing."""
    from models.course import Course
    from models.lecture import Lecture

    course = Course(
        course_key=SEED_COURSE_WITH_LECTURES_KEY,
        title="講義付きコース",
        description="講義を含むコース",
        sort_no=2,
    )
    db_session.add(course)
    db_session.flush()

    for key in SEED_LECTURE_KEYS:
        lec = Lecture(
            lecture_key=key,
            title="テスト講義",
            course_id=course.id,
            sort_no=0,
        )
        db_session.add(lec)
    db_session.flush()
    return course


@pytest.fixture()
def seed_lectures(
    db_session: Session, seed_course_with_lectures: Course
) -> List[Lecture]:
    """Return the 2 lectures that belong to seed_course_with_lectures."""
    return (
        db_session.query(Lecture)
        .filter(Lecture.course_id == seed_course_with_lectures.id)
        .order_by(Lecture.sort_no)
        .all()
    )


# ---------------------------------------------------------------------------
# Student-user override — reusable for any student-facing endpoint tests
# ---------------------------------------------------------------------------


@pytest.fixture()
def seed_student_user(db_session: Session) -> User:
    """Insert a single student user with a known user_key for current-user override."""
    from models.user import User, Role

    user = User(
        user_key=STUDENT_USER_KEYS[0],
        username="student1",
        password="hashed_not_used",
        real_name="生徒1",
        role=Role.student.value,
        school="テスト校",
        grade=1,
        email="student1@example.com",
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture()
def as_student(seed_student_user: User) -> Generator[User, None, None]:
    """Override get_current_user to act as the seeded student for this test."""
    from auth.auth import get_current_user
    from models.user import Role

    original = app.dependency_overrides.get(get_current_user)

    def mock_student_user():
        mock = Mock(spec=User)
        mock.user_key = seed_student_user.user_key
        mock.email = seed_student_user.email
        mock.role = Role.student.value
        return mock

    app.dependency_overrides[get_current_user] = mock_student_user
    yield seed_student_user

    if original:
        app.dependency_overrides[get_current_user] = original
    else:
        app.dependency_overrides.pop(get_current_user, None)
