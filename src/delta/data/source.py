"""The ``DataSource`` interface and the normalized chain schema.

Every vendor returns chains in the same column layout, so the screener and
(later) the backtest never see vendor-specific names.
"""

from __future__ import annotations

from datetime import date
from typing import Protocol

import pandas as pd

# Subset of the spec's snapshot schema that a live yfinance chain can fill.
CHAIN_COLUMNS: tuple[str, ...] = (
    "underlying",
    "contract_symbol",
    "expiry",
    "strike",
    "right",
    "bid",
    "ask",
    "last",
    "volume",
    "open_interest",
    "vendor_iv",
)


class DataSource(Protocol):
    """A vendor that can return a spot price and option chains."""

    def spot(self, underlying: str) -> float: ...

    def expiries(self, underlying: str) -> list[date]: ...

    def chain(self, underlying: str, expiry: date) -> pd.DataFrame:
        """Return calls and puts for one expiry, with columns ``CHAIN_COLUMNS``."""
        ...


def mid(chain: pd.DataFrame) -> pd.Series:
    """Mid price, falling back to ``last`` when bid/ask are missing or crossed."""
    valid = (chain["bid"] > 0) & (chain["ask"] > chain["bid"])
    quoted = (chain["bid"] + chain["ask"]) / 2
    return quoted.where(valid, chain["last"])
