from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from delta.screen.v1 import vertical_spread
from tests.conftest import EXP1, make_chain

price = st.floats(min_value=0.05, max_value=20, allow_nan=False)


@given(
    k1=st.integers(80, 120),
    width=st.integers(1, 10),
    p_near=price,
    p_far=price,
    right=st.sampled_from(["C", "P"]),
)
def test_debit_vertical_profit_plus_loss_is_width(k1, width, p_near, p_far, right):
    k2 = k1 + width
    rows = [(right, k1, p_near, p_near + 0.1, 500, 0.3), (right, k2, p_far, p_far + 0.1, 500, 0.3)]
    s = vertical_spread(make_chain("XYZ", EXP1, rows), "XYZ", EXP1, right)
    long_mid, short_mid = (p_near, p_far) if right == "C" else (p_far, p_near)
    debit = long_mid - short_mid
    if not 0 < debit < width:
        assert s is None  # bad quotes never produce a candidate
        return
    assert s is not None
    assert 0 < s.max_loss < width
    assert abs(s.max_profit + s.max_loss - width) < 1e-9
    # Long leg is always the one nearer the money.
    assert s.long_strike == (k1 if right == "C" else k2)
