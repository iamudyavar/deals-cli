from __future__ import annotations

from deals.models import Deal, DealCategory, DealScope
from deals.stores import NearbyStore, match_deal_to_store, normalize_store_key


def test_normalize_aliases() -> None:
    assert normalize_store_key("7-Eleven") == "7eleven"


def test_match_deal_title_to_nearby_target() -> None:
    stores = [NearbyStore(name="Target", brand="Target", category=DealCategory.RETAIL)]
    deal = Deal(
        title="Target: 20% off home decor",
        merchant="Target",
        category=DealCategory.OTHER,
        scope=DealScope.NATIONAL,
        source_id="doc_deals",
    )
    matched = match_deal_to_store(deal, stores)
    assert matched is not None
    assert matched.brand == "Target"


def test_no_match_unrelated_merchant() -> None:
    stores = [NearbyStore(name="Target", brand="Target", category=DealCategory.RETAIL)]
    deal = Deal(
        title="Random bank bonus",
        merchant="Chase",
        category=DealCategory.OTHER,
        scope=DealScope.NATIONAL,
        source_id="doc_deals",
    )
    assert match_deal_to_store(deal, stores) is None