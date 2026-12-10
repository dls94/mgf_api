from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.database.models import MomentModel
from magnify_core.application.ports.moment_repository import MomentRepositoryPort
from magnify_core.domain.models import Moment

# Les plus récents d'abord ; les passages sans date passent en dernier.
_ORDER = (
    MomentModel.recorded_on.desc().nulls_last(),
    MomentModel.created_at.desc(),
)


class MomentRepository(MomentRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, moment: Moment) -> Moment:
        model = await self.session.get(MomentModel, moment.id)

        if model is None:
            model = MomentModel(id=moment.id, created_at=moment.created_at)
            self.session.add(model)

        model.guest_name = moment.guest_name
        model.youtube_url = moment.youtube_url
        model.title = moment.title
        model.description = moment.description
        model.recorded_on = moment.recorded_on
        model.is_published = moment.is_published
        model.published_at = moment.published_at

        await self.session.commit()

        return moment

    async def get_by_id(self, moment_id: UUID) -> Moment | None:
        model = await self.session.get(MomentModel, moment_id)

        return None if model is None else self._to_domain(model)

    async def list_all(self) -> list[Moment]:
        result = await self.session.execute(select(MomentModel).order_by(*_ORDER))

        return [self._to_domain(model) for model in result.scalars().all()]

    async def list_published(self) -> list[Moment]:
        result = await self.session.execute(
            select(MomentModel)
            .where(MomentModel.is_published.is_(True))
            .order_by(*_ORDER)
        )

        return [self._to_domain(model) for model in result.scalars().all()]

    async def delete(self, moment_id: UUID) -> bool:
        result = await self.session.execute(
            delete(MomentModel).where(MomentModel.id == moment_id)
        )

        if result.rowcount == 0:
            return False

        await self.session.commit()
        return True

    @staticmethod
    def _to_domain(model: MomentModel) -> Moment:
        return Moment(
            id=model.id,
            guest_name=model.guest_name,
            youtube_url=model.youtube_url,
            title=model.title,
            description=model.description,
            recorded_on=model.recorded_on,
            is_published=model.is_published,
            published_at=model.published_at,
            created_at=model.created_at,
        )
