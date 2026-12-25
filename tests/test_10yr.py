"""The ten-year comparison of the Nifty 500 and the 650 stocks (scripts/test_10yr.py) and its data (scripts/build_10yr_data.py)."""

import pandas as pd
import pytest

from scripts import build_10yr_data as data
from scripts import test_10yr as ten


def test_official_list_takes_over_from_the_standin():
    columns = ["current_symbol", "start", "end"]
    standin = pd.DataFrame([("OLD", "2016-10-01", "2018-04-01"), ("BOTH", "2020-10-01", "9999"), ("LATE", "2021-10-01", "9999")], columns=columns)
    official = pd.DataFrame([("BOTH", "2021-06-12", "9999"), ("NEW", "2021-06-12", "2022-03-31"), ("GONE", "2021-06-12", "2021-06-20")], columns=columns)
    d = ten.spliced(standin, official)
    on = lambda day: set(d.loc[(d["start"] <= day) & (day < d["end"]), "current_symbol"])
    assert on("2017-01-01") == {"OLD"}
    assert on("2021-06-30") == {"BOTH"}
    assert on("2021-07-01") == {"BOTH", "NEW"}
    assert on("2022-04-01") == {"BOTH"}


def test_market_value_moves_with_the_price_and_guesses_the_rest():
    days = [f"{d:%Y-%m-%d}" for d in pd.bdate_range("2019-01-01", periods=60)]
    closes = pd.DataFrame({"A": 10.0, "B": 10.0, "GONE": 5.0}, index=days)
    closes.loc["2019-02-01":, "A"] = 20.0  # doubles after the file's day
    turnover = pd.DataFrame({"A": 1.0, "B": 1.0, "GONE": 2.0}, index=days)
    known = {"2019-01-31": pd.Series({"A": 100.0, "B": 100.0}), "2019-03-20": pd.Series({"A": 9999.0, "B": 9999.0})}
    value, guessed = data.market_values(closes, turnover, known, "2019-02-15")
    window = closes.loc[:"2019-02-14", "A"]
    assert value["A"] == pytest.approx(100 * window.mean() / 10)  # the later file is not used
    assert value["B"] == pytest.approx(100)
    assert guessed == {"GONE"}
    assert value["GONE"] == pytest.approx(2 * (value["A"] + value["B"]) / 2)


def test_pick_leaves_out_members_and_thin_stocks():
    value, traded = pd.Series({"BIG": 9.0, "MEMBER": 8.0, "THIN": 7.0, "SMALL": 1.0}), pd.Series({"BIG": 5.0, "MEMBER": 9.0, "THIN": 0.1, "SMALL": 4.0})
    assert data.pick("value", value, traded, set(value.index), {"MEMBER"}) == ["BIG", "THIN", "SMALL"]
    assert data.pick("value, 3 most traded", value, traded, set(value.index), {"MEMBER"}) == ["BIG", "SMALL"]
    assert data.pick("turnover", value, traded, {"SMALL", "THIN"}, set()) == ["SMALL", "THIN"]


def test_verdict_needs_all_conditions():
    good, bad = {"a": True, "b": True}, {"a": True, "b": False}
    assert ten.verdict(good, 28, 90, 22, 1.0) == "650 CONFIRMED"
    assert ten.verdict(good, 28, 90, 28, 1.2).startswith("UNDECIDED")  # the stand-in flatters
    assert ten.verdict(good, 28, 90, 21, 1.0).startswith("UNDECIDED")
    assert ten.verdict(bad, 25, 80, 28, 1.0).startswith("UNDECIDED")
    assert ten.verdict(bad, 6, 20, 28, 1.0) == "THE NIFTY 500 IS BETTER"
    assert ten.verdict(bad, 6, 21, 28, 1.0).startswith("UNDECIDED")


def test_newer_days_are_added_on_the_old_price_level():
    candles = lambda days, prices: pd.DataFrame({"date": days, **{k: prices for k in ("open", "high", "low", "close")}, "volume": 100.0})
    old = candles(["2026-12-09", "2026-12-10", "2026-12-11"], [100.0, 110.0, 120.0])
    new = candles(["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"], [50.0, 55.0, 60.0, 66.0])  # 1:1 bonus since
    add = data.newer_days(old, new)
    assert add[["date", "close", "volume"]].values.tolist() == [["2026-12-14", 132.0, 50.0]]
    with pytest.raises(ValueError):
        data.newer_days(old, new.assign(close=[50.0, 70.0, 60.0, 66.0]))
