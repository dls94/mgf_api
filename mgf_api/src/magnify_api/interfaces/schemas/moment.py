from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MomentCreate(BaseModel):
    guest_name: str = Field(max_length=200)
    youtube_url: str = Field(max_length=500)
    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    recorded_on: date | None = None


class MomentUpdate(BaseModel):
    """Champs absents : inchangés. Champs facultatifs à null : effacés."""

    guest_name: str | None = Field(default=None, max_length=200)
    youtube_url: str | None = Field(default=None, max_length=500)
    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    recorded_on: date | None = None


class MomentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    guest_name: str
    youtube_url: str
    youtube_video_id: str
    thumbnail_url: str
    title: str | None
    description: str | None
    recorded_on: date | None
    is_published: bool
    published_at: datetime | None
    created_at: datetime
