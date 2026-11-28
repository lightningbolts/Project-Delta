"""Pydantic config models. A bad key stops the run with a clear error."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class V1ScreenConfig(_Strict):
    """Config for the ported v1 screener (``configs/screen_v1.yaml``)."""

    name: str
    universe: list[str] = Field(min_length=1)
    vendor: Literal["yfinance"] = "yfinance"
    strategy: Literal["single", "spread"] = "single"
    right: Literal["C", "P"] = "C"
    max_strike_diff: float = Field(default=5.0, gt=0)
    min_open_interest: int = Field(default=100, ge=0)
    quote_filter: bool = True  # drop bad quotes; set false to inspect a chain after hours


def load_screen_config(path: Path) -> V1ScreenConfig:
    with path.open() as f:
        raw = yaml.safe_load(f)
    return V1ScreenConfig.model_validate(raw)
