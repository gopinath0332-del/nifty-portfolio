"""The stand-in for the 250 companies below the Nifty 500 and Microcap 250 (scripts/build_next250.py)."""

import pandas as pd

from scripts import build_next250 as nxt


def frame(**columns):
    days = [f"{d:%Y-%m-%d}" for d in pd.bdate_range(end="2021-07-02", periods=150)]
    return pd.DataFrame(columns, index=days)


def test_ranked_by_earlier_turnover_only():
    turnover = frame(BIG=9.0, MID=5.0, SMALL=1.0, LATER=2.0, NEW=8.0, INDEX=20.0)
    turnover.loc["2021-07-01":, "LATER"] = 1000.0  # on and after the 1st: not known yet
    turnover.loc[:"2021-03-31", "NEW"] = None  # listed too recently: under 90% of the days
    assert nxt.next_most_traded(turnover, "2021-07-01", {"INDEX", "NOT_TRADED"}, size=3) == ["BIG", "MID", "LATER"]


def test_bz_is_the_last_series_before_the_month():
    series = frame(BACK="BZ", FELL="EQ", LATER="EQ")
    series.loc["2021-06-29":, "BACK"] = "EQ"
    series.loc["2021-06-29", "FELL"] = "BZ"
    series.loc["2021-06-30":, "FELL"] = None  # suspended after that
    series.loc["2021-07-01":, "LATER"] = "BZ"
    assert nxt.bz(series, "2021-07-01") == {"FELL"}


def test_leaving_and_coming_back_gives_two_spells():
    d = nxt.spells({"2021-07-01": ["A", "B"], "2021-08-01": ["B"], "2021-09-01": ["A", "B"]})
    got = [tuple(None if pd.isna(x) else x for x in r) for r in d[["current_symbol", "start", "end"]].itertuples(index=False)]
    assert got == [("A", "2021-07-01", "2021-08-01"), ("A", "2021-09-01", None), ("B", "2021-07-01", None)]


def test_compare_counts_missing_days_and_different_moves():
    nse = pd.DataFrame({"date": ["2021-01-01", "2021-01-04", "2021-01-05", "2021-01-06"], "close": [10.0, 11.0, 11.0, 12.0]})
    kite = pd.DataFrame({"date": ["2021-01-01 00:00:00+05:30", "2021-01-04 00:00:00+05:30", "2021-01-05 00:00:00+05:30"], "close": [5.0, 5.5, 6.0]})
    assert nxt.compare(kite, nse) == (0.75, 1)  # half the price is fine (a split), a different daily change is not
