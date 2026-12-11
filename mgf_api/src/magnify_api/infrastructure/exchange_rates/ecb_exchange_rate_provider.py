"""Taux de change moyens mensuels USD/EUR publiés par la Banque centrale européenne."""

import asyncio
import csv
import io
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import date
from decimal import Decimal

from magnify_core.application.ports.exchange_rate_provider import (
    ExchangeRateProviderPort,
)
from magnify_core.domain.models import ExchangeRate

ECB_URL = (
    "https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.A"
    "?startPeriod={start}&endPeriod={end}&format=csvdata"
)


def _download(url: str, timeout: float) -> str:
    request = urllib.request.Request(url, headers={"Accept": "text/csv"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == 404:  # aucun taux publié sur la période demandée
            return ""
        raise


def parse_ecb_csv(content: str) -> list[ExchangeRate]:
    """Lit la réponse CSV de la BCE (colonnes TIME_PERIOD et OBS_VALUE)."""
    rates = []
    for row in csv.DictReader(io.StringIO(content.lstrip("﻿"))):
        period, value = row.get("TIME_PERIOD"), row.get("OBS_VALUE")
        if not period or not value:
            continue
        year, month = period.split("-")[:2]
        rates.append(ExchangeRate(date(int(year), int(month), 1), Decimal(value)))
    return rates


class EcbExchangeRateProvider(ExchangeRateProviderPort):
    def __init__(
        self,
        download: Callable[[str, float], str] = _download,
        timeout: float = 15.0,
    ) -> None:
        self.download = download
        self.timeout = timeout

    async def monthly_usd_per_eur(self, start: date, end: date) -> list[ExchangeRate]:
        url = ECB_URL.format(start=start.strftime("%Y-%m"), end=end.strftime("%Y-%m"))
        content = await asyncio.to_thread(self.download, url, self.timeout)
        return parse_ecb_csv(content)
