from __future__ import annotations

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from deals.location import LocationContext
from deals.models import Deal
from deals.providers.base import DealSource
from deals.providers.registry import enabled_source_ids, get_source


def default_feed_batch_size(user_limit: int) -> int:
    multiplier = int(os.environ.get("DEALS_FEED_BATCH_MULTIPLIER", "4"))
    minimum = int(os.environ.get("DEALS_FEED_BATCH_MIN", "80"))
    return max(user_limit * multiplier, minimum)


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


def fetch_feed_deals(
    ctx: LocationContext,
    *,
    limit: int,
    client: httpx.Client | None = None,
    progress_console: Console | None = None,
) -> list[Deal]:
    source_ids = enabled_source_ids()
    sources = [(sid, get_source(sid)) for sid in source_ids]
    if not sources:
        return []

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

            return _fetch_all(
                sources,
                ctx,
                limit=limit,
                client=client,
                on_source_done=tick,
            )

    if progress_console is not None:
        progress_console.print("[dim]Fetching deal feeds…[/]")
    return _fetch_all(sources, ctx, limit=limit, client=client)