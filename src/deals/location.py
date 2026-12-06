from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

_US_ZIP = re.compile(r"^\d{5}(-\d{4})?$")
_CA_POSTAL = re.compile(r"^[A-Za-z]\d[A-Za-z][ -]?\d[A-Za-z]\d$")


@dataclass(frozen=True, slots=True)
class LocationContext:
    """Resolved US location for local deal sources."""

    postal_code: str
    query: str
    label: str


def _display_label(query: str, postal_code: str) -> str:
    stripped = query.strip()
    if postal_code != stripped:
        return f"{stripped} ({postal_code})"
    return postal_code


def resolve_location(location: str, *, client: httpx.Client | None = None) -> LocationContext:
    """Turn a US ZIP or place name into a LocationContext."""
    raw = location.strip()
    if _US_ZIP.match(raw):
        postal = raw[:5]
        return LocationContext(postal_code=postal, query=raw, label=_display_label(raw, postal))

    normalized_ca = raw.upper().replace(" ", "")
    if _CA_POSTAL.match(raw) or (len(normalized_ca) == 6 and normalized_ca[0].isalpha()):
        raise ValueError("Canadian postal codes are not supported in v1 (US ZIP or city only).")

    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=15.0)
    try:
        response = client.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": raw,
                "format": "json",
                "addressdetails": 1,
                "limit": 1,
                "countrycodes": "us",
            },
            headers={"User-Agent": "deals-cli/0.1 (local deals lookup)"},
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            raise ValueError(f"Could not resolve US location: {raw!r}")
        address = results[0].get("address") or {}
        country = str(address.get("country_code") or "").lower()
        if country and country != "us":
            raise ValueError(f"Location is outside the US: {raw!r}")
        for key in ("postcode", "postal_code"):
            if address.get(key):
                code = str(address[key]).strip()
                if _US_ZIP.match(code):
                    postal = code[:5]
                    return LocationContext(
                        postal_code=postal,
                        query=raw,
                        label=_display_label(raw, postal),
                    )
        raise ValueError(f"No US ZIP code found for: {raw!r}")
    finally:
        if owns_client:
            client.close()


def resolve_postal_code(location: str, *, client: httpx.Client | None = None) -> str:
    """Return the ZIP for LOCATION. Prefer resolve_location for new code."""
    return resolve_location(location, client=client).postal_code