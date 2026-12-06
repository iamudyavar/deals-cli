from __future__ import annotations

from datetime import datetime

from rich.console import Console
from rich.table import Table

from deals.models import Deal


def _expires_label(when: datetime | None) -> str:
    if when is None:
        return "expiry unknown"
    local = when.astimezone()
    return local.strftime("%a %b %-d, %Y %-I:%M %p %Z")


def print_deals(deals: list[Deal], *, location_label: str, console: Console | None = None) -> None:
    out = console or Console()
    if not deals:
        out.print(f"[yellow]No food or retail flyer deals found near {location_label}.[/]")
        return

    out.print(f"[bold]Deals near {location_label}[/] ({len(deals)} shown)\n")

    for deal in deals:
        table = Table(show_header=False, box=None, pad_edge=False, padding=(0, 1))
        table.add_column(style="bold")
        table.add_column()

        price_bits = []
        if deal.price:
            price_bits.append(deal.price)
        if deal.was_price:
            price_bits.append(f"[dim]was {deal.was_price}[/]")
        price_line = " · ".join(price_bits) if price_bits else "see store"

        table.add_row(deal.category.value, deal.title)
        table.add_row("store", deal.merchant)
        table.add_row("price", price_line)
        table.add_row("expires", _expires_label(deal.expires_at))
        for i, catch in enumerate(deal.catches):
            label = "catch" if i == 0 else ""
            table.add_row(label, f"[dim]{catch}[/]")
        out.print(table)
        out.print()