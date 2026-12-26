"""Buying more of stocks that went up (scripts/test_add_to_winners.py and the simulator it runs on)."""

import pandas as pd
import pytest

from scripts import test_add_to_winners as aw
from scripts import test_monthly_momentum as mm
from src.config import ChargesConfig, TaxConfig

FREE, NAMES, DAYS = ChargesConfig(enabled=False), [f"S{i}" for i in range(1, 7)], pd.bdate_range("2024-01-01", periods=6)
ADD = {"first": 0.5, "gain": 0.2, "size": 0.5, "times": 1}


def frame(value=100.0):
    return pd.DataFrame(value, index=DAYS, columns=NAMES)


def run(opens, closes, checks=(0, 2), orders=None, slots=4, charges=FREE, **more):
    orders = orders or {DAYS[i]: NAMES for i in checks}
    return mm.simulate(opens, closes, orders, 100_000.0, charges, TaxConfig(), slots=slots, sell_below=5, **more)


def adds(r, symbol="S1"):
    return [(t["day"], t["qty"]) for t in r["stock_trades"] if t["symbol"] == symbol][1:]


def risen(day=1, value=120.0):
    opens, closes = frame(), frame()
    closes.loc[DAYS[day]:, "S1"], opens.loc[DAYS[day + 1]:, "S1"] = value, value
    return opens, closes


def test_adds_at_the_next_check_after_the_close_reached_the_gain():
    r = run(*risen(), add=ADD)  # 125 shares each at first; worth 1,02,500 later, so half of a quarter is 12,812
    assert adds(r) == [(DAYS[2], 106)] and not adds(r, "S2")
    assert not adds(run(*risen(value=119.9), add=ADD))


def test_the_open_of_the_check_day_is_not_known_yet():
    opens, closes = risen(day=2)  # only closes higher on the check day itself
    opens.loc[DAYS[2], "S1"] = 130.0
    assert not adds(run(opens, closes, add=ADD))


def test_at_most_times_and_each_gain_counts_from_the_last_purchase():
    opens, closes = risen()
    assert len(adds(run(opens, closes, checks=(0, 2, 3, 4), add={**ADD, "times": 3}))) == 1  # no further rise
    closes.loc[DAYS[3]:, "S1"] = opens.loc[DAYS[4]:, "S1"] = 144.0
    assert len(adds(run(opens, closes, checks=(0, 2, 4), add={**ADD, "times": 3}))) == 2
    assert len(adds(run(opens, closes, checks=(0, 2, 4), add=ADD))) == 1


def test_winners_come_before_new_stocks():
    opens, closes = risen()
    first, later = NAMES, ["S1", "S2", "S3", "S5", "S6", "S4"]  # S4 is sold for 25,000, a purchase is about 26,250
    r = run(opens, closes, orders={DAYS[0]: first, DAYS[2]: later}, add={**ADD, "first": 1.0, "size": 1.0})
    assert adds(r) and [t["symbol"] for t in r["still_held"]] == ["S1", "S2", "S3"]
    r = run(opens, closes, orders={DAYS[0]: first, DAYS[2]: later}, add={**ADD, "first": 1.0, "size": 1.0, "gain": 0.3})
    assert [t["symbol"] for t in r["still_held"]] == ["S1", "S2", "S3", "S5"]


def test_no_add_to_a_blocked_locked_or_sold_stock():
    opens, closes = risen()
    assert not adds(run(opens, closes, far={DAYS[0]: set(), DAYS[2]: {"S1"}}, add=ADD))
    assert not adds(run(opens, closes, far={DAYS[0]: set(), DAYS[2]: {"S1"}}, add={**ADD, "daily": True}, checks=(0, 2)), "S2")
    sold = run(opens, closes, orders={DAYS[0]: NAMES, DAYS[2]: [*NAMES[1:], "S1"]}, add=ADD)
    assert adds(sold) == [(DAYS[2], -125)]
    opens.loc[DAYS[2], "S1"] = float("nan")
    assert not adds(run(opens, closes, add=ADD))


def test_any_day_and_whatever_the_price():
    opens, closes = risen()
    assert not adds(run(opens, closes, checks=(0,), add=ADD))
    assert [d for d, _ in adds(run(opens, closes, checks=(0,), add={**ADD, "daily": True}))] == [DAYS[2]]
    r = run(frame(), frame(), add={**ADD, "gain": None})
    assert all(adds(r, s) for s in NAMES[:4])


def test_profit_and_tax_of_a_stock_bought_twice():
    opens, closes = risen()
    opens.loc[DAYS[4]:, "S1"] = closes.loc[DAYS[4]:, "S1"] = 150.0
    r = run(opens, closes, orders={DAYS[0]: NAMES, DAYS[2]: NAMES, DAYS[4]: [*NAMES[1:], "S1"]}, add=ADD)
    gain = 125 * 50 + 106 * 30
    assert [(t["symbol"], t["qty"], t["pnl"]) for t in r["closed"]] == [("S1", 231, pytest.approx(gain))]
    assert r["tax"] == pytest.approx(gain * 0.15 * 1.04)


def test_off_changes_nothing():
    opens, closes = risen()
    assert run(opens, closes)["stock_trades"] == run(opens, closes, add=None)["stock_trades"]
    assert not adds(run(opens, closes))


def test_choice_uses_neighbours_the_early_years_and_the_fall():
    med = pd.DataFrame({"early": 100.0, "early_dd": -40.0, "late": 0.0, "late_dd": -40.0}, index=[aw.LIVE, *aw.GRID])
    name = lambda gain: aw.label("full first", gain, 0.5, 1)
    med.loc[aw.label("half first", 0.3, 0.25, 3), "early"] = 200  # a lone peak
    med.loc[[name(0.2), name(0.3), name(0.5)], "early"] = 180
    med.loc[name(1.0), "late"] = 900
    assert aw.choose(med) == name(0.3)
    med.loc[name(0.3), "early_dd"] = -42.1
    assert aw.choose(med) != name(0.3)


def test_halves_and_largest_weight(monkeypatch):
    equity = pd.Series([100.0, 50.0, 200.0, 150.0, 300.0], index=pd.to_datetime(["2021-01-01", "2021-06-01", "2021-12-31", "2022-01-03", "2022-06-01"]))
    assert aw.halves(equity, 100.0) == {"early": 100.0, "late": 50.0, "early_dd": -50.0, "late_dd": -25.0}
    opens, closes = risen()
    monkeypatch.setattr(mm, "CLOSES", closes)
    assert aw.largest_weight(run(opens, closes, add=ADD)) == pytest.approx(231 * 120 / 102_500 * 100)
