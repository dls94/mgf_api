"""add is_former to artists

Revision ID: 7a4d2e1f9b30
Revises: 5b1f2c7d8e90
Create Date: 2026-12-09 23:55:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7a4d2e1f9b30"
down_revision: str | Sequence[str] | None = "5b1f2c7d8e90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "artists",
        sa.Column(
            "is_former",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("artists", "is_former")
