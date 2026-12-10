import asyncio
from getpass import getpass

from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.repositories.artist_repository import (
    ArtistRepository,
)
from magnify_api.infrastructure.database.repositories.user_repository import (
    UserRepository,
)
from magnify_api.infrastructure.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from magnify_core.application.exceptions import DuplicateUserEmailError
from magnify_core.application.ports.user_repository import UserRepositoryPort
from magnify_core.application.use_cases.user import CreateUser
from magnify_core.domain.models import UserRole


async def create_admin(
    create_user: CreateUser,
    password_hasher: Argon2PasswordHasher,
    user_repository: UserRepositoryPort,
) -> None:
    email = input("Admin email: ")
    password = getpass("Admin password: ")

    password_hash = password_hasher.hash(password)

    # Le premier administrateur créé devient le propriétaire : lui seul pourra
    # retirer les droits des autres administrateurs.
    is_owner = not any(user.is_owner for user in await user_repository.list_all())

    await create_user.execute(
        email=email,
        password_hash=password_hash,
        role=UserRole.ADMIN,
        is_owner=is_owner,
    )

    if is_owner:
        print(f"Compte propriétaire créé : {email}")
    else:
        print(f"Compte administrateur créé : {email}")


async def main() -> None:
    async with AsyncSessionLocal() as session:
        user_repository = UserRepository(session)
        artist_repository = ArtistRepository(session)
        password_hasher = Argon2PasswordHasher()

        create_user = CreateUser(
            repository=user_repository,
            artist_repository=artist_repository,
        )

        try:
            await create_admin(create_user, password_hasher, user_repository)
        except DuplicateUserEmailError:
            print("Un utilisateur existe déjà avec cet email.")


if __name__ == "__main__":
    asyncio.run(main())