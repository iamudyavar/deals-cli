from __future__ import annotations

import re
import time
from dataclasses import dataclass

import httpx

from deals.location import LocationContext
from deals.models import Deal, DealCategory

_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
_USER_AGENT = "deals-cli/0.1 (personal deals lookup)"
_DEFAULT_RADIUS_M = 12_000
_MAX_STORE_NODES = 300
_OVERPASS_ATTEMPTS = 4
_OVERPASS_TIMEOUT = httpx.Timeout(15.0, read=90.0)

_FOOD_SHOPS = frozenset(
    {
        "supermarket",
        "grocery",
        "convenience",
        "bakery",
        "butcher",
        "seafood",
        "deli",
        "greengrocer",
        "alcohol",
        "beverages",
        "wine",
    }
)
_RETAIL_SHOPS = frozenset(
    {
        "department_store",
        "clothes",
        "shoes",
        "electronics",
        "hardware",
        "mall",
        "furniture",
        "houseware",
        "chemist",
        "beauty",
        "books",
        "toys",
        "sports",
        "pet",
        "stationery",
        "variety_store",
        "general",
    }
)

_NAME_ALIASES: dict[str, str] = {
    "7eleven": "7eleven",
    "711": "7eleven",
    "heb": "heb",
    "traderjoes": "traderjoes",
    "wholefoodsmarket": "wholefoodsmarket",
    "wholefoods": "wholefoodsmarket",
}


@dataclass(frozen=True, slots=True)
class NearbyStore:
    name: str
    brand: str | None
    category: DealCategory


def normalize_store_key(name: str) -> str:
    key = re.sub(r"[^a-z0-9]+", "", name.casefold())
    return _NAME_ALIASES.get(key, key)


def _shop_category(shop: str | None) -> DealCategory:
    if not shop:
        return DealCategory.OTHER
    value = shop.casefold()
    if value in _FOOD_SHOPS:
        return DealCategory.FOOD
    if value in _RETAIL_SHOPS:
        return DealCategory.RETAIL
    return DealCategory.OTHER


def _parse_overpass(elements: list[dict]) -> list[NearbyStore]:
    seen: set[str] = set()
    stores: list[NearbyStore] = []
    for element in elements:
        tags = element.get("tags") or {}
        name = str(tags.get("name") or tags.get("brand") or "").strip()
        if not name:
            continue
        brand = str(tags.get("brand")).strip() if tags.get("brand") else None
        key = normalize_store_key(brand or name)
        if len(key) < 2 or key in seen:
            continue
        seen.add(key)
        category = _shop_category(str(tags.get("shop")) if tags.get("shop") else None)
        stores.append(NearbyStore(name=name, brand=brand, category=category))
    stores.sort(key=lambda s: (s.category.value, s.name.casefold()))
    return stores


def _overpass_query(lat: float, lon: float, *, radius_m: int) -> str:
    # Nodes only keeps the public Overpass load lower than node+way "out center".
    return (
        f"[out:json][timeout:60];"
        f'node(around:{radius_m},{lat},{lon})["shop"]["name"];'
        f"out tags {_MAX_STORE_NODES};"
    )


def _post_overpass(client: httpx.Client, query: str) -> list[dict]:
    last_error: Exception | None = None
    for attempt in range(_OVERPASS_ATTEMPTS):
        try:
            response = client.post(
                _OVERPASS_URL,
                data={"data": query},
                headers={"User-Agent": _USER_AGENT},
                timeout=_OVERPASS_TIMEOUT,
            )
            if response.status_code in (429, 502, 503, 504):
                raise httpx.HTTPStatusError(
                    "Overpass busy",
                    request=response.request,
                    response=response,
                )
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if "json" not in content_type:
                body = response.text.strip().splitlines()[0][:120]
                raise ValueError(f"Overpass returned non-JSON response ({body})")
            payload = response.json()
            return list(payload.get("elements") or [])
        except (httpx.TimeoutException, httpx.HTTPStatusError, ValueError) as exc:
            last_error = exc
            if attempt + 1 >= _OVERPASS_ATTEMPTS:
                break
            time.sleep(2**attempt)
    message = "Could not load nearby stores from OpenStreetMap (Overpass busy or slow)."
    raise RuntimeError(message) from last_error


def fetch_nearby_stores(
    ctx: LocationContext,
    *,
    client: httpx.Client,
    radius_m: int = _DEFAULT_RADIUS_M,
) -> list[NearbyStore]:
    query = _overpass_query(ctx.latitude, ctx.longitude, radius_m=radius_m)
    elements = _post_overpass(client, query)
    return _parse_overpass(elements)


def match_deal_to_store(deal: Deal, stores: list[NearbyStore]) -> NearbyStore | None:
    hay = normalize_store_key(f"{deal.title} {deal.merchant}")
    if not hay:
        return None
    best: NearbyStore | None = None
    best_len = 0
    for store in stores:
        for label in (store.brand, store.name):
            if not label:
                continue
            needle = normalize_store_key(label)
            if len(needle) < 3:
                continue
            if needle in hay and len(needle) > best_len:
                best = store
                best_len = len(needle)
    return best