from __future__ import annotations

from datetime import datetime, timezone

from deals.models import Deal, DealCategory, DealScope
from deals.providers.registry import dedupe_deals, finalize_deals, sort_deals


def _deal(
    *,
    title: str,
    merchant: str = "Store",
    category: DealCategory = DealCategory.FOOD,
    scope: DealScope = DealScope.LOCAL,
    published_at: datetime | None = None,
) -> Deal:
    return Deal(
        title=title,
        merchant=merchant,
        category=category,
        scope=scope,
        published_at=published_at,
    )


def test_dedupe_by_title_and_merchant() -> None:
    deals = [
        _deal(title="Milk", merchant="A"),
        _deal(title="milk", merchant="a"),
        _deal(title="Bread", merchant="A"),
    ]
    assert len(dedupe_deals(deals)) == 2


def test_sort_local_food_before_retail_then_national_by_published() -> None:
    older = datetime(2024, 1, 1, tzinfo=timezone.utc)
    newer = datetime(2025, 1, 1, tzinfo=timezone.utc)
    deals = [
        _deal(title="National old", scope=DealScope.NATIONAL, published_at=older),
        _deal(title="Retail", category=DealCategory.RETAIL),
        _deal(title="Food", category=DealCategory.FOOD),
        _deal(title="National new", scope=DealScope.NATIONAL, published_at=newer),
    ]
    ordered = sort_deals(deals)
    titles = [d.title for d in ordered]
    assert titles == ["Food", "Retail", "National new", "National old"]


def test_finalize_applies_limit_after_sort() -> None:
    deals = [
        _deal(title=f"Item {i}", category=DealCategory.RETAIL if i % 2 else DealCategory.FOOD)
        for i in range(5)
    ]
    out = finalize_deals(deals, limit=2)
    assert len(out) == 2