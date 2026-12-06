from __future__ import annotations

import pytest

from deals.location import LocationContext, resolve_location, resolve_postal_code


def test_resolve_us_zip_five_digit() -> None:
    ctx = resolve_location("78758")
    assert ctx == LocationContext(postal_code="78758", query="78758", label="78758")


def test_resolve_us_zip_zip_plus_four() -> None:
    ctx = resolve_location("78758-1234")
    assert ctx.postal_code == "78758"
    assert ctx.label == "78758-1234 (78758)"


def test_resolve_postal_code_wrapper() -> None:
    assert resolve_postal_code("90210") == "90210"


def test_reject_canadian_postal() -> None:
    with pytest.raises(ValueError, match="Canadian postal"):
        resolve_location("K1A 0B1")