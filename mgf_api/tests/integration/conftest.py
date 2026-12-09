from uuid import uuid4

import pytest

from magnify_api.infrastructure.security.dependencies import get_authenticated_user
from magnify_api.main import app
from magnify_core.domain.models import User, UserRole


def _login_as(user: User):
    async def fake_authenticated_user() -> User:
        return user

    app.dependency_overrides[get_authenticated_user] = fake_authenticated_user


@pytest.fixture
def authenticated_admin():
    admin = User(
        email=f"admin-{uuid4()}@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ADMIN,
    )
    _login_as(admin)

    yield admin

    app.dependency_overrides.clear()


@pytest.fixture
def authenticated_artist():
    artist_user = User(
        email=f"artist-{uuid4()}@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ARTIST,
        artist_id=uuid4(),
    )
    _login_as(artist_user)

    yield artist_user

    app.dependency_overrides.clear()
