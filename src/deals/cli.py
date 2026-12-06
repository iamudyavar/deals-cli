from __future__ import annotations

import typer
from rich.console import Console

from deals.display import print_deals
from deals.location import resolve_location
from deals.providers import fetch_deals_near

app = typer.Typer(
    name="deals",
    help="Food and retail deals near a location, with catches and expiry.",
    no_args_is_help=True,
)
console = Console(stderr=True)


@app.callback()
def _root() -> None:
    """Food and retail deals near you."""


@app.command()
def near(
    location: str = typer.Argument(..., help="US ZIP or place, e.g. 78758 or Austin, TX"),
    limit: int = typer.Option(40, "--limit", "-n", min=1, max=100, help="Max deals to show"),
) -> None:
    """List current flyer deals near LOCATION."""
    try:
        ctx = resolve_location(location)
    except ValueError as exc:
        console.print(f"[red]Location error:[/] {exc}")
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        console.print(f"[red]Could not resolve location:[/] {exc}")
        raise typer.Exit(code=1) from exc

    try:
        deals = fetch_deals_near(ctx, limit=limit)
    except ValueError as exc:
        console.print(f"[red]Configuration error:[/] {exc}")
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        console.print(f"[red]Failed to fetch deals:[/] {exc}")
        raise typer.Exit(code=1) from exc

    print_deals(deals, location_label=ctx.label, console=Console())


def main() -> None:
    app()


if __name__ == "__main__":
    main()