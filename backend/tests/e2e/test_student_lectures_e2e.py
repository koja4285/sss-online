"""
E2E service tests for /student/lectures endpoints (student-facing).

These tests hit real FastAPI endpoints backed by a real MySQL database.
Each test is isolated via the savepoint pattern (see e2e/conftest.py).
The `as_student` fixture overrides get_current_user to act as a student.
"""

import uuid
from typing import List

import pytest
from fastapi.testclient import TestClient

from models.course import Course
from models.lecture import Lecture
from models.user import User
from models.user_lecture import UserLecture, UserLectureStatus
from tests.e2e.conftest import (
    SEED_COURSE_KEY,
    SEED_COURSE_WITH_LECTURES_KEY,
    SEED_DOCUMENT_LECTURE_KEY,
    SEED_LECTURE_KEYS,
    SEED_VIDEO_LECTURE_KEY,
)

pytestmark = pytest.mark.integration

BASE_URL = "/student/lectures"


# ===================================================================
# GET /student/lectures?courseKey=xxx
# ===================================================================


class TestListStudentLectures:
    def test_list_lectures_empty(
        self,
        test_client: TestClient,
        as_student: User,
        seed_course: Course,
    ) -> None:
        resp = test_client.get(BASE_URL, params={"courseKey": SEED_COURSE_KEY})
        assert resp.status_code == 200
        assert resp.json() == {"progressPercentage": 0, "lectures": []}

    def test_list_lectures_returns_lectures(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.get(
            BASE_URL, params={"courseKey": SEED_COURSE_WITH_LECTURES_KEY}
        )
        assert resp.status_code == 200

        data = resp.json()
        assert data["progressPercentage"] == 0
        assert len(data["lectures"]) == 2
        keys = {lec["lectureKey"] for lec in data["lectures"]}
        assert keys == set(SEED_LECTURE_KEYS)
        assert all(lec["status"] is None for lec in data["lectures"])

    def test_list_lectures_camel_case_response(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.get(
            BASE_URL, params={"courseKey": SEED_COURSE_WITH_LECTURES_KEY}
        )
        assert resp.status_code == 200

        data = resp.json()
        assert "progressPercentage" in data
        assert "lectures" in data
        assert len(data["lectures"]) > 0
        lecture = data["lectures"][0]
        for field in (
            "lectureKey",
            "title",
            "courseKey",
            "sortNo",
            "createdDate",
            "status",
        ):
            assert field in lecture, f"Missing camelCase field: {field}"

    def test_list_lectures_sorted_by_sort_no(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
        seed_course: Course,
    ) -> None:
        """Lectures should be returned ordered by sortNo."""
        lec_a = Lecture(
            lecture_key=str(uuid.uuid4()),
            title="講義B（後）",
            course_id=seed_course.id,
            sort_no=20,
        )
        lec_b = Lecture(
            lecture_key=str(uuid.uuid4()),
            title="講義A（先）",
            course_id=seed_course.id,
            sort_no=10,
        )
        db_session.add_all([lec_a, lec_b])
        db_session.flush()

        resp = test_client.get(BASE_URL, params={"courseKey": SEED_COURSE_KEY})
        assert resp.status_code == 200

        data = resp.json()
        assert len(data["lectures"]) == 2
        assert data["lectures"][0]["title"] == "講義A（先）"
        assert data["lectures"][1]["title"] == "講義B（後）"

    def test_list_lectures_progress_percentage_partial(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
        seed_lectures: List[Lecture],
    ) -> None:
        db_session.add(
            UserLecture(
                user_id=as_student.id,
                course_id=seed_lectures[0].course_id,
                lecture_id=seed_lectures[0].id,
                status=UserLectureStatus.COMPLETED,
            )
        )
        db_session.flush()

        resp = test_client.get(
            BASE_URL, params={"courseKey": SEED_COURSE_WITH_LECTURES_KEY}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["progressPercentage"] == 50
        status_by_key = {lec["lectureKey"]: lec["status"] for lec in data["lectures"]}
        assert status_by_key[seed_lectures[0].lecture_key] == "COMPLETED"
        assert status_by_key[seed_lectures[1].lecture_key] is None

    def test_list_lectures_progress_percentage_completed_all(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
        seed_lectures: List[Lecture],
    ) -> None:
        for lecture in seed_lectures:
            db_session.add(
                UserLecture(
                    user_id=as_student.id,
                    course_id=lecture.course_id,
                    lecture_id=lecture.id,
                    status=UserLectureStatus.COMPLETED,
                )
            )
        db_session.flush()

        resp = test_client.get(
            BASE_URL, params={"courseKey": SEED_COURSE_WITH_LECTURES_KEY}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["progressPercentage"] == 100
        assert all(lec["status"] == "COMPLETED" for lec in data["lectures"])

    def test_list_lectures_missing_course_key(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(BASE_URL)
        assert resp.status_code == 422

    def test_list_lectures_nonexistent_course(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(BASE_URL, params={"courseKey": str(uuid.uuid4())})
        assert resp.status_code == 404
        assert resp.json()["detail"] == "リソースが見つかりません"

    def test_list_lectures_invalid_course_key(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(BASE_URL, params={"courseKey": "not-a-uuid"})
        assert resp.status_code == 422


# ===================================================================
# GET /student/lectures/{lecture_key}
# ===================================================================


class TestGetStudentLecture:
    def test_get_lecture_by_key(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["lectureKey"] == SEED_LECTURE_KEYS[0]
        assert data["title"] == "テスト講義"
        assert data["courseKey"] == SEED_COURSE_WITH_LECTURES_KEY
        assert data["createdDate"] is not None
        assert data["status"] is None

    def test_get_lecture_camel_case_response(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert resp.status_code == 200

        data = resp.json()
        for field in (
            "lectureKey",
            "title",
            "kind",
            "courseKey",
            "parentLectureKey",
            "url",
            "fileName",
            "sortNo",
            "createdDate",
            "updatedDate",
            "status",
        ):
            assert field in data, f"Missing camelCase field: {field}"

    def test_get_lecture_with_video_kind(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
        seed_course: Course,
    ) -> None:
        """Lecture with kind=1 (Video) should return kind in response."""
        lec = Lecture(
            lecture_key=str(uuid.uuid4()),
            title="動画講義",
            course_id=seed_course.id,
            kind=1,
            url="https://example.com/video.mp4",
            file_name="video.mp4",
            sort_no=1,
        )
        db_session.add(lec)
        db_session.flush()

        resp = test_client.get(f"{BASE_URL}/{lec.lecture_key}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["kind"] == 1
        assert data["url"] == "https://example.com/video.mp4"
        assert data["fileName"] == "video.mp4"

    def test_get_lecture_with_document_kind(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
        seed_course: Course,
    ) -> None:
        """Lecture with kind=2 (Document) should return kind in response."""
        lec = Lecture(
            lecture_key=str(uuid.uuid4()),
            title="PDF講義",
            course_id=seed_course.id,
            kind=2,
            url="https://example.com/doc.pdf",
            file_name="doc.pdf",
            sort_no=1,
        )
        db_session.add(lec)
        db_session.flush()

        resp = test_client.get(f"{BASE_URL}/{lec.lecture_key}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["kind"] == 2
        assert data["url"] == "https://example.com/doc.pdf"
        assert data["fileName"] == "doc.pdf"

    def test_get_lecture_with_parent_lecture(
        self,
        test_client: TestClient,
        as_student: User,
        db_session,
        seed_course: Course,
    ) -> None:
        """Child lectures should resolve parentLectureKey."""
        parent = Lecture(
            lecture_key=str(uuid.uuid4()),
            title="親講義",
            course_id=seed_course.id,
            sort_no=1,
        )
        db_session.add(parent)
        db_session.flush()

        child = Lecture(
            lecture_key=str(uuid.uuid4()),
            title="子講義",
            course_id=seed_course.id,
            parent_lecture_id=parent.id,
            sort_no=2,
        )
        db_session.add(child)
        db_session.flush()

        resp = test_client.get(f"{BASE_URL}/{child.lecture_key}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["parentLectureKey"] == parent.lecture_key

    def test_get_lecture_not_found(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{uuid.uuid4()}")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "リソースが見つかりません"

    def test_get_lecture_invalid_uuid(
        self, test_client: TestClient, as_student: User
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/not-a-valid-uuid")
        assert resp.status_code == 422
        assert resp.json()["detail"] == "無効なキー形式です"


# ===================================================================
# PATCH /student/lectures/{lecture_key}
# ===================================================================


class TestPatchStudentLectureStatus:
    def test_patch_lecture_status_in_progress_create(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
        db_session,
    ) -> None:
        lecture_key = SEED_LECTURE_KEYS[0]
        resp = test_client.patch(
            f"{BASE_URL}/{lecture_key}", json={"status": "IN_PROGRESS"}
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "IN_PROGRESS"

    def test_patch_lecture_status_keeps_completed_when_in_progress_requested(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
        db_session,
    ) -> None:
        lecture = seed_lectures[0]
        db_session.add(
            UserLecture(
                user_id=as_student.id,
                course_id=lecture.course_id,
                lecture_id=lecture.id,
                status=UserLectureStatus.COMPLETED,
            )
        )
        db_session.flush()

        resp = test_client.patch(
            f"{BASE_URL}/{lecture.lecture_key}", json={"status": "IN_PROGRESS"}
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "COMPLETED"

    def test_patch_lecture_status_completed_success(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
        db_session,
    ) -> None:
        lecture = seed_lectures[0]
        resp = test_client.patch(
            f"{BASE_URL}/{lecture.lecture_key}", json={"status": "COMPLETED"}
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "COMPLETED"

    def test_patch_lecture_status_not_found(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.patch(
            f"{BASE_URL}/{uuid.uuid4()}", json={"status": "IN_PROGRESS"}
        )
        assert resp.status_code == 404
        assert resp.json()["detail"] == "リソースが見つかりません"

    def test_patch_lecture_status_invalid_uuid(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.patch(
            f"{BASE_URL}/not-a-valid-uuid", json={"status": "IN_PROGRESS"}
        )
        assert resp.status_code == 422
        assert resp.json()["detail"] == "無効なキー形式です"

    def test_patch_lecture_status_missing_body(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.patch(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert resp.status_code == 422

    def test_patch_lecture_status_invalid_value(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.patch(
            f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}", json={"status": "DONE"}
        )
        assert resp.status_code == 422


# ===================================================================
# GET /student/lectures/in-progress
# ===================================================================


class TestListInProgressLectures:
    def test_list_in_progress_empty(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/in-progress")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_in_progress_returns_only_in_progress(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
        db_session,
    ) -> None:
        in_progress_lecture = seed_lectures[0]
        completed_lecture = seed_lectures[1]
        db_session.add_all(
            [
                UserLecture(
                    user_id=as_student.id,
                    course_id=in_progress_lecture.course_id,
                    lecture_id=in_progress_lecture.id,
                    status=UserLectureStatus.IN_PROGRESS,
                ),
                UserLecture(
                    user_id=as_student.id,
                    course_id=completed_lecture.course_id,
                    lecture_id=completed_lecture.id,
                    status=UserLectureStatus.COMPLETED,
                ),
            ]
        )
        db_session.flush()

        resp = test_client.get(f"{BASE_URL}/in-progress")
        assert resp.status_code == 200

        data = resp.json()
        assert len(data) == 1
        assert data[0]["lectureKey"] == in_progress_lecture.lecture_key
        assert data[0]["status"] == "IN_PROGRESS"


# ===================================================================
# Method restrictions
# ===================================================================


class TestStudentLecturesReadOnly:
    def test_post_not_allowed(
        self, test_client: TestClient, as_student: User, seed_course: Course
    ) -> None:
        payload = {"title": "不正作成", "courseKey": SEED_COURSE_KEY}
        resp = test_client.post(BASE_URL, json=payload)
        assert resp.status_code == 405

    def test_put_not_allowed_on_detail(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
    ) -> None:
        payload = {"title": "不正更新"}
        resp = test_client.put(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}", json=payload)
        assert resp.status_code == 405

    def test_delete_not_allowed(
        self,
        test_client: TestClient,
        as_student: User,
        seed_lectures: List[Lecture],
    ) -> None:
        resp = test_client.delete(f"{BASE_URL}/{SEED_LECTURE_KEYS[0]}")
        assert resp.status_code == 405


# ===================================================================
# GET /student/lectures/{lecture_key} — last-watched position fields
# ===================================================================


class TestGetStudentLectureWithProgress:
    def test_response_includes_last_watched_position_when_progress_exists(
        self,
        test_client: TestClient,
        as_student: User,
        seed_user_lecture_in_progress,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["lastWatchedPosition"] == 120
        assert data["lastWatchedProgressPercentage"] == 40.0
        assert data["status"] == "IN_PROGRESS"

    def test_response_null_when_no_user_lecture(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}")
        assert resp.status_code == 200

        data = resp.json()
        assert data["lastWatchedPosition"] is None
        assert data["lastWatchedProgressPercentage"] is None
        assert data["status"] is None


# ===================================================================
# GET /student/lectures/{lecture_key}/progress
# ===================================================================


class TestGetLectureProgress:
    def test_get_progress_returns_zeros_when_no_record(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress")
        assert resp.status_code == 200

        data = resp.json()
        assert data == {
            "watchTimeSeconds": 0,
            "progressPercentage": 0.0,
            "reviewCount": 0,
            "lastReviewedDate": None,
            "status": None,
            "totalWatchDurationSeconds": 0,
        }

    def test_get_progress_returns_existing_values(
        self,
        test_client: TestClient,
        as_student: User,
        seed_user_lecture_in_progress,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress")
        assert resp.status_code == 200

        data = resp.json()
        assert data["watchTimeSeconds"] == 120
        assert data["progressPercentage"] == 40.0
        assert data["reviewCount"] == 0
        assert data["status"] == "IN_PROGRESS"
        assert data["totalWatchDurationSeconds"] == 120

    def test_get_progress_lecture_not_found(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.get(f"{BASE_URL}/{uuid.uuid4()}/progress")
        assert resp.status_code == 404


# ===================================================================
# POST /student/lectures/{lecture_key}/progress
# ===================================================================


class TestUpdateLectureProgress:
    def test_update_progress_success_below_threshold(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 300, "progressPercentage": 45.5},
        )
        assert resp.status_code == 200

        data = resp.json()
        assert data["status"] == "IN_PROGRESS"
        assert data["isAutoCompleted"] is False

    def test_update_progress_auto_completes_at_90_percent(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 540, "progressPercentage": 91.0},
        )
        assert resp.status_code == 200

        data = resp.json()
        assert data["status"] == "COMPLETED"
        assert data["isAutoCompleted"] is True

    def test_update_progress_persists_to_db(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
        db_session,
    ) -> None:
        from models.user_lecture import UserLecture as _UL

        test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 200, "progressPercentage": 30.0},
        )

        row = (
            db_session.query(_UL)
            .filter(
                _UL.user_id == as_student.id,
                _UL.lecture_id == seed_video_lecture.id,
            )
            .first()
        )
        assert row is not None
        assert row.watch_time_seconds == 200
        assert float(row.progress_percentage) == 30.0
        assert row.total_watch_duration_seconds == 200

    def test_update_progress_second_call_does_not_re_auto_complete(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        # 1回目で COMPLETED へ
        test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 540, "progressPercentage": 95.0},
        )
        # 2回目: 再視聴 (review_count++) でも isAutoCompleted は False
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 600, "progressPercentage": 98.0},
        )
        assert resp.status_code == 200
        assert resp.json()["isAutoCompleted"] is False
        assert resp.json()["status"] == "COMPLETED"

    def test_update_progress_rejected_for_document_lecture(
        self,
        test_client: TestClient,
        as_student: User,
        seed_document_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_DOCUMENT_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 10, "progressPercentage": 50.0},
        )
        assert resp.status_code == 400

    def test_update_progress_lecture_not_found(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{uuid.uuid4()}/progress",
            json={"watchTimeSeconds": 10, "progressPercentage": 10.0},
        )
        assert resp.status_code == 404

    def test_update_progress_missing_payload(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 10},
        )
        assert resp.status_code == 422

    def test_update_progress_rejects_negative_watch_time(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": -1, "progressPercentage": 10.0},
        )
        assert resp.status_code == 422

    def test_update_progress_rejects_over_100_percent(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/progress",
            json={"watchTimeSeconds": 10, "progressPercentage": 101.0},
        )
        assert resp.status_code == 422


# ===================================================================
# POST /student/lectures/{lecture_key}/document-progress
# ===================================================================


class TestUpdateDocumentProgress:
    def test_document_progress_not_last_page(
        self,
        test_client: TestClient,
        as_student: User,
        seed_document_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_DOCUMENT_LECTURE_KEY}/document-progress",
            json={"pageNumber": 3, "totalPages": 10},
        )
        assert resp.status_code == 200

        data = resp.json()
        assert data["status"] == "IN_PROGRESS"
        assert data["isAutoCompleted"] is False

    def test_document_progress_last_page_auto_completes(
        self,
        test_client: TestClient,
        as_student: User,
        seed_document_lecture: Lecture,
        db_session,
    ) -> None:
        from models.user_lecture import UserLecture as _UL

        resp = test_client.post(
            f"{BASE_URL}/{SEED_DOCUMENT_LECTURE_KEY}/document-progress",
            json={"pageNumber": 10, "totalPages": 10},
        )
        assert resp.status_code == 200

        data = resp.json()
        assert data["status"] == "COMPLETED"
        assert data["isAutoCompleted"] is True

        row = (
            db_session.query(_UL)
            .filter(
                _UL.user_id == as_student.id,
                _UL.lecture_id == seed_document_lecture.id,
            )
            .first()
        )
        assert row is not None
        assert float(row.progress_percentage) == 100.0

    def test_document_progress_rejects_page_over_total(
        self,
        test_client: TestClient,
        as_student: User,
        seed_document_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_DOCUMENT_LECTURE_KEY}/document-progress",
            json={"pageNumber": 11, "totalPages": 10},
        )
        assert resp.status_code == 400

    def test_document_progress_rejected_for_video_lecture(
        self,
        test_client: TestClient,
        as_student: User,
        seed_video_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_VIDEO_LECTURE_KEY}/document-progress",
            json={"pageNumber": 1, "totalPages": 5},
        )
        assert resp.status_code == 400

    def test_document_progress_lecture_not_found(
        self,
        test_client: TestClient,
        as_student: User,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{uuid.uuid4()}/document-progress",
            json={"pageNumber": 1, "totalPages": 5},
        )
        assert resp.status_code == 404

    def test_document_progress_missing_payload(
        self,
        test_client: TestClient,
        as_student: User,
        seed_document_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_DOCUMENT_LECTURE_KEY}/document-progress",
            json={"pageNumber": 3},
        )
        assert resp.status_code == 422

    def test_document_progress_rejects_invalid_page_zero(
        self,
        test_client: TestClient,
        as_student: User,
        seed_document_lecture: Lecture,
    ) -> None:
        resp = test_client.post(
            f"{BASE_URL}/{SEED_DOCUMENT_LECTURE_KEY}/document-progress",
            json={"pageNumber": 0, "totalPages": 5},
        )
        assert resp.status_code == 422
