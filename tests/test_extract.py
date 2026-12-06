from __future__ import annotations

from datetime import datetime, timezone

from deals.extract import extract_catches_and_expiry, plain_text


def test_zaxbys_title_and_summary() -> None:
    text = (
        "Zaxby's: Free Milkshake With Promo Code FREESHAKE [12/12 Only]\n"
        "Zaxby's is offering a free Milkshake with promo code FREESHAKE. "
        "No purchase required. Valid December 12 only."
    )
    ref = datetime(2026, 12, 5, tzinfo=timezone.utc)
    catches, expires_at = extract_catches_and_expiry(text, reference=ref)
    assert any("FREESHAKE" in c for c in catches)
    assert any("No purchase required" in c for c in catches)
    assert expires_at is not None
    assert expires_at.month == 12 and expires_at.day == 12


def test_ymmv_and_targeted() -> None:
    catches, _ = extract_catches_and_expiry("Great bank bonus YMMV and targeted offer")
    assert "YMMV." in catches
    assert "May be targeted." in catches


def test_through_date_in_title() -> None:
    text = "7-Eleven: $0.5 Off Per Gallon through 12/11/26"
    _, expires_at = extract_catches_and_expiry(text)
    assert expires_at is not None
    assert expires_at.year == 2026
    assert expires_at.month == 12
    assert expires_at.day == 11


def test_plain_text_strips_html() -> None:
    assert "free Milkshake" in plain_text("<p>free <b>Milkshake</b> today</p>")