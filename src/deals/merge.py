from __future__ import annotations

from datetime import datetime, timezone

from deals.models import Deal, DealCategory


def _dedupe_key(deal: Deal) -> tuple[str, str]:
    return (deal.title.casefold().strip(), deal.merchant.casefold().strip())


def dedupe_deals(deals: list[Deal]) -> list[Deal]:
    seen: set[tuple[str, str]] = set()
    out: list[Deal] = []
    for deal in deals:
        key = _dedupe_key(deal)
        if key in seen:
            continue
        seen.add(key)
        out.append(deal)
    return out


def _category_rank(category: DealCategory) -> int:
    if category == DealCategory.FOOD:
        return 0
    if category == DealCategory.RETAIL:
        return 1
    return 2


def _published_sort_key(deal: Deal) -> float:
    when = deal.published_at
    if when is None:
        return 0.0
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.timestamp()


def sort_deals(deals: list[Deal]) -> list[Deal]:
    def sort_key(deal: Deal) -> tuple:
        return (
            _category_rank(deal.category),
            -_published_sort_key(deal),
            deal.merchant.casefold(),
            deal.title.casefold(),
        )

    return sorted(deals, key=sort_key)


def finalize_deals(deals: list[Deal], *, limit: int) -> list[Deal]:
    merged = sort_deals(dedupe_deals(deals))
    return merged[:limit]