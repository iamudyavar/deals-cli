from __future__ import annotations

import os

from deals.providers.base import DealSource
from deals.providers.rss import DocDealsRssSource, SlickdealsFrontRssSource

_DEFAULT_ORDER = ("doc_deals", "slickdeals_fp")

_SOURCES: dict[str, DealSource] = {
    DocDealsRssSource.id: DocDealsRssSource(),
    SlickdealsFrontRssSource.id: SlickdealsFrontRssSource(),
}


def registered_source_ids() -> tuple[str, ...]:
    return tuple(_SOURCES.keys())


def get_source(source_id: str) -> DealSource:
    return _SOURCES[source_id]


def enabled_source_ids() -> tuple[str, ...]:
    raw = os.environ.get("DEALS_SOURCES", "").strip()
    if not raw:
        return _DEFAULT_ORDER
    chosen = tuple(part.strip() for part in raw.split(",") if part.strip())
    unknown = [sid for sid in chosen if sid not in _SOURCES]
    if unknown:
        names = ", ".join(registered_source_ids())
        raise ValueError(f"Unknown DEALS_SOURCES id(s): {', '.join(unknown)}. Known: {names}")
    return chosen