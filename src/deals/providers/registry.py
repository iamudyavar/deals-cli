from __future__ import annotations

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from deals.location import LocationContext
from deals.models import Deal, DealCategory, DealScope
from deals.providers.base import DealSource
from deals.providers.rss import DocDealsRssSource, SlickdealsFrontRssSource
from deals.stores import fetch_nearby_stores, match_deal_to_store

_DEFAULT_ORDER = ("doc_deals", "slickdeals_fp")

_SOURCES: dict[str, DealSource] = {
    DocDealsRssSource.id: DocDealsRssSource(),
    SlickdealsFrontRssSource.id: SlickdealsFrontRssSource(),
}

_FEED_FETCH_MULTIPLIER = 4
_FEED_FETCH_MIN = 80


@dataclass(frozen=True, slots=True)
class AggregateResult:
    deals: list[Deal]
    nearby_store_count: int


def registered_source_ids() -> tuple[str, ...]:
    return tuple(_SOURCES.keys())


def _enabled_source_ids() -> tuple[str, ...]:
    raw = os.environ.get("DEALS_SOURCES", "").strip()
    if not raw:
        return _DEFAULT_ORDER
    chosen = tuple(part.strip() for part in raw.split(",") if part.strip())
    unknown = [sid for sid in chosen if sid not in _SOURCES]
    if unknown:
        names = ", ".join(registered_source_ids())
        raise ValueError(f"Unknown DEALS_SOURCES id(s): {', '.join(unknown)}. Known: {names}")
    return chosen


def _dedupe_key(deal: Deal) -> tuple[str, str]:
    return (deal.title.casefold().strip(), deal.merchant.casefold().strip())


def dedupe_deals(deals: list[Deal]) -> list[Deal]:
    seen: set[tuple[str, str]] = set()
    out: list[Deal] = []
    for deal in deals:
        key = _dedupe_key(deal)
        if key in seen:
            continue
        seen.add(key)
        out.append(deal)
    return out


def _category_rank(category: DealCategory) -> int:
    if category == DealCategory.FOOD:
        return 0
    if category == DealCategory.RETAIL:
        return 1
    return 2


def _published_sort_key(deal: Deal) -> float:
    when = deal.published_at
    if when is None:
        return 0.0
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.timestamp()


def sort_deals(deals: list[Deal]) -> list[Deal]:
    def sort_key(deal: Deal) -> tuple:
        return (
            _category_rank(deal.category),
            -_published_sort_key(deal),
            deal.merchant.casefold(),
            deal.title.casefold(),
        )

    return sorted(deals, key=sort_key)


def finalize_deals(deals: list[Deal], *, limit: int) -> list[Deal]:
    merged = sort_deals(dedupe_deals(deals))
    return merged[:limit]


def _match_feed_deals(deals: list[Deal], stores: list) -> list[Deal]:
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


def _fetch_one(
    source: DealSource,
    ctx: LocationContext,
    *,
    limit: int,
    client: httpx.Client | None,
) -> list[Deal]:
    if client is not None:
        return source.fetch(ctx, client=client, limit=limit)
    with httpx.Client(timeout=20.0) as owned:
        return source.fetch(ctx, client=owned, limit=limit)


def _fetch_all_feeds(
    sources: list[tuple[str, DealSource]],
    ctx: LocationContext,
    *,
    limit: int,
    client: httpx.Client | None,
    on_source_done: Callable[[str], None] | None = None,
) -> list[Deal]:
    merged: list[Deal] = []
    use_pool = client is None and len(sources) > 1
    if not use_pool:
        for sid, source in sources:
            merged.extend(_fetch_one(source, ctx, limit=limit, client=client))
            if on_source_done:
                on_source_done(sid)
        return merged

    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        futures = {
            pool.submit(_fetch_one, source, ctx, limit=limit, client=None): sid
            for sid, source in sources
        }
        for future in as_completed(futures):
            sid = futures[future]
            merged.extend(future.result())
            if on_source_done:
                on_source_done(sid)
    return merged


def aggregate_deals(
    ctx: LocationContext,
    *,
    limit: int = 40,
    client: httpx.Client | None = None,
    progress_console: Console | None = None,
) -> AggregateResult:
    """Nearby stores first, then feed deals that mention those merchants."""
    source_ids = _enabled_source_ids()
    sources = [(sid, _SOURCES[sid]) for sid in source_ids]
    feed_limit = max(limit * _FEED_FETCH_MULTIPLIER, _FEED_FETCH_MIN)

    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=httpx.Timeout(15.0, read=90.0))

    try:
        if progress_console is not None:
            progress_console.print("[dim]Finding nearby stores…[/]")

        stores = fetch_nearby_stores(ctx, client=client)
        if not stores:
            return AggregateResult(deals=[], nearby_store_count=0)

        merged: list[Deal]
        if progress_console is not None and len(sources) > 1:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=progress_console,
                transient=True,
            ) as progress:
                task_id = progress.add_task("Fetching deal feeds…", total=len(sources))

                def tick(sid: str) -> None:
                    progress.update(task_id, description=f"Fetching {sid}…")
                    progress.advance(task_id)

                merged = _fetch_all_feeds(
                    sources,
                    ctx,
                    limit=feed_limit,
                    client=client,
                    on_source_done=tick,
                )
        else:
            if progress_console is not None:
                progress_console.print("[dim]Fetching deal feeds…[/]")
            merged = _fetch_all_feeds(
                sources,
                ctx,
                limit=feed_limit,
                client=client,
            )

        deals = finalize_deals(_match_feed_deals(merged, stores), limit=limit)
        return AggregateResult(deals=deals, nearby_store_count=len(stores))
    finally:
        if owns_client and client is not None:
            client.close()