"""update_processing_status_enum_to_uppercase

Revision ID: 8dc7af6b4117
Revises: d8d8fd624827
Create Date: 2025-12-29 15:54:53.731652

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8dc7af6b4117"
down_revision: Union[str, Sequence[str], None] = "d8d8fd624827"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # MySQLでENUMの値を更新
    op.execute("""
        ALTER TABLE VideoProcessing 
        MODIFY COLUMN Status ENUM('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED') 
        NOT NULL DEFAULT 'PENDING'
    """)

    # 既存データの値を大文字に変換
    op.execute("UPDATE VideoProcessing SET Status = 'PENDING' WHERE Status = 'pending'")
    op.execute(
        "UPDATE VideoProcessing SET Status = 'PROCESSING' WHERE Status = 'processing'"
    )
    op.execute(
        "UPDATE VideoProcessing SET Status = 'COMPLETED' WHERE Status = 'completed'"
    )
    op.execute("UPDATE VideoProcessing SET Status = 'FAILED' WHERE Status = 'failed'")


def downgrade() -> None:
    """Downgrade schema."""
    # 値を小文字に戻す
    op.execute("UPDATE VideoProcessing SET Status = 'pending' WHERE Status = 'PENDING'")
    op.execute(
        "UPDATE VideoProcessing SET Status = 'processing' WHERE Status = 'PROCESSING'"
    )
    op.execute(
        "UPDATE VideoProcessing SET Status = 'completed' WHERE Status = 'COMPLETED'"
    )
    op.execute("UPDATE VideoProcessing SET Status = 'failed' WHERE Status = 'FAILED'")

    # ENUMを元に戻す
    op.execute("""
        ALTER TABLE VideoProcessing 
        MODIFY COLUMN Status ENUM('pending', 'processing', 'completed', 'failed') 
        NOT NULL DEFAULT 'pending'
    """)
