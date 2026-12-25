"""Stop-loss and risk-based sizes (scripts/test_risk_sizing.py and the simulator they run on)."""

import pandas as pd
import pytest

from scripts import test_monthly_momentum as mm
from scripts import test_risk_sizing as rk
from src.config import ChargesConfig, TaxConfig

FREE, NAMES, DAYS = ChargesConfig(enabled=False), [f"S{i}" for i in range(1, 7)], pd.bdate_range("2024-01-01", periods=5)


def frame(value):
    return pd.DataFrame(value, index=DAYS, columns=NAMES)


def run(opens, closes, checks=(0,), gap=0.08, **more):
    gap = gap if isinstance(gap, pd.DataFrame) else frame(gap)
    return mm.simulate(opens, closes, {DAYS[i]: NAMES for i in checks}, 100_000.0, FREE, TaxConfig(), stop_gap=gap, **more)


def bought(r):
    return {t["symbol"]: t["qty"] for t in r["still_held"]}


def test_atr_uses_only_the_days_before():
    high, low, close = (pd.DataFrame({"A": v}) for v in ([11.0, 12.0, 20.0, 99.0], [9.0, 11.0, 18.0, 1.0], [10.0, 11.0, 20.0, 50.0]))
    got = rk.atr_share(high, low, close, days=2)["A"]  # true ranges: 2 (no close before), 2, 20 - 11 = 9
    assert got.iloc[2] == pytest.approx(2 / 11) and got.iloc[3] == pytest.approx(5.5 / 20)


def test_size_from_risk_and_no_crumbs_with_the_last_cash():
    r = run(frame(100.0), frame(100.0), risk=0.02)  # 2% / 8% = 25% each: four stocks use all the cash
    assert bought(r) == {s: 250 for s in NAMES[:4]}
    r = run(frame(100.0), frame(100.0), gap=0.05, risk=0.02)  # 40% each: the third gets the last 20%, which is half
    assert bought(r) == {"S1": 400, "S2": 400, "S3": 200}
    r = run(frame(100.0), frame(100.0), gap=0.045, risk=0.02)  # 44% each: the last 11% is too little
    assert bought(r) == {"S1": 444, "S2": 444}
    r = run(frame(100.0), frame(100.0), gap=0.05, risk=0.02, max_weight=0.15)
    assert list(bought(r).values()) == [150] * 6


def test_no_purchase_without_an_atr():
    gap = frame(0.08)
    gap["S1"] = float("nan")
    assert list(bought(run(frame(100.0), frame(100.0), gap=gap, risk=0.02))) == NAMES[1:5]


def test_stop_sells_at_the_next_open_and_loses_the_risk():
    opens, closes = frame(100.0), frame(100.0)
    closes.loc[DAYS[1]:, "S1"], closes.loc[DAYS[1]:, "S2"] = 91.9, 92.0  # the stop is 92: only a close below it counts
    opens.loc[DAYS[2]:, "S1"] = 92.0
    r = run(opens, closes, risk=0.02)
    assert [(t["symbol"], t["sold"], t["pnl"], t["stopped"]) for t in r["closed"]] == [("S1", DAYS[2], pytest.approx(-2_000), True)]
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(23_000)  # waits for the next check
    assert not run(opens, closes, risk=0.02, use_stop=False)["closed"]


def test_stop_on_a_check_day_is_not_bought_back_and_a_locked_day_waits():
    opens, closes = frame(100.0), frame(100.0)
    closes.loc[DAYS[1]:, "S1"] = 80.0
    r = run(opens, closes, checks=(0, 2), risk=0.02)
    assert [t["sold"] for t in r["closed"]] == [DAYS[2]] and set(bought(r)) == {"S2", "S3", "S4", "S5"}
    opens.loc[DAYS[2], "S1"] = float("nan")
    assert [t["sold"] for t in run(opens, closes, risk=0.02)["closed"]] == [DAYS[3]]


def test_equal_sizes_with_a_stop():
    assert list(bought(run(frame(100.0), frame(100.0), slots=5)).values()) == [200] * 5
