"""add is_owner to users

Le plus ancien compte administrateur devient le propriétaire : c'est le
compte créé avec scripts/create_admin.py lors de l'installation.

Revision ID: d4f6a8b0c2e1
Revises: b8e3f1a2c4d5
Create Date: 2026-12-10 19:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4f6a8b0c2e1"
down_revision: str | Sequence[str] | None = "b8e3f1a2c4d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column(
            "is_owner",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    # Un seul propriétaire possible.
    op.create_index(
        "uq_users_single_owner",
        "users",
        ["is_owner"],
        unique=True,
        postgresql_where=sa.text("is_owner"),
    )
    op.execute(
        """
        UPDATE users SET is_owner = true
        WHERE id = (
            SELECT id FROM users
            WHERE role = 'ADMIN'
            ORDER BY created_at
            LIMIT 1
        )
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("uq_users_single_owner", table_name="users")
    op.drop_column("users", "is_owner")
