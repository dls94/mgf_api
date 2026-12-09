from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from magnify_api.infrastructure.database.dependencies import (
    get_contact_message_use_case,
    get_delete_contact_message_use_case,
    get_list_contact_messages_use_case,
    get_mark_contact_message_as_read_use_case,
    get_submit_contact_message_use_case,
)
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.contact import (
    ContactAcknowledgement,
    ContactMessageCreate,
    ContactMessageResponse,
)
from magnify_core.application.use_cases.contact import (
    DeleteContactMessage,
    GetContactMessage,
    ListContactMessages,
    MarkContactMessageAsRead,
    SubmitContactMessage,
)
from magnify_core.domain.models import ContactMessage

MESSAGE_NOT_FOUND = "Message introuvable."
ACKNOWLEDGEMENT = ContactAcknowledgement(detail="Message envoyé.")

router = APIRouter(prefix="/api/v1/contact", tags=["contact"])

admin_router = APIRouter(
    prefix="/api/v1/admin/contact-messages",
    tags=["admin: contact"],
    dependencies=[Depends(require_admin)],
)


@router.post(
    "",
    response_model=ContactAcknowledgement,
    status_code=status.HTTP_202_ACCEPTED,
)
async def submit_contact_message(
    data: ContactMessageCreate,
    use_case: SubmitContactMessage = Depends(get_submit_contact_message_use_case),
) -> ContactAcknowledgement:
    if data.website:
        # Pot de miel rempli : très probablement un robot. On répond comme
        # d'habitude pour ne rien lui apprendre, sans rien enregistrer.
        return ACKNOWLEDGEMENT

    try:
        await use_case.execute(
            name=data.name,
            email=str(data.email),
            subject=data.subject,
            message=data.message,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return ACKNOWLEDGEMENT


@admin_router.get("", response_model=list[ContactMessageResponse])
async def list_contact_messages(
    use_case: ListContactMessages = Depends(get_list_contact_messages_use_case),
) -> list[ContactMessage]:
    return await use_case.execute()


@admin_router.get("/{message_id}", response_model=ContactMessageResponse)
async def get_contact_message(
    message_id: UUID,
    use_case: GetContactMessage = Depends(get_contact_message_use_case),
) -> ContactMessage:
    return _found(await use_case.execute(message_id))


@admin_router.post("/{message_id}/read", response_model=ContactMessageResponse)
async def mark_contact_message_as_read(
    message_id: UUID,
    use_case: MarkContactMessageAsRead = Depends(
        get_mark_contact_message_as_read_use_case
    ),
) -> ContactMessage:
    return _found(await use_case.execute(message_id))


@admin_router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact_message(
    message_id: UUID,
    use_case: DeleteContactMessage = Depends(get_delete_contact_message_use_case),
) -> Response:
    if not await use_case.execute(message_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=MESSAGE_NOT_FOUND)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _found(message: ContactMessage | None) -> ContactMessage:
    if message is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=MESSAGE_NOT_FOUND)

    return message
