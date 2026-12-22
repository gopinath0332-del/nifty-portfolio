"""Neighbours and decision rule of scripts/test_size_and_cutoff.py."""

import pandas as pd

from scripts import test_portfolio_size as ps
from scripts import test_size_and_cutoff as grid


def test_neighbours_stay_inside_the_grid():
    assert set(grid.neighbours((20, 100))) == {(15, 100), (25, 100), (20, 75), (20, 125)}
    assert set(grid.neighbours((10, 30))) == {(12, 30), (10, 40)}
    assert set(grid.neighbours((40, 40))) == {(35, 40), (40, 50)}  # 40 / 30 cannot exist


def test_checks_compare_with_the_live_pair():
    rows = [{"kind": kind, "day": day, "draw": None, "size": n, "cutoff": c, "end": c, **{p: c for p in ps.PERIODS}}
            for kind in ("main", "without") for day in ps.DAYS for n, c in grid.PAIRS]
    df = pd.DataFrame(rows)
    assert all(grid.checks(df, (20, 100)).values())
    assert list(grid.checks(df, (20, 60)).values()) == [False, True, True, True]  # its neighbour is the live pair itself
    df.loc[(df["kind"] == "without") & (df["cutoff"] == 100), "end"] = 1
    assert list(grid.checks(df, (20, 100)).values()) == [True, True, True, False]
