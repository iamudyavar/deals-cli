from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DealCategory(str, Enum):
    FOOD = "food"
    RETAIL = "retail"
    OTHER = "other"


class DealScope(str, Enum):
    LOCAL = "local"
    NATIONAL = "national"
    ONLINE = "online"


class Deal(BaseModel):
    title: str
    merchant: str
    category: DealCategory
    scope: DealScope = DealScope.LOCAL
    price: str | None = None
    was_price: str | None = None
    catches: list[str] = Field(default_factory=list)
    expires_at: datetime | None = None
    published_at: datetime | None = None
    url: str | None = None
    source_id: str = "unknown"