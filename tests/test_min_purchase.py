"""The minimum purchase size on the monthly momentum simulator (scripts/test_min_purchase.py)."""

import pandas as pd

from scripts import test_min_purchase as mp
from scripts import test_monthly_momentum as mm
from src.config import ChargesConfig, TaxConfig

DAYS = pd.bdate_range("2024-01-01", periods=3)


def bought(rule, capital=1_000.0, **prices):
    """Two places of half the money each."""
    frame = pd.DataFrame(prices, index=DAYS)
    r = mm.simulate(frame, frame, {DAYS[0]: list(prices)}, capital, ChargesConfig(enabled=False), TaxConfig(), slots=2, sell_below=3, **mp.rules(rule))
    return {t["symbol"]: t["cost"] for t in r["still_held"]}


def test_a_small_purchase_is_replaced_by_the_next_rank():
    assert bought(mp.be.LIVE, A=300.0, B=100.0) == {"A": 300.0, "B": 500.0}
    assert bought("70%", A=300.0, B=100.0) == {"B": 500.0}
    assert bought("60%", A=300.0, B=100.0) == {"A": 300.0, "B": 500.0}  # exactly the minimum is enough


def test_minimum_in_rupees_does_not_grow_with_the_portfolio():
    assert bought("₹500", A=300.0, B=100.0) == {"B": 500.0}
    assert bought("₹500", capital=10_000.0, A=300.0, B=100.0) == {"A": 4_800.0, "B": 5_000.0}
