"""The v1 screener, ported from ``options.py``.

Behavior matches v1 with these fixes:

* Prices use the mid (bid/ask), with ``last`` only as a fallback. v1 used
  ``lastPrice``, which can be stale.
* Quotes that fail the data-layer quality filters (zero bid, crossed or wide
  market, mid below intrinsic) are dropped before selection. Turn this off with
  ``quote_filter=False``, for example to look at a chain after hours.
* The put spread is a real bear put spread: buy the higher strike, sell the
  lower one. v1 bought the lower strike, which is a credit bull put spread,
  and reported a negative cost.
* A debit spread whose debit is not strictly between 0 and the width is
  rejected, since that only comes from bad quotes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

import pandas as pd

from delta.data.quality import quote_ok
from delta.data.source import DataSource, mid

Right = Literal["C", "P"]


@dataclass(frozen=True)
class SingleCandidate:
    underlying: str
    expiry: date
    right: Right
    strike: float
    price: float
    vendor_iv: float


@dataclass(frozen=True)
class SpreadCandidate:
    underlying: str
    expiry: date
    right: Right
    long_strike: float
    short_strike: float
    net_debit: float
    max_profit: float
    max_loss: float


def filter_strikes(
    chain: pd.DataFrame,
    spot: float,
    right: Right,
    max_strike_diff: float = 5.0,
    min_open_interest: int = 100,
    quote_filter: bool = True,
) -> pd.DataFrame:
    """Out-of-the-money contracts within ``max_strike_diff`` of spot, with enough OI.

    Same rule as v1 ``filter_options``, plus the quote-quality filter when
    ``quote_filter`` is on. Output is sorted by strike, ascending.
    """
    if quote_filter:
        chain = chain[quote_ok(chain, spot)]
    side = chain[chain["right"] == right]
    if right == "C":
        band = (side["strike"] > spot) & (side["strike"] <= spot + max_strike_diff)
    else:
        band = (side["strike"] < spot) & (side["strike"] >= spot - max_strike_diff)
    out = side[band & (side["open_interest"] >= min_open_interest)]
    return out.sort_values("strike")


def vertical_spread(
    filtered: pd.DataFrame, underlying: str, expiry: date, right: Right
) -> SpreadCandidate | None:
    """Debit vertical from the two strikes nearest the money.

    Calls: buy the lower strike, sell the next one up (bull call spread).
    Puts: buy the higher strike, sell the next one down (bear put spread).
    """
    if len(filtered) < 2:
        return None
    priced = filtered.assign(price=mid(filtered))
    if right == "C":
        long_leg, short_leg = priced.iloc[0], priced.iloc[1]
    else:
        long_leg, short_leg = priced.iloc[-1], priced.iloc[-2]
    width = abs(float(short_leg["strike"]) - float(long_leg["strike"]))
    debit = float(long_leg["price"]) - float(short_leg["price"])
    if not 0 < debit < width:
        return None
    return SpreadCandidate(
        underlying=underlying,
        expiry=expiry,
        right=right,
        long_strike=float(long_leg["strike"]),
        short_strike=float(short_leg["strike"]),
        net_debit=debit,
        max_profit=width - debit,
        max_loss=debit,
    )


def lowest_iv(filtered: pd.DataFrame, underlying: str, expiry: date) -> SingleCandidate | None:
    """The contract with the lowest vendor IV (v1 ``select_option``)."""
    if filtered.empty:
        return None
    row = filtered.assign(price=mid(filtered)).sort_values("vendor_iv").iloc[0]
    return SingleCandidate(
        underlying=underlying,
        expiry=expiry,
        right=row["right"],
        strike=float(row["strike"]),
        price=float(row["price"]),
        vendor_iv=float(row["vendor_iv"]),
    )


def screen_single(
    source: DataSource,
    underlying: str,
    right: Right,
    max_strike_diff: float = 5.0,
    min_open_interest: int = 100,
    quote_filter: bool = True,
) -> SingleCandidate | None:
    """Lowest-IV contract across every expiry (v1 single-option recommendation)."""
    spot = source.spot(underlying)
    best: SingleCandidate | None = None
    for expiry in source.expiries(underlying):
        filtered = filter_strikes(
            source.chain(underlying, expiry),
            spot,
            right,
            max_strike_diff,
            min_open_interest,
            quote_filter,
        )
        cand = lowest_iv(filtered, underlying, expiry)
        if cand is not None and (best is None or cand.vendor_iv < best.vendor_iv):
            best = cand
    return best


def screen_spread(
    source: DataSource,
    underlying: str,
    right: Right,
    max_strike_diff: float = 5.0,
    min_open_interest: int = 100,
    quote_filter: bool = True,
) -> SpreadCandidate | None:
    """First expiry with two qualifying strikes (v1 spread recommendation)."""
    spot = source.spot(underlying)
    for expiry in source.expiries(underlying):
        filtered = filter_strikes(
            source.chain(underlying, expiry),
            spot,
            right,
            max_strike_diff,
            min_open_interest,
            quote_filter,
        )
        cand = vertical_spread(filtered, underlying, expiry, right)
        if cand is not None:
            return cand
    return None
