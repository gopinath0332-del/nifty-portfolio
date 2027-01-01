"""Selling a stock that doubled, on the monthly momentum simulator (scripts/test_double_exit.py)."""

import pandas as pd
import pytest

from scripts import test_double_exit as de
from scripts import test_monthly_momentum as mm
from src.config import ChargesConfig, TaxConfig

DAYS = pd.bdate_range("2024-01-01", periods=8)


def run(closes, checks, rule=de.DOUBLE):
    """One place. A is always the best stock, B the next one."""
    frame = lambda v: pd.DataFrame({"A": v, "B": 100.0}, index=DAYS)
    return mm.simulate(frame(100.0), frame(closes), {DAYS[c]: ["A", "B"] for c in (0, *checks)}, 100_000.0, ChargesConfig(enabled=False),
                       TaxConfig(), slots=1, sell_below=1 if len(checks) > 1 else 2, **de.rules(rule))


def test_sells_at_the_next_open_and_keeps_the_cash_until_the_check():
    r = run([100.0, 199.9, 200.0, 150.0, 100.0, 100.0, 100.0, 100.0], [5])
    assert [(t["symbol"], t["sold"]) for t in r["closed"]] == [("A", DAYS[3])]
    assert r["curve"]["cash"].iloc[4] == pytest.approx(100_000)
    assert [(t["symbol"], t["bought"]) for t in r["still_held"]] == [("B", DAYS[5])]


def test_a_little_less_than_double_is_kept():
    assert not run([100.0] + [199.9] * 7, [5])["closed"]
    assert not run([100.0] + [300.0] * 7, [5], de.be.LIVE)["closed"]


def test_can_be_bought_again_at_the_second_check_only():
    closes = [100.0, 200.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
    r = run(closes, [4, 6])  # with a cutoff of 1, only A may be bought
    assert [t["bought"] for t in r["still_held"]] == [DAYS[6]]
    assert [t["bought"] for t in run(closes, [4, 6], "+100%, back at once")["still_held"]] == [DAYS[4]]


def test_doubling_just_before_a_check_is_replaced_the_same_day():
    for rule in (de.DOUBLE, "+100%, monthly"):
        r = run([100.0, 100.0, 200.0, 100.0, 100.0, 100.0, 100.0, 100.0], [3], rule)
        assert [(t["symbol"], t["sold"]) for t in r["closed"]] == [("A", DAYS[3])]
        assert [(t["symbol"], t["bought"]) for t in r["still_held"]] == [("B", DAYS[3])]


def test_monthly_rule_does_nothing_between_checks():
    assert not run([100.0, 200.0, 200.0, 100.0, 100.0, 100.0, 100.0, 100.0], [5], "+100%, monthly")["closed"]
