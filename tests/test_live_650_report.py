"""Measures added in scripts/live_650_report.py."""

import pandas as pd
import pytest

from scripts import live_650_report as rep


def test_trade_stats():
    got = rep.trade_stats(pd.Series([300.0, 100.0, -50.0, 0.0]))
    assert got == {"count": 4, "win": 50.0, "avg_won": 200.0, "avg_lost": -25.0, "factor": 8.0}


def test_per_year_uses_calendar_time():
    assert rep.per_year(pd.Series([400.0]), 100.0, 730.5)[0] == pytest.approx(100)


def test_spans_and_holding_periods():
    assert rep.spans("2026-12-11") == {"2026 so far": "2026-01-01", "Last 12 months": "2025-12-12", "Last 2 years": "2024-12-12",
                                       "Last 3 years": "2023-12-12", "Last 5 years": "2021-12-12"}
    days = pd.date_range("2020-01-31", periods=26, freq="ME")
    value = pd.Series([100.0] * 12 + [200.0] * 12 + [400.0, 50.0], index=days)
    assert rep.held_for(value, 1).round(6).tolist() == [100.0] * 13 + [-75.0]
    assert rep.held_for(value, 2).round(6).tolist() == [100.0, pytest.approx(-29.289322)]


def test_only_the_ten_year_report_uses_the_live_minimum_purchase(monkeypatch):
    from src.config import load_config
    assert rep.d650.MIN_BUY == {}
    monkeypatch.setattr(rep.d650, "MIN_BUY", {})
    monkeypatch.setattr(rep.mm, "CFG", load_config(env_path="no-such.env"))
    monkeypatch.setattr(rep, "init_10yr", lambda: None)
    rep.init_report()
    assert rep.d650.MIN_BUY == {"650": 5_000.0}  # not the older Nifty 500 list
