from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from magnify_api.infrastructure.database.dependencies import get_moment_repository
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.moment import (
    MomentCreate,
    MomentResponse,
    MomentUpdate,
)
from magnify_core.application.ports.moment_repository import MomentRepositoryPort
from magnify_core.application.use_cases.moment import (
    CreateMoment,
    DeleteMoment,
    GetMoment,
    ListMoments,
    PublishMoment,
    UnpublishMoment,
    UpdateMoment,
)
from magnify_core.domain.models import Moment

MOMENT_NOT_FOUND = "Passage introuvable."
_CLEARABLE = ("title", "description", "recorded_on")

# Vitrine : uniquement les passages publiés.
router = APIRouter(prefix="/api/v1/moments", tags=["moments"])

# Back-office : tous les passages, réservé aux administrateurs.
admin_router = APIRouter(
    prefix="/api/v1/admin/moments",
    tags=["admin: moments"],
    dependencies=[Depends(require_admin)],
)


@router.get("", response_model=list[MomentResponse])
async def list_published_moments(
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> list[Moment]:
    return await ListMoments(repository).execute_published()


@admin_router.get("", response_model=list[MomentResponse])
async def list_all_moments(
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> list[Moment]:
    return await ListMoments(repository).execute()


@admin_router.post(
    "", response_model=MomentResponse, status_code=status.HTTP_201_CREATED
)
async def create_moment(
    data: MomentCreate,
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> Moment:
    try:
        return await CreateMoment(repository).execute(**data.model_dump())
    except ValueError as exc:
        raise _bad_request(exc) from exc


@admin_router.get("/{moment_id}", response_model=MomentResponse)
async def get_moment(
    moment_id: UUID,
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> Moment:
    return _found(await GetMoment(repository).execute(moment_id))


@admin_router.patch("/{moment_id}", response_model=MomentResponse)
async def update_moment(
    moment_id: UUID,
    data: MomentUpdate,
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> Moment:
    provided = data.model_fields_set
    clear = {
        name for name in _CLEARABLE if name in provided and getattr(data, name) is None
    }

    try:
        moment = await UpdateMoment(repository).execute(
            moment_id=moment_id,
            guest_name=data.guest_name,
            youtube_url=data.youtube_url,
            title=data.title,
            description=data.description,
            recorded_on=data.recorded_on,
            clear=clear,
        )
    except ValueError as exc:
        raise _bad_request(exc) from exc

    return _found(moment)


@admin_router.post("/{moment_id}/publish", response_model=MomentResponse)
async def publish_moment(
    moment_id: UUID,
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> Moment:
    try:
        return _found(await PublishMoment(repository).execute(moment_id))
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@admin_router.post("/{moment_id}/unpublish", response_model=MomentResponse)
async def unpublish_moment(
    moment_id: UUID,
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> Moment:
    try:
        return _found(await UnpublishMoment(repository).execute(moment_id))
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@admin_router.delete("/{moment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_moment(
    moment_id: UUID,
    repository: MomentRepositoryPort = Depends(get_moment_repository),
) -> Response:
    if not await DeleteMoment(repository).execute(moment_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=MOMENT_NOT_FOUND)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _found(moment: Moment | None) -> Moment:
    if moment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=MOMENT_NOT_FOUND)

    return moment


def _bad_request(exc: ValueError) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc))
