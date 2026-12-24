"""A fixed share of the portfolio in gold (scripts/test_gold_share.py) and the tax on a gold ETF."""

import dataclasses

import pandas as pd
import pytest

from scripts import test_gold_share as gs
from scripts import test_monthly_momentum as mm
from src.config import ChargesConfig, TaxConfig
from src.tax import CapitalGainsTaxBook, gold_etf_tax

REGIMES = [{"effective_from": "2018-04-01", "stcg_pct": 15.0, "ltcg_pct": 10.0, "ltcg_exemption": 100000.0},
           {"effective_from": "2024-07-23", "stcg_pct": 20.0, "ltcg_pct": 12.5, "ltcg_exemption": 125000.0}]
TAX = TaxConfig(enabled=True, regimes=REGIMES)
DAY = pd.Timestamp


@pytest.mark.parametrize("bought, sold, expected", [
    ("2021-07-21", "2024-01-22", ("ST", 30.0)),  # 30 months, 36 were needed
    ("2020-01-21", "2024-01-22", ("LT", 20.0)),
    ("2022-01-21", "2025-01-21", ("LT", 12.5)),  # 12 months are enough from 23 July 2024
    ("2023-04-03", "2025-01-21", ("ST", 30.0)),  # bought from April 2023: slab, however long
    ("2023-04-03", "2025-04-01", ("LT", 12.5)),  # until April 2025
    ("2026-01-21", "2026-12-11", ("ST", 30.0))])
def test_gold_tax_by_dates(bought, sold, expected):
    assert gold_etf_tax(DAY(bought), DAY(sold), 30.0) == expected


def test_long_term_gold_has_no_exemption_but_takes_losses_first():
    book = CapitalGainsTaxBook(TAX)
    book.record(DAY("2025-08-01"), "LT", 125_000.0)
    book.record(DAY("2025-08-01"), "LT", 10_000.0, 12.5)
    assert book.preview_fy(2025).tax == pytest.approx(10_000 * 0.125 * 1.04)
    book.record(DAY("2025-08-01"), "ST", -4_000.0)
    assert book.settle_fy(2025).tax == pytest.approx(6_000 * 0.125 * 1.04)


def test_reset_days():
    checks = [DAY(d) for d in ("2021-07-21", "2021-08-23", "2022-01-21", "2022-07-21", "2023-01-23")]
    assert gs.resets(checks, "January") == {checks[0], checks[2], checks[4]}
    assert gs.resets(checks, "July") == {checks[0], checks[3]} and gs.resets(checks, "never") == {checks[0]}


def test_worst_fall_within_each_period():
    e = pd.Series([100.0, 80, 90, 72], index=pd.to_datetime(["2024-01-01", "2024-06-01", "2025-01-01", "2025-06-01"]))
    f = gs.falls(e)
    assert f["dd 2021-2024"] == pytest.approx(-20) and f["dd 2025-2026"] == pytest.approx(-20) and f["over_20"] == 25


@pytest.mark.parametrize("stock, gold", [(150.0, 10.0), (100.0, 20.0)])  # stocks ran ahead, or gold did
def test_the_share_is_restored_and_the_money_adds_up(stock, gold):
    days = pd.DatetimeIndex(["2021-07-21", "2021-08-23", "2022-01-21", "2022-01-24"])
    px = pd.DataFrame({"A": [100.0, 100, stock, stock], "B": [200.0, 200, stock * 2, stock * 2]}, index=days)
    fund = pd.DataFrame({"fill": [10.0, 10, gold, gold], "close": [10.0, 10, gold, gold]}, index=days)
    charges = ChargesConfig(enabled=True, dp_charge_per_sell=15.0)
    r = mm.simulate(px, px, {d: ["A", "B"] for d in days[:3]}, 1_000_000.0, charges, TAX, slots=2, sell_below=2, park=fund,
                    park_charges=dataclasses.replace(charges, stt_pct=0.0), park_tax=30.0, park_share=0.3, park_resets=frozenset({days[0], days[2]}))
    weight = [g / e for (g, _), e in zip(r["park"], r["curve"]["equity"])]
    assert weight[0] == pytest.approx(0.3, abs=0.001) and weight[2] == pytest.approx(0.3, abs=0.002)
    assert (r["curve"]["cash"].iloc[:-1] >= 0).all() and len(r["park_trades"]) == 2
    value, cost = r["park"][-1]
    pnl = sum(t["pnl"] for t in r["still_held"]) + sum(t["gain"] or 0 for t in r["park_trades"]) + value - cost
    assert r["curve"]["equity"].iloc[-1] == pytest.approx(1_000_000 + pnl - r["tax"])
    assert r["tax_if_sold"] > 0
