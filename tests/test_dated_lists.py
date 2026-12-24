"""Index membership and price adjustment used by scripts/test_dated_lists.py."""

import pandas as pd

from scripts import build_microcap_lists as micro
from scripts import fetch_delisted as fd
from scripts import test_dated_lists as dated
from scripts import test_monthly_momentum as mm


def test_a_spell_includes_its_first_day_but_not_its_last():
    spells = pd.DataFrame({"current_symbol": ["OLD", "NEW"], "start": ["2015-01-01", "2020-06-26"], "end": ["2020-06-26", "9999"]})
    assert dated.members(spells, pd.Timestamp("2020-06-25")) == {"OLD"}
    assert dated.members(spells, pd.Timestamp("2020-06-26")) == {"NEW"}


def test_a_stock_that_left_is_ranked_last_and_not_bought(monkeypatch):
    day = pd.Timestamp("2021-01-21")
    monkeypatch.setattr(mm, "DFS", dict.fromkeys(["A", "B", "C"]))
    monkeypatch.setattr(dated, "ranking", lambda date: {day: ["C", "B", "A"]})
    monkeypatch.setattr(dated, "GAPPED", pd.DataFrame({"A": [True], "B": [False], "C": [False]}, index=[day]))
    monkeypatch.setitem(dated.SPELLS, "Nifty 500", pd.DataFrame(
        {"current_symbol": ["A", "B", "C"], "start": ["2015-01-01"] * 3, "end": ["9999", "9999", "2020-06-26"]}))
    orders, blocked = dated.orders_and_blocked("Nifty 500", 21, set())
    assert orders[day] == ["B", "A", "C"]
    assert blocked[day] == {"A", "C"}  # A had a large gap, C has left
    orders, blocked = dated.orders_and_blocked("Nifty 500", 21, set(), too_small={day: {"B"}})
    assert orders[day] == ["A", "B", "C"] and blocked[day] == {"A", "B", "C"}


def test_microcap_changes_are_read_from_a_notice():
    text = """ These changes shall become effective from September 30, 2024 (close of September 27, 2024).
 1) Nifty 500
 The following company is being excluded:
     1   Big Ltd.     BIG
 o) Nifty Microcap 250
 The following companies are being excluded:
   Sr. No.   Company Name          Symbol
     1       Accelya Ltd.          ACCELYA
             A long name of a company
     2                             JCHAC
 The following companies are being included:
     1       M&M Two Ltd.*         M&MTWO
 p) Nifty Total Market
 The following company is being included:
     1       Other Ltd.            OTHER
"""
    assert micro.changes(text) == (["ACCELYA", "JCHAC"], ["M&MTWO"], "2024-09-30")


def test_split_and_bonus_wording(monkeypatch):
    acts = pd.DataFrame({"SYMBOL": ["X"] * 5, "SERIES": ["EQ"] * 5, "EX-DATE": ["29-Sep-2020", "01-Jul-2021", "01-Jul-2022", "03-Oct-2022", "03-Oct-2022"],
                         "PURPOSE": ["Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share", "Bonus 1:2",
                                     "Interim Dividend - Rs 1.50 Per Share", "Face Value Split From Rs 2 To Re 1", "Bonus 1:1"]})
    monkeypatch.setattr(pd, "read_csv", lambda *a, **k: acts)
    got = fd.factors("X")
    assert {k: round(v, 4) for k, v in got.items()} == {"2020-09-29": 0.2, "2021-07-01": 0.6667, "2022-10-03": 0.25}
