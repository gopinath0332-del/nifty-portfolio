"""Date logic of scripts/test_earnings_reaction.py: nothing may be known early."""

import numpy as np
import pandas as pd
import pytest

from scripts import test_earnings_reaction as er

# Trading days: Mon 1 - Fri 5 Jan 2024, then Mon 8 - Fri 12 without Wed 10 (holiday)
DATES = pd.bdate_range("2024-01-01", "2024-01-12").drop(pd.Timestamp("2024-01-10"))


@pytest.mark.parametrize("meeting, pre, react", [
    ("2024-01-03", "2024-01-02", "2024-01-04"),  # weekday
    ("2024-01-06", "2024-01-05", "2024-01-08"),  # Saturday
    ("2024-01-05", "2024-01-04", "2024-01-08"),  # Friday: reaction is Monday
    ("2024-01-10", "2024-01-09", "2024-01-11"),  # weekday holiday
])
def test_event_days(meeting, pre, react):
    a, b = er.event_days(DATES, pd.Timestamp(meeting))
    assert (DATES[a], DATES[b]) == (pd.Timestamp(pre), pd.Timestamp(react))


def test_merge_meetings_keeps_latest_notice_and_separate_quarters():
    n = pd.DataFrame([
        ("A", "2025-02-18", "2024-12-13"), ("A", "2025-02-17", "2024-12-26"),  # moved one day earlier
        ("A", "2025-05-10", "2025-05-01"),
        ("B", "2024-07-22", "2024-07-16"), ("B", "2024-08-13", "2024-08-08"),  # two quarters, 22 days apart
    ], columns=["symbol", "meeting", "broadcast"])
    n[["meeting", "broadcast"]] = n[["meeting", "broadcast"]].apply(pd.to_datetime)
    out = er.merge_meetings(n).sort_values(["symbol", "meeting"])
    assert [(s, str(m.date())) for s, m in zip(out.symbol, out.meeting)] == [
        ("A", "2025-02-17"), ("A", "2025-05-10"), ("B", "2024-07-22"), ("B", "2024-08-13")]


def test_rank_uses_only_earlier_events_within_90_days(monkeypatch):
    monkeypatch.setattr(er, "MIN_POOL", 2)
    days = pd.Series(pd.to_datetime(["2024-01-01", "2024-03-01", "2024-03-02", "2024-04-10", "2024-04-10", "2024-04-11"]))
    surprise = pd.Series([99.0, 1.0, 2.0, 3.0, 50.0, 100.0])
    fifths = er.rank_fifths(days, surprise)
    # 10 Apr: the 99.0 is over 90 days old and the same-day 50.0 does not count, so 3.0 beats everything
    assert fifths.iloc[:2].isna().all()
    assert fifths.iloc[3] == 5
    before = fifths.iloc[3]
    surprise.iloc[5] = -100.0  # a later event cannot change an earlier rank
    assert er.rank_fifths(days, surprise).iloc[3] == before


def test_excess_return_window_and_bad_jump():
    px = pd.DataFrame({"open": [100.0, 110, 120], "close": [105.0, 115, 132]})
    idx = pd.DataFrame({"open": [100.0, 100, 100], "close": [100.0, 100, 105]})
    assert er.excess_return("X", px, idx, 1, 2) == pytest.approx((132 / 110 - 105 / 100) * 100)
    assert er.excess_return("X", px, idx, 1, 3) is None  # window runs past the data
    px.loc[1, "open"] = np.nan
    assert er.excess_return("X", px, idx, 1, 2) is None
    day = pd.Timestamp("2025-04-07")
    assert er.hits_bad_jump("SIEMENS", day - pd.Timedelta(days=1), day)
    assert not er.hits_bad_jump("SIEMENS", day, day + pd.Timedelta(days=9))


def test_verdict():
    assert er.verdict(1.2, 2.0, 0.1) == "PASS"
    assert er.verdict(1.2, 1.5, 0.1) == "COULD BE LUCK"
    assert er.verdict(0.9, 3.0, 0.1) == "FAIL"
    assert er.verdict(1.2, 3.0, -0.1) == "FAIL"
