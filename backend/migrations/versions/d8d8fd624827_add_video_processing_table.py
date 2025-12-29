"""add_video_processing_table

Revision ID: d8d8fd624827
Revises: f02d25c35ff2
Create Date: 2025-12-25 17:47:30.217092

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8d8fd624827"
down_revision: Union[str, Sequence[str], None] = "f02d25c35ff2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "VideoProcessing",
        sa.Column(
            "VideoProcessingId", sa.BigInteger(), autoincrement=True, nullable=False
        ),
        sa.Column("LectureId", sa.BigInteger(), nullable=False),
        sa.Column(
            "Status",
            sa.Enum(
                "pending", "processing", "completed", "failed", name="processingstatus"
            ),
            nullable=False,
        ),
        sa.Column("JobId", sa.String(length=200), nullable=True),
        sa.Column("OutputUrls", sa.Text(), nullable=True),
        sa.Column("ThumbnailUrl", sa.String(length=500), nullable=True),
        sa.Column("ErrorMessage", sa.Text(), nullable=True),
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
        sa.PrimaryKeyConstraint("VideoProcessingId"),
    )
    # Create composite index for LectureId queries with sorting
    op.create_index(
        "ix_videoprocessing_lectureid_createddate",
        "VideoProcessing",
        ["LectureId", sa.text("CreatedDate DESC")],
    )
    # Create composite index for Status queries with sorting
    op.create_index(
        "ix_videoprocessing_status_createddate",
        "VideoProcessing",
        ["Status", sa.text("CreatedDate DESC")],
    )
    # Create index on CreatedDate for sorting all records
    op.create_index(
        "ix_videoprocessing_createddate",
        "VideoProcessing",
        [sa.text("CreatedDate DESC")],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_videoprocessing_createddate", table_name="VideoProcessing")
    op.drop_index("ix_videoprocessing_status_createddate", table_name="VideoProcessing")
    op.drop_index(
        "ix_videoprocessing_lectureid_createddate", table_name="VideoProcessing"
    )
    op.drop_table("VideoProcessing")
