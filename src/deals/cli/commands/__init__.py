from __future__ import annotations

import typer

from deals.cli.commands.near import register as register_near


def register_commands(app: typer.Typer) -> None:
    """Attach all `deals <command>` handlers to the root Typer app."""
    register_near(app)