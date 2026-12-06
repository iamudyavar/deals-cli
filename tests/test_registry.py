from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from deals.location import LocationContext
from deals.models import DealCategory
from deals.providers import registry as reg
from deals.stores import NearbyStore

FIXTURES = Path(__file__).parent / "fixtures"


def test_aggregate_matches_nearby_store_to_doc_feed(monkeypatch) -> None:
    stores = [NearbyStore(name="Zaxby's", brand="Zaxby's", category=DealCategory.FOOD)]
    monkeypatch.setattr(reg, "fetch_nearby_stores", lambda *args, **kwargs: stores)

    xml = (FIXTURES / "doc_deals_item.xml").read_text()
    feed_response = MagicMock()
    feed_response.text = xml
    feed_response.raise_for_status = MagicMock()

    overpass_response = MagicMock()
    overpass_response.json.return_value = {"elements": []}
    overpass_response.raise_for_status = MagicMock()

    client = MagicMock()
    client.post.return_value = overpass_response
    client.get.return_value = feed_response

    ctx = LocationContext(
        postal_code="78758",
        query="78758",
        label="78758",
        latitude=30.4,
        longitude=-97.7,
    )
    monkeypatch.setenv("DEALS_SOURCES", "doc_deals")
    result = reg.aggregate_deals(ctx, limit=5, client=client)
    assert result.nearby_store_count == 1
    assert len(result.deals) == 1
    assert result.deals[0].merchant == "Zaxby's"
    assert result.deals[0].category == DealCategory.FOOD


def test_aggregate_empty_when_no_stores(monkeypatch) -> None:
    monkeypatch.setattr(reg, "fetch_nearby_stores", lambda *args, **kwargs: [])
    ctx = LocationContext(
        postal_code="78758",
        query="78758",
        label="78758",
        latitude=30.4,
        longitude=-97.7,
    )
    client = MagicMock()
    result = reg.aggregate_deals(ctx, limit=5, client=client)
    assert result.deals == []
    assert result.nearby_store_count == 0