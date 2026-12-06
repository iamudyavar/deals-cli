from __future__ import annotations

import json

from deals.models import Deal


def serialize_deals_json(deals: list[Deal]) -> str:
    """JSON array of deals for --json and MCP parity."""
    payload = [deal.model_dump(mode="json") for deal in deals]
    return json.dumps(payload, indent=2) + "\n"