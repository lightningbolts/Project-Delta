from __future__ import annotations

from delta.data.quality import chain_is_usable, quote_ok
from tests.conftest import EXP1, make_chain


def test_quote_filters():
    chain = make_chain(
        "XYZ",
        EXP1,
        [
            ("C", 100, 2.0, 2.2, 1, 0.3),  # good
            ("C", 100, 0.0, 0.2, 1, 0.3),  # bid = 0
            ("C", 100, 2.0, 2.0, 1, 0.3),  # ask <= bid
            ("C", 100, 1.0, 3.0, 1, 0.3),  # spread 100% of mid
            ("C", 90, 5.0, 5.2, 1, 0.3),  # mid below intrinsic 10
            ("P", 110, 10.0, 10.4, 1, 0.3),  # ITM put at intrinsic, good
        ],
    )
    assert quote_ok(chain, 100.0).tolist() == [True, False, False, False, False, True]


def test_chain_skipped_when_over_20pct_fail():
    good = [("C", 100, 2.0, 2.2, 1, 0.3)] * 4
    assert chain_is_usable(make_chain("XYZ", EXP1, [*good, ("C", 100, 0, 1, 1, 0.3)]), 100.0)
    bad = [*good, ("C", 100, 0, 1, 1, 0.3), ("C", 100, 0, 1, 1, 0.3)]
    assert not chain_is_usable(make_chain("XYZ", EXP1, bad), 100.0)
    assert not chain_is_usable(make_chain("XYZ", EXP1, []), 100.0)
