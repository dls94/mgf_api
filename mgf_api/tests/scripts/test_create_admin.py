from unittest.mock import AsyncMock, Mock, patch

import pytest

from magnify_core.domain.models import User, UserRole
from scripts.create_admin import create_admin, main
from tests.fakes.user_repository import InMemoryUserRepository


@pytest.mark.asyncio
async def test_create_admin_creates_admin_user():
    create_user = Mock()
    create_user.execute = AsyncMock()

    password_hasher = Mock()
    password_hasher.hash.return_value = "hashed-password"

    with (
        patch("scripts.create_admin.input", return_value="admin@magnify.music"),
        patch("scripts.create_admin.getpass", return_value="super-secret"),
    ):
        await create_admin(create_user, password_hasher, InMemoryUserRepository())

    password_hasher.hash.assert_called_once_with("super-secret")

    create_user.execute.assert_awaited_once_with(
        email="admin@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ADMIN,
        is_owner=True,
    )

@pytest.mark.asyncio
async def test_main_builds_dependencies_and_runs_bootstrap():
    with (
        patch("scripts.create_admin.AsyncSessionLocal") as session_factory,
        patch("scripts.create_admin.create_admin", new_callable=AsyncMock) as bootstrap,
    ):
        await main()

    bootstrap.assert_awaited_once()
    session_factory.assert_called_once()

@pytest.mark.asyncio
async def test_create_admin_propagates_duplicate_email_error():
    from magnify_core.application.exceptions import DuplicateUserEmailError

    create_user = Mock()
    create_user.execute = AsyncMock(
        side_effect=DuplicateUserEmailError,
    )

    password_hasher = Mock()
    password_hasher.hash.return_value = "hashed-password"

    with (
        patch(
            "scripts.create_admin.input",
            return_value="admin@magnify.music",
        ),
        patch(
            "scripts.create_admin.getpass",
            return_value="super-secret",
        ),
        pytest.raises(DuplicateUserEmailError),
    ):
        await create_admin(create_user, password_hasher, InMemoryUserRepository())

@pytest.mark.asyncio
async def test_main_reports_duplicate_email(capsys):
    from magnify_core.application.exceptions import DuplicateUserEmailError

    with (
        patch("scripts.create_admin.AsyncSessionLocal"),
        patch(
            "scripts.create_admin.create_admin",
            new_callable=AsyncMock,
            side_effect=DuplicateUserEmailError,
        ),
    ):
        await main()

    captured = capsys.readouterr()

    assert "Un utilisateur existe déjà avec cet email." in captured.out

@pytest.mark.asyncio
async def test_create_admin_confirms_success(capsys):
    create_user = Mock()
    create_user.execute = AsyncMock()
    password_hasher = Mock()
    password_hasher.hash.return_value = "hashed-password"

    with (
        patch("scripts.create_admin.input", return_value="admin@magnify.music"),
        patch("scripts.create_admin.getpass", return_value="super-secret"),
    ):
        await create_admin(create_user, password_hasher, InMemoryUserRepository())

    assert "Compte propriétaire créé : admin@magnify.music" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_create_admin_is_not_owner_when_an_owner_exists(capsys):
    repository = InMemoryUserRepository()
    await repository.save(
        User(email="owner@magnify.music", password_hash="h", is_owner=True)
    )
    create_user = Mock()
    create_user.execute = AsyncMock()
    password_hasher = Mock()
    password_hasher.hash.return_value = "hashed-password"

    with (
        patch("scripts.create_admin.input", return_value="admin@magnify.music"),
        patch("scripts.create_admin.getpass", return_value="super-secret"),
    ):
        await create_admin(create_user, password_hasher, repository)

    create_user.execute.assert_awaited_once_with(
        email="admin@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ADMIN,
        is_owner=False,
    )
    assert "Compte administrateur créé : admin@magnify.music" in capsys.readouterr().out
