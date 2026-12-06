from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from deals.cli import app
from deals.models import Deal, DealCategory, DealScope
from deals.providers.registry import AggregateResult


runner = CliRunner()


def test_near_json_stdout() -> None:
    sample = AggregateResult(
        deals=[
            Deal(
                title="Test",
                merchant="Grocer",
                category=DealCategory.FOOD,
                scope=DealScope.LOCAL,
                source_id="doc_deals",
            )
        ],
        nearby_store_count=3,
    )
    with patch("deals.cli.resolve_location") as resolve:
        resolve.return_value = MagicMock(label="78758", postal_code="78758")
        with patch("deals.cli.aggregate_deals", return_value=sample):
            result = runner.invoke(app, ["near", "78758", "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert len(payload) == 1
    assert payload[0]["title"] == "Test"