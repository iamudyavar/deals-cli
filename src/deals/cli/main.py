from __future__ import annotations

import typer

from deals.cli.commands import register_commands

app = typer.Typer(
    name="deals",
    help="Deal discovery: pluggable commands over shared models and providers.",
    no_args_is_help=True,
)


@app.callback()
def _root() -> None:
    """Deal discovery commands."""


register_commands(app)


def main() -> None:
    app()