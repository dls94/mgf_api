from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.config import Settings, get_smtp_settings
from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.repositories.artist_repository import (
    ArtistRepository,
)
from magnify_api.infrastructure.database.repositories.contact_message_repository import (
    ContactMessageRepository,
)
from magnify_api.infrastructure.database.repositories.event_repository import (
    EventRepository,
)
from magnify_api.infrastructure.database.repositories.moment_repository import (
    MomentRepository,
)
from magnify_api.infrastructure.database.repositories.news_repository import (
    NewsRepository,
)
from magnify_api.infrastructure.database.repositories.release_repository import (
    ReleaseRepository,
)
from magnify_api.infrastructure.database.repositories.royalty_repository import (
    RoyaltyRepository,
)
from magnify_api.infrastructure.database.repositories.site_page_repository import (
    SitePageRepository,
)
from magnify_api.infrastructure.database.repositories.user_repository import (
    UserRepository,
)
from magnify_api.infrastructure.exchange_rates import EcbExchangeRateProvider
from magnify_api.infrastructure.notifications import (
    LoggingContactNotifier,
    SmtpContactNotifier,
)
from magnify_api.infrastructure.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from magnify_api.infrastructure.security.jwt_token_provider import JwtTokenProvider
from magnify_core.application import GetEvent, GetRelease, ListArtists, UpdateArtist
from magnify_core.application.ports import (
    ArtistRepositoryPort,
    ContactMessageRepositoryPort,
    ContactNotifierPort,
    ExchangeRateProviderPort,
    NewsRepositoryPort,
    RoyaltyRepositoryPort,
)
from magnify_core.application.ports.event_repository import EventRepositoryPort
from magnify_core.application.ports.moment_repository import MomentRepositoryPort
from magnify_core.application.ports.release_repository import ReleaseRepositoryPort
from magnify_core.application.ports.site_page_repository import SitePageRepositoryPort
from magnify_core.application.ports.user_repository import UserRepositoryPort
from magnify_core.application.use_cases.artist.create_artist import CreateArtist
from magnify_core.application.use_cases.artist.delete_artist import DeleteArtist
from magnify_core.application.use_cases.artist.get_artist import GetArtist
from magnify_core.application.use_cases.artist.get_current_artist import (
    GetCurrentArtist,
)
from magnify_core.application.use_cases.contact import (
    DeleteContactMessage,
    GetContactMessage,
    ListContactMessages,
    MarkContactMessageAsRead,
    SubmitContactMessage,
)
from magnify_core.application.use_cases.event import PublishEvent, UnpublishEvent
from magnify_core.application.use_cases.event.create_event import CreateEvent
from magnify_core.application.use_cases.event.delete_event import DeleteEvent
from magnify_core.application.use_cases.event.list_events import ListEvents
from magnify_core.application.use_cases.event.update_event import UpdateEvent
from magnify_core.application.use_cases.news import (
    CreateNews,
    DeleteNews,
    GetNews,
    ListNews,
    PublishNews,
    UnpublishNews,
    UpdateNews,
)
from magnify_core.application.use_cases.release import (
    FeatureRelease,
    GetFeaturedRelease,
    PublishRelease,
    ReplaceReleaseTracks,
    UnfeatureRelease,
    UnpublishRelease,
)
from magnify_core.application.use_cases.release.create_release import CreateRelease
from magnify_core.application.use_cases.release.delete_release import DeleteRelease
from magnify_core.application.use_cases.release.get_current_artist_releases import (
    GetCurrentArtistReleases,
)
from magnify_core.application.use_cases.release.list_releases import ListReleases
from magnify_core.application.use_cases.release.update_release import UpdateRelease
from magnify_core.application.use_cases.user import (
    AuthenticateUser,
    ChangePassword,
    CreateUser,
)
from magnify_core.application.use_cases.user.delete_user import DeleteUser
from magnify_core.application.use_cases.user.get_user import GetUser
from magnify_core.application.use_cases.user.list_users import ListUsers
from magnify_core.application.use_cases.user.update_user import UpdateUser


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

def get_artist_repository(
    session: AsyncSession = Depends(get_session),
) -> ArtistRepositoryPort:
    return ArtistRepository(session)

def get_list_artists_use_case(
    repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> ListArtists:
    return ListArtists(repository)

def get_artist_use_case(
    repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> GetArtist:
    return GetArtist(repository)

def get_create_artist_use_case(
    repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> CreateArtist:
    return CreateArtist(repository)

def get_update_artist_use_case(
    repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> UpdateArtist:
    return UpdateArtist(repository)

def get_delete_artist_use_case(
    repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> DeleteArtist:
    return DeleteArtist(repository)

def get_release_repository(
    session: AsyncSession = Depends(get_session),
) -> ReleaseRepositoryPort:
    return ReleaseRepository(session)


def get_create_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
    artist_repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> CreateRelease:
    return CreateRelease(repository, artist_repository)

def get_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> GetRelease:
    return GetRelease(repository)

def get_list_releases_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> ListReleases:
    return ListReleases(repository)

def get_update_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
    artist_repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> UpdateRelease:
    return UpdateRelease(repository, artist_repository)

def get_delete_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> DeleteRelease:
    return DeleteRelease(repository)

def get_event_repository(
    session: AsyncSession = Depends(get_session),
) -> EventRepositoryPort:
    return EventRepository(session)

def get_create_event_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
    artist_repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> CreateEvent:
    return CreateEvent(repository, artist_repository)


def get_event_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
) -> GetEvent:
    return GetEvent(repository)


def get_list_events_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
) -> ListEvents:
    return ListEvents(repository)


def get_update_event_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
    artist_repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> UpdateEvent:
    return UpdateEvent(repository, artist_repository)


def get_delete_event_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
) -> DeleteEvent:
    return DeleteEvent(repository)

def get_token_provider() -> JwtTokenProvider:
    settings = Settings()

    return JwtTokenProvider(
        secret_key=settings.jwt_secret_key,
        access_token_expire_minutes=settings.access_token_expire_minutes,
    )

def get_user_repository(
    session: AsyncSession = Depends(get_session),
) -> UserRepositoryPort:
    return UserRepository(session)

def get_authenticate_user(
    repository: UserRepositoryPort = Depends(get_user_repository),
) -> AuthenticateUser:
    password_hasher = Argon2PasswordHasher()

    return AuthenticateUser(
        repository=repository,
        password_hasher=password_hasher,
    )

def get_create_user_use_case(
    repository: UserRepositoryPort = Depends(get_user_repository),
    artist_repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> CreateUser:
    return CreateUser(repository, artist_repository)

def get_password_hasher() -> Argon2PasswordHasher:
    return Argon2PasswordHasher()

def get_change_password_use_case(
    repository: UserRepositoryPort = Depends(get_user_repository),
) -> ChangePassword:
    return ChangePassword(repository, Argon2PasswordHasher())

def get_list_users_use_case(
    repository: UserRepositoryPort = Depends(get_user_repository),
) -> ListUsers:
    return ListUsers(repository)

def get_get_user_use_case(
    repository: UserRepositoryPort = Depends(get_user_repository),
) -> GetUser:
    return GetUser(repository)

def get_update_user_use_case(
    repository: UserRepositoryPort = Depends(get_user_repository),
    artist_repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> UpdateUser:
    return UpdateUser(repository, artist_repository)

def get_delete_user_use_case(
    repository: UserRepositoryPort = Depends(get_user_repository),
) -> DeleteUser:
    return DeleteUser(repository)

def get_current_artist_use_case(
    repository: ArtistRepositoryPort = Depends(get_artist_repository),
) -> GetCurrentArtist:
    return GetCurrentArtist(repository)

def get_current_artist_releases_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> GetCurrentArtistReleases:
    return GetCurrentArtistReleases(repository)


def get_featured_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> GetFeaturedRelease:
    return GetFeaturedRelease(repository)


def get_feature_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> FeatureRelease:
    return FeatureRelease(repository)


def get_unfeature_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> UnfeatureRelease:
    return UnfeatureRelease(repository)


def get_news_repository(
    session: AsyncSession = Depends(get_session),
) -> NewsRepositoryPort:
    return NewsRepository(session)


def get_create_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> CreateNews:
    return CreateNews(repository)


def get_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> GetNews:
    return GetNews(repository)


def get_list_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> ListNews:
    return ListNews(repository)


def get_update_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> UpdateNews:
    return UpdateNews(repository)


def get_delete_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> DeleteNews:
    return DeleteNews(repository)


def get_publish_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> PublishNews:
    return PublishNews(repository)


def get_unpublish_news_use_case(
    repository: NewsRepositoryPort = Depends(get_news_repository),
) -> UnpublishNews:
    return UnpublishNews(repository)


def get_contact_message_repository(
    session: AsyncSession = Depends(get_session),
) -> ContactMessageRepositoryPort:
    return ContactMessageRepository(session)


def get_contact_notifier() -> ContactNotifierPort:
    smtp_settings = get_smtp_settings()

    if smtp_settings is None:
        return LoggingContactNotifier()

    return SmtpContactNotifier(smtp_settings)


def get_submit_contact_message_use_case(
    repository: ContactMessageRepositoryPort = Depends(
        get_contact_message_repository
    ),
    notifier: ContactNotifierPort = Depends(get_contact_notifier),
) -> SubmitContactMessage:
    return SubmitContactMessage(repository, notifier)


def get_list_contact_messages_use_case(
    repository: ContactMessageRepositoryPort = Depends(
        get_contact_message_repository
    ),
) -> ListContactMessages:
    return ListContactMessages(repository)


def get_contact_message_use_case(
    repository: ContactMessageRepositoryPort = Depends(
        get_contact_message_repository
    ),
) -> GetContactMessage:
    return GetContactMessage(repository)


def get_mark_contact_message_as_read_use_case(
    repository: ContactMessageRepositoryPort = Depends(
        get_contact_message_repository
    ),
) -> MarkContactMessageAsRead:
    return MarkContactMessageAsRead(repository)


def get_delete_contact_message_use_case(
    repository: ContactMessageRepositoryPort = Depends(
        get_contact_message_repository
    ),
) -> DeleteContactMessage:
    return DeleteContactMessage(repository)


# --- Publication des sorties / événements et morceaux (back-office) ---------

def get_publish_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> PublishRelease:
    return PublishRelease(repository)


def get_unpublish_release_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> UnpublishRelease:
    return UnpublishRelease(repository)


def get_replace_release_tracks_use_case(
    repository: ReleaseRepositoryPort = Depends(get_release_repository),
) -> ReplaceReleaseTracks:
    return ReplaceReleaseTracks(repository)


def get_publish_event_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
) -> PublishEvent:
    return PublishEvent(repository)


def get_unpublish_event_use_case(
    repository: EventRepositoryPort = Depends(get_event_repository),
) -> UnpublishEvent:
    return UnpublishEvent(repository)


def get_moment_repository(
    session: AsyncSession = Depends(get_session),
) -> MomentRepositoryPort:
    return MomentRepository(session)


def get_site_page_repository(
    session: AsyncSession = Depends(get_session),
) -> SitePageRepositoryPort:
    return SitePageRepository(session)


def get_royalty_repository(
    session: AsyncSession = Depends(get_session),
) -> RoyaltyRepositoryPort:
    return RoyaltyRepository(session)


def get_exchange_rate_provider() -> ExchangeRateProviderPort:
    return EcbExchangeRateProvider()
