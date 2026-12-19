"""Score, timing and ranking logic of scripts/test_earnings_rank.py."""

import numpy as np
import pandas as pd
import pytest

from scripts import test_earnings_rank as er

DATES = pd.bdate_range("2024-01-01", periods=100)


def profits(values, basis="consolidated", start="2020Q1"):
    q = pd.period_range(start, periods=len(values), freq="Q")
    return pd.DataFrame({"symbol": "A", "quarter_end": q.end_time.normalize(), "basis": basis,
                         "published": q.end_time.normalize() + pd.Timedelta(days=30, hours=12), "net_profit": values})


def test_score_excludes_current_change_and_needs_six():
    vals = [10.0, 12, 9, 14, 15, 13, 17, 20, 21, 30, 90]
    out = er.surprise_scores(profits(vals))
    changes = np.array(vals[4:]) - np.array(vals[:-4])
    assert out["score"].iloc[:-1].isna().all()  # five earlier changes are not enough
    assert out["score"].iloc[-1] == pytest.approx(changes[-1] / changes[:-1].std(ddof=1))


def test_score_uses_one_basis_first_filing_and_calendar_quarters():
    vals = [10.0, 12, 9, 14, 15, 13, 17, 20, 21, 30, 90]
    base = er.surprise_scores(profits(vals))
    revised = profits([999.0] * 11).assign(published=lambda d: d["published"] + pd.Timedelta(days=200))
    other = profits([1.0] * 5, basis="standalone")
    pd.testing.assert_frame_equal(er.surprise_scores(pd.concat([profits(vals), revised, other])), base)
    gap = er.surprise_scores(profits(vals).drop(index=3))  # a missing quarter must not shift the yearly comparison
    assert np.isnan(gap["score"].iloc[-1])


@pytest.mark.parametrize("published, first", [
    ("2024-01-03 12:00", "2024-01-03"), ("2024-01-03 15:30", "2024-01-03"), ("2024-01-03 15:31", "2024-01-04"),
    ("2024-01-05 18:00", "2024-01-08"), ("2024-01-06 11:00", "2024-01-08"), ("2024-01-06 18:00", "2024-01-08"),
])
def test_first_day(published, first):
    assert DATES[er.first_day(DATES, pd.Timestamp(published))] == pd.Timestamp(first)


def test_daily_scores_expire_and_are_replaced():
    r = pd.DataFrame({"published": pd.to_datetime(["2024-01-01 16:00", "2024-04-01 10:00"]), "score": [2.0, np.nan]})
    s = er.daily_scores(DATES, r)
    assert np.isnan(s[0]) and (s[1:61] == 2.0).all() and np.isnan(s[61:]).all()
    r["published"] = pd.to_datetime(["2024-01-01 16:00", "2024-01-10 10:00"])
    assert np.isnan(er.daily_scores(DATES, r)[7:]).all()  # new results without a score end the old one


def test_earnings_rank_puts_positive_scores_first_and_keeps_order(monkeypatch):
    close = {"A": 120.0, "B": 105.0, "C": 103.0, "D": 130.0}
    dfs = {s: pd.DataFrame({"close": [c], "high_50_prev": [100.0], "rvol": [1.5], "is_stage_2": [True]}) for s, c in close.items()}
    score = {"A": np.nan, "B": 0.5, "C": 3.0, "D": -1.0}
    monkeypatch.setattr(er, "SCORES", {s: np.array([v]) for s, v in score.items()})

    def order(how):  # the engine's own formula
        out = er.ranked(dfs, how)
        return sorted(out, key=lambda s: -(out[s]["close"][0] - 100) * max(out[s]["rvol"][0], 0.1))
    assert order("production") == order("same") == ["D", "A", "B", "C"]
    assert order("earnings") == ["B", "C", "D", "A"]


def test_pick_respects_sector_cap():
    sector = {"H": "IT", "A": "IT", "B": "IT", "C": "Auto"}
    assert er.pick(["A", "B", "C"], 2, ["H"], sector, 2) == ["A", "C"]


def test_slippage_is_a_tenth_of_a_percent_per_side(monkeypatch):
    from src.charges import delivery_charges
    monkeypatch.setattr(er, "CFG", er.load_config(env_path=er.Path("no-such.env")))
    ch = er.make_bt("build", 15.34).charges_cfg
    for side in ("buy", "sell"):
        extra = delivery_charges(100000, side, ch).total - delivery_charges(100000, side, er.CFG.charges).total
        assert extra == pytest.approx(100)
