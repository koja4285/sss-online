"""
Unit tests for crud.user_lecture_crud (学習進捗トラッキング)

カバー範囲:
- _apply_progress_update: review_count, total_watch_duration_seconds の集計ロジック
- update_user_lecture_progress: 新規作成 / 既存更新 / 90% 自動完了 / 再視聴カウント
"""

from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from crud import user_lecture_crud
from crud.user_lecture_crud import (
    AUTO_COMPLETE_THRESHOLD,
    _apply_progress_update,
    update_user_lecture_progress,
)
from models.user_lecture import UserLecture, UserLectureStatus


# ===================================================================
# Helpers
# ===================================================================


def _make_user_lecture(
    *,
    status: UserLectureStatus = UserLectureStatus.IN_PROGRESS,
    watch_time_seconds: int = 0,
    progress_percentage: Decimal | float = Decimal("0.00"),
    review_count: int = 0,
    total_watch_duration_seconds: int = 0,
    last_reviewed_date: datetime | None = None,
) -> UserLecture:
    """Create a real UserLecture instance with sensible defaults (no DB)."""
    ul = UserLecture(
        user_id=1,
        course_id=2,
        lecture_id=3,
        status=status,
        watch_time_seconds=watch_time_seconds,
        progress_percentage=Decimal(str(progress_percentage)),
        review_count=review_count,
        total_watch_duration_seconds=total_watch_duration_seconds,
        last_reviewed_date=last_reviewed_date,
    )
    return ul


def _make_mock_db_with_existing(user_lecture: UserLecture | None) -> MagicMock:
    """Build a Mock Session whose with_for_update().first() returns the given row."""
    db = MagicMock()
    chain = (
        db.query.return_value
        .filter.return_value
        .with_for_update.return_value
    )
    chain.first.return_value = user_lecture
    return db


# ===================================================================
# _apply_progress_update
# ===================================================================


class TestApplyProgressUpdate:
    def test_updates_watch_time_and_progress(self) -> None:
        ul = _make_user_lecture(
            watch_time_seconds=10, progress_percentage=Decimal("5.00")
        )
        _apply_progress_update(ul, Decimal("25.00"), 60)

        assert ul.watch_time_seconds == 60
        assert ul.progress_percentage == Decimal("25.00")

    def test_accumulates_total_watch_duration_when_watch_time_increases(self) -> None:
        ul = _make_user_lecture(
            watch_time_seconds=30, total_watch_duration_seconds=30
        )
        _apply_progress_update(ul, Decimal("40.00"), 90)
        # delta = 90 - 30 = 60 → 30 + 60 = 90
        assert ul.total_watch_duration_seconds == 90

    def test_does_not_accumulate_when_watch_time_decreases(self) -> None:
        """シーク戻りで watch_time が減る場合は total を増やさない。"""
        ul = _make_user_lecture(
            watch_time_seconds=120, total_watch_duration_seconds=120
        )
        _apply_progress_update(ul, Decimal("30.00"), 60)
        assert ul.total_watch_duration_seconds == 120
        assert ul.watch_time_seconds == 60

    def test_negative_watch_time_clamped_to_zero(self) -> None:
        ul = _make_user_lecture(watch_time_seconds=10)
        _apply_progress_update(ul, Decimal("10.00"), -5)
        assert ul.watch_time_seconds == 0

    def test_does_not_increment_review_count_for_in_progress(self) -> None:
        ul = _make_user_lecture(
            status=UserLectureStatus.IN_PROGRESS,
            progress_percentage=Decimal("20.00"),
            review_count=0,
        )
        _apply_progress_update(ul, Decimal("30.00"), 30)
        assert ul.review_count == 0
        assert ul.last_reviewed_date is None

    def test_increments_review_count_when_completed_and_progress_grows(self) -> None:
        ul = _make_user_lecture(
            status=UserLectureStatus.COMPLETED,
            progress_percentage=Decimal("90.00"),
            review_count=2,
        )
        _apply_progress_update(ul, Decimal("95.00"), 100)
        assert ul.review_count == 3
        assert ul.last_reviewed_date is not None
        assert ul.last_reviewed_date.tzinfo is not None

    def test_does_not_increment_review_count_when_progress_not_grown(self) -> None:
        ul = _make_user_lecture(
            status=UserLectureStatus.COMPLETED,
            progress_percentage=Decimal("95.00"),
            review_count=1,
        )
        _apply_progress_update(ul, Decimal("95.00"), 200)
        assert ul.review_count == 1
        assert ul.last_reviewed_date is None


# ===================================================================
# update_user_lecture_progress - 新規作成
# ===================================================================


class TestUpdateUserLectureProgressNewRow:
    def test_creates_new_in_progress_row_when_absent(self) -> None:
        db = _make_mock_db_with_existing(None)

        result, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=30,
            progress_percentage=15.0,
        )

        db.add.assert_called_once()
        added_obj = db.add.call_args.args[0]
        assert isinstance(added_obj, UserLecture)
        assert added_obj.user_id == 1
        assert added_obj.course_id == 2
        assert added_obj.lecture_id == 3
        assert added_obj.status == UserLectureStatus.IN_PROGRESS
        assert added_obj.watch_time_seconds == 30
        assert added_obj.progress_percentage == Decimal("15.0")
        assert added_obj.total_watch_duration_seconds == 30

        assert is_auto_completed is False
        db.flush.assert_called_once()
        db.commit.assert_called_once()
        db.refresh.assert_called_once_with(result)

    def test_new_row_auto_completes_when_progress_at_threshold(self) -> None:
        db = _make_mock_db_with_existing(None)

        result, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=540,
            progress_percentage=90.0,
        )

        assert is_auto_completed is True
        assert result.status == UserLectureStatus.COMPLETED

    def test_new_row_clamps_negative_watch_time(self) -> None:
        db = _make_mock_db_with_existing(None)

        update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=-10,
            progress_percentage=5.0,
        )

        added_obj = db.add.call_args.args[0]
        assert added_obj.watch_time_seconds == 0
        assert added_obj.total_watch_duration_seconds == 0


# ===================================================================
# update_user_lecture_progress - 既存行更新
# ===================================================================


class TestUpdateUserLectureProgressExistingRow:
    def test_updates_in_progress_row_below_threshold(self) -> None:
        existing = _make_user_lecture(
            status=UserLectureStatus.IN_PROGRESS,
            watch_time_seconds=60,
            progress_percentage=Decimal("20.00"),
            total_watch_duration_seconds=60,
        )
        db = _make_mock_db_with_existing(existing)

        result, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=120,
            progress_percentage=45.0,
        )

        assert result is existing
        assert result.status == UserLectureStatus.IN_PROGRESS
        assert result.watch_time_seconds == 120
        assert result.progress_percentage == Decimal("45.0")
        assert result.total_watch_duration_seconds == 120  # 60 + (120-60)
        assert is_auto_completed is False
        db.add.assert_not_called()
        db.commit.assert_called_once()

    def test_auto_completes_at_exactly_90_percent(self) -> None:
        existing = _make_user_lecture(
            status=UserLectureStatus.IN_PROGRESS,
            progress_percentage=Decimal("85.00"),
            watch_time_seconds=510,
            total_watch_duration_seconds=510,
        )
        db = _make_mock_db_with_existing(existing)

        result, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=540,
            progress_percentage=90.0,
        )

        assert is_auto_completed is True
        assert result.status == UserLectureStatus.COMPLETED
        assert Decimal(str(AUTO_COMPLETE_THRESHOLD)) == Decimal("90.0")

    def test_does_not_auto_complete_below_threshold(self) -> None:
        existing = _make_user_lecture(
            status=UserLectureStatus.IN_PROGRESS,
            progress_percentage=Decimal("80.00"),
        )
        db = _make_mock_db_with_existing(existing)

        result, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=540,
            progress_percentage=89.99,
        )

        assert is_auto_completed is False
        assert result.status == UserLectureStatus.IN_PROGRESS

    def test_no_re_auto_complete_when_already_completed(self) -> None:
        existing = _make_user_lecture(
            status=UserLectureStatus.COMPLETED,
            progress_percentage=Decimal("100.00"),
        )
        db = _make_mock_db_with_existing(existing)

        _, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=600,
            progress_percentage=100.0,
        )

        assert is_auto_completed is False

    def test_increments_review_count_on_re_watch(self) -> None:
        existing = _make_user_lecture(
            status=UserLectureStatus.COMPLETED,
            progress_percentage=Decimal("90.00"),
            review_count=0,
        )
        db = _make_mock_db_with_existing(existing)

        result, _ = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=600,
            progress_percentage=92.0,
        )

        assert result.review_count == 1
        assert result.last_reviewed_date is not None


# ===================================================================
# update_user_lecture_progress - 並行作成時の IntegrityError ハンドリング
# ===================================================================


class TestUpdateUserLectureProgressConcurrency:
    def test_recovers_from_integrity_error_by_refetching(self) -> None:
        """別リクエストが先に行を作成した場合、IntegrityError を捕捉して既存行を更新する。"""
        existing_after_conflict = _make_user_lecture(
            status=UserLectureStatus.IN_PROGRESS,
            watch_time_seconds=10,
            progress_percentage=Decimal("5.00"),
            total_watch_duration_seconds=10,
        )

        db = MagicMock()
        chain = (
            db.query.return_value
            .filter.return_value
            .with_for_update.return_value
        )
        # 1回目: None (新規作成へ) / 2回目: 競合先が作った行
        chain.first.side_effect = [None, existing_after_conflict]
        db.flush.side_effect = IntegrityError("stmt", {}, Exception("dup"))

        result, is_auto_completed = update_user_lecture_progress(
            db=db,
            user_id=1,
            course_id=2,
            lecture_id=3,
            watch_time_seconds=50,
            progress_percentage=25.0,
        )

        db.rollback.assert_called_once()
        assert result is existing_after_conflict
        assert result.watch_time_seconds == 50
        assert result.progress_percentage == Decimal("25.0")
        assert is_auto_completed is False

    def test_reraises_integrity_error_if_row_still_missing(self) -> None:
        """IntegrityError 発生後に行が見つからない異常系は再 raise する。"""
        db = MagicMock()
        chain = (
            db.query.return_value
            .filter.return_value
            .with_for_update.return_value
        )
        chain.first.side_effect = [None, None]
        db.flush.side_effect = IntegrityError("stmt", {}, Exception("dup"))

        with pytest.raises(IntegrityError):
            update_user_lecture_progress(
                db=db,
                user_id=1,
                course_id=2,
                lecture_id=3,
                watch_time_seconds=10,
                progress_percentage=10.0,
            )


# ===================================================================
# get_user_lecture
# ===================================================================


class TestGetUserLecture:
    def test_returns_first_match(self) -> None:
        expected = _make_user_lecture()
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = expected

        result = user_lecture_crud.get_user_lecture(db, user_id=1, lecture_id=3)

        assert result is expected

    def test_returns_none_when_absent(self) -> None:
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None

        result = user_lecture_crud.get_user_lecture(db, user_id=1, lecture_id=3)

        assert result is None
