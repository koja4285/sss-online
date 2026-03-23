"""add_uuid_key_columns

Revision ID: b1a2c3d4e5f6
Revises: 8dc7af6b4117
Create Date: 2026-03-16 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b1a2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "8dc7af6b4117"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tables and their PK column names for positioning
TABLES = [
    ("User", "UserKey", "Id"),
    ("Course", "CourseKey", "CourseId"),
    ("Lecture", "LectureKey", "LectureId"),
    ("UserCourse", "UserCourseKey", "UserCourseId"),
    ("VideoProcessing", "VideoProcessingKey", "VideoProcessingId"),
]


def upgrade() -> None:
    """Add UUID Key columns to all entity tables."""
    for table, key_col, pk_col in TABLES:
        # DEFAULT (UUID()) is unsafe in statement-based binary logging because
        # UUID() is non-deterministic in DDL. Use empty default then UPDATE.
        op.execute(
            f"ALTER TABLE `{table}` "
            f"ADD COLUMN `{key_col}` CHAR(36) NOT NULL DEFAULT '' "
            f"AFTER `{pk_col}`"
        )

        # Backfill existing rows with unique UUIDs
        op.execute(f"UPDATE `{table}` SET `{key_col}` = UUID()")

        # Create unique index
        op.execute(
            f"CREATE UNIQUE INDEX `ix_{table.lower()}_{key_col.lower()}` "
            f"ON `{table}` (`{key_col}`)"
        )


def downgrade() -> None:
    """Remove UUID Key columns from all entity tables."""
    for table, key_col, _ in TABLES:
        op.execute(f"DROP INDEX `ix_{table.lower()}_{key_col.lower()}` ON `{table}`")
        op.execute(f"ALTER TABLE `{table}` DROP COLUMN `{key_col}`")
