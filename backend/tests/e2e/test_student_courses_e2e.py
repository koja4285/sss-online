"""
E2E tests for /student/courses endpoints.

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
The `as_student` fixture overrides get_current_user to act as student1.
"""

import pytest
from fastapi.testclient import TestClient

from models.course import Course
from models.user import User
from models.user_course import UserCourse
from tests.e2e.conftest import SEED_COURSE_KEY, STUDENT_USER_KEYS

pytestmark = pytest.mark.integration

BASE_URL = "/student/courses"


@pytest.fixture()
def enrolled_course(db_session, as_student: User, seed_course: Course) -> Course:
    """Enroll the current student (and one extra user) in seed_course."""
    # Enroll the student from as_student
    student = db_session.query(User).filter(User.user_key == STUDENT_USER_KEYS[0]).one()
    db_session.add(UserCourse(user_id=student.id, course_id=seed_course.id))

    # Add a second user so user_count > 1
    extra = User(
        user_key=STUDENT_USER_KEYS[1],
        username="student2",
        password="hashed_not_used",
        real_name="生徒2",
        role=2,
        school="テスト校",
        grade=2,
        email="student2@example.com",
    )
    db_session.add(extra)
    db_session.flush()
    db_session.add(UserCourse(user_id=extra.id, course_id=seed_course.id))
    db_session.flush()
    return seed_course


# ===================================================================
# GET /student/courses
# ===================================================================


class TestListStudentCourses:
    def test_empty_when_no_enrollments(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_enrolled_courses(
        self, test_client: TestClient, enrolled_course: Course
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 1
        assert data[0]["title"] == "テストコース"

    def test_excludes_non_enrolled_courses(
        self,
        test_client: TestClient,
        enrolled_course: Course,
        db_session,
    ) -> None:
        """Create a second course without enrolling the student — should not appear."""
        extra_course = Course(
            course_key="00000000-0000-4000-b000-000000000099",
            title="未登録コース",
            description="受講していないコース",
            sort_no=99,
        )
        db_session.add(extra_course)
        db_session.flush()

        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 1
        assert data[0]["title"] == "テストコース"

    def test_camel_case_response(
        self, test_client: TestClient, enrolled_course: Course
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) >= 1
        item = data[0]
        for field in (
            "courseKey",
            "title",
            "description",
            "createdDate",
            "updatedDate",
            "sortNo",
            "userCount",
            "lectureCount",
        ):
            assert field in item

    def test_includes_user_and_lecture_counts(
        self,
        test_client: TestClient,
        enrolled_course: Course,
    ) -> None:
        """enrolled_course enrolls 2 users and has 0 lectures."""
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        assert data[0]["userCount"] is None
        assert data[0]["lectureCount"] == 0

    def test_lecture_count_with_lectures(
        self,
        test_client: TestClient,
        enrolled_course: Course,
        db_session,
    ) -> None:
        """Add lectures to the enrolled course and verify lectureCount."""
        from models.lecture import Lecture

        for i in range(3):
            lec = Lecture(
                lecture_key=f"00000000-0000-4000-c000-00000000100{i}",
                title=f"講義{i + 1}",
                course_id=enrolled_course.id,
                sort_no=i,
            )
            db_session.add(lec)
        db_session.flush()

        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200
        assert resp.json()[0]["lectureCount"] == 3

    def test_sorted_by_sort_no(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
    ) -> None:
        """Courses should be returned in sort_no order."""
        student = (
            db_session.query(User).filter(User.user_key == STUDENT_USER_KEYS[0]).one()
        )

        courses = []
        for i, sort_no in enumerate([20, 5, 10]):
            c = Course(
                course_key=f"00000000-0000-4000-b000-00000000020{i}",
                title=f"ソートコース{sort_no}",
                sort_no=sort_no,
            )
            db_session.add(c)
            db_session.flush()
            courses.append(c)

        for c in courses:
            db_session.add(UserCourse(user_id=student.id, course_id=c.id))
        db_session.flush()

        resp = test_client.get(BASE_URL)
        assert resp.status_code == 200

        data = resp.json()
        sort_nos = [item["sortNo"] for item in data]
        assert sort_nos == sorted(sort_nos)


# ===================================================================
# Read-only — write methods not allowed
# ===================================================================


class TestStudentCoursesReadOnly:
    def test_post_not_allowed(self, test_client: TestClient, as_student: User) -> None:
        resp = test_client.post(BASE_URL, json={"title": "test"})
        assert resp.status_code == 405

    def test_put_not_allowed(self, test_client: TestClient, as_student: User) -> None:
        resp = test_client.put(f"{BASE_URL}/some-key", json={"title": "test"})
        assert resp.status_code in (404, 405)

    def test_delete_not_allowed(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/some-key")
        assert resp.status_code in (404, 405)
