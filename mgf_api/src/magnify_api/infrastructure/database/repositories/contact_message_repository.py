from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.database.models import ContactMessageModel
from magnify_core.application.ports.contact_message_repository import (
    ContactMessageRepositoryPort,
)
from magnify_core.domain.models import ContactMessage


class ContactMessageRepository(ContactMessageRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, message: ContactMessage) -> ContactMessage:
        model = await self.session.get(ContactMessageModel, message.id)

        if model is None:
            model = ContactMessageModel(id=message.id, created_at=message.created_at)
            self.session.add(model)

        model.name = message.name
        model.email = message.email
        model.subject = message.subject
        model.message = message.message
        model.is_read = message.is_read

        await self.session.commit()

        return message

    async def get_by_id(self, message_id: UUID) -> ContactMessage | None:
        model = await self.session.get(ContactMessageModel, message_id)

        if model is None:
            return None

        return self._to_domain(model)

    async def list_all(self) -> list[ContactMessage]:
        result = await self.session.execute(
            select(ContactMessageModel).order_by(ContactMessageModel.created_at.desc())
        )

        return [self._to_domain(model) for model in result.scalars().all()]

    async def delete(self, message_id: UUID) -> bool:
        result = await self.session.execute(
            delete(ContactMessageModel).where(ContactMessageModel.id == message_id)
        )

        if result.rowcount == 0:
            return False

        await self.session.commit()
        return True

    @staticmethod
    def _to_domain(model: ContactMessageModel) -> ContactMessage:
        return ContactMessage(
            id=model.id,
            name=model.name,
            email=model.email,
            subject=model.subject,
            message=model.message,
            is_read=model.is_read,
            created_at=model.created_at,
        )
