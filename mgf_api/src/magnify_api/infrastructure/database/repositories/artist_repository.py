from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.database.models.artist import ArtistModel
from magnify_core.application.exceptions import ReferencedArtistDeletionError
from magnify_core.application.ports import ArtistRepositoryPort
from magnify_core.domain.models import Artist


class ArtistRepository(ArtistRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, artist: Artist) -> Artist:
        result = await self.session.execute(
            select(ArtistModel).where(ArtistModel.id == artist.id)
        )

        artist_model = result.scalar_one_or_none()

        if artist_model is None:
            artist_model = ArtistModel(
                id=artist.id,
                name=artist.name,
                bio=artist.bio,
                spotify_url=artist.spotify_url,
                instagram_url=artist.instagram_url,
                picture_url=artist.picture_url,
                is_former=artist.is_former,
                created_at=artist.created_at,
            )

            self.session.add(artist_model)
        else:
            artist_model.name = artist.name
            artist_model.bio = artist.bio
            artist_model.spotify_url = artist.spotify_url
            artist_model.instagram_url = artist.instagram_url
            artist_model.picture_url = artist.picture_url
            artist_model.is_former = artist.is_former

        await self.session.commit()

        return artist

    async def get_by_id(self, artist_id: UUID) -> Artist | None:
        result = await self.session.execute(
            select(ArtistModel).where(ArtistModel.id == artist_id)
        )

        artist_model = result.scalar_one_or_none()

        if artist_model is None:
            return None

        return Artist(
            id=artist_model.id,
            name=artist_model.name,
            bio=artist_model.bio,
            spotify_url=artist_model.spotify_url,
            instagram_url=artist_model.instagram_url,
            picture_url=artist_model.picture_url,
            is_former=artist_model.is_former,
            created_at=artist_model.created_at,
        )

    async def list_all(self) -> list[Artist]:
        result = await self.session.execute(
            select(ArtistModel)
        )

        artist_models = result.scalars().all()

        return [
            Artist(
                id=artist_model.id,
                name=artist_model.name,
                bio=artist_model.bio,
                spotify_url=artist_model.spotify_url,
                instagram_url=artist_model.instagram_url,
                picture_url=artist_model.picture_url,
                is_former=artist_model.is_former,
                created_at=artist_model.created_at,
            )
            for artist_model in artist_models
        ]

    async def delete(self, artist_id: UUID) -> bool:
        result = await self.session.execute(
            select(ArtistModel).where(ArtistModel.id == artist_id)
        )
        artist_model = result.scalar_one_or_none()

        if artist_model is None:
            return False

        await self.session.delete(artist_model)

        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()

            raise ReferencedArtistDeletionError from exc

        return True