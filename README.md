# deals

Python toolkit and CLI for deal discovery. Commands are thin wrappers over **pipelines** (orchestration), **providers** (RSS and other sources), and shared **models**.

## Setup

```bash
uv sync
uv run deals --help
```

## Commands

| Command | Pipeline | Summary |
|---------|----------|---------|
| `deals near <location>` | `pipeline.nearby` | Feed posts matched to OpenStreetMap shops near a US ZIP or place |

```bash
deals near 78758
deals near "Austin, TX" --limit 20 --json
```

Listings go to stdout. Errors and progress go to stderr.

## Layout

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

Add a command: add `cli/commands/<name>.py` with a `register(app)` function, call it from `cli/commands/__init__.py`, and add a pipeline under `pipeline/` when orchestration differs from existing flows.

Library embedders can call pipelines directly (`pipeline.nearby.run_nearby_matched_deals`) or use aliases in `compat.py`.

## Configuration

| Variable | Role |
|----------|------|
| `DEALS_SOURCES` | Comma-separated provider ids (default `doc_deals,slickdeals_fp`) |

## Development

```bash
uv sync --group dev
uv run pytest
```