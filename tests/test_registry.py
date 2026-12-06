from __future__ import annotations

from unittest.mock import MagicMock

from deals.location import LocationContext
from deals.providers.registry import aggregate_deals


def test_aggregate_deals_uses_flipp_mock() -> None:
    payload = {
        "items": [
            {
                "name": "Bananas",
                "merchant_name": "Grocer",
                "_L1": "Food, Beverages & Tobacco",
                "current_price": 0.59,
                "valid_to": "2030-06-01T00:00:00",
            }
        ]
    }
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status = MagicMock()
    client = MagicMock()
    client.get.return_value = response

    ctx = LocationContext(postal_code="78758", query="78758", label="78758")
    deals = aggregate_deals(ctx, limit=5, client=client)
    assert len(deals) == 1
    assert deals[0].title == "Bananas"
    client.get.assert_called_once()