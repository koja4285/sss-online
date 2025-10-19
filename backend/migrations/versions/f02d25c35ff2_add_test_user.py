"""Add admin user

Revision ID: f02d25c35ff2
Revises: a3d130bc8487
Create Date: 2025-10-05 16:30:09.175137

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f02d25c35ff2"
down_revision: Union[str, Sequence[str], None] = "a3d130bc8487"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # This migration only creates the table structure
    # Admin user should be created separately using a development script
    pass


def downgrade() -> None:
    """Downgrade schema."""
    # This migration only creates the table structure
    pass
