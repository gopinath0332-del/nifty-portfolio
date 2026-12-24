"""The weekly market filter and the gold holding (scripts/test_regime_filter.py)."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from scripts import test_monthly_momentum as mm
from scripts import test_regime_filter as rf
from src.config import ChargesConfig, TaxConfig
from src.tax import CapitalGainsTaxBook

TAX = TaxConfig(enabled=True, regimes=[{"effective_from": "2018-04-01", "stcg_pct": 20.0, "ltcg_pct": 12.5, "ltcg_exemption": 125000.0}])


def test_a_weekly_signal_is_used_only_after_the_week_has_closed():
    days = pd.bdate_range("2024-01-01", periods=60)
    close = pd.Series(100.0 + np.arange(60), index=days)
    close.iloc[42:] = 50.0  # Wednesday of the ninth week
    off = rf.in_sell_state(pd.DataFrame({"high": close + 1, "low": close - 1, "close": close}), days, 1, 2.5)
    assert days[42].day_name() == "Wednesday"
    assert not off.iloc[:45].any() and off.iloc[45] and days[45].day_name() == "Monday"


def test_buying_back_at_once_or_at_the_next_check():
    days = pd.bdate_range("2024-01-01", periods=10)
    off = pd.Series([0, 0, 1, 1, 0, 0, 0, 0, 0, 0], index=days).astype(bool)
    checks = [days[1], days[7]]
    assert rf.buy_back_days(off, checks) == [days[4]]
    late = rf.until_next_check(off, checks)
    assert list(late) == [False, False, *[True] * 5, *[False] * 3] and rf.buy_back_days(late, checks) == [days[7]]


def test_a_far_off_gold_open_is_replaced_by_the_close():
    gold = pd.DataFrame({"open": [100.0, 110.0, 110.0], "close": [100.0, 100.0, 111.0]})
    assert list(rf.gold_fill(gold)) == [100.0, 100.0, 110.0]  # the last is a real gap: the close confirms it


def run(gold: bool, part: float = 1.0) -> dict:
    """A is bought on day 0, sold on day 2, not bought at the check on day 3, and bought back on day 6. The tax year ends before day 4."""
    days = pd.DatetimeIndex(["2024-03-26", "2024-03-27", "2024-03-28", "2024-03-29", "2024-04-01", "2024-04-02", "2024-04-03", "2024-04-04"])
    px = pd.DataFrame({"A": [100.0, 100, 120, 60, 60, 60, 60, 66]}, index=days)
    off = pd.Series([0, 0, 1, 1, 1, 1, 0, 0], index=days).astype(bool)
    charges = ChargesConfig(enabled=True, dp_charge_per_sell=15.0)
    more = {"park": pd.DataFrame({"on": off, "fill": 10.0, "close": 10.0}).assign(fill=[10, 10, 10, 10, 10, 11, 12, 12.0], close=[10, 10, 10, 10, 10.5, 11, 12, 12.0]),
            "park_charges": dataclasses.replace(charges, stt_pct=0.0), "park_tax": 30.0, "park_part": part} if gold else {}
    return mm.simulate(px, px, {d: ["A"] for d in (days[0], days[3], days[6])}, 100_000.0, charges, TAX, slots=1, sell_below=1,
                       weak=pd.DataFrame({"A": off}), weak_daily=True, **more) | {"days": days, "tax_cfg": TAX}


@pytest.mark.parametrize("gold", [False, True])
def test_everything_is_sold_and_bought_back_on_the_signal_days(gold):
    r = run(gold)
    assert [(t["bought"], t["sold"]) for t in r["closed"]] == [(r["days"][0], r["days"][2])]
    assert [t["bought"] for t in r["still_held"]] == [r["days"][6]]
    assert not r["holdings"][r["days"][3]]  # the monthly check buys nothing


def test_gold_money_adds_up():
    r = run(True)
    d, t = r["days"], r["park_trades"]
    assert [x["day"] for x in t] == [d[2], d[4], d[6]] and sum(x["qty"] for x in t) == 0  # bought, part sold for tax, rest sold
    assert (r["curve"]["cash"].iloc[:-1] >= 0).all()  # the last day also pays the tax still due
    assert r["park"][3][0] == t[0]["qty"] * 10 and r["park"][6][0] == 0
    gains = [x["gain"] for x in t if x["gain"] is not None]
    assert sum(gains) == pytest.approx(sum(-x["qty"] * x["price"] - x["fee"] for x in t))
    pnl = r["closed"][0]["pnl"] + r["still_held"][0]["pnl"] + sum(gains)
    assert r["curve"]["equity"].iloc[-1] == pytest.approx(100_000 + pnl - r["tax"])


def test_half_in_gold_leaves_the_rest_as_cash():
    r = run(True, 0.5)
    d, t = r["days"], r["park_trades"]
    assert [x["day"] for x in t] == [d[2], d[6]]  # the April tax comes from the cash half
    cash = r["curve"].at[d[2], "cash"]
    assert t[0]["qty"] * 10 == pytest.approx(cash, rel=0.005)
    pnl = r["closed"][0]["pnl"] + r["still_held"][0]["pnl"] + t[1]["gain"]
    assert r["curve"]["equity"].iloc[-1] == pytest.approx(100_000 + pnl - r["tax"])


def test_gold_is_taxed_at_its_own_rate_and_shares_losses():
    book = CapitalGainsTaxBook(TAX)
    book.record(pd.Timestamp("2024-08-01"), "ST", 1000.0)
    book.record(pd.Timestamp("2024-08-01"), "ST", 1000.0, 30.0)
    book.record(pd.Timestamp("2024-08-01"), "ST", -400.0)
    assert book.preview_fy(2024, [(pd.Timestamp("2024-08-02"), "ST", 100.0)]).tax == pytest.approx((600 * 0.3 + 1100 * 0.2) * 1.04)
    assert book.settle_fy(2024).tax == pytest.approx((600 * 0.3 + 1000 * 0.2) * 1.04)
