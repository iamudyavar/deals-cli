from __future__ import annotations

from deals.models import Deal, DealScope
from deals.stores import NearbyStore, match_deal_to_store


def deals_for_nearby_stores(deals: list[Deal], stores: list[NearbyStore]) -> list[Deal]:
    """Keep feed deals whose text matches a nearby store; rewrite merchant and category."""
    matched: list[Deal] = []
    for deal in deals:
        store = match_deal_to_store(deal, stores)
        if store is None:
            continue
        merchant = store.brand or store.name
        matched.append(
            deal.model_copy(
                update={
                    "merchant": merchant,
                    "category": store.category,
                    "scope": DealScope.LOCAL,
                }
            )
        )
    return matched