from __future__ import annotations

from datetime import datetime, timezone

from deals.models import Deal, DealCategory, DealScope
from deals.providers.registry import dedupe_deals, finalize_deals, sort_deals


def _deal(
    *,
    title: str,
    merchant: str = "Store",
    category: DealCategory = DealCategory.FOOD,
    published_at: datetime | None = None,
) -> Deal:
    return Deal(
        title=title,
        merchant=merchant,
        category=category,
        scope=DealScope.LOCAL,
        published_at=published_at,
    )


def test_dedupe_by_title_and_merchant() -> None:
    deals = [
        _deal(title="Milk", merchant="A"),
        _deal(title="milk", merchant="a"),
        _deal(title="Bread", merchant="A"),
    ]
    assert len(dedupe_deals(deals)) == 2


def test_sort_food_before_retail_then_newest() -> None:
    older = datetime(2024, 1, 1, tzinfo=timezone.utc)
    newer = datetime(2025, 1, 1, tzinfo=timezone.utc)
    deals = [
        _deal(title="Retail old", category=DealCategory.RETAIL, published_at=older),
        _deal(title="Food", category=DealCategory.FOOD, published_at=older),
        _deal(title="Retail new", category=DealCategory.RETAIL, published_at=newer),
    ]
    ordered = sort_deals(deals)
    titles = [d.title for d in ordered]
    assert titles == ["Food", "Retail new", "Retail old"]


def test_finalize_applies_limit_after_sort() -> None:
    deals = [
        _deal(title=f"Item {i}", category=DealCategory.RETAIL if i % 2 else DealCategory.FOOD)
        for i in range(5)
    ]
    out = finalize_deals(deals, limit=2)
    assert len(out) == 2