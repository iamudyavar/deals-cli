from __future__ import annotations

import os

import httpx

from deals.location import LocationContext
from deals.models import Deal
from deals.providers.base import DealSource
from deals.providers.flipp import FlippSource

_DEFAULT_ORDER = ("flipp",)

_SOURCES: dict[str, DealSource] = {
    FlippSource.id: FlippSource(),
}


def registered_source_ids() -> tuple[str, ...]:
    return tuple(_SOURCES.keys())


def _enabled_source_ids() -> tuple[str, ...]:
    raw = os.environ.get("DEALS_SOURCES", "").strip()
    if not raw:
        return _DEFAULT_ORDER
    chosen = tuple(part.strip() for part in raw.split(",") if part.strip())
    unknown = [sid for sid in chosen if sid not in _SOURCES]
    if unknown:
        names = ", ".join(registered_source_ids())
        raise ValueError(f"Unknown DEALS_SOURCES id(s): {', '.join(unknown)}. Known: {names}")
    return chosen


def aggregate_deals(
    ctx: LocationContext,
    *,
    limit: int = 40,
    client: httpx.Client | None = None,
) -> list[Deal]:
    """Fetch deals from all enabled sources and merge up to LIMIT."""
    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=20.0)
    try:
        merged: list[Deal] = []
        for source_id in _enabled_source_ids():
            source = _SOURCES[source_id]
            merged.extend(source.fetch(ctx, client=client, limit=limit))
            if len(merged) >= limit:
                break
        return merged[:limit]
    finally:
        if owns_client:
            client.close()