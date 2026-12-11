from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.dependencies import get_exchange_rate_provider
from magnify_api.infrastructure.database.models import (
    ExchangeRateModel,
    ReleaseModel,
    RoyaltyImportModel,
    RoyaltyLineModel,
)
from magnify_api.infrastructure.exchange_rates.ecb_exchange_rate_provider import (
    EcbExchangeRateProvider,
    parse_ecb_csv,
)
from magnify_api.main import app
from magnify_core.domain.models import ExchangeRate

client = TestClient(app)
URL = "/api/v1/admin/royalties"

HEADER = (
    '"Date Inserted","Reporting Date","Sale Month","Store","Artist","Title","ISRC",'
    '"UPC","Quantity","Team Percentage","Source Type","Country of Sale",'
    '"Songwriter Royalties Withheld (USD)","Earnings (USD)","Recoup (USD)"'
)


def row(inserted="2026-11-27", month="2026-10", store="Spotify", artist="Roxy Olua",
        title="Éclat", isrc="FR9W1", upc="198027813915", qty=10, usd="1.10",
        country="FR"):
    return (
        f'"{inserted}","{inserted}","{month}","{store}","{artist}","{title}","{isrc}",'
        f'"{upc}","{qty}","100","Song","{country}","0.00000","{usd}",'
    )


def report(*rows) -> bytes:
    return ("\n".join((HEADER, *rows)) + "\n").encode()


class FakeProvider:
    def __init__(self) -> None:
        self.rates = {date(2026, 9, 1): "1.25", date(2026, 10, 1): "1.10"}
        self.fail = False

    async def monthly_usd_per_eur(self, start, end):
        if self.fail:
            raise ConnectionError("BCE injoignable")
        return [
            ExchangeRate(m, Decimal(v)) for m, v in self.rates.items() if start <= m <= end
        ]


@pytest.fixture
def provider(authenticated_admin):
    async def clean():
        async with AsyncSessionLocal() as session:
            for model in (RoyaltyLineModel, RoyaltyImportModel, ExchangeRateModel):
                await session.execute(delete(model))
            await session.commit()

    import asyncio

    asyncio.run(clean())
    fake = FakeProvider()
    app.dependency_overrides[get_exchange_rate_provider] = lambda: fake
    yield fake


def _import(content: bytes, filename="results.csv"):
    return client.post(
        f"{URL}/imports",
        params={"filename": filename},
        content=content,
        headers={"Content-Type": "text/csv"},
    )


def test_royalties_are_admin_only(authenticated_artist):
    assert client.get(f"{URL}/dashboard").status_code == 403
    assert _import(report(row())).status_code == 403
    assert client.get(f"{URL}/export").status_code == 403


def test_royalties_require_login():
    assert client.get(f"{URL}/dashboard").status_code == 401


def test_import_then_dashboard_in_usd_and_eur(provider, authenticated_admin):
    response = _import(
        report(
            row(month="2026-09", usd="2.50", qty=5),
            row(usd="1.10", store="Deezer", country="BE"),
            row(artist="Paola Adams", title="TVM", isrc="FR9W2", upc="199746106401",
                usd="11"),
        )
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["line_count"] == 3
    assert data["imported_by"] == str(authenticated_admin.id)

    dashboard = client.get(f"{URL}/dashboard").json()

    assert dashboard["totals"]["quantity"] == 25
    assert dashboard["totals"]["earnings_usd"] == pytest.approx(14.6)
    assert dashboard["totals"]["earnings_eur"] == pytest.approx(13.0)
    assert dashboard["totals"]["first_month"] == "2026-09-01"
    assert [b["key"] for b in dashboard["by_month"]] == ["2026-09", "2026-10"]
    assert [b["label"] for b in dashboard["by_artist"]] == ["Paola Adams", "Roxy Olua"]
    assert dashboard["by_release"][0]["label"] == "UPC 199746106401"
    assert dashboard["by_track"][0]["label"] == "TVM"
    assert dashboard["estimated_months"] == []
    assert [i["filename"] for i in client.get(f"{URL}/imports").json()] == [
        "results.csv"
    ]


def test_reimport_does_not_double_count(provider):
    content = report(row(), row())  # lignes identiques légitimes
    _import(content)

    second = _import(content).json()

    assert second["replaced_line_count"] == 2
    assert client.get(f"{URL}/dashboard").json()["totals"]["line_count"] == 2


def test_release_label_comes_from_catalogue_upc(provider):
    upc = str(uuid4().int)[:12]

    async def add_release():
        async with AsyncSessionLocal() as session:
            session.add(
                ReleaseModel(id=uuid4(), title="Éclat", release_type="ALBUM",
                             release_date=date(2023, 9, 1), upc=upc, is_published=False,
                             is_featured=False, created_at=datetime.now(UTC))
            )
            await session.commit()

    import asyncio

    asyncio.run(add_release())
    _import(report(row(upc=upc)))

    dashboard = client.get(f"{URL}/dashboard").json()

    assert dashboard["by_release"][0]["label"] == "Éclat"


def test_filters_and_export(provider):
    _import(report(row(month="2026-09"), row(), row(artist="Paola Adams", usd="11")))

    filtered = client.get(
        f"{URL}/dashboard", params={"artist": "Roxy Olua", "start": "2026-10"}
    ).json()
    assert filtered["totals"]["earnings_usd"] == pytest.approx(1.1)

    export = client.get(f"{URL}/export", params={"artist": "Paola Adams"})
    assert export.status_code == 200
    assert "attachment" in export.headers["content-disposition"]
    lines = export.text.strip().splitlines()
    assert len(lines) == 2 and "Paola Adams" in lines[1]


def test_unpublished_month_is_flagged_as_estimate(provider):
    _import(report(row(month="2026-11")))

    assert client.get(f"{URL}/dashboard").json()["estimated_months"] == ["2026-11"]


def test_bad_inputs_are_rejected(provider):
    assert _import(b"a,b\n1,2\n").status_code == 400
    assert client.get(f"{URL}/dashboard", params={"start": "oct"}).status_code == 400
    response = client.get(f"{URL}/dashboard", params={"start": "2026-10", "end": "2026-09"})
    assert response.status_code == 400


def test_import_fails_cleanly_without_exchange_rates(provider):
    provider.fail = True

    response = _import(report(row()))

    assert response.status_code == 400
    assert "taux de change" in response.json()["detail"]
    assert client.get(f"{URL}/dashboard").json()["totals"]["line_count"] == 0


def test_parse_ecb_csv():
    content = (
        "KEY,FREQ,CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE\n"
        "EXR.M.USD.EUR.SP00.A,M,USD,EUR,SP00,A,2026-09,1.1734\n"
        "EXR.M.USD.EUR.SP00.A,M,USD,EUR,SP00,A,2026-10,1.1612\n"
    )

    rates = parse_ecb_csv(content)

    assert rates[1] == ExchangeRate(date(2026, 10, 1), Decimal("1.1612"))


async def test_ecb_provider_builds_the_monthly_url():
    calls = []

    def download(url, timeout):
        calls.append(url)
        return ""

    rates = await EcbExchangeRateProvider(download).monthly_usd_per_eur(
        date(2026, 6, 1), date(2026, 10, 1)
    )

    assert rates == []
    assert "M.USD.EUR.SP00.A" in calls[0]
    assert "startPeriod=2026-06&endPeriod=2026-10" in calls[0]


IMUSICIAN_HEADER = (
    '"Sales date","Statement date",Artist,"Release title",Barcode,Label,ISRC,'
    '"Track title","Track version",Shop,"Transaction type",Country,Quantity,'
    '"Revenue EUR"'
)


def im_report(*rows) -> bytes:
    return ("\n".join((IMUSICIAN_HEADER, *rows)) + "\n").encode()


def im_row(statement="2026-10", eur="0.80", shop="Spotify", barcode="4061798917303"):
    return (
        f'2026-09,{statement},"Roxy Olua","Na Longi",{barcode},"Magnify Music",'
        f'FR9W12103915,"Na Longi",,{shop},Stream,"Great Britain",4,{eur}'
    )


def test_imusician_statement_is_recognised_and_kept_in_euros(provider):
    _import(report(row(usd="1.10")))  # 1 € en octobre

    response = _import(im_report(im_row(), im_row(shop="YouTube Content ID", barcode="")))
    assert response.status_code == 201, response.text
    assert response.json()["distributor"] == "iMusician"
    _import(im_report(im_row(), im_row(shop="YouTube Content ID", barcode="")))

    dashboard = client.get(f"{URL}/dashboard").json()
    assert dashboard["totals"]["line_count"] == 3
    assert dashboard["totals"]["earnings_eur"] == pytest.approx(2.6)
    assert [b["key"] for b in dashboard["by_distributor"]] == ["iMusician", "DistroKid"]
    assert "GB" in [b["key"] for b in dashboard["by_country"]]

    only = client.get(f"{URL}/dashboard", params={"distributor": "iMusician"}).json()
    assert only["totals"]["earnings_eur"] == pytest.approx(1.6)
    assert only["totals"]["earnings_usd"] == pytest.approx(2.0)  # 1,25 $/€ en sept.
    assert only["by_release"][0]["key"] == "4061798917303"

    export = client.get(f"{URL}/export", params={"distributor": "iMusician"}).text
    assert "iMusician" in export.splitlines()[1]
