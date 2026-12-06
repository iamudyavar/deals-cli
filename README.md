# deals

CLI for deals at stores near a US location. Resolves the area, lists nearby shops (OpenStreetMap), then pulls Doctor of Credit and Slickdeals RSS posts that name those merchants.

## Setup

```bash
uv sync
uv run deals near 78758
```

## Usage

```bash
deals near 78758
deals near "Austin, TX"
deals near 78758 --limit 20
deals near 78758 --json
deals near 78758 --json | jq length
```

Listings go to stdout. Errors and progress go to stderr.

## Sources

| Step | Source |
|------|--------|
| Store list | [OpenStreetMap](https://www.openstreetmap.org/) via Overpass |
| Deal posts | `doc_deals`, `slickdeals_fp` RSS feeds |

`DEALS_SOURCES` controls feed ids (default: `doc_deals,slickdeals_fp`).

## Development

```bash
uv sync --group dev
uv run pytest
```