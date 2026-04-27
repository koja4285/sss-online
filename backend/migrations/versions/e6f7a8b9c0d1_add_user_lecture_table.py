"""add_user_lecture_table

Revision ID: e6f7a8b9c0d1
Revises: c1c12be08a14
Create Date: 2026-04-26 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e6f7a8b9c0d1"
down_revision: Union[str, Sequence[str], None] = "c1c12be08a14"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "UserLecture",
        sa.Column("UserLectureId", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("UserId", sa.BigInteger(), nullable=True),
        sa.Column("CourseId", sa.BigInteger(), nullable=True),
        sa.Column("LectureId", sa.BigInteger(), nullable=True),
        sa.Column(
            "Status",
            sa.Enum("IN_PROGRESS", "COMPLETED", name="userlecturestatus"),
            nullable=False,
        ),
        sa.Column(
            "CreatedDate",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "UpdatedDate",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["CourseId"], ["Course.CourseId"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["LectureId"], ["Lecture.LectureId"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["UserId"], ["User.Id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("UserLectureId"),
        sa.UniqueConstraint(
            "UserId", "LectureId", name="uq_userlecture_userid_lectureid"
        ),
    )
    op.create_index(
        "ix_userlecture_userid_status",
        "UserLecture",
        ["UserId", "Status"],
    )
    op.create_index(
        "ix_userlecture_userid_courseid",
        "UserLecture",
        ["UserId", "CourseId"],
    )
    op.create_index(
        "ix_userlecture_userid_lectureid",
        "UserLecture",
        ["UserId", "LectureId"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_userlecture_userid_lectureid", table_name="UserLecture")
    op.drop_index("ix_userlecture_userid_courseid", table_name="UserLecture")
    op.drop_index("ix_userlecture_userid_status", table_name="UserLecture")
    op.drop_table("UserLecture")
