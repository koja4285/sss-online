"""
E2E test fixtures — real MySQL database with per-test savepoint isolation.

Tables are created once per session via Base.metadata.create_all().
Each test runs inside a nested transaction (savepoint) that is rolled back
after the test, so tests never see each other's data.
"""

import os
import json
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
from config import settings
from main import app
from models.course import Course
from models.lecture import Lecture, StorageType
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
_env_test = _backend_dir / ".env.test"
_env_values = dotenv_values(_env_test) if _env_test.exists() else {}
_DATABASE_URL = _env_values.get("DATABASE_URL") or os.environ.get("DATABASE_URL")

if not _DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL not found. Create backend/.env.test with a test database URL."
    )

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

# Video-processing deterministic keys
SEED_LECTURE_WITH_VIDEO_KEY = "00000000-0000-4000-c000-000000000010"
SEED_LECTURE_NO_VIDEO_KEY = "00000000-0000-4000-c000-000000000011"
SEED_VP_COMPLETED_KEY = "00000000-0000-4000-d000-000000000001"
SEED_VP_FAILED_KEY = "00000000-0000-4000-d000-000000000002"
SEED_VP_PENDING_KEY = "00000000-0000-4000-d000-000000000003"
SEED_VP_PROCESSING_KEY = "00000000-0000-4000-d000-000000000004"

# Lecture-progress deterministic keys
SEED_VIDEO_LECTURE_KEY = "00000000-0000-4000-c000-000000000020"
SEED_DOCUMENT_LECTURE_KEY = "00000000-0000-4000-c000-000000000021"

# Video-streaming deterministic keys
SEED_DOCUMENT_NO_URL_LECTURE_KEY = "00000000-0000-4000-c000-000000000030"
SEED_LOCAL_VIDEO_LECTURE_KEY = "00000000-0000-4000-c000-000000000031"
SEED_LOCAL_VIDEO_OTHER_LECTURE_KEY = "00000000-0000-4000-c000-000000000032"
SEED_LOCAL_VIDEO_NO_URL_LECTURE_KEY = "00000000-0000-4000-c000-000000000033"
SEED_LOCAL_VIDEO_MISSING_FILE_LECTURE_KEY = "00000000-0000-4000-c000-000000000034"
SEED_LOCAL_VIDEO_TRAVERSAL_LECTURE_KEY = "00000000-0000-4000-c000-000000000035"

# 4096 bytes of deterministic content for local video streaming tests
LOCAL_VIDEO_BYTES = bytes(range(256)) * 16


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
        id=1,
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
    startId = 2  # Start after the admin user
    for i, key in enumerate(STUDENT_USER_KEYS):
        u = User(
            id=startId + i,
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
        mock.id = seed_student_user.id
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


# ---------------------------------------------------------------------------
# Video-processing seed fixtures
# ---------------------------------------------------------------------------
@pytest.fixture()
def seed_lecture_with_video(db_session: Session, seed_course: Course) -> Lecture:
    """Insert a lecture that has a video URL set."""
    lec = Lecture(
        lecture_key=SEED_LECTURE_WITH_VIDEO_KEY,
        title="動画付き講義",
        course_id=seed_course.id,
        url="videos/course_1/lecture_10/test.mp4",
        sort_no=10,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_lecture_no_video(db_session: Session, seed_course: Course) -> Lecture:
    """Insert a lecture with no video URL."""
    lec = Lecture(
        lecture_key=SEED_LECTURE_NO_VIDEO_KEY,
        title="動画なし講義",
        course_id=seed_course.id,
        sort_no=11,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_vp_completed(db_session: Session, seed_lecture_with_video: Lecture):
    """Insert a COMPLETED VideoProcessing record."""
    from models.video_processing import VideoProcessing, ProcessingStatus

    vp = VideoProcessing(
        video_processing_key=SEED_VP_COMPLETED_KEY,
        lecture_id=seed_lecture_with_video.id,
        status=ProcessingStatus.COMPLETED,
        job_id="JOB-DONE-001",
        output_urls=json.dumps(
            {
                "hls_master_url": "s3://test-bucket/processed/course_1/lecture_10/master.m3u8",
                "thumbnail_url": "s3://test-bucket/thumbnails/course_1/lecture_10/thumb.jpg",
            }
        ),
        thumbnail_name="thumb.jpg",
    )
    db_session.add(vp)
    db_session.flush()
    return vp


@pytest.fixture()
def seed_vp_failed(db_session: Session, seed_lecture_with_video: Lecture):
    """Insert a FAILED VideoProcessing record."""
    from models.video_processing import VideoProcessing, ProcessingStatus

    vp = VideoProcessing(
        video_processing_key=SEED_VP_FAILED_KEY,
        lecture_id=seed_lecture_with_video.id,
        status=ProcessingStatus.FAILED,
        error_message="動画処理でエラーが発生しました",
    )
    db_session.add(vp)
    db_session.flush()
    return vp


@pytest.fixture()
def seed_vp_pending(db_session: Session, seed_lecture_with_video: Lecture):
    """Insert a PENDING VideoProcessing record."""
    from models.video_processing import VideoProcessing, ProcessingStatus

    vp = VideoProcessing(
        video_processing_key=SEED_VP_PENDING_KEY,
        lecture_id=seed_lecture_with_video.id,
        status=ProcessingStatus.PENDING,
    )
    db_session.add(vp)
    db_session.flush()
    return vp


# ---------------------------------------------------------------------------
# Lecture-progress seed fixtures (動画 / ドキュメント講義 + UserLecture)
# ---------------------------------------------------------------------------
@pytest.fixture()
def seed_video_lecture(db_session: Session, seed_course: Course) -> Lecture:
    """kind=1 (動画) の講義をシードする。"""
    lec = Lecture(
        lecture_key=SEED_VIDEO_LECTURE_KEY,
        title="動画講義（進捗テスト用）",
        course_id=seed_course.id,
        kind=1,
        url="videos/course_1/lecture_20/master.m3u8",
        sort_no=20,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_document_lecture(db_session: Session, seed_course: Course) -> Lecture:
    """kind=2 (ドキュメント/PDF) の講義をシードする。"""
    lec = Lecture(
        lecture_key=SEED_DOCUMENT_LECTURE_KEY,
        title="PDF講義（進捗テスト用）",
        course_id=seed_course.id,
        kind=2,
        url="documents/course_1/lecture_21/doc.pdf",
        file_name="doc.pdf",
        sort_no=21,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_user_lecture_in_progress(
    db_session: Session, seed_student_user: User, seed_video_lecture: Lecture
):
    """seed_student_user × seed_video_lecture の IN_PROGRESS 行（進捗 40%）。"""
    from decimal import Decimal as _Decimal

    from models.user_lecture import UserLecture, UserLectureStatus

    ul = UserLecture(
        user_id=seed_student_user.id,
        course_id=seed_video_lecture.course_id,
        lecture_id=seed_video_lecture.id,
        status=UserLectureStatus.IN_PROGRESS,
        watch_time_seconds=120,
        progress_percentage=_Decimal("40.00"),
        review_count=0,
        total_watch_duration_seconds=120,
    )
    db_session.add(ul)
    db_session.flush()
    return ul


@pytest.fixture()
def seed_vp_active(db_session: Session, seed_lecture_with_video: Lecture):
    """Insert a PROCESSING VideoProcessing record with a job_id."""
    from models.video_processing import VideoProcessing, ProcessingStatus

    vp = VideoProcessing(
        video_processing_key=SEED_VP_PROCESSING_KEY,
        lecture_id=seed_lecture_with_video.id,
        status=ProcessingStatus.PROCESSING,
        job_id="JOB-ACTIVE-001",
    )
    db_session.add(vp)
    db_session.flush()
    return vp


# ---------------------------------------------------------------------------
# Video-streaming seed fixtures (document URL / local uploads streaming)
# ---------------------------------------------------------------------------
@pytest.fixture()
def seed_document_lecture_no_url(db_session: Session, seed_course: Course) -> Lecture:
    """kind=2 (ドキュメント) だが URL 未設定の講義をシードする。"""
    lec = Lecture(
        lecture_key=SEED_DOCUMENT_NO_URL_LECTURE_KEY,
        title="URL未設定のPDF講義",
        course_id=seed_course.id,
        kind=2,
        url=None,
        sort_no=30,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def local_upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """LOCAL_UPLOAD_DIR を一時ディレクトリに差し替え、sample.mp4 を配置する。"""
    monkeypatch.setattr(settings, "local_upload_dir", str(tmp_path))
    (tmp_path / "sample.mp4").write_bytes(LOCAL_VIDEO_BYTES)
    return tmp_path


def _add_local_video_lecture(
    db_session: Session, course: Course, key: str, url: str | None, sort_no: int
) -> Lecture:
    lec = Lecture(
        lecture_key=key,
        title="ローカル動画講義",
        course_id=course.id,
        kind=1,
        url=url,
        storage_type=StorageType.LOCAL,
        sort_no=sort_no,
    )
    db_session.add(lec)
    db_session.flush()
    return lec


@pytest.fixture()
def seed_local_video_lecture(
    db_session: Session, seed_course: Course, local_upload_dir: Path
) -> Lecture:
    """uploads 内の sample.mp4 を指す動画講義。"""
    return _add_local_video_lecture(
        db_session,
        seed_course,
        SEED_LOCAL_VIDEO_LECTURE_KEY,
        "sample.mp4",
        31,
    )


@pytest.fixture()
def seed_local_video_other_lecture(
    db_session: Session, seed_course: Course, local_upload_dir: Path
) -> Lecture:
    """トークンの講義不一致テスト用の別の動画講義。"""
    return _add_local_video_lecture(
        db_session,
        seed_course,
        SEED_LOCAL_VIDEO_OTHER_LECTURE_KEY,
        "sample.mp4",
        32,
    )


@pytest.fixture()
def seed_local_video_no_url_lecture(
    db_session: Session, seed_course: Course, local_upload_dir: Path
) -> Lecture:
    """URL 未設定の動画講義。"""
    return _add_local_video_lecture(
        db_session, seed_course, SEED_LOCAL_VIDEO_NO_URL_LECTURE_KEY, None, 33
    )


@pytest.fixture()
def seed_local_video_missing_file_lecture(
    db_session: Session, seed_course: Course, local_upload_dir: Path
) -> Lecture:
    """URL は設定されているがファイルが存在しない動画講義。"""
    return _add_local_video_lecture(
        db_session,
        seed_course,
        SEED_LOCAL_VIDEO_MISSING_FILE_LECTURE_KEY,
        "missing.mp4",
        34,
    )


@pytest.fixture()
def seed_local_video_traversal_lecture(
    db_session: Session, seed_course: Course, local_upload_dir: Path
) -> Lecture:
    """URL に ../ を含み、uploads の外のファイルを指そうとする動画講義。"""
    (local_upload_dir.parent / "secret.mp4").write_bytes(b"secret")
    return _add_local_video_lecture(
        db_session,
        seed_course,
        SEED_LOCAL_VIDEO_TRAVERSAL_LECTURE_KEY,
        "../secret.mp4",
        35,
    )
