from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.database.models import NewsModel
from magnify_core.application.ports.news_repository import NewsRepositoryPort
from magnify_core.domain.models import News


class NewsRepository(NewsRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, news: News) -> News:
        news_model = await self.session.get(NewsModel, news.id)

        if news_model is None:
            news_model = NewsModel(id=news.id, created_at=news.created_at)
            self.session.add(news_model)

        news_model.title = news.title
        news_model.content = news.content
        news_model.cover_image_url = news.cover_image_url
        news_model.link_url = news.link_url
        news_model.is_published = news.is_published
        news_model.published_at = news.published_at

        await self.session.commit()

        return news

    async def get_by_id(self, news_id: UUID) -> News | None:
        news_model = await self.session.get(NewsModel, news_id)

        if news_model is None:
            return None

        return self._to_domain(news_model)

    async def list_all(self) -> list[News]:
        result = await self.session.execute(
            select(NewsModel).order_by(NewsModel.created_at.desc())
        )

        return [self._to_domain(model) for model in result.scalars().all()]

    async def list_published(self) -> list[News]:
        result = await self.session.execute(
            select(NewsModel)
            .where(NewsModel.is_published.is_(True))
            .order_by(NewsModel.published_at.desc())
        )

        return [self._to_domain(model) for model in result.scalars().all()]

    async def delete(self, news_id: UUID) -> bool:
        result = await self.session.execute(
            delete(NewsModel).where(NewsModel.id == news_id)
        )

        if result.rowcount == 0:
            return False

        await self.session.commit()
        return True

    @staticmethod
    def _to_domain(news_model: NewsModel) -> News:
        return News(
            id=news_model.id,
            title=news_model.title,
            content=news_model.content,
            cover_image_url=news_model.cover_image_url,
            link_url=news_model.link_url,
            is_published=news_model.is_published,
            published_at=news_model.published_at,
            created_at=news_model.created_at,
        )
