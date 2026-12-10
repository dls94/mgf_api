import os
from pathlib import Path
from uuid import uuid4

from alembic.config import Config
from sqlalchemy import create_engine, inspect

from alembic import command
from magnify_api.infrastructure.database.base import Base

ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"


def make_alembic_config() -> Config:
    return Config(str(ALEMBIC_INI))


def test_migrations_upgrade_to_head_creates_all_tables():
    command.upgrade(make_alembic_config(), "head")

    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        table_names = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    assert set(Base.metadata.tables) <= table_names


def test_migrations_are_in_sync_with_models():
    config = make_alembic_config()
    command.upgrade(config, "head")

    command.check(config)


def test_is_owner_migration_makes_the_oldest_admin_owner():
    from sqlalchemy import text

    config = make_alembic_config()
    command.upgrade(config, "head")
    command.downgrade(config, "b8e3f1a2c4d5")

    engine = create_engine(os.environ["DATABASE_URL"])
    oldest, newer = str(uuid4()), str(uuid4())
    try:
        with engine.begin() as connection:
            for user_id, created_at in ((oldest, "1990-01-01"), (newer, "1991-01-01")):
                connection.execute(
                    text(
                        "INSERT INTO users (id, email, password_hash, role, "
                        "is_active, created_at) VALUES "
                        "(:id, :email, 'hash', 'ADMIN', true, :created_at)"
                    ),
                    {"id": user_id, "email": f"{user_id}@magnify.music",
                     "created_at": created_at},
                )

        command.upgrade(config, "head")

        with engine.connect() as connection:
            owners = connection.execute(
                text("SELECT id::text FROM users WHERE is_owner")
            ).scalars().all()

        assert owners == [oldest]
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE id IN (:a, :b)"),
                {"a": oldest, "b": newer},
            )
        engine.dispose()
