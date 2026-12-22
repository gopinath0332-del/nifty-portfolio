"""Joining older candles and the measures in scripts/live_strategy_report.py."""

import numpy as np
import pandas as pd
import pytest

from scripts import live_strategy_report as rep
from scripts.extend_daily_history import join


def candles(days, closes):
    return pd.DataFrame({"date": [f"{d} 00:00:00+05:30" for d in days], "close": closes})


def test_join_puts_older_days_first_and_keeps_the_newer_file():
    old = candles(["2018-12-31", "2019-01-01", "2019-01-02"], [10.0, 11.0, 12.0])
    new = candles(["2019-01-01", "2019-01-02", "2019-01-03"], [11.0, 12.01, 13.0])
    got = join(old, new)
    assert list(got["close"]) == [10.0, 11.0, 12.01, 13.0] and list(got.columns) == ["date", "close"]


def test_join_refuses_prices_adjusted_differently_or_without_a_shared_day():
    new = candles(["2019-01-01", "2019-01-02"], [11.0, 12.0])
    assert join(candles(["2018-12-31", "2019-01-01"], [20.0, 22.0]), new) is None
    assert join(candles(["2018-12-31"], [10.0]), new) is None


def test_beta_return_and_fall():
    days = pd.bdate_range("2019-01-01", periods=300)
    m = np.random.default_rng(1).normal(0.0005, 0.01, 299)
    market = pd.Series(np.concatenate([[1.0], (1 + m).cumprod()]), days)
    double = pd.Series(np.concatenate([[1.0], (1 + 2 * m).cumprod()]), days)
    s = rep.stats(double, market)
    assert s["beta"] == pytest.approx(2) and rep.stats(market, market)["beta"] == pytest.approx(1)
    years = (days[-1] - days[0]).days / 365.25
    assert (1 + s["cagr"] / 100) ** years == pytest.approx(1 + s["total"] / 100) == pytest.approx(double.iloc[-1])


def test_period_starts_from_the_value_before_it():
    c = pd.Series([1.0, 2.0, 3.0, 4.0], pd.to_datetime(["2020-02-18", "2020-02-19", "2020-02-20", "2020-02-21"]))
    assert list(rep.period(c, "2020-02-20", "2020-02-20")) == [2.0, 3.0]


@pytest.mark.parametrize("volatility, fall, rating", [(9, -9, "Low"), (12, -5, "Moderate"), (9, -25, "Moderately high"), (22, -38, "High"), (12, -45, "Very high"), (26, -5, "Very high")])
def test_risk_rating_takes_the_worse_score(volatility, fall, rating):
    assert rep.risk_rating(volatility, fall) == rating


def test_deepest_falls_are_separate_and_know_when_the_peak_was_regained():
    c = pd.Series([100.0, 80, 90, 101, 95, 110, 55], pd.bdate_range("2020-01-01", periods=7))
    got = rep.deepest_falls(c)
    assert [(round(f), back is None) for *_, back, f in got] == [(-50, True), (-20, False), (-6, False)]
