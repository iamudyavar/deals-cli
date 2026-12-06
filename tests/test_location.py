from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from deals.location import LocationContext, resolve_location, resolve_postal_code


def _nominatim_response(*, postal: str = "78758", lat: str = "30.395", lon: str = "-97.745") -> MagicMock:
    response = MagicMock()
    response.raise_for_status = MagicMock()
    response.json.return_value = [
        {
            "lat": lat,
            "lon": lon,
            "address": {"postcode": postal, "country_code": "us"},
        }
    ]
    return response


def test_resolve_us_zip_five_digit() -> None:
    client = MagicMock()
    client.get.return_value = _nominatim_response()
    ctx = resolve_location("78758", client=client)
    assert ctx == LocationContext(
        postal_code="78758",
        query="78758",
        label="78758",
        latitude=30.395,
        longitude=-97.745,
    )


def test_resolve_us_zip_zip_plus_four() -> None:
    client = MagicMock()
    client.get.return_value = _nominatim_response()
    ctx = resolve_location("78758-1234", client=client)
    assert ctx.postal_code == "78758"
    assert ctx.label == "78758-1234 (78758)"


def test_resolve_postal_code_wrapper() -> None:
    client = MagicMock()
    client.get.return_value = _nominatim_response(postal="90210")
    assert resolve_postal_code("90210", client=client) == "90210"


def test_reject_canadian_postal() -> None:
    with pytest.raises(ValueError, match="Canadian postal"):
        resolve_location("K1A 0B1")