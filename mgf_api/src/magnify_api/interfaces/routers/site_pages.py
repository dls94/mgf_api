from fastapi import APIRouter, Depends, HTTPException, status

from magnify_api.infrastructure.database.dependencies import get_site_page_repository
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.site_page import SitePageResponse, SitePageSave
from magnify_core.application.ports.site_page_repository import SitePageRepositoryPort
from magnify_core.application.use_cases.site_page import GetSitePage, SaveSitePage
from magnify_core.domain.models import SitePage

PAGE_NOT_FOUND = "Page introuvable."

router = APIRouter(prefix="/api/v1/pages", tags=["pages"])

admin_router = APIRouter(
    prefix="/api/v1/admin/pages",
    tags=["admin: pages"],
    dependencies=[Depends(require_admin)],
)


@router.get("/{slug}", response_model=SitePageResponse)
async def get_page(
    slug: str,
    repository: SitePageRepositoryPort = Depends(get_site_page_repository),
) -> SitePage:
    page = await GetSitePage(repository).execute(slug)

    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=PAGE_NOT_FOUND)

    return page


@admin_router.put("/{slug}", response_model=SitePageResponse)
async def save_page(
    slug: str,
    data: SitePageSave,
    repository: SitePageRepositoryPort = Depends(get_site_page_repository),
) -> SitePage:
    try:
        return await SaveSitePage(repository).execute(
            slug=slug, title=data.title, body=data.body
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
