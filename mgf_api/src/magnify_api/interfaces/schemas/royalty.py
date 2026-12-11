from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RoyaltyImportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    line_count: int
    replaced_line_count: int
    first_date_inserted: date
    last_date_inserted: date
    total_earnings_usd: float
    imported_by: UUID | None
    distributor: str
    imported_at: datetime


class RoyaltyBucketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    label: str
    quantity: int
    earnings_usd: float
    earnings_eur: float


class RoyaltyTotalsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    quantity: int
    earnings_usd: float
    earnings_eur: float
    line_count: int
    first_month: date | None
    last_month: date | None


class RoyaltyDashboardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    totals: RoyaltyTotalsResponse
    by_month: list[RoyaltyBucketResponse]
    by_artist: list[RoyaltyBucketResponse]
    by_release: list[RoyaltyBucketResponse]
    by_track: list[RoyaltyBucketResponse]
    by_store: list[RoyaltyBucketResponse]
    by_country: list[RoyaltyBucketResponse]
    by_distributor: list[RoyaltyBucketResponse]
    estimated_months: list[str]
