from __future__ import annotations

from datetime import datetime

from rich.console import Console
from rich.table import Table

from deals.models import Deal, DealScope


def _expires_label(when: datetime | None) -> str:
    if when is None:
        return "expiry unknown"
    local = when.astimezone()
    return local.strftime("%a %b %-d, %Y %-I:%M %p %Z")


def _print_one_deal(deal: Deal, out: Console) -> None:
    table = Table(show_header=False, box=None, pad_edge=False, padding=(0, 1))
    table.add_column(style="bold")
    table.add_column()

    price_bits = []
    if deal.price:
        price_bits.append(deal.price)
    if deal.was_price:
        price_bits.append(f"[dim]was {deal.was_price}[/]")
    price_line = " · ".join(price_bits) if price_bits else "see store"

    scope_note = ""
    if deal.scope != DealScope.LOCAL:
        scope_note = f" · {deal.scope.value}"

    table.add_row(deal.category.value, f"{deal.title}[dim]{scope_note}[/]")
    table.add_row("store", deal.merchant)
    table.add_row("price", price_line)
    table.add_row("expires", _expires_label(deal.expires_at))
    if deal.url:
        table.add_row("link", deal.url)
    for i, catch in enumerate(deal.catches):
        label = "catch" if i == 0 else ""
        table.add_row(label, f"[dim]{catch}[/]")
    out.print(table)
    out.print()


def print_deals(deals: list[Deal], *, location_label: str, console: Console | None = None) -> None:
    out = console or Console()
    if not deals:
        out.print(f"[yellow]No deals found for {location_label}.[/]")
        return

    local = [d for d in deals if d.scope == DealScope.LOCAL]
    national = [d for d in deals if d.scope != DealScope.LOCAL]

    out.print(f"[bold]Deals for {location_label}[/] ({len(deals)} shown)\n")

    if local:
        out.print(f"[bold underline]Near you[/] ({len(local)})\n")
        for deal in local:
            _print_one_deal(deal, out)

    if national:
        out.print(f"[bold underline]Nationwide[/] ({len(national)})\n")
        for deal in national:
            _print_one_deal(deal, out)