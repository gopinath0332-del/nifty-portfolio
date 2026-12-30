"""Which stocks count as too expensive, and when that is known (scripts/test_pe_filter.py)."""

import numpy as np
import pandas as pd
import pytest

from scripts import test_pe_filter as pf

DAYS = pd.bdate_range("2026-01-05", periods=8)


def test_only_files_before_the_check_count_and_a_split_day_is_ignored():
    pe = pd.DataFrame({"SPLIT": 20.0, "LATER": 30.0}, index=DAYS)
    pe.loc[DAYS[4], "SPLIT"] = 200.0  # NSE's error on the day of a 1:10 split
    pe.loc[DAYS[5]:, "LATER"] = 90.0
    assert pf.known_pe(pe, DAYS[5]).to_dict() == {"SPLIT": 20.0, "LATER": 30.0}
    with pytest.raises(AssertionError):
        pf.known_pe(pe, DAYS[-1] + pd.Timedelta(days=11))  # too old
    with pytest.raises(AssertionError):
        pf.known_pe(pe, DAYS[0])


def test_flagged_stocks():
    pe = pd.Series({**{f"S{i}": float(i) for i in range(1, 11)}, "LOSS": np.nan, "OUTSIDE": 999.0})
    eligible = set(pe.index) - {"OUTSIDE"}
    assert pf.flagged(pf.LIVE, pe, eligible) == set()
    assert pf.flagged(pf.RULE, pe, eligible) == pf.flagged(pf.SELLS_TOO, pe, eligible) == {"S9", "S10"}  # LOSS may be bought
    assert pf.flagged("no dear tenth", pe, eligible) == {"S10"}
    assert pf.flagged(pf.NO_CHEAP, pe, eligible) == {"S1", "S2"}
    assert pf.flagged(pf.NO_PE, pe, eligible | {"UNKNOWN"}) == {"LOSS", "UNKNOWN"}


def test_files_are_read_under_the_latest_symbol(tmp_path):
    (tmp_path / "2026-01-05.csv").write_text("SYMBOL,SYMBOL P/E,ADJUSTED P/E\nOLD,10.0,12.0\nGAIN,3.2,\n")
    (tmp_path / "2026-01-06.csv").write_text("SYMBOL,SYMBOL P/E,ADJUSTED P/E\nNEW,11.0,13.0\nGAIN,3.2,\n")
    pe = pf.read_pe(tmp_path, {"OLD": [("2026-01-06", "NEW")]})
    assert pe["NEW"].tolist() == [12.0, 13.0] and pe["GAIN"].isna().all() and "OLD" not in pe


def test_a_flagged_holding_is_kept(monkeypatch):
    """The rule only blocks purchases: it must not reach the ranking, which decides the sales. SELLS_TOO does."""
    day, seen = DAYS[0], {}
    stocks = [f"S{i}" for i in range(1, 11)]
    turnover = pd.DataFrame(5.0, index=[day], columns=stocks)
    monkeypatch.setattr(pf.uni, "tradable", lambda: (turnover, turnover))
    monkeypatch.setattr(pf, "checks_of", lambda date: {day: (stocks, pd.Series(range(1, 11), stocks, dtype=float))})
    monkeypatch.setattr(pf.dated, "orders_and_blocked", lambda *a, too_small: seen.update(small=too_small[day]) or ({day: stocks}, {day: set()}))
    monkeypatch.setattr(pf.mm, "CLOSES", turnover)
    monkeypatch.setattr(pf.mm, "costs", lambda *a: None)
    monkeypatch.setattr(pf.mm, "CFG", type("C", (), {"capital": type("K", (), {"total_capital": 1}), "tax": None}))
    monkeypatch.setattr(pf.mm, "simulate", lambda *a, far, **k: seen.update(far=far[day]))
    pf.simulate(pf.RULE, 21, 0.0)
    assert seen == {"small": set(), "far": {"S9", "S10"}}
    pf.simulate(pf.SELLS_TOO, 21, 0.0)
    assert seen["small"] == {"S9", "S10"}
