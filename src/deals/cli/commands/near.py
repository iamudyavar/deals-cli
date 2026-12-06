from __future__ import annotations

import sys

import typer
from rich.console import Console

from deals.display import print_deals
from deals.location import resolve_location
from deals.output import serialize_deals_json
from deals.pipeline.nearby import run_nearby_matched_deals

COMMAND_NAME = "near"

stderr = Console(stderr=True)
stdout = Console(file=sys.stdout, stderr=False)


def register(app: typer.Typer) -> None:
    @app.command(
        COMMAND_NAME,
        help="Match community feed posts to shops near a US ZIP or place.",
    )
    def near(
        location: str = typer.Argument(..., help="US ZIP or place, e.g. 78758 or Austin, TX"),
        limit: int = typer.Option(40, "--limit", "-n", min=1, max=100, help="Max deals to show"),
        json_output: bool = typer.Option(False, "--json", help="Print deals as JSON on stdout"),
    ) -> None:
        """Resolve LOCATION, discover nearby stores, list matching feed deals."""
        try:
            ctx = resolve_location(location)
        except ValueError as exc:
            stderr.print(f"[red]Location error:[/] {exc}")
            raise typer.Exit(code=1) from exc
        except Exception as exc:
            stderr.print(f"[red]Could not resolve location:[/] {exc}")
            raise typer.Exit(code=1) from exc

        try:
            result = run_nearby_matched_deals(
                ctx,
                limit=limit,
                progress_console=stderr if not json_output else None,
            )
        except ValueError as exc:
            stderr.print(f"[red]Configuration error:[/] {exc}")
            raise typer.Exit(code=1) from exc
        except Exception as exc:
            stderr.print(f"[red]Failed to fetch deals:[/] {exc}")
            raise typer.Exit(code=1) from exc

        if not json_output:
            stderr.print(
                f"[dim]{result.nearby_store_count} stores near {ctx.label}; "
                f"{len(result.deals)} matching deals.[/]"
            )

        if json_output:
            sys.stdout.write(serialize_deals_json(result.deals))
            return

        print_deals(result.deals, location_label=ctx.label, console=stdout)