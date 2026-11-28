"""The ``delta`` command line."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from delta import __version__
from delta.config import V1ScreenConfig, load_screen_config
from delta.data.source import DataSource
from delta.screen.v1 import screen_single, screen_spread

app = typer.Typer(no_args_is_help=True, help="Delta v2: options research platform.")

DISCLAIMER = "Research output only. Not investment advice."


def _make_source(vendor: str) -> DataSource:
    if vendor == "yfinance":
        from delta.data.yfinance_source import YFinanceSource

        return YFinanceSource()
    raise typer.BadParameter(f"Unknown vendor: {vendor}")


def run_screen(cfg: V1ScreenConfig, source: DataSource) -> list[str]:
    """Run the v1 screener and return one line per underlying."""
    kind = "call" if cfg.right == "C" else "put"
    lines = []
    for ticker in cfg.universe:
        try:
            if cfg.strategy == "spread":
                s = screen_spread(
                    source,
                    ticker,
                    cfg.right,
                    cfg.max_strike_diff,
                    cfg.min_open_interest,
                    cfg.quote_filter,
                )
                lines.append(
                    f"{ticker}: no {kind} spread found"
                    if s is None
                    else f"{ticker} {s.expiry} {kind} spread: buy {s.long_strike:g}, "
                    f"sell {s.short_strike:g}, debit {s.net_debit:.2f}, "
                    f"max profit {s.max_profit:.2f}, max loss {s.max_loss:.2f}"
                )
            else:
                c = screen_single(
                    source,
                    ticker,
                    cfg.right,
                    cfg.max_strike_diff,
                    cfg.min_open_interest,
                    cfg.quote_filter,
                )
                lines.append(
                    f"{ticker}: no {kind} found"
                    if c is None
                    else f"{ticker} {c.expiry} {c.strike:g} {kind}: mid {c.price:.2f}, "
                    f"vendor IV {c.vendor_iv:.1%}"
                )
        except Exception as exc:  # one bad ticker must not stop the screen
            lines.append(f"{ticker}: error ({exc})")
    return lines


@app.command()
def screen(config: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """Run the live screener from a YAML config."""
    try:
        cfg = load_screen_config(config)
    except ValidationError as exc:
        typer.echo(f"Bad config {config}:\n{exc}", err=True)
        raise typer.Exit(code=2) from exc
    for line in run_screen(cfg, _make_source(cfg.vendor)):
        typer.echo(line)
    if cfg.quote_filter:
        typer.echo(
            "Quotes failing quality filters were dropped. "
            "Outside market hours this can empty the screen (set quote_filter: false)."
        )
    typer.echo(DISCLAIMER)


@app.command()
def version() -> None:
    """Print the Delta version."""
    typer.echo(__version__)


if __name__ == "__main__":
    app()
