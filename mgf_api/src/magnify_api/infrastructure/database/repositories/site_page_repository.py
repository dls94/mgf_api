from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.database.models import SitePageModel
from magnify_core.application.ports.site_page_repository import SitePageRepositoryPort
from magnify_core.domain.models import SitePage


class SitePageRepository(SitePageRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_slug(self, slug: str) -> SitePage | None:
        model = await self.session.get(SitePageModel, slug)

        if model is None:
            return None

        return SitePage(
            slug=model.slug,
            title=model.title,
            body=model.body,
            updated_at=model.updated_at,
        )

    async def save(self, page: SitePage) -> SitePage:
        model = await self.session.get(SitePageModel, page.slug)

        if model is None:
            model = SitePageModel(slug=page.slug)
            self.session.add(model)

        model.title = page.title
        model.body = page.body
        model.updated_at = page.updated_at

        await self.session.commit()

        return page
