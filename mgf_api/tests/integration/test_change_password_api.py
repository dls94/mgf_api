from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.repositories.user_repository import (
    UserRepository,
)
from magnify_api.infrastructure.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from magnify_api.main import app
from magnify_core.domain.models import User

client = TestClient(app)


@pytest.fixture
async def account():
    hasher = Argon2PasswordHasher()
    user = User(
        email=f"admin-{uuid4()}@magnify.music",
        password_hash=hasher.hash("ancien-mdp-123"),
    )
    async with AsyncSessionLocal() as session:
        await UserRepository(session).save(user)

    yield user

    async with AsyncSessionLocal() as session:
        await UserRepository(session).delete(user.id)


def login(email: str, password: str):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def auth_header(email: str, password: str) -> dict[str, str]:
    token = login(email, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_user_changes_own_password(account):
    headers = auth_header(account.email, "ancien-mdp-123")

    response = client.post(
        "/api/v1/auth/password",
        json={"current_password": "ancien-mdp-123", "new_password": "nouveau-mdp-456"},
        headers=headers,
    )

    assert response.status_code == 204
    assert login(account.email, "ancien-mdp-123").status_code == 401
    assert login(account.email, "nouveau-mdp-456").status_code == 200


def test_change_password_requires_current_password(account):
    headers = auth_header(account.email, "ancien-mdp-123")

    response = client.post(
        "/api/v1/auth/password",
        json={"current_password": "faux", "new_password": "nouveau-mdp-456"},
        headers=headers,
    )

    assert response.status_code == 400
    assert "actuel est incorrect" in response.json()["detail"]
    assert login(account.email, "ancien-mdp-123").status_code == 200


def test_change_password_requires_authentication():
    response = client.post(
        "/api/v1/auth/password",
        json={"current_password": "a", "new_password": "nouveau-mdp-456"},
    )

    assert response.status_code == 401
