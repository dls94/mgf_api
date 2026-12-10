import pytest

from magnify_core.application.exceptions import InvalidPasswordError
from magnify_core.application.use_cases.user import ChangePassword
from magnify_core.domain.models import User
from tests.fakes.user_repository import InMemoryUserRepository


class FakeHasher:
    def hash(self, password: str) -> str:
        return f"hashed:{password}"

    def verify(self, password: str, password_hash: str) -> bool:
        return password_hash == f"hashed:{password}"


async def setup():
    repository = InMemoryUserRepository()
    user = User(email="admin@magnify.music", password_hash="hashed:ancien-mdp")
    await repository.save(user)
    return repository, user, ChangePassword(repository, FakeHasher())


async def test_change_password_with_current_password():
    repository, user, use_case = await setup()

    await use_case.execute(
        user.id, current_password="ancien-mdp", new_password="nouveau-mdp"
    )

    saved = await repository.get_by_id(user.id)
    assert saved.password_hash == "hashed:nouveau-mdp"


async def test_change_password_rejects_wrong_current_password():
    _, user, use_case = await setup()

    with pytest.raises(InvalidPasswordError, match="actuel est incorrect"):
        await use_case.execute(
            user.id, current_password="faux", new_password="nouveau-mdp"
        )

    assert user.password_hash == "hashed:ancien-mdp"


async def test_change_password_rejects_short_password():
    _, user, use_case = await setup()

    with pytest.raises(InvalidPasswordError, match="au moins 8 caractères"):
        await use_case.execute(
            user.id, current_password="ancien-mdp", new_password="court"
        )


async def test_change_password_rejects_unchanged_password():
    _, user, use_case = await setup()

    with pytest.raises(InvalidPasswordError, match="différent"):
        await use_case.execute(
            user.id, current_password="ancien-mdp", new_password="ancien-mdp"
        )
