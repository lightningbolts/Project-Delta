from __future__ import annotations

import pytest

from delta.screen.v1 import filter_strikes, screen_single, screen_spread
from tests.conftest import EXP1, EXP2


def test_filter_calls_keeps_otm_band_with_oi(source):
    out = filter_strikes(source.chain("XYZ", EXP1), 100.0, "C")
    assert out["strike"].tolist() == [101, 103]


def test_filter_puts_keeps_otm_band_with_oi(source):
    out = filter_strikes(source.chain("XYZ", EXP1), 100.0, "P")
    assert out["strike"].tolist() == [97, 99]


def test_single_picks_lowest_iv_across_expiries(source):
    c = screen_single(source, "XYZ", "C")
    assert c is not None
    assert (c.expiry, c.strike) == (EXP2, 102)
    assert c.price == pytest.approx(3.1)


def test_call_spread_is_bull_call_debit(source):
    s = screen_spread(source, "XYZ", "C")
    assert s is not None
    assert (s.expiry, s.long_strike, s.short_strike) == (EXP1, 101, 103)
    assert s.net_debit == pytest.approx(2.1 - 1.1)
    assert s.max_profit == pytest.approx(2.0 - 1.0)
    assert s.max_loss == pytest.approx(1.0)


def test_put_spread_is_bear_put_debit(source):
    s = screen_spread(source, "XYZ", "P")
    assert s is not None
    assert (s.long_strike, s.short_strike) == (99, 97)
    assert s.net_debit == pytest.approx(2.1 - 1.2)
    assert s.net_debit > 0
    assert s.max_profit + s.max_loss == pytest.approx(2.0)


def test_spread_none_when_too_few_strikes(source):
    assert screen_spread(source, "XYZ", "C", max_strike_diff=1.5) is None


def test_bad_quotes_dropped_unless_filter_off(source):
    chain = source.chain("XYZ", EXP1)
    # Stale after-hours quote on the 101 call: zero bid.
    chain.loc[(chain["right"] == "C") & (chain["strike"] == 101), ["bid", "ask"]] = 0.0
    assert filter_strikes(chain, 100.0, "C")["strike"].tolist() == [103]
    assert filter_strikes(chain, 100.0, "C", quote_filter=False)["strike"].tolist() == [101, 103]


def test_spread_rejected_when_debit_not_inside_width(source):
    chain = source.chain("XYZ", EXP1)
    # Long 101 call priced at the 103 call: zero debit.
    chain.loc[(chain["right"] == "C") & (chain["strike"] == 101), ["bid", "ask"]] = [1.0, 1.2]
    s = screen_spread(source, "XYZ", "C")
    # EXP1 is skipped, and EXP2 has only one call strike.
    assert s is None
