"""Pass mark of scripts/test_universe.py."""

import pandas as pd

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr


def results(idea: float, dear: float) -> pd.DataFrame:
    """Every run ends at 100 for the live list, at `idea` for the 650, and at `dear` for the 650 with high slippage."""
    keys = [("main", d, ex.DP, -1) for d in vr.DATES]
    keys += [(k, uni.DATE, float(dp), -1) for k in ("main", "without") for dp in mm.DP if k == "without" or float(dp) != ex.DP]
    keys += [("thinned", uni.DATE, ex.DP, i) for i in range(vr.DRAWS)]
    rows = [(*key, name, slip, end) for key in keys for name, slip, end in
            ((uni.LIVE, 0.1, 100), (uni.LIVE, uni.HIGH_SLIPPAGE, 1), (uni.IDEA, 0.1, idea), (uni.IDEA, uni.HIGH_SLIPPAGE, dear))]
    df = pd.DataFrame(rows, columns=["kind", "day", "dp", "draw", "name", "slip", "end"])
    return df.assign(**{p: df["end"] for p in ex.PERIODS})


def test_high_slippage_is_compared_with_the_live_list_at_normal_slippage():
    assert all(uni.checks(results(120, 110), uni.IDEA).values())
    assert list(uni.checks(results(120, 90), uni.IDEA).values()) == [True] * 5 + [False]
    assert not any(uni.checks(results(90, 80), uni.IDEA).values())


def test_checks_can_use_another_live_list_and_slippage():
    df = results(110, 90).replace({"name": {uni.LIVE: "other"}})
    assert not all(uni.checks(df, uni.IDEA, "other").values())  # 90 against 100
    assert all(uni.checks(df, uni.IDEA, "other", uni.HIGH_SLIPPAGE).values())  # 90 against 1
