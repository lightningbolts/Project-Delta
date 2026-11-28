"""Quote-quality filters from the Data layer section of the spec."""

from __future__ import annotations

import pandas as pd

MAX_SPREAD_OF_MID = 0.50
MAX_FAIL_SHARE = 0.20


def quote_ok(chain: pd.DataFrame, spot: float) -> pd.Series:
    """True for quotes that pass every filter.

    Drops a quote with bid = 0, ask <= bid, a spread wider than 50% of the mid,
    or a mid below American intrinsic value.
    """
    bid, ask = chain["bid"], chain["ask"]
    m = (bid + ask) / 2
    intrinsic = (spot - chain["strike"]).where(chain["right"] == "C", chain["strike"] - spot)
    intrinsic = intrinsic.clip(lower=0)
    return (
        (bid > 0)
        & (ask > bid)
        & ((ask - bid) <= MAX_SPREAD_OF_MID * m)
        & (m >= intrinsic)
    )


def chain_is_usable(chain: pd.DataFrame, spot: float) -> bool:
    """False when more than 20% of quotes fail, so the snapshot should be skipped."""
    if chain.empty:
        return False
    fail_share = 1 - quote_ok(chain, spot).mean()
    return bool(fail_share <= MAX_FAIL_SHARE)
