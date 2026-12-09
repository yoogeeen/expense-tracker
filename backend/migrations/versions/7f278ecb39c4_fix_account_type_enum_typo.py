"""fix account type enum typo

Revision ID: 7f278ecb39c4
Revises: fdc4cb459166
Create Date: 2026-12-09 05:27:45.198130

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7f278ecb39c4'
down_revision: Union[str, Sequence[str], None] = 'fdc4cb459166'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "ALTER TYPE account_type "
        "RENAME VALUE 'CHECKIONG' TO 'CHECKING'"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "ALTER TYPE account_type "
        "RENAME VALUE 'CHECKIONG' TO 'CHECKING'"
    )
