from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Index,
    Integer,
    Numeric,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column

from magnify_api.infrastructure.database.base import Base


class RoyaltyLineModel(Base):
    """Ligne brute d'un rapport DistroKid (revenus : réservé aux admins)."""

    __tablename__ = "royalty_lines"
    __table_args__ = (
        Index("ix_royalty_lines_distributor_date_inserted", "distributor", "date_inserted"),
        Index("ix_royalty_lines_sale_month", "sale_month"),
        Index("ix_royalty_lines_artist_name", "artist_name"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    date_inserted: Mapped[date] = mapped_column(Date, nullable=False)
    reporting_date: Mapped[date] = mapped_column(Date, nullable=False)
    sale_month: Mapped[date] = mapped_column(Date, nullable=False)
    store: Mapped[str] = mapped_column(Text, nullable=False)
    artist_name: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    isrc: Mapped[str] = mapped_column(Text, nullable=False)
    upc: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    team_percentage: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    source_type: Mapped[str] = mapped_column(Text, nullable=False)
    country: Mapped[str] = mapped_column(Text, nullable=False)
    earnings_usd: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    distributor: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="DistroKid"
    )
    # Euros d'origine (iMusician). NULL : conversion des dollars au taux BCE.
    earnings_eur: Mapped[Decimal | None] = mapped_column(Numeric(24, 12), nullable=True)


class RoyaltyImportModel(Base):
    __tablename__ = "royalty_imports"

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True)
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, nullable=False)
    replaced_line_count: Mapped[int] = mapped_column(Integer, nullable=False)
    first_date_inserted: Mapped[date] = mapped_column(Date, nullable=False)
    last_date_inserted: Mapped[date] = mapped_column(Date, nullable=False)
    total_earnings_usd: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    imported_by: Mapped[UUID | None] = mapped_column(
        PostgreSQLUUID(as_uuid=True), nullable=True
    )
    distributor: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="DistroKid"
    )
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ExchangeRateModel(Base):
    """Taux moyen mensuel BCE : dollars pour 1 euro."""

    __tablename__ = "exchange_rates"

    month: Mapped[date] = mapped_column(Date, primary_key=True)
    usd_per_eur: Mapped[Decimal] = mapped_column(Numeric(12, 6), nullable=False)
    is_estimate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
