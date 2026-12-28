"""add_lecture_storage_type

Revision ID: d7e8f9a0b1c2
Revises: 3b9cd7432894
Create Date: 2026-12-27 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d7e8f9a0b1c2"
down_revision: Union[str, Sequence[str], None] = "3b9cd7432894"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    既存の講義はすべて S3 に保存されているため、既定値は S3。
    """
    op.add_column(
        "Lecture",
        sa.Column(
            "StorageType",
            sa.Enum("S3", "LOCAL", name="storagetype"),
            nullable=False,
            server_default="S3",
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("Lecture", "StorageType")
