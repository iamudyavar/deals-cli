from __future__ import annotations

from dataclasses import dataclass

import httpx
from rich.console import Console

from deals.location import LocationContext
from deals.matching import deals_for_nearby_stores
from deals.merge import finalize_deals
from deals.models import Deal
from deals.providers.feeds import default_feed_batch_size, fetch_feed_deals
from deals.stores import fetch_nearby_stores


@dataclass(frozen=True, slots=True)
class NearbyResult:
    deals: list[Deal]
    nearby_store_count: int


def run_nearby_matched_deals(
    ctx: LocationContext,
    *,
    limit: int = 40,
    client: httpx.Client | None = None,
    progress_console: Console | None = None,
) -> NearbyResult:
    """Pipeline: nearby OSM shops → feed posts → match → sort/limit."""
    feed_limit = default_feed_batch_size(limit)
    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=httpx.Timeout(15.0, read=90.0))

    try:
        if progress_console is not None:
            progress_console.print("[dim]Finding nearby stores…[/]")

        stores = fetch_nearby_stores(ctx, client=client)
        if not stores:
            return NearbyResult(deals=[], nearby_store_count=0)

        raw_deals = fetch_feed_deals(
            ctx,
            limit=feed_limit,
            client=client,
            progress_console=progress_console,
        )
        matched = deals_for_nearby_stores(raw_deals, stores)
        deals = finalize_deals(matched, limit=limit)
        return NearbyResult(deals=deals, nearby_store_count=len(stores))
    finally:
        if owns_client and client is not None:
            client.close()