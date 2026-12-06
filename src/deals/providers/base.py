from __future__ import annotations

from typing import Protocol

import httpx

from deals.location import LocationContext
from deals.models import Deal


class DealSource(Protocol):
    id: str
    national: bool

    def fetch(
        self,
        ctx: LocationContext,
        *,
        client: httpx.Client,
        limit: int,
    ) -> list[Deal]: ...