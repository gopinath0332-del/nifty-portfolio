"""Which stocks count as hard to sell (scripts/test_circuit_filter.py)."""

import pandas as pd

from scripts import test_circuit_filter as cf

DAYS = pd.bdate_range("2024-01-01", periods=200)


def test_series_is_the_one_of_the_last_trade_before_the_day():
    series = pd.DataFrame({"MOVED": "EQ", "PAUSED": "BE", "BAD": "BZ"}, index=DAYS)
    series.loc[DAYS[10]:, "MOVED"] = "BE"
    series.loc[DAYS[5]:, "PAUSED"] = None  # no trades since
    be = cf.last_series_is_be(series)
    assert not be.at[DAYS[10], "MOVED"] and be.at[DAYS[11], "MOVED"]  # not known before the first BE day's open
    assert be.at[DAYS[20], "PAUSED"] and be.at[DAYS[20], "BAD"]


def test_locked_days_use_only_the_window_before_the_day(monkeypatch):
    low = pd.DataFrame({"A": 9.0, "B": 9.0}, index=DAYS)
    high = low + 1
    high.loc[DAYS[10:15], "A"] = 9.0  # 5 one-price days
    high.loc[DAYS[10:14], "B"] = 9.0  # 4
    locked = cf.locked_days(high, low)
    assert list(locked["A"].loc[[DAYS[14], DAYS[15], DAYS[136], DAYS[137]]]) == [4, 5, 5, 4]

    monkeypatch.setattr(cf, "LOCKED", locked)
    monkeypatch.setattr(cf, "BE", pd.DataFrame({"A": False, "B": True}, index=DAYS))
    names = (cf.LIVE, "no BE", "no locked", "neither", "no locked, 3 days", "no locked, 10 days", cf.SELLS_TOO)
    assert [cf.flagged(n, DAYS[20]) for n in names] == [set(), {"B"}, {"A"}, {"A", "B"}, {"A", "B"}, set(), {"A", "B"}]


def test_opening_at_the_limit():
    before, opens = pd.DataFrame({"UP": [100.0], "FREE": [100.0], "DOWN": [100.0]}), pd.DataFrame({"UP": [105.0], "FREE": [103.0], "DOWN": [95.0]})
    assert cf.at_limit(opens, opens, before, 1).iloc[0].tolist() == [True, False, False]
    assert cf.at_limit(opens, opens, before, -1).iloc[0].tolist() == [False, False, True]
    assert not cf.at_limit(opens, opens + 1, before, 1).any(axis=None)  # traded higher later
