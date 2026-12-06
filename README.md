# deals

CLI for food and retail deals near a US location. Each listing shows price, store, catch (flyer terms and promos), and expiry when the source provides it.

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
deals near 78758 --no-national
```

Deal listings go to **stdout** (tables or JSON). Errors and fetch progress go to **stderr**, so you can pipe JSON:

```bash
deals near 78758 --json | jq length
```

`--no-national` skips RSS-style nationwide feeds and keeps local weekly-ad sources only (Flipp today). National feeds arrive in PR3; the flag is already wired.

## Sources (v1)

| Source | Scope | Notes |
|--------|-------|--------|
| [Flipp](https://flipp.com) weekly ads | Local (ZIP) | Grocery and retail flyer items via public web endpoints used by the Flipp site. Personal use; see [Flipp Terms of Use](https://corp.flipp.com/terms-of-use/). |

More sources (RSS deal blogs, national feeds) plug in through the provider registry. Set `DEALS_SOURCES` to a comma-separated list of source ids (default: `flipp`).

## MCP

A thin MCP wrapper can expose `deals_near(location)` with the same output as the CLI. Not bundled yet.

## Development

```bash
uv sync --group dev
uv run pytest
```