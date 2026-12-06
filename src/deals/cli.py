from __future__ import annotations

import sys

import typer
from rich.console import Console

from deals.display import print_deals
from deals.location import resolve_location
from deals.output import serialize_deals_json
from deals.providers.registry import aggregate_deals

app = typer.Typer(
    name="deals",
    help="Food and retail deals near a location, with catches and expiry.",
    no_args_is_help=True,
)
stderr = Console(stderr=True)
stdout = Console(file=sys.stdout, stderr=False)


@app.callback()
def _root() -> None:
    """Food and retail deals near you."""


@app.command()
def near(
    location: str = typer.Argument(..., help="US ZIP or place, e.g. 78758 or Austin, TX"),
    limit: int = typer.Option(40, "--limit", "-n", min=1, max=100, help="Max deals to show"),
    json_output: bool = typer.Option(False, "--json", help="Print deals as JSON on stdout"),
    no_national: bool = typer.Option(
        False,
        "--no-national",
        help="Skip national/online feed sources; local flyer deals only",
    ),
) -> None:
    """List current deals near LOCATION."""
    try:
        ctx = resolve_location(location)
    except ValueError as exc:
        stderr.print(f"[red]Location error:[/] {exc}")
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        stderr.print(f"[red]Could not resolve location:[/] {exc}")
        raise typer.Exit(code=1) from exc

    include_national = not no_national

    try:
        deals = aggregate_deals(
            ctx,
            limit=limit,
            include_national=include_national,
            progress_console=stderr if not json_output else None,
        )
    except ValueError as exc:
        stderr.print(f"[red]Configuration error:[/] {exc}")
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        stderr.print(f"[red]Failed to fetch deals:[/] {exc}")
        raise typer.Exit(code=1) from exc

    if json_output:
        sys.stdout.write(serialize_deals_json(deals))
        return

    print_deals(deals, location_label=ctx.label, console=stdout)


def main() -> None:
    app()


if __name__ == "__main__":
    main()