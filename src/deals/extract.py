from __future__ import annotations

import re
from datetime import datetime, timezone
from html import unescape

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")

_PROMO_CODE = re.compile(
    r"(?:promo\s+code|promotion\s+code|use\s+code|code)\s*[:\s]*([A-Z0-9][A-Z0-9-]{3,})",
    re.IGNORECASE,
)

_LITERAL_CATCHES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bYMMV\b", re.IGNORECASE), "YMMV."),
    (re.compile(r"\btargeted\b", re.IGNORECASE), "May be targeted."),
    (re.compile(r"\bno\s+purchase\s+required\b", re.IGNORECASE), "No purchase required."),
    (re.compile(r"\buntil\s+sold\s+out\b", re.IGNORECASE), "Until sold out."),
    (re.compile(r"\blimited\s+quantity\b", re.IGNORECASE), "Limited quantity."),
    (re.compile(r"\bin[- ]store\s+only\b", re.IGNORECASE), "In-store only."),
    (re.compile(r"\bonline\s+only\b", re.IGNORECASE), "Online only."),
)

_BRACKET_DATE = re.compile(
    r"\[\s*(\d{1,2}/\d{1,2}(?:/\d{2,4})?)\s+only\s*\]",
    re.IGNORECASE,
)
_THROUGH_SLASH = re.compile(
    r"\bthrough\s+(\d{1,2}/\d{1,2}/\d{2,4})\b",
    re.IGNORECASE,
)
_VALID_UNTIL = re.compile(
    r"\bvalid\s+(?:through|until)\s+"
    r"(\d{1,2}/\d{1,2}/\d{2,4}|\w+\s+\d{1,2}(?:,?\s+\d{4})?(?:\s+only)?)",
    re.IGNORECASE,
)
_MONTH_DAY_ONLY = re.compile(
    r"\bvalid\s+(\w+\s+\d{1,2})\s+only\b",
    re.IGNORECASE,
)


def plain_text(text: str) -> str:
    cleaned = _TAG_RE.sub(" ", unescape(text or ""))
    return _WS_RE.sub(" ", cleaned).strip()


def _parse_expiry_date(raw: str, *, reference: datetime | None) -> datetime | None:
    token = raw.strip().rstrip(".")
    ref = reference or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)

    formats_with_year = ("%m/%d/%y", "%m/%d/%Y")
    for fmt in formats_with_year:
        try:
            parsed = datetime.strptime(token, fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue

    m = re.match(r"^(\d{1,2})/(\d{1,2})$", token, re.IGNORECASE)
    if m:
        month, day = int(m.group(1)), int(m.group(2))
        year = ref.year
        try:
            parsed = datetime(year, month, day, tzinfo=timezone.utc)
        except ValueError:
            return None
        if parsed < ref.replace(hour=0, minute=0, second=0, microsecond=0):
            try:
                parsed = datetime(year + 1, month, day, tzinfo=timezone.utc)
            except ValueError:
                return None
        return parsed

    for fmt in ("%B %d", "%b %d"):
        try:
            parsed = datetime.strptime(token, fmt)
            year = ref.year
            parsed = parsed.replace(year=year, tzinfo=timezone.utc)
            if parsed < ref.replace(hour=0, minute=0, second=0, microsecond=0):
                parsed = parsed.replace(year=year + 1)
            return parsed
        except ValueError:
            continue
    return None


def _find_expiry(text: str, *, reference: datetime | None) -> datetime | None:
    for pattern in (_BRACKET_DATE, _THROUGH_SLASH, _VALID_UNTIL, _MONTH_DAY_ONLY):
        match = pattern.search(text)
        if match:
            found = _parse_expiry_date(match.group(1), reference=reference)
            if found:
                return found
    return None


def extract_catches_and_expiry(
    text: str,
    *,
    reference: datetime | None = None,
) -> tuple[list[str], datetime | None]:
    """Heuristic catches and expiry from unstructured deal text."""
    body = plain_text(text)
    if not body:
        return [], None

    catches: list[str] = []
    seen: set[str] = set()

    def add(line: str) -> None:
        key = line.casefold()
        if key in seen:
            return
        seen.add(key)
        catches.append(line)

    for pattern, message in _LITERAL_CATCHES:
        if pattern.search(body):
            add(message)

    for match in _PROMO_CODE.finditer(body):
        add(f"Promo code {match.group(1).upper()}.")

    expires_at = _find_expiry(body, reference=reference)
    return catches, expires_at