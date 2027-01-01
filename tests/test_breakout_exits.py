"""Exits of the breakout strategy on the monthly momentum simulator (scripts/test_breakout_exits.py)."""

import pandas as pd
import pytest

from scripts import test_breakout_exits as be
from scripts import test_monthly_momentum as mm
from src.config import ChargesConfig, TaxConfig

DAYS = pd.bdate_range("2024-01-01", periods=6)


def run(closes, **more):
    frame = lambda v: pd.DataFrame({"A": v, "B": 100.0}, index=DAYS)
    return mm.simulate(frame(100.0), frame(closes), {DAYS[0]: ["A", "B"]}, 100_000.0, ChargesConfig(enabled=False), TaxConfig(), slots=2, **more)


def test_loss_cut_waits_for_its_days_then_sells_at_the_next_open():
    r = run([100.0, 99.0, 99.0, 99.0, 99.0, 99.0], loss_days=3)  # third day held is DAYS[3], sold on the next one
    assert [(t["symbol"], t["sold"], t["stopped"]) for t in r["closed"]] == [("A", DAYS[4], True)]
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(50_000)  # waits for the next check


def test_loss_cut_only_sells_below_the_purchase_price():
    assert not run([100.0, 99.0, 99.0, 100.0, 101.0, 100.0], loss_days=3)["closed"]
    assert [t["sold"] for t in run([100.0, 99.0, 99.0, 101.0, 99.0, 99.0], loss_days=3)["closed"]] == [DAYS[5]]
    assert not run([100.0, 50.0, 50.0, 50.0, 50.0, 50.0])["closed"]  # live has no such exit


def test_live_with_the_same_cash_is_read_off_between_the_controls():
    rows = [(be.LIVE, 0.0, -50.0), ("live, 10% cash", 10.0, -46.0), ("live, 20% cash", 20.0, -40.0), (be.EMA, 15.0, -30.0)]
    dates = pd.DataFrame([{"name": n, "day": 21, "cash": c, "dd": d} for n, c, d in rows])
    assert be.same_cash(dates, be.EMA, "dd")[21] == pytest.approx(-43.0)
