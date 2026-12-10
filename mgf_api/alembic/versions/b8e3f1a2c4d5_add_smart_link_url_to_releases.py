"""add smart_link_url to releases

Revision ID: b8e3f1a2c4d5
Revises: 7a4d2e1f9b30
Create Date: 2026-12-10 00:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b8e3f1a2c4d5"
down_revision: str | Sequence[str] | None = "7a4d2e1f9b30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "releases",
        sa.Column("smart_link_url", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("releases", "smart_link_url")
