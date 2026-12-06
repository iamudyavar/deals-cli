from __future__ import annotations

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from deals.location import LocationContext
from deals.models import Deal, DealCategory, DealScope
from deals.providers.base import DealSource
from deals.providers.flipp import FlippSource
from deals.providers.rss import DocDealsRssSource, SlickdealsFrontRssSource

_DEFAULT_ORDER = ("flipp", "doc_deals", "slickdeals_fp")

_SOURCES: dict[str, DealSource] = {
    FlippSource.id: FlippSource(),
    DocDealsRssSource.id: DocDealsRssSource(),
    SlickdealsFrontRssSource.id: SlickdealsFrontRssSource(),
}


def registered_source_ids() -> tuple[str, ...]:
    return tuple(_SOURCES.keys())


def _enabled_source_ids(*, include_national: bool) -> tuple[str, ...]:
    raw = os.environ.get("DEALS_SOURCES", "").strip()
    if not raw:
        chosen: tuple[str, ...] = _DEFAULT_ORDER
    else:
        chosen = tuple(part.strip() for part in raw.split(",") if part.strip())
        unknown = [sid for sid in chosen if sid not in _SOURCES]
        if unknown:
            names = ", ".join(registered_source_ids())
            raise ValueError(f"Unknown DEALS_SOURCES id(s): {', '.join(unknown)}. Known: {names}")
    if include_national:
        return chosen
    return tuple(sid for sid in chosen if not _SOURCES[sid].national)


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


def _published_sort_key(deal: Deal) -> float:
    when = deal.published_at
    if when is None:
        return 0.0
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.timestamp()


def sort_deals(deals: list[Deal]) -> list[Deal]:
    def sort_key(deal: Deal) -> tuple:
        if deal.scope == DealScope.LOCAL:
            if deal.category == DealCategory.FOOD:
                cat_rank = 0
            elif deal.category == DealCategory.RETAIL:
                cat_rank = 1
            else:
                cat_rank = 2
            expiry = deal.expires_at or datetime.max.replace(tzinfo=timezone.utc)
            return (0, cat_rank, expiry)
        return (1, -_published_sort_key(deal), deal.title.casefold())

    return sorted(deals, key=sort_key)


def finalize_deals(deals: list[Deal], *, limit: int) -> list[Deal]:
    merged = sort_deals(dedupe_deals(deals))
    return merged[:limit]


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


def _fetch_all(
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
    include_national: bool = True,
    client: httpx.Client | None = None,
    progress_console: Console | None = None,
) -> list[Deal]:
    """Fetch deals from enabled sources, merge, dedupe, sort, and cap at LIMIT."""
    source_ids = _enabled_source_ids(include_national=include_national)
    if not source_ids:
        return []

    sources = [(sid, _SOURCES[sid]) for sid in source_ids]
    show_progress = progress_console is not None and client is None and len(sources) > 1

    if not show_progress:
        merged = _fetch_all(sources, ctx, limit=limit, client=client)
        return finalize_deals(merged, limit=limit)

    merged: list[Deal] = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=progress_console,
        transient=True,
    ) as progress:
        task_id = progress.add_task("Fetching deals…", total=len(sources))

        def tick(sid: str) -> None:
            progress.update(task_id, description=f"Fetching {sid}…")
            progress.advance(task_id)

        merged = _fetch_all(
            sources,
            ctx,
            limit=limit,
            client=None,
            on_source_done=tick,
        )

    return finalize_deals(merged, limit=limit)