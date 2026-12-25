"""Signals of the weekly CCI rule (scripts/test_weekly_cci.py)."""

import numpy as np
import pandas as pd
import pytest

from scripts import test_weekly_cci as wc


def series(*values):
    return pd.Series(values, index=pd.date_range("2024-01-07", periods=len(values), freq="W-SUN"), dtype=float)


def test_cci_by_hand():
    days = pd.to_datetime(["2024-01-01", "2024-01-05", "2024-01-08", "2024-01-15"])  # two days in the first week
    d = pd.DataFrame({"high": [11.0, 12.0, 14.0, 20.0], "low": [9.0, 10.0, 12.0, 16.0], "close": [10.0, 9.0, 13.0, 18.0]}, index=days)
    cci = wc.weekly_cci(d, 3)  # typical prices 10, 13, 18: mean 41/3, mean absolute deviation 26/9
    assert cci.isna().tolist() == [True, True, False]
    assert cci.iloc[-1] == pytest.approx((18 - 41 / 3) / (0.015 * 26 / 9))
    assert cci.index[-1] == pd.Timestamp("2024-01-21")


def test_sell_needs_a_recovery_first():
    cci = series(-90, -160, -120, -155, -90, 50, -101, -160)
    assert wc.buy_signals(cci).tolist() == [False, True, False, True, False, False, False, True]
    assert wc.holding(cci, wc.IDEA).tolist() == [False, True, True, True, True, True, False, True]
    assert wc.holding(cci, wc.USUAL).tolist() == [False, True, True, True, False, False, False, True]


def test_buy_and_sell_signal_in_one_week_keeps_the_holding():
    assert wc.holding(series(-90, -160, -50, -170, -160), wc.IDEA).tolist() == [False, True, True, True, True]


def test_traded_after_the_week_and_sold_when_trading_stops():
    days = pd.bdate_range("2024-01-08", "2024-01-26")
    state = series(np.nan, 1, 1)  # known on Sunday the 14th
    assert list(days[wc.on_days(state, days, days[-1])]) == list(pd.bdate_range("2024-01-15", "2024-01-26"))
    assert days[wc.on_days(state, days, pd.Timestamp("2024-01-18"))][-1] == pd.Timestamp("2024-01-18")
