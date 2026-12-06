# deals

CLI for food and retail deals near a US location. Each listing shows price, store, catch, and expiry when the source provides it.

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
deals near 78758 --json | jq length
```

Listings go to stdout. Errors go to stderr.

## Sources

| Source | Scope | Notes |
|--------|-------|--------|
| [Flipp](https://flipp.com) weekly ads | Local (ZIP) | Public web endpoints used by the Flipp site. Personal use; see [Flipp Terms of Use](https://corp.flipp.com/terms-of-use/). |

`DEALS_SOURCES` is a comma-separated list of provider ids (default: `flipp`).

## Development

```bash
uv sync --group dev
uv run pytest
```