"""add_unique_constraint_userlecture_user_lecture

UserLecture テーブルに (UserId, LectureId) のユニーク制約を追加。
並行リクエストによる重複行作成を DB レイヤで防ぐ。

Revision ID: 3b9cd7432894
Revises: 2a8ba6321783
Create Date: 2026-06-10 22:55:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '3b9cd7432894'
down_revision: Union[str, Sequence[str], None] = '2a8ba6321783'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 既存の重複行があると制約追加が失敗するため、事前に最も古い1行のみを残して削除する。
    # MySQL: 自結合で UserLectureId が最小ではない行を削除。
    op.execute(
        """
        DELETE ul1 FROM UserLecture ul1
        INNER JOIN UserLecture ul2
        WHERE ul1.UserId = ul2.UserId
          AND ul1.LectureId = ul2.LectureId
          AND ul1.UserLectureId > ul2.UserLectureId
        """
    )
    op.create_unique_constraint(
        "uq_userlecture_user_lecture",
        "UserLecture",
        ["UserId", "LectureId"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "uq_userlecture_user_lecture",
        "UserLecture",
        type_="unique",
    )
