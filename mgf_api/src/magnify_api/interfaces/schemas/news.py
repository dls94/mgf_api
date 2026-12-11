from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NewsCreate(BaseModel):
    title: str = Field(max_length=200)
    content: str = Field(max_length=20000)
    cover_image_url: str | None = Field(default=None, max_length=2000)
    link_url: str | None = Field(default=None, max_length=2000)


class NewsUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    content: str | None = Field(default=None, max_length=20000)
    cover_image_url: str | None = Field(default=None, max_length=2000)
    link_url: str | None = Field(default=None, max_length=2000)


class NewsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: str
    cover_image_url: str | None
    link_url: str | None
    is_published: bool
    published_at: datetime | None
    created_at: datetime
