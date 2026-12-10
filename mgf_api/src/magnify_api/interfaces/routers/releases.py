from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from magnify_api.infrastructure.database.dependencies import (
    get_create_release_use_case,
    get_delete_release_use_case,
    get_feature_release_use_case,
    get_featured_release_use_case,
    get_list_releases_use_case,
    get_publish_release_use_case,
    get_release_use_case,
    get_replace_release_tracks_use_case,
    get_unfeature_release_use_case,
    get_unpublish_release_use_case,
    get_update_release_use_case,
)
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.releases import (
    ReleaseCreate,
    ReleaseResponse,
    ReleaseUpdate,
    TrackPayload,
)
from magnify_core.application import GetRelease
from magnify_core.application.exceptions import ArtistNotFoundError
from magnify_core.application.use_cases.release import (
    FeatureRelease,
    GetFeaturedRelease,
    PublishRelease,
    ReplaceReleaseTracks,
    TrackInput,
    UnfeatureRelease,
    UnpublishRelease,
)
from magnify_core.application.use_cases.release.create_release import CreateRelease
from magnify_core.application.use_cases.release.delete_release import DeleteRelease
from magnify_core.application.use_cases.release.list_releases import ListReleases
from magnify_core.application.use_cases.release.update_release import UpdateRelease
from magnify_core.domain.models import Release, User

router = APIRouter(
    prefix="/api/v1/releases",
    tags=["releases"],
)


@router.post(
    "",
    response_model=ReleaseResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_release(
    data: ReleaseCreate,
    use_case: CreateRelease = Depends(get_create_release_use_case),
    _: User = Depends(require_admin),

) -> Release:
    try:
        return await use_case.execute(
            title=data.title,
            artist_id=data.artist_id,
            release_type=data.release_type,
            release_date=data.release_date,
            cover_url=(
                str(data.cover_url)
                if data.cover_url is not None
                else None
            ),
        )
    except ArtistNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

@router.get(
    "/featured",
    response_model=ReleaseResponse | None,
)
async def get_featured_release(
    use_case: GetFeaturedRelease = Depends(get_featured_release_use_case),
) -> Release | None:
    """Sortie « à la une » de la vitrine, ou null s'il n'y en a pas."""
    release = await use_case.execute()

    if release is None or not release.is_published:
        return None

    return release


@router.put(
    "/{release_id}/featured",
    response_model=ReleaseResponse,
)
async def feature_release(
    release_id: UUID,
    use_case: FeatureRelease = Depends(get_feature_release_use_case),
    _: User = Depends(require_admin),
) -> Release:
    """Met la sortie à la une (et retire la précédente)."""
    try:
        return _release_found(await use_case.execute(release_id))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{release_id}/featured",
    response_model=ReleaseResponse,
)
async def unfeature_release(
    release_id: UUID,
    use_case: UnfeatureRelease = Depends(get_unfeature_release_use_case),
    _: User = Depends(require_admin),
) -> Release:
    return _release_found(await use_case.execute(release_id))


def _release_found(release: Release | None) -> Release:
    if release is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found",
        )

    return release

@router.get(
    "/{release_id}",
    response_model=ReleaseResponse,
)
async def get_release(
    release_id: UUID,
    use_case: GetRelease = Depends(get_release_use_case),
) -> Release:
    release = await use_case.execute(release_id)

    # La vitrine ne montre que les sorties publiées.
    if release is None or not release.is_published:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found",
        )

    return release

@router.get(
    "",
    response_model=list[ReleaseResponse],
)
async def list_releases(
    use_case: ListReleases = Depends(get_list_releases_use_case),
) -> list[Release]:
    return await use_case.execute_published()

@router.patch(
    "/{release_id}",
    response_model=ReleaseResponse,
)
async def update_release(
    release_id: UUID,
    data: ReleaseUpdate,
    use_case: UpdateRelease = Depends(get_update_release_use_case),
    _: User = Depends(require_admin),

) -> Release:
    try:
        release = await use_case.execute(
            release_id=release_id,
            title=data.title,
            artist_id=data.artist_id,
            artist_id_provided="artist_id" in data.model_fields_set,
            release_type=data.release_type,
            release_date=data.release_date,
            cover_url=(
                str(data.cover_url)
                if data.cover_url is not None
                else None
            ),
            upc=data.upc,
            spotify_url=(
                str(data.spotify_url)
                if data.spotify_url is not None
                else None
            ),
            smart_link_url=(
                str(data.smart_link_url)
                if data.smart_link_url is not None
                else None
            ),
        )
    except ArtistNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if release is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found",
        )

    return release

@router.delete(
    "/{release_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_release(
    release_id: UUID,
    use_case: DeleteRelease = Depends(get_delete_release_use_case),
    _: User = Depends(require_admin),

) -> None:
    deleted = await use_case.execute(release_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Release not found",
        )


# --- Back-office : brouillons compris, publication et morceaux -------------

admin_router = APIRouter(
    prefix="/api/v1/admin/releases",
    tags=["admin: releases"],
    dependencies=[Depends(require_admin)],
)


@admin_router.get("", response_model=list[ReleaseResponse])
async def list_all_releases(
    use_case: ListReleases = Depends(get_list_releases_use_case),
) -> list[Release]:
    return await use_case.execute()


@admin_router.get("/{release_id}", response_model=ReleaseResponse)
async def get_any_release(
    release_id: UUID,
    use_case: GetRelease = Depends(get_release_use_case),
) -> Release:
    return _release_found(await use_case.execute(release_id))


@admin_router.post("/{release_id}/publish", response_model=ReleaseResponse)
async def publish_release(
    release_id: UUID,
    use_case: PublishRelease = Depends(get_publish_release_use_case),
) -> Release:
    try:
        return _release_found(await use_case.execute(release_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@admin_router.post("/{release_id}/unpublish", response_model=ReleaseResponse)
async def unpublish_release(
    release_id: UUID,
    use_case: UnpublishRelease = Depends(get_unpublish_release_use_case),
) -> Release:
    try:
        return _release_found(await use_case.execute(release_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@admin_router.put("/{release_id}/tracks", response_model=ReleaseResponse)
async def replace_release_tracks(
    release_id: UUID,
    tracks: list[TrackPayload],
    use_case: ReplaceReleaseTracks = Depends(get_replace_release_tracks_use_case),
) -> Release:
    try:
        release = await use_case.execute(
            release_id,
            [
                TrackInput(
                    title=track.title,
                    duration_seconds=track.duration_seconds,
                    isrc=track.isrc,
                )
                for track in tracks
            ],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return _release_found(release)
