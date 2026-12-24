"""Measures added in scripts/live_650_report.py."""

import pandas as pd
import pytest

from scripts import live_650_report as rep


def test_trade_stats():
    got = rep.trade_stats(pd.Series([300.0, 100.0, -50.0, 0.0]))
    assert got == {"count": 4, "win": 50.0, "avg_won": 200.0, "avg_lost": -25.0, "factor": 8.0}


def test_per_year_uses_calendar_time():
    assert rep.per_year(pd.Series([400.0]), 100.0, 730.5)[0] == pytest.approx(100)
