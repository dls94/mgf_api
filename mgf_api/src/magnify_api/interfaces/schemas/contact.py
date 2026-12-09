from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ContactMessageCreate(BaseModel):
    name: str = Field(max_length=100)
    email: EmailStr
    subject: str | None = Field(default=None, max_length=200)
    message: str = Field(max_length=5000)
    # Pot de miel anti-spam : champ caché côté front, laissé vide par les humains.
    website: str | None = Field(default=None, max_length=500)


class ContactAcknowledgement(BaseModel):
    detail: str


class ContactMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str
    subject: str | None
    message: str
    is_read: bool
    created_at: datetime
