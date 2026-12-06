from __future__ import annotations

from datetime import datetime

from deals.models import DealCategory, DealScope
from deals.providers.flipp import parse_flipp_items


def test_parse_flipp_items_maps_food_deal() -> None:
    items = [
        {
            "name": "Organic Milk",
            "merchant_name": "Test Mart",
            "_L1": "Food, Beverages & Tobacco",
            "current_price": 3.99,
            "original_price": 5.49,
            "valid_to": "2030-01-15T23:59:59",
            "sale_story": "Limit 2 per household.",
        },
        {
            "name": "Ignored category item",
            "merchant_name": "Test Mart",
            "_L1": "Vehicles",
            "current_price": 1.0,
        },
    ]
    deals = parse_flipp_items(items, limit=10)
    assert len(deals) == 1
    deal = deals[0]
    assert deal.title == "Organic Milk"
    assert deal.merchant == "Test Mart"
    assert deal.category == DealCategory.FOOD
    assert deal.scope == DealScope.LOCAL
    assert deal.price == "$3.99"
    assert deal.was_price == "$5.49"
    assert deal.source_id == "flipp"
    assert deal.expires_at == datetime.fromisoformat("2030-01-15T23:59:59")
    assert "Limit 2 per household." in deal.catches