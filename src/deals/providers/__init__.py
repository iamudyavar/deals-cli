from __future__ import annotations

from deals.location import LocationContext, resolve_location
from deals.models import Deal
from deals.providers.registry import AggregateResult, aggregate_deals, registered_source_ids

__all__ = [
    "AggregateResult",
    "aggregate_deals",
    "fetch_deals_near",
    "registered_source_ids",
]


def fetch_deals_near(
    location: LocationContext | str,
    *,
    limit: int = 40,
) -> list[Deal]:
    """Load deals for stores near a ZIP or LocationContext."""
    ctx = location if isinstance(location, LocationContext) else resolve_location(location)
    return aggregate_deals(ctx, limit=limit).deals