from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser
import httpx

from deals.extract import extract_catches_and_expiry, plain_text
from deals.location import LocationContext
from deals.models import Deal, DealCategory, DealScope

_USER_AGENT = "deals-cli/0.1 (personal deals aggregator)"

_VIA_MERCHANT = re.compile(r"\bvia\s+([A-Za-z][A-Za-z0-9]*)", re.IGNORECASE)


def _entry_published(entry: dict[str, Any]) -> datetime | None:
    if entry.get("published_parsed"):
        tt = entry.published_parsed
        return datetime(*tt[:6], tzinfo=timezone.utc)
    raw = entry.get("published") or entry.get("updated")
    if not raw:
        return None
    try:
        return parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None


def _merchant_from_title(title: str) -> str:
    head = title.split(":", 1)[0].strip()
    head = re.sub(r"['']s$", "", head)
    return head or "Unknown"


def _merchant_from_summary(summary: str) -> str | None:
    match = _VIA_MERCHANT.search(plain_text(summary))
    if match:
        return match.group(1).strip()
    return None


def _entry_link(entry: dict[str, Any]) -> str | None:
    link = entry.get("link")
    return str(link) if link else None


def deals_from_feed(
    parsed: feedparser.FeedParserDict,
    *,
    source_id: str,
    limit: int,
    merchant_from_entry: Any | None = None,
) -> list[Deal]:
    deals: list[Deal] = []
    for entry in list(parsed.entries)[:limit]:
        title = plain_text(str(entry.get("title") or "Untitled"))
        summary = str(entry.get("summary") or entry.get("description") or "")
        content = entry.get("content")
        if content and isinstance(content, list):
            summary = f"{summary} {content[0].get('value', '')}"
        combined = f"{title}\n{summary}"
        published_at = _entry_published(entry)
        catches, expires_at = extract_catches_and_expiry(combined, reference=published_at)
        if not catches:
            catches = ["See link for terms."]
        if merchant_from_entry:
            merchant = merchant_from_entry(entry, title, summary)
        else:
            merchant = _merchant_from_title(title)
        deals.append(
            Deal(
                title=title,
                merchant=merchant,
                category=DealCategory.OTHER,
                scope=DealScope.NATIONAL,
                catches=catches,
                expires_at=expires_at,
                published_at=published_at,
                url=_entry_link(entry),
                source_id=source_id,
            )
        )
    return deals


class RssDealSource:
    national = True

    feed_url: str
    id: str

    def fetch(
        self,
        ctx: LocationContext,
        *,
        client: httpx.Client,
        limit: int,
    ) -> list[Deal]:
        del ctx
        response = client.get(
            self.feed_url,
            headers={"User-Agent": _USER_AGENT},
        )
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        return deals_from_feed(parsed, source_id=self.id, limit=limit)


class DocDealsRssSource(RssDealSource):
    id = "doc_deals"
    feed_url = "https://www.doctorofcredit.com/category/deals/feed/"


class SlickdealsFrontRssSource(RssDealSource):
    id = "slickdeals_fp"
    feed_url = (
        "https://slickdeals.net/newsearch.php"
        "?mode=frontpage&searcharea=deals&searchin=first&rss=1"
    )

    @staticmethod
    def _merchant(entry: dict[str, Any], title: str, summary: str) -> str:
        del entry, title
        return _merchant_from_summary(summary) or "Slickdeals"

    def fetch(
        self,
        ctx: LocationContext,
        *,
        client: httpx.Client,
        limit: int,
    ) -> list[Deal]:
        del ctx
        response = client.get(
            self.feed_url,
            headers={"User-Agent": _USER_AGENT},
        )
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        raw = deals_from_feed(
            parsed,
            source_id=self.id,
            limit=limit,
            merchant_from_entry=self._merchant,
        )
        deals: list[Deal] = []
        for deal in raw:
            catches = list(deal.catches)
            if not any("sold out" in c.casefold() for c in catches):
                catches.append("Verify price at checkout.")
            deals.append(deal.model_copy(update={"catches": catches}))
        return deals