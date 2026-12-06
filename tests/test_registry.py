from __future__ import annotations

from unittest.mock import MagicMock

import httpx

from deals.location import LocationContext
from deals.models import Deal, DealCategory, DealScope
from deals.providers import registry as reg


def test_aggregate_deals_uses_flipp_mock(monkeypatch) -> None:
    monkeypatch.setenv("DEALS_SOURCES", "flipp")
    payload = {
        "items": [
            {
                "name": "Bananas",
                "merchant_name": "Grocer",
                "_L1": "Food, Beverages & Tobacco",
                "current_price": 0.59,
                "valid_to": "2030-06-01T00:00:00",
            }
        ]
    }
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status = MagicMock()
    client = MagicMock()
    client.get.return_value = response

    ctx = LocationContext(postal_code="78758", query="78758", label="78758")
    deals = reg.aggregate_deals(ctx, limit=5, client=client)
    assert len(deals) == 1
    assert deals[0].title == "Bananas"
    client.get.assert_called_once()


class _FakeNational:
    id = "fake_national"
    national = True

    def fetch(
        self,
        ctx: LocationContext,
        *,
        client: httpx.Client,
        limit: int,
    ) -> list[Deal]:
        return [
            Deal(
                title="Nationwide promo",
                merchant="Web",
                category=DealCategory.OTHER,
                scope=DealScope.NATIONAL,
                source_id="fake_national",
            )
        ]


def test_no_national_skips_national_sources(monkeypatch) -> None:
    monkeypatch.setitem(reg._SOURCES, _FakeNational.id, _FakeNational())
    monkeypatch.setenv("DEALS_SOURCES", "flipp,fake_national")

    flipp_response = MagicMock()
    flipp_response.json.return_value = {"items": []}
    flipp_response.raise_for_status = MagicMock()
    client = MagicMock()
    client.get.return_value = flipp_response

    ctx = LocationContext(postal_code="78758", query="78758", label="78758")
    deals = reg.aggregate_deals(ctx, limit=10, include_national=False, client=client)
    assert all(d.source_id != "fake_national" for d in deals)
    assert client.get.call_count == 1

    deals_all = reg.aggregate_deals(ctx, limit=10, include_national=True, client=client)
    assert any(d.source_id == "fake_national" for d in deals_all)