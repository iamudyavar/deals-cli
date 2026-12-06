# deals

A small CLI to help you find real-world deals: near your ZIP, at stores you care about, and (over time) other ways to search. It pulls community deal write-ups, matches them to shops in your area, and prints each offer with catches, links, and expiry when we can infer it.

**Today:** `deals near <location>` is the main command. **Coming:** merchant-focused flows like `deals at <store>` use the same pipelines and providers underneath.

## Quick start

```bash
uv sync
deals near 78758
deals near "Austin, TX" --limit 20
deals near 78758 --json | jq '.[0].title'
```

Listings go to **stdout**. Errors and progress go to **stderr**, so JSON pipes stay clean.

## Commands

| Command | What it does |
|---------|----------------|
| `deals near <location>` | Find feed posts that name stores near a US ZIP or city (OpenStreetMap + RSS) |

```bash
deals near 78758
deals near "Austin, TX" --limit 20 --json
```

Run `deals --help` and `deals near --help` for flags.

## How it works (short)

1. Geocode your location.  
2. List nearby shops from OpenStreetMap.  
3. Download deal posts from configured RSS sources.  
4. Keep posts that mention those shops, sort by category (food, retail, other), and show the best matches.

## Configuration

| Variable | Role |
|----------|------|
| `DEALS_SOURCES` | Comma-separated provider ids (default `doc_deals,slickdeals_fp`) |

## For contributors

The codebase is split so new commands stay small: CLI handlers in `cli/commands/`, orchestration in `pipeline/`, HTTP sources in `providers/`.

```
src/deals/
  cli/commands/     one module per `deals <name>` subcommand
  pipeline/         use-case orchestration (nearby matching today)
  providers/        registered deal sources + HTTP fetch
  matching/         join rules (feeds ↔ local context)
  stores.py         OpenStreetMap shop discovery
  location.py       geocoding
  merge.py          dedupe, sort, limit
  models.py         Deal
  display.py        Rich output
  extract.py        catches / expiry heuristics
```

To add a command: create `cli/commands/<name>.py` with `register(app)`, wire it in `cli/commands/__init__.py`, and add a pipeline if the flow is new. Library callers can use `pipeline.nearby.run_nearby_matched_deals` or aliases in `compat.py`.

## Development

```bash
uv sync --group dev
uv run pytest
```