import os
from pathlib import Path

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
