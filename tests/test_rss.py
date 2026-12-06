from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import feedparser

from deals.location import LocationContext
from deals.providers.rss import (
    DocDealsRssSource,
    SlickdealsFrontRssSource,
    deals_from_feed,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_doc_feed_fixture_maps_deal() -> None:
    xml = (FIXTURES / "doc_deals_item.xml").read_text()
    parsed = feedparser.parse(xml)
    deals = deals_from_feed(parsed, source_id="doc_deals", limit=5)
    assert len(deals) == 1
    deal = deals[0]
    assert "FREESHAKE" in deal.title or any("FREESHAKE" in c for c in deal.catches)
    assert deal.url == "https://www.doctorofcredit.com/zaxbys-free-milkshake/"
    assert deal.source_id == "doc_deals"
    assert deal.merchant == "Zaxby"
    assert deal.catches
    assert deal.published_at is not None


def test_slickdeals_feed_fixture_maps_deal() -> None:
    xml = (FIXTURES / "slickdeals_fp_item.xml").read_text()
    parsed = feedparser.parse(xml)
    deals = deals_from_feed(
        parsed,
        source_id="slickdeals_fp",
        limit=5,
        merchant_from_entry=SlickdealsFrontRssSource._merchant,
    )
    assert len(deals) == 1
    deal = deals[0]
    assert deal.merchant == "Amazon"
    assert deal.url is not None
    assert any("JSQK83YM" in c for c in deal.catches)
    assert deal.source_id == "slickdeals_fp"


def test_doc_source_fetch_uses_client() -> None:
    xml = (FIXTURES / "doc_deals_item.xml").read_text()
    response = MagicMock()
    response.text = xml
    response.raise_for_status = MagicMock()
    client = MagicMock()
    client.get.return_value = response

    ctx = LocationContext(
        postal_code="78758",
        query="78758",
        label="78758",
        latitude=30.4,
        longitude=-97.7,
    )
    deals = DocDealsRssSource().fetch(ctx, client=client, limit=3)
    assert len(deals) == 1
    client.get.assert_called_once()