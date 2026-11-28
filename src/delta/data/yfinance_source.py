"""Live chains from yfinance (today only; no point-in-time history)."""

from __future__ import annotations

from datetime import date

import pandas as pd

from delta.data.source import CHAIN_COLUMNS

_RENAME = {
    "contractSymbol": "contract_symbol",
    "lastPrice": "last",
    "openInterest": "open_interest",
    "impliedVolatility": "vendor_iv",
}


class YFinanceSource:
    """``DataSource`` backed by yfinance. Kept as the live-screener fallback."""

    def __init__(self) -> None:
        import yfinance as yf  # imported lazily so tests never need the network

        self._yf = yf

    def spot(self, underlying: str) -> float:
        history = self._yf.Ticker(underlying).history(period="1d")
        if history.empty:
            raise ValueError(f"No price history for {underlying}")
        return float(history["Close"].iloc[-1])

    def expiries(self, underlying: str) -> list[date]:
        return [date.fromisoformat(e) for e in self._yf.Ticker(underlying).options]

    def chain(self, underlying: str, expiry: date) -> pd.DataFrame:
        raw = self._yf.Ticker(underlying).option_chain(expiry.isoformat())
        frames = []
        for right, df in (("C", raw.calls), ("P", raw.puts)):
            df = df.rename(columns=_RENAME).copy()
            df["right"] = right
            frames.append(df)
        out = pd.concat(frames, ignore_index=True)
        out["underlying"] = underlying
        out["expiry"] = expiry
        for col in ("bid", "ask", "last", "volume", "open_interest", "vendor_iv"):
            out[col] = pd.to_numeric(out.get(col), errors="coerce").fillna(0.0)
        return pd.DataFrame(out[list(CHAIN_COLUMNS)])
