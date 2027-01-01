"""Selling a stock that is 45% down, on the monthly momentum simulator (scripts/test_wide_stop.py)."""

import pandas as pd
import pytest

from scripts import test_monthly_momentum as mm
from scripts import test_wide_stop as ws
from src.config import ChargesConfig, TaxConfig

DAYS = pd.bdate_range("2024-01-01", periods=8)


def run(monkeypatch, closes, check=5, rule=ws.STOP):
    """One place. A is always the best stock, B the next one."""
    frame = lambda v: pd.DataFrame({"A": v, "B": 100.0}, index=DAYS)
    monkeypatch.setattr(mm, "CLOSES", frame(closes))
    return mm.simulate(frame(100.0), frame(closes), {DAYS[c]: ["A", "B"] for c in (0, check)}, 100_000.0, ChargesConfig(enabled=False),
                       TaxConfig(), slots=1, sell_below=2, **ws.rules(rule))


def test_sells_at_the_next_open_and_keeps_the_cash_until_the_check(monkeypatch):
    r = run(monkeypatch, [100.0, 55.1, 54.9, 50.0, 50.0, 100.0, 100.0, 100.0])
    assert [(t["symbol"], t["sold"]) for t in r["closed"]] == [("A", DAYS[3])]
    assert r["curve"]["cash"].iloc[3:5].tolist() == pytest.approx([100_000] * 2)
    assert [(t["symbol"], t["bought"]) for t in r["still_held"]] == [("A", DAYS[5])]  # ranked first again at the next check


def test_a_smaller_fall_is_kept(monkeypatch):
    assert not run(monkeypatch, [100.0] + [55.1] * 7)["closed"]
    assert run(monkeypatch, [100.0] + [55.1] * 7, rule="-35%")["closed"]


def test_a_stop_just_before_a_check_is_replaced_the_same_day(monkeypatch):
    r = run(monkeypatch, [100.0, 100.0, 50.0, 50.0, 50.0, 50.0, 50.0, 50.0], check=3)
    assert [(t["symbol"], t["sold"]) for t in r["closed"]] == [("A", DAYS[3])]
    assert [(t["symbol"], t["bought"]) for t in r["still_held"]] == [("B", DAYS[3])]
