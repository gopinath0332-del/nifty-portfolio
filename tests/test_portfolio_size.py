"""Refresh days and decision rule of scripts/test_portfolio_size.py."""

import pandas as pd

from scripts import test_portfolio_size as ps


def test_nth_day_needs_12_months_of_history_and_enough_trading_days():
    days = pd.bdate_range("2024-01-01", "2024-03-05")
    assert [str(d.date()) for d in ps.nth_days(days, 3, pd.Timestamp("2022-06-01"))] == ["2024-01-03", "2024-02-05", "2024-03-05"]
    assert [str(d.date()) for d in ps.nth_days(days, 4, pd.Timestamp("2022-06-01"))] == ["2024-01-04", "2024-02-06"]
    assert [str(d.date()) for d in ps.nth_days(days, 3, pd.Timestamp("2023-02-01"))] == ["2024-02-05", "2024-03-05"]


def results(without_ten: float, days_won: int) -> pd.DataFrame:
    """10 stocks is the best size; it wins `days_won` days and ends at `without_ten` without the best stocks."""
    rows = []
    for kind in ("main", "without"):
        for day in ps.DAYS:
            for size, end in ((9, 3.0), (10, 4.0 if day <= days_won else 1.0), (11, 3.0), (20, 2.0)):
                if kind == "without" and size == 10:
                    end = without_ten
                rows.append({"kind": kind, "day": day, "size": size, "end": end, "banned": None, "draw": None,
                             **{p: end for p in ps.PERIODS}})
    return pd.DataFrame(rows)


def test_a_size_must_pass_every_check():
    best, checks = ps.judge(results(without_ten=2.5, days_won=14))
    assert best == 10 and all(checks.values())
    assert list(ps.judge(results(without_ten=2.5, days_won=13))[1].values()) == [True, False, True, True]
    assert list(ps.judge(results(without_ten=1.5, days_won=14))[1].values()) == [True, True, True, False]
