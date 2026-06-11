"""add_lecture_progress_tracking

UserLecture テーブルに学習進捗トラッキング用カラムを追加:
- WatchTimeSeconds: 現在の視聴位置（秒）
- ProgressPercentage: 視聴率（0.00-100.00%）
- ReviewCount: 再視聴回数
- LastReviewedDate: 最後の再視聴日時
- TotalWatchDurationSeconds: 総視聴時間（秒）

Revision ID: 2a8ba6321783
Revises: e6f7a8b9c0d1
Create Date: 2026-06-10 20:28:04.249396

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2a8ba6321783'
down_revision: Union[str, Sequence[str], None] = 'e6f7a8b9c0d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'UserLecture',
        sa.Column('WatchTimeSeconds', sa.Integer(), server_default='0', nullable=False),
    )
    op.add_column(
        'UserLecture',
        sa.Column(
            'ProgressPercentage',
            sa.Numeric(precision=5, scale=2),
            server_default='0.00',
            nullable=False,
        ),
    )
    op.add_column(
        'UserLecture',
        sa.Column('ReviewCount', sa.Integer(), server_default='0', nullable=False),
    )
    op.add_column(
        'UserLecture',
        sa.Column('LastReviewedDate', sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        'UserLecture',
        sa.Column(
            'TotalWatchDurationSeconds',
            sa.Integer(),
            server_default='0',
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('UserLecture', 'TotalWatchDurationSeconds')
    op.drop_column('UserLecture', 'LastReviewedDate')
    op.drop_column('UserLecture', 'ReviewCount')
    op.drop_column('UserLecture', 'ProgressPercentage')
    op.drop_column('UserLecture', 'WatchTimeSeconds')
