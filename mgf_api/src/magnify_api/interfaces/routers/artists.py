from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from magnify_api.infrastructure.database.dependencies import (
    get_artist_use_case,
    get_create_artist_use_case,
    get_delete_artist_use_case,
    get_list_artists_use_case,
    get_update_artist_use_case,
)
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.artists import (
    ArtistCreate,
    ArtistResponse,
    ArtistUpdate,
)
from magnify_core.application import ListArtists, UpdateArtist
from magnify_core.application.exceptions import ReferencedArtistDeletionError
from magnify_core.application.use_cases.artist.create_artist import CreateArtist
from magnify_core.application.use_cases.artist.delete_artist import DeleteArtist
from magnify_core.application.use_cases.artist.get_artist import GetArtist
from magnify_core.domain.models import Artist, User

router = APIRouter(
    prefix="/api/v1/artists",
    tags=["artists"],
)


@router.get("", response_model=list[ArtistResponse])
async def list_artists(
    current_only: bool = False,
    use_case: ListArtists = Depends(get_list_artists_use_case),
) -> list[Artist]:
    return await use_case.execute(include_former=not current_only)

@router.get("/{artist_id}", response_model=ArtistResponse)
async def get_artist(
    artist_id: UUID,
    use_case: GetArtist = Depends(get_artist_use_case),
) -> Artist:
    artist = await use_case.execute(artist_id)

    if artist is None:
        raise HTTPException(
            status_code=404,
            detail="Artist not found",
        )

    return artist

@router.post("", response_model=ArtistResponse, status_code=status.HTTP_201_CREATED)
async def create_artist(
    payload: ArtistCreate,
    use_case: CreateArtist = Depends(get_create_artist_use_case),
    _: User = Depends(require_admin),
) -> Artist:
    try:
        return await use_case.execute(
            name=payload.name,
            bio=payload.bio,
            spotify_url=(
                str(payload.spotify_url)
                if payload.spotify_url is not None
                else None
            ),
            instagram_url=(
                str(payload.instagram_url)
                if payload.instagram_url is not None
                else None
            ),
            picture_url=(
                str(payload.picture_url)
                if payload.picture_url is not None
                else None
            ),
            is_former=payload.is_former,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

@router.patch("/{artist_id}", response_model=ArtistResponse, status_code=status.HTTP_200_OK)
async def update_artist(
    artist_id: UUID,
    payload: ArtistUpdate,
    use_case: UpdateArtist = Depends(get_update_artist_use_case),
    _: User = Depends(require_admin),
) -> Artist:
    artist = await use_case.execute(
        artist_id=artist_id,
        name=payload.name,
        bio=payload.bio,
        spotify_url=(
            str(payload.spotify_url)
            if payload.spotify_url is not None
            else None
        ),
        instagram_url=(
            str(payload.instagram_url)
            if payload.instagram_url is not None
            else None
        ),
        picture_url=(
            str(payload.picture_url)
            if payload.picture_url is not None
            else None
        ),
        is_former=payload.is_former,
    )

    if artist is None:
        raise HTTPException(
            status_code=404,
            detail="Artist not found",
        )

    return artist

@router.delete("/{artist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_artist(
    artist_id: UUID,
    use_case: DeleteArtist = Depends(get_delete_artist_use_case),
    _: User = Depends(require_admin),
) -> None:
    try:
        deleted = await use_case.execute(artist_id)
    except ReferencedArtistDeletionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Impossible de supprimer un artiste associé "
                "à des données existantes."
            ),
        ) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artist not found",
        )