"""学習進捗トラッキング用 CRUD モジュール。

動画/ドキュメント視聴の進捗記録、90% 到達時の自動完了、
再視聴回数のカウント、総視聴時間の累積を扱う。
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Tuple

from sqlalchemy.orm import Session

from models.user_lecture import UserLecture, UserLectureStatus

AUTO_COMPLETE_THRESHOLD = Decimal("90.0")


def get_user_lecture(
    db: Session, user_id: int, lecture_id: int
) -> UserLecture | None:
    """指定ユーザー・講義の UserLecture を取得"""
    return (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == user_id,
            UserLecture.lecture_id == lecture_id,
        )
        .first()
    )


def update_user_lecture_progress(
    db: Session,
    user_id: int,
    course_id: int,
    lecture_id: int,
    watch_time_seconds: int,
    progress_percentage: float,
) -> Tuple[UserLecture, bool]:
    """進捗を記録し、90% 到達なら自動完了する。

    並行更新によるロストアップデート（特に `total_watch_duration_seconds` の
    加算や `review_count`）を防ぐため、既存行は `SELECT ... FOR UPDATE` で
    行ロックを取得した上で読み込み・更新する。

    戻り値: (UserLecture, is_auto_completed)
    is_auto_completed は「この呼び出しで COMPLETED に遷移したか」を表す。
    """
    new_percentage = Decimal(str(progress_percentage))

    # 同一ユーザー・同一講義の並行更新を直列化するため、
    # 既存行があれば行ロックを取得する。
    user_lecture = (
        db.query(UserLecture)
        .filter(
            UserLecture.user_id == user_id,
            UserLecture.lecture_id == lecture_id,
        )
        .with_for_update()
        .first()
    )

    was_already_completed = (
        user_lecture is not None
        and user_lecture.status == UserLectureStatus.COMPLETED
    )

    if user_lecture is None:
        user_lecture = UserLecture(
            user_id=user_id,
            course_id=course_id,
            lecture_id=lecture_id,
            status=UserLectureStatus.IN_PROGRESS,
            watch_time_seconds=max(watch_time_seconds, 0),
            progress_percentage=new_percentage,
            review_count=0,
            total_watch_duration_seconds=max(watch_time_seconds, 0),
        )
        db.add(user_lecture)
    else:
        prev_percentage = user_lecture.progress_percentage or Decimal("0")
        prev_watch_time_seconds = user_lecture.watch_time_seconds or 0

        # 再視聴判定: 完了済みで再生位置が前回より進んだ → 再視聴セッション
        if (
            user_lecture.status == UserLectureStatus.COMPLETED
            and new_percentage > prev_percentage
        ):
            user_lecture.review_count = (user_lecture.review_count or 0) + 1
            user_lecture.last_reviewed_date = datetime.now(timezone.utc)

        # 総視聴時間を累積（進んだぶんだけ加算）
        if watch_time_seconds > prev_watch_time_seconds:
            delta = watch_time_seconds - prev_watch_time_seconds
            user_lecture.total_watch_duration_seconds = (
                user_lecture.total_watch_duration_seconds or 0
            ) + delta

        user_lecture.watch_time_seconds = max(watch_time_seconds, 0)
        user_lecture.progress_percentage = new_percentage

    is_auto_completed = False
    if (
        not was_already_completed
        and new_percentage >= AUTO_COMPLETE_THRESHOLD
    ):
        user_lecture.status = UserLectureStatus.COMPLETED
        is_auto_completed = True

    db.commit()
    db.refresh(user_lecture)
    return user_lecture, is_auto_completed
