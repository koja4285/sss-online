"""add_master_playlist_name_column

Revision ID: c4e5f6a7b8d9
Revises: b1a2c3d4e5f6
Create Date: 2026-04-12 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4e5f6a7b8d9"
down_revision: Union[str, Sequence[str], None] = "b1a2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add MasterPlaylistName column to VideoProcessing table."""
    op.execute("SET SESSION lock_wait_timeout = 10")
    op.add_column(
        "VideoProcessing",
        sa.Column("MasterPlaylistName", sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    """Remove MasterPlaylistName column from VideoProcessing table."""
    op.drop_column("VideoProcessing", "MasterPlaylistName")
