"""Revenus (DistroKid, iMusician) : import des relevés et dashboard (admins uniquement)."""

import re
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from magnify_api.infrastructure.database.dependencies import (
    get_exchange_rate_provider,
    get_royalty_repository,
)
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.royalty import (
    RoyaltyDashboardResponse,
    RoyaltyImportResponse,
)
from magnify_core.application.ports import (
    ExchangeRateProviderPort,
    RoyaltyRepositoryPort,
)
from magnify_core.application.use_cases.royalty import (
    ExportRoyaltyLines,
    GetRoyaltyDashboard,
    ImportRoyaltyReport,
    ListRoyaltyImports,
    RoyaltyReportError,
)
from magnify_core.domain.models import RoyaltyFilters, RoyaltyImport, User

MAX_REPORT_BYTES = 30 * 1024 * 1024
_MONTH = re.compile(r"^\d{4}-\d{2}$")

router = APIRouter(
    prefix="/api/v1/admin/royalties",
    tags=["admin: revenus"],
    dependencies=[Depends(require_admin)],
)


@router.post(
    "/imports",
    response_model=RoyaltyImportResponse,
    status_code=status.HTTP_201_CREATED,
)
async def import_report(
    request: Request,
    filename: str = Query("rapport.csv", max_length=255),
    user: User = Depends(require_admin),
    repository: RoyaltyRepositoryPort = Depends(get_royalty_repository),
    rate_provider: ExchangeRateProviderPort = Depends(get_exchange_rate_provider),
) -> RoyaltyImport:
    """Corps de la requête : le fichier brut (DistroKid ou iMusician, reconnu seul)."""
    body = await request.body()
    if len(body) > MAX_REPORT_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, detail="Fichier trop volumineux (30 Mo max)."
        )
    try:
        content = body.decode("utf-8")
    except UnicodeDecodeError:
        content = body.decode("latin-1")

    try:
        return await ImportRoyaltyReport(repository, rate_provider).execute(
            content, filename, user.id
        )
    except RoyaltyReportError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/imports", response_model=list[RoyaltyImportResponse])
async def list_imports(
    repository: RoyaltyRepositoryPort = Depends(get_royalty_repository),
) -> list[RoyaltyImport]:
    return await ListRoyaltyImports(repository).execute()


def get_filters(
    start: str | None = Query(None, description="Mois de début, AAAA-MM"),
    end: str | None = Query(None, description="Mois de fin, AAAA-MM"),
    artist: str | None = None,
    upc: str | None = None,
    isrc: str | None = None,
    store: str | None = None,
    country: str | None = None,
    distributor: str | None = None,
) -> RoyaltyFilters:
    try:
        return RoyaltyFilters(
            start_month=_month(start),
            end_month=_month(end),
            artist_name=artist or None,
            upc=upc or None,
            isrc=isrc or None,
            store=store or None,
            country=country or None,
            distributor=distributor or None,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/dashboard", response_model=RoyaltyDashboardResponse)
async def dashboard(
    filters: RoyaltyFilters = Depends(get_filters),
    limit: int = Query(10, ge=1, le=500),
    repository: RoyaltyRepositoryPort = Depends(get_royalty_repository),
) -> dict:
    result = await GetRoyaltyDashboard(repository).execute(filters, limit)
    rates = await repository.get_exchange_rates()
    months = {bucket.key for bucket in result.by_month}
    estimated = sorted(
        key
        for month, rate in rates.items()
        if rate.is_estimate and (key := month.strftime("%Y-%m")) in months
    )
    return {**result.__dict__, "estimated_months": estimated}


@router.get("/export")
async def export_lines(
    filters: RoyaltyFilters = Depends(get_filters),
    repository: RoyaltyRepositoryPort = Depends(get_royalty_repository),
) -> Response:
    content = await ExportRoyaltyLines(repository).execute(filters)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="revenus-distrokid.csv"'},
    )


def _month(value: str | None) -> date | None:
    if not value:
        return None
    if not _MONTH.match(value):
        raise ValueError(f"Mois « {value} » invalide (format attendu : AAAA-MM).")
    year, month = value.split("-")
    return date(int(year), int(month), 1)
