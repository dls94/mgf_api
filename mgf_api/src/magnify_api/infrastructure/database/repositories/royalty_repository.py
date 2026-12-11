from collections.abc import Collection, Sequence
from datetime import date
from decimal import Decimal

from sqlalchemy import Select, delete, func, insert, literal, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from magnify_api.infrastructure.database.models import (
    ExchangeRateModel,
    ReleaseModel,
    RoyaltyImportModel,
    RoyaltyLineModel,
)
from magnify_core.application.ports.royalty_repository import RoyaltyRepositoryPort
from magnify_core.domain.models import (
    ExchangeRate,
    RoyaltyBucket,
    RoyaltyDimension,
    RoyaltyFilters,
    RoyaltyImport,
    RoyaltyLine,
    RoyaltyTotals,
)

_LINE = RoyaltyLineModel
_RATE = ExchangeRateModel
_BATCH = 5000
_LINE_FIELDS = (
    "date_inserted",
    "reporting_date",
    "sale_month",
    "store",
    "artist_name",
    "title",
    "isrc",
    "upc",
    "quantity",
    "team_percentage",
    "source_type",
    "country",
    "earnings_usd",
    "distributor",
    "earnings_eur",
)

_quantity = func.coalesce(func.sum(_LINE.quantity), 0)
_usd = func.coalesce(func.sum(_LINE.earnings_usd), 0)
# Chaque ligne est convertie avec le taux de son mois de vente.
# Montant natif en euros s'il existe (iMusician).
_eur = func.coalesce(
    func.sum(
        func.coalesce(_LINE.earnings_eur, _LINE.earnings_usd / _RATE.usd_per_eur)
    ),
    0,
)


class RoyaltyRepository(RoyaltyRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def replace_report(
        self,
        lines: Sequence[RoyaltyLine],
        dates_inserted: Collection[date],
        record: RoyaltyImport,
    ) -> RoyaltyImport:
        try:
            result = await self.session.execute(
                delete(_LINE).where(
                    _LINE.distributor == record.distributor,
                    _LINE.date_inserted.in_(list(dates_inserted)),
                )
            )
            record.replaced_line_count = result.rowcount or 0

            rows = [
                {name: getattr(line, name) for name in _LINE_FIELDS} for line in lines
            ]
            for start in range(0, len(rows), _BATCH):
                await self.session.execute(insert(_LINE), rows[start : start + _BATCH])

            self.session.add(
                RoyaltyImportModel(
                    id=record.id,
                    filename=record.filename,
                    line_count=record.line_count,
                    replaced_line_count=record.replaced_line_count,
                    first_date_inserted=record.first_date_inserted,
                    last_date_inserted=record.last_date_inserted,
                    total_earnings_usd=record.total_earnings_usd,
                    imported_by=record.imported_by,
                    distributor=record.distributor,
                    imported_at=record.imported_at,
                )
            )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        return record

    async def list_imports(self) -> list[RoyaltyImport]:
        result = await self.session.execute(
            select(RoyaltyImportModel).order_by(RoyaltyImportModel.imported_at.desc())
        )
        return [
            RoyaltyImport(
                id=model.id,
                filename=model.filename,
                line_count=model.line_count,
                replaced_line_count=model.replaced_line_count,
                first_date_inserted=model.first_date_inserted,
                last_date_inserted=model.last_date_inserted,
                total_earnings_usd=model.total_earnings_usd,
                imported_by=model.imported_by,
                distributor=model.distributor,
                imported_at=model.imported_at,
            )
            for model in result.scalars().all()
        ]

    async def totals(self, filters: RoyaltyFilters) -> RoyaltyTotals:
        query = _with_rates(
            select(
                _quantity,
                _usd,
                _eur,
                func.count(_LINE.id),
                func.min(_LINE.sale_month),
                func.max(_LINE.sale_month),
            ),
            filters,
        )
        quantity, usd, eur, count, first, last = (await self.session.execute(query)).one()
        return RoyaltyTotals(
            quantity=int(quantity),
            earnings_usd=Decimal(usd),
            earnings_eur=Decimal(eur),
            line_count=count,
            first_month=first,
            last_month=last,
        )

    async def breakdown(
        self,
        dimension: RoyaltyDimension,
        filters: RoyaltyFilters,
        limit: int | None = None,
    ) -> list[RoyaltyBucket]:
        if dimension is RoyaltyDimension.MONTH:
            key = func.to_char(_LINE.sale_month, "YYYY-MM")
            label = func.min(key)
        elif dimension is RoyaltyDimension.RELEASE:
            key = _LINE.upc
            label = func.coalesce(
                select(func.min(ReleaseModel.title))
                .where(ReleaseModel.upc == _LINE.upc)
                .correlate(_LINE)
                .scalar_subquery(),
                literal("UPC ") + _LINE.upc,
            )
        elif dimension is RoyaltyDimension.TRACK:
            key = _LINE.isrc
            label = func.max(_LINE.title)
        else:
            key = {
                RoyaltyDimension.ARTIST: _LINE.artist_name,
                RoyaltyDimension.STORE: _LINE.store,
                RoyaltyDimension.COUNTRY: _LINE.country,
                RoyaltyDimension.DISTRIBUTOR: _LINE.distributor,
            }[dimension]
            label = func.min(key)

        query = _with_rates(select(key, label, _quantity, _usd, _eur), filters).group_by(
            key
        )
        if dimension is RoyaltyDimension.MONTH:
            query = query.order_by(key)
        else:
            query = query.order_by(_usd.desc(), key)
        if limit:
            query = query.limit(limit)

        result = await self.session.execute(query)
        return [
            RoyaltyBucket(
                key=row[0],
                label=row[1],
                quantity=int(row[2]),
                earnings_usd=Decimal(row[3]),
                earnings_eur=Decimal(row[4]),
            )
            for row in result.all()
        ]

    async def list_lines(self, filters: RoyaltyFilters) -> list[RoyaltyLine]:
        query = _filtered(select(_LINE), filters).order_by(
            _LINE.sale_month, _LINE.store, _LINE.id
        )
        result = await self.session.execute(query)
        return [
            RoyaltyLine(**{name: getattr(model, name) for name in _LINE_FIELDS})
            for model in result.scalars().all()
        ]

    async def get_exchange_rates(self) -> dict[date, ExchangeRate]:
        result = await self.session.execute(select(_RATE))
        return {
            model.month: ExchangeRate(model.month, model.usd_per_eur, model.is_estimate)
            for model in result.scalars().all()
        }

    async def save_exchange_rates(self, rates: Sequence[ExchangeRate]) -> None:
        if not rates:
            return
        statement = pg_insert(_RATE).values(
            [
                {
                    "month": rate.month,
                    "usd_per_eur": rate.usd_per_eur,
                    "is_estimate": rate.is_estimate,
                }
                for rate in rates
            ]
        )
        statement = statement.on_conflict_do_update(
            index_elements=[_RATE.month],
            set_={
                "usd_per_eur": statement.excluded.usd_per_eur,
                "is_estimate": statement.excluded.is_estimate,
            },
        )
        await self.session.execute(statement)
        await self.session.commit()


def _with_rates(query: Select, filters: RoyaltyFilters) -> Select:
    query = query.select_from(_LINE).outerjoin(_RATE, _RATE.month == _LINE.sale_month)
    return _filtered(query, filters)


def _filtered(query: Select, filters: RoyaltyFilters) -> Select:
    if filters.start_month:
        query = query.where(_LINE.sale_month >= filters.start_month)
    if filters.end_month:
        query = query.where(_LINE.sale_month <= filters.end_month)
    for column, value in (
        (_LINE.artist_name, filters.artist_name),
        (_LINE.upc, filters.upc),
        (_LINE.isrc, filters.isrc),
        (_LINE.store, filters.store),
        (_LINE.country, filters.country),
        (_LINE.distributor, filters.distributor),
    ):
        if value is not None:
            query = query.where(column == value)
    return query
