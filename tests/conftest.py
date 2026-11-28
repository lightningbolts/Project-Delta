from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from delta.data.source import CHAIN_COLUMNS

EXP1 = date(2026, 12, 18)
EXP2 = date(2027, 1, 15)


def make_chain(underlying: str, expiry: date, rows: list[tuple]) -> pd.DataFrame:
    """rows: (right, strike, bid, ask, open_interest, vendor_iv)."""
    records = [
        {
            "underlying": underlying,
            "contract_symbol": f"{underlying}{expiry:%y%m%d}{r}{int(k * 1000):08d}",
            "expiry": expiry,
            "strike": k,
            "right": r,
            "bid": b,
            "ask": a,
            "last": (b + a) / 2,
            "volume": 10,
            "open_interest": oi,
            "vendor_iv": iv,
        }
        for r, k, b, a, oi, iv in rows
    ]
    return pd.DataFrame(records, columns=list(CHAIN_COLUMNS))


class FakeSource:
    """In-memory ``DataSource`` with spot 100."""

    def __init__(self) -> None:
        self.chains = {
            EXP1: make_chain(
                "XYZ",
                EXP1,
                [
                    ("C", 95, 6.0, 6.2, 500, 0.30),
                    ("C", 101, 2.0, 2.2, 500, 0.28),
                    ("C", 103, 1.0, 1.2, 500, 0.27),
                    ("C", 104, 0.6, 0.8, 50, 0.20),  # OI too low
                    ("C", 110, 0.1, 0.2, 500, 0.10),  # too far OTM
                    ("P", 97, 1.1, 1.3, 500, 0.31),
                    ("P", 99, 2.0, 2.2, 500, 0.30),
                    ("P", 105, 5.5, 5.7, 500, 0.29),  # ITM
                ],
            ),
            EXP2: make_chain(
                "XYZ",
                EXP2,
                [
                    ("C", 102, 3.0, 3.2, 500, 0.22),
                    ("P", 98, 2.5, 2.7, 500, 0.33),
                ],
            ),
        }

    def spot(self, underlying: str) -> float:
        return 100.0

    def expiries(self, underlying: str) -> list[date]:
        return list(self.chains)

    def chain(self, underlying: str, expiry: date) -> pd.DataFrame:
        return self.chains[expiry]


@pytest.fixture
def source() -> FakeSource:
    return FakeSource()
