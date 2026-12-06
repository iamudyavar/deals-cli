from __future__ import annotations

from deals.location import LocationContext
from deals.models import Deal
from deals.providers.flipp import fetch_flipp_deals
from deals.providers.registry import aggregate_deals, registered_source_ids

__all__ = [
    "aggregate_deals",
    "fetch_deals_near",
    "fetch_flipp_deals",
    "registered_source_ids",
]


def fetch_deals_near(
    location: LocationContext | str,
    *,
    limit: int = 40,
    include_national: bool = True,
) -> list[Deal]:
    """Load deals for a ZIP or LocationContext."""
    ctx = (
        location
        if isinstance(location, LocationContext)
        else LocationContext(
            postal_code=location,
            query=location,
            label=location,
        )
    )
    return aggregate_deals(ctx, limit=limit, include_national=include_national)