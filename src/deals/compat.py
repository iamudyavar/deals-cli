"""Stable library aliases for embedders and older call sites."""

from __future__ import annotations

from deals.location import LocationContext, resolve_location
from deals.models import Deal
from deals.pipeline.nearby import NearbyResult, run_nearby_matched_deals

AggregateResult = NearbyResult
aggregate_deals = run_nearby_matched_deals

__all__ = [
    "AggregateResult",
    "NearbyResult",
    "aggregate_deals",
    "fetch_deals_near",
    "run_nearby_matched_deals",
]


def fetch_deals_near(
    location: LocationContext | str,
    *,
    limit: int = 40,
) -> list[Deal]:
    ctx = location if isinstance(location, LocationContext) else resolve_location(location)
    return run_nearby_matched_deals(ctx, limit=limit).deals