from __future__ import annotations

from datetime import datetime

import httpx

from deals.location import LocationContext
from deals.models import Deal, DealCategory, DealScope

_FLIPP_SEARCH = "https://backflipp.wishabi.com/flipp/items/search"

_FOOD_L1 = {"Food, Beverages & Tobacco"}
_RETAIL_L1 = {
    "Apparel & Accessories",
    "Arts & Entertainment",
    "Baby & Toddler",
    "Health & Beauty",
    "Home & Garden",
    "Office Supplies",
    "Sporting Goods",
    "Toys & Games",
}


def _category(l1: str | None) -> DealCategory:
    if l1 in _FOOD_L1:
        return DealCategory.FOOD
    if l1 in _RETAIL_L1:
        return DealCategory.RETAIL
    return DealCategory.OTHER


def _format_money(value: float | int | None) -> str | None:
    if value is None:
        return None
    return f"${float(value):.2f}"


def _parse_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    return datetime.fromisoformat(raw)


def _catches_for_item(item: dict) -> list[str]:
    catches: list[str] = ["In-store / weekly ad price; confirm at the store."]
    story = item.get("sale_story")
    if story:
        catches.append(str(story))
    pre = item.get("pre_price_text")
    post = item.get("post_price_text")
    if pre or post:
        bits = [b for b in (pre, post) if b]
        catches.append(" ".join(bits))
    if item.get("original_price") and item.get("current_price"):
        catches.append("Advertised sale; was / now shown in listing.")
    return catches


def _item_to_deal(item: dict) -> Deal:
    l1 = item.get("_L1")
    price = _format_money(item.get("current_price"))
    was = _format_money(item.get("original_price"))
    if not price:
        pre = item.get("pre_price_text")
        if pre:
            price = str(pre)

    return Deal(
        title=str(item.get("name") or "Untitled offer"),
        merchant=str(item.get("merchant_name") or "Unknown store"),
        category=_category(l1 if isinstance(l1, str) else None),
        scope=DealScope.LOCAL,
        price=price,
        was_price=was,
        catches=_catches_for_item(item),
        expires_at=_parse_dt(item.get("valid_to")),
        source_id="flipp",
    )


def parse_flipp_items(items: list[dict], *, limit: int) -> list[Deal]:
    deals = [_item_to_deal(i) for i in items]
    deals = [d for d in deals if d.category in (DealCategory.FOOD, DealCategory.RETAIL)]
    deals.sort(
        key=lambda d: (
            0 if d.category == DealCategory.FOOD else 1,
            d.expires_at or datetime.max,
        ),
    )
    return deals[:limit]


class FlippSource:
    id = "flipp"
    national = False

    def fetch(
        self,
        ctx: LocationContext,
        *,
        client: httpx.Client,
        limit: int,
    ) -> list[Deal]:
        response = client.get(
            _FLIPP_SEARCH,
            params={"postal_code": ctx.postal_code, "q": ""},
        )
        response.raise_for_status()
        payload = response.json()
        items: list[dict] = list(payload.get("items") or [])
        return parse_flipp_items(items, limit=limit)


def fetch_flipp_deals(
    postal_code: str,
    *,
    client: httpx.Client | None = None,
    limit: int = 40,
) -> list[Deal]:
    """Fetch Flipp deals for a ZIP. Used by tests and legacy callers."""
    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=20.0)
    try:
        ctx = LocationContext(postal_code=postal_code, query=postal_code, label=postal_code)
        return FlippSource().fetch(ctx, client=client, limit=limit)
    finally:
        if owns_client:
            client.close()