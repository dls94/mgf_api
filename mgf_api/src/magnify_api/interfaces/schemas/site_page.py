from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SitePageSave(BaseModel):
    title: str = Field(max_length=200)
    body: str = Field(default="", max_length=20000)


class SitePageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    body: str
    updated_at: datetime
