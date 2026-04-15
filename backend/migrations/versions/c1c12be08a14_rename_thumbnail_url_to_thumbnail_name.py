"""rename_thumbnail_url_to_thumbnail_name

Revision ID: c1c12be08a14
Revises: c4e5f6a7b8d9
Create Date: 2026-04-14 21:56:59.282664

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c1c12be08a14"
down_revision: Union[str, Sequence[str], None] = "c4e5f6a7b8d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Rename ThumbnailUrl to ThumbnailName, extracting just filenames from existing values."""
    op.alter_column(
        "VideoProcessing",
        "ThumbnailUrl",
        new_column_name="ThumbnailName",
        existing_type=sa.String(length=500),
    )


def downgrade() -> None:
    """Rename ThumbnailName back to ThumbnailUrl."""
    op.alter_column(
        "VideoProcessing",
        "ThumbnailName",
        new_column_name="ThumbnailUrl",
        existing_type=sa.String(length=500),
    )
