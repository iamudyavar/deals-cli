from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

_US_ZIP = re.compile(r"^\d{5}(-\d{4})?$")
_CA_POSTAL = re.compile(r"^[A-Za-z]\d[A-Za-z][ -]?\d[A-Za-z]\d$")
_NOMINATIM = "https://nominatim.openstreetmap.org/search"
_USER_AGENT = "deals-cli/0.1 (local deals lookup)"


@dataclass(frozen=True, slots=True)
class LocationContext:
    """Resolved US location with coordinates for nearby store lookup."""

    postal_code: str
    query: str
    label: str
    latitude: float
    longitude: float


def _display_label(query: str, postal_code: str) -> str:
    stripped = query.strip()
    if postal_code != stripped:
        return f"{stripped} ({postal_code})"
    return postal_code


def _postal_from_address(address: dict) -> str | None:
    for key in ("postcode", "postal_code"):
        if address.get(key):
            code = str(address[key]).strip()
            if _US_ZIP.match(code):
                return code[:5]
    return None


def _nominatim(
    client: httpx.Client,
    *,
    params: dict[str, str],
) -> tuple[float, float, str | None]:
    response = client.get(
        _NOMINATIM,
        params={**params, "format": "json", "addressdetails": "1", "limit": "1"},
        headers={"User-Agent": _USER_AGENT},
    )
    response.raise_for_status()
    results = response.json()
    if not results:
        raise ValueError(f"Could not resolve US location: {params!r}")
    row = results[0]
    address = row.get("address") or {}
    country = str(address.get("country_code") or "").lower()
    if country and country != "us":
        raise ValueError("Location is outside the US.")
    postal = _postal_from_address(address)
    return float(row["lat"]), float(row["lon"]), postal


def resolve_location(location: str, *, client: httpx.Client | None = None) -> LocationContext:
    """Turn a US ZIP or place name into a LocationContext with coordinates."""
    raw = location.strip()
    if _US_ZIP.match(raw):
        postal = raw[:5]
        owns_client = client is None
        if owns_client:
            client = httpx.Client(timeout=15.0)
        try:
            lat, lon, from_addr = _nominatim(
                client,
                params={"postalcode": postal, "countrycodes": "us"},
            )
            resolved_postal = from_addr or postal
            return LocationContext(
                postal_code=resolved_postal,
                query=raw,
                label=_display_label(raw, resolved_postal),
                latitude=lat,
                longitude=lon,
            )
        finally:
            if owns_client:
                client.close()

    normalized_ca = raw.upper().replace(" ", "")
    if _CA_POSTAL.match(raw) or (len(normalized_ca) == 6 and normalized_ca[0].isalpha()):
        raise ValueError("Canadian postal codes are not supported (US ZIP or city only).")

    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=15.0)
    try:
        lat, lon, postal = _nominatim(client, params={"q": raw, "countrycodes": "us"})
        if not postal:
            raise ValueError(f"No US ZIP code found for: {raw!r}")
        return LocationContext(
            postal_code=postal,
            query=raw,
            label=_display_label(raw, postal),
            latitude=lat,
            longitude=lon,
        )
    finally:
        if owns_client:
            client.close()


def resolve_postal_code(location: str, *, client: httpx.Client | None = None) -> str:
    return resolve_location(location, client=client).postal_code