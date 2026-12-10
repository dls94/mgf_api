from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from magnify_core.domain.models import ReleaseType


class ReleaseCreate(BaseModel):
    title: str = Field(min_length=1)
    artist_id: UUID | None = None
    release_type: ReleaseType
    release_date: date
    cover_url: HttpUrl | None = None


class TrackPayload(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    duration_seconds: int = Field(gt=0)
    isrc: str | None = Field(default=None, max_length=15)


class TrackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    track_number: int
    title: str
    duration_seconds: int
    isrc: str | None = None


class ReleaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    artist_id: UUID | None
    release_type: ReleaseType
    release_date: date
    cover_url: str | None = None
    spotify_url: str | None = None
    smart_link_url: str | None = None
    upc: str | None = None
    is_published: bool = False
    is_featured: bool = False
    tracks: list[TrackResponse] = []


class ReleaseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    artist_id: UUID | None = None
    release_type: ReleaseType | None = None
    release_date: date | None = None
    cover_url: HttpUrl | None = None
    upc: str | None = None
    spotify_url: HttpUrl | None = None
    smart_link_url: HttpUrl | None = None