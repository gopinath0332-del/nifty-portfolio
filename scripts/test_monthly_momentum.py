"""
scripts/test_monthly_momentum.py
================================
Research benchmark: a monthly momentum portfolio, separate from the live breakout strategy.

  venv/bin/python scripts/test_monthly_momentum.py --version A
  venv/bin/python scripts/test_monthly_momentum.py --version B   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version D   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version G   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version F   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version H   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version V   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version W   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version L   # shown beside A; the live rule on 2026-12-22 and 23
  venv/bin/python scripts/test_monthly_momentum.py --version S   # shown beside L
  venv/bin/python scripts/test_monthly_momentum.py --version M   # shown beside L
  venv/bin/python scripts/test_monthly_momentum.py --version R   # shown beside L
  venv/bin/python scripts/test_monthly_momentum.py --version X   # shown beside L
  venv/bin/python scripts/test_monthly_momentum.py --version E   # shown beside C, at two starting amounts
  venv/bin/python scripts/test_monthly_momentum.py --version C   # shown beside A, at two starting amounts
  venv/bin/python scripts/test_monthly_momentum.py --split       # half in A, half in the production strategy
  venv/bin/python scripts/test_monthly_momentum.py --split --unique   # the same, never owning the same stock twice
  venv/bin/python scripts/test_monthly_momentum.py --compare     # A to E in one table, 2020-2024 only
  venv/bin/python scripts/test_monthly_momentum.py --compare --all-data   # the same table in one run over all the data
  venv/bin/python scripts/test_monthly_momentum.py --version A --start 2025-01-01   # fresh start on a later date

Version A, rules and pass mark fixed before any run:
  - Refresh on the last Monday of each month, or the next trading day if that is a holiday.
  - Rank on closes up to the previous trading day: percentile of the 1, 3, 6 and 12-calendar-month
    returns, averaged equally. Stocks with under 12 months of prices are skipped.
  - At that day's open, sell holdings ranked 51st or worse. Then buy best rank first until 20 are
    held. Unheld top-20 names always cover the free slots, so a buy goes past rank 20 only when a
    better one could not be bought (one share too dear, or no candle that day), never past rank 50.
  - Amount per new stock: portfolio value at that open / 20, limited by cash. No resizing, stop,
    market filter or sector cap.
Version B, the only change: sell holdings ranked 21st or worse. Buys also stop at the sell cutoff, so when
a top-20 stock cannot be bought the cash is kept.

Version C, the only change: 50 holdings, bought from the top 50 with portfolio value / 50 each. It is also
run with Rs 10,00,000, because many shares cost more than Rs 4,000; the pass mark uses Rs 2,00,000 only.

Version D, the only change: rank on the 12-month return alone, latest month included. A related idea, ranking
the live strategy's breakouts by 12-month momentum without the latest month, is already Rejected in AGENTS.md.

Version E is version C with 8% of the portfolio in each stock ranked 1-10 and 0.5% in each ranked 11-50. Every
refresh resizes all holdings to those targets at the open, sales first. A target below one share stays in cash, so
a holding whose target falls below one share is sold. Its random portfolios copy, each month, how many stocks
enter, leave and move between E's top 10 and the rest. Tax uses the oldest shares first. A trade runs from the
first purchase until the stock is fully sold; trims and top-ups are counted separately.

Version F, the only change from A: a market filter. When the Nifty 500 closed below its 200-day average on the
previous trading day, that refresh buys nothing; it still sells as usual. Fixed before running: F succeeds if its
worst fall is at least 10 points smaller than A's and it ends above production.

Version G, the only change from A: 25% of the portfolio is kept in cash. At each refresh a quarter of its value cannot
be used for buying, and each new stock gets 75% of the portfolio / 20. Nothing is sold just to refill the cash,
which earns no interest. Same aim as version F, fixed before running.

Version H, the only change from A: at most 5 stocks per sector (Industry in data/nifty500.csv, today's labels). A stock
whose sector is full is skipped for the next rank, never past rank 50. Nothing is sold because of the limit. Its random
portfolios obey the limit too. 5 of 20 is the live strategy's old 3 of 12. Same aim as version F, fixed before running.

Version V is the recipe in Zerodha Varsity's "Momentum Portfolios" chapter: rank on the 12-month return, hold the top 12
with 1/12 of the portfolio in each new one, sell what leaves the top 12, trade on the first trading day of the month. It
starts with the first month that has a full year of prices before it. Fixed before running: V succeeds if it ends above A
in all 7 runs after costs.

Version W, the only change from A: buy only stocks whose previous close is within 10% of their 52-week high (the breakout
strategy's rule and limit). Others are skipped for the next rank, never past rank 50. Ranking and selling do not change.
Its random portfolios obey the rule too. Fixed before running: W succeeds if it ends above A in all 7 runs after costs, and
on at least 14 of the first 18 trading days of the month when each is used as the refresh day.

Version L, the only change from A: sell holdings ranked 101st or worse. Chosen by the user on 2026-12-22 after the results of
scripts/test_size_and_cutoff.py, so its run here describes the live rule and is not a fresh test.

--split puts half the money in version A and half in the production strategy, as two separate pots that never
exchange money. It also estimates resetting them to half and half every January, from their daily returns and
without the cost of moving money. Random runs replace A's pot only. Each pot pays its own tax, so a loss in one
does not reduce the other's tax. Same aim as version F, fixed before running.

--unique: a stock held by one pot cannot be bought by the other. The blocked pot takes its next choice. When both want
a stock at the same open, production goes first.

Version S, the only change from L: rank on the 6-month return alone. Stocks still need 12 months of prices, so both versions
choose from the same stocks. Fixed before running: S is better than L only if it ends higher in 7 of 7 runs on the last Monday,
has a higher median over 18 other refresh days and ends higher on at least 14 of them, has a higher median return in 2020-2024
and also in 2025-2026, and still has a higher median when each run's own 5 best stocks are never bought. Worst fall is reported only.

Version M, the only change from L: check on the first trading day of the month instead of the last Monday. Fixed before running:
M is better than L only if it ends higher in 7 of 7 runs, has a higher return in 2020-2024 and also in 2025-2026, still ends
higher when each run's own 5 best stocks are never bought, ends higher in at least 70 of 90 pairs in which a random 20% of the
stocks do not exist, and the 2nd and 3rd trading days also end above L (otherwise the 1st was a lucky day).

Version R, the only change from L: rank on (3-month + 6-month + 9-month return) / 3-month volatility.
Version X, the only change from L: rank on (3-month + 6-month + 9-month + 12-month return) / 4-month volatility.
Checks and other refresh days of both: scripts/test_volatility_rank.py. X is the live ranking since 2026-12-23, but live it is
checked on the 21st: here it runs on the last Monday.

Compared with the Nifty 500, 100 random portfolios with the tested version's own monthly sales and holding
counts, and the production strategy. One unbroken run over all the data; 2020-2024 was run first.

Same conventions as scripts/backtest.py: tax is paid from cash in April (cash may go below zero until
the next sales), the last year's tax is accrued, and slippage goes in as brokerage.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
from functools import lru_cache, partial
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts.test_turtle_classic import make_prod_bt
from src.charges import buy_cost_multiplier, delivery_charges
from src.config import load_config
from src.formatting import rs
from src.momentum import rank_per_volatility, rank_stocks, share_count, to_sell
from src.tax import CapitalGainsTaxBook, fy_of, gold_etf_tax, is_long_term

START, END = "2020-01-01", "2026-12-11"  # all shared data; the first year of candles is ranking history
YEARS = (pd.Timestamp(END) - pd.Timestamp(START)).days / 365.25
INDEX_CSV = "../backtest-data/index-india/NIFTY500_INDEX.csv"
SLOTS = {"A": 20, "B": 20, "C": 50, "D": 20, "E": 50, "F": 20, "G": 20, "H": 20, "V": 12, "W": 20, "L": 20, "S": 20, "M": 20, "R": 20, "X": 20}  # version -> stocks held
SELL_BELOW = {"A": 50, "B": 20, "C": 50, "D": 50, "E": 50, "F": 50, "G": 50, "H": 50, "V": 12, "W": 50, "L": 100, "S": 100, "M": 100, "R": 100, "X": 100}  # version -> worst rank that is kept
LOOKBACKS = {"A": (1, 3, 6, 12), "B": (1, 3, 6, 12), "C": (1, 3, 6, 12), "D": (12,),
             "E": (1, 3, 6, 12), "F": (1, 3, 6, 12), "G": (1, 3, 6, 12), "H": (1, 3, 6, 12), "V": (12,), "W": (1, 3, 6, 12), "L": (1, 3, 6, 12), "S": (6,), "M": (1, 3, 6, 12), "R": (3, 6, 9), "X": (3, 6, 9, 12)}  # months; 12 sets eligibility
WEIGHTS = {"E": [0.08] * 10 + [0.005] * 40}  # share of the portfolio by rank, reset at every refresh
CASH_KEPT = {"G": 0.25}  # share of the portfolio that buying cannot use
MAX_PER_SECTOR = {"H": 5}
NEAR_HIGH = {"W": 10.0}  # version -> buy only within this % of the 52-week high
FIRST_DAY = {"V", "M"}  # trade on the first trading day of the month instead of the last Monday
BASELINE = {"E": "C", "S": "L", "M": "L", "R": "L", "X": "L"}  # version it is shown beside, otherwise A
PER_VOLATILITY = {"R": 3, "X": 4}  # version -> months of volatility; ranked by rank_per_volatility instead of rank_stocks
TOP = 10
FILTER_DAYS, DD_BETTER = 200, 10.0  # version F: index average, and points the worst fall of F, G and H must improve on A
DP = np.linspace(15.00, 15.75, 7)  # tiny cost changes, to show how much one run depends on trade order
SEEDS = 100
COMPARE_END = "2024-12-31"  # --compare sees no later price, not even to choose the stocks
LARGE_CAPITAL = 1_000_000.0  # versions C and E only
JUMP = 0.20  # leave out stocks with a larger opening gap: mostly demergers and bad data
SLIPPAGE_PCT = 0.1
MAX_DD_EXTRA = 5.0
T_NEEDED = 3.29

CFG = DFS = OPENS = CLOSES = ORDERS = None
FAR: Dict[str, Dict[pd.Timestamp, set]] = {}  # version -> refresh day -> stocks too far below their 52-week high
SECTORS: Dict[str, str] = {}  # symbol -> industry
NO_BUY: Dict[str, set] = {}  # version -> refresh days on which it buys nothing


def refresh_dates(calendar: pd.DatetimeIndex) -> List[pd.Timestamp]:
    """Last Monday of each month, or the next trading day."""
    out = []
    for month_end in pd.date_range(calendar[0], calendar[-1] + pd.offsets.MonthEnd(0), freq="ME"):
        monday = month_end.normalize() - pd.Timedelta(days=month_end.weekday())
        i = calendar.searchsorted(monday)
        if monday >= calendar[0] and i < len(calendar):
            out.append(calendar[i])
    return out


def first_days(calendar: pd.DatetimeIndex, history_start: pd.Timestamp) -> List[pd.Timestamp]:
    """First trading day of each month whose signal, the previous trading day, has 12 months of prices before it."""
    return [day for before, day in zip(calendar, calendar[1:])
            if before.month != day.month and before - pd.DateOffset(months=12) >= history_start]


def below_average(index_close: pd.Series, days: List[pd.Timestamp], length: int = FILTER_DAYS) -> set:
    """Days whose previous index close was below its `length`-day average."""
    past = {day: index_close.loc[index_close.index < day].iloc[-length:] for day in days}
    assert all(len(p) == length for p in past.values()), "not enough index history for the average"
    return {day for day, p in past.items() if p.iloc[-1] < p.mean()}


def far_from_high(days: List[pd.Timestamp], limit: float) -> Dict[pd.Timestamp, set]:
    """Stocks whose previous close was more than `limit`% below the highest price of the last 252 trading days."""
    below = pd.DataFrame({s: d.set_index("dt")["dist_52w_high_pct"] for s, d in DFS.items()}).sort_index().ffill()
    last = {day: below.iloc[below.index.searchsorted(day) - 1] for day in days}
    return {day: set(row.index[row < -limit]) for day, row in last.items()}


def rules(version: str) -> dict:
    return {"slots": SLOTS[version], "sell_below": SELL_BELOW[version], "weights": WEIGHTS.get(version),
            "no_buy": NO_BUY.get(version, frozenset()), "cash_kept": CASH_KEPT.get(version, 0.0),
            "max_per_sector": MAX_PER_SECTOR.get(version), "far": FAR.get(version)}


def random_orders(orders: Dict[pd.Timestamp, List[str]], opens: pd.DataFrame, size: int, seed: int) -> Dict[pd.Timestamp, List[str]]:
    """Random rankings whose top 10 and top `size` change by as many names each month as the real ones."""
    rng, out = np.random.default_rng(seed), {}
    real_top, real_rest, top, rest = set(), set(), [], []
    for day, order in orders.items():
        new_top, new_rest = set(order[:TOP]), set(order[TOP:size])
        top, rest = list(rng.permutation(top)), list(rng.permutation(rest))
        old = set(top) | set(rest)
        down, up = len(real_top & new_rest), len(real_rest & new_top)
        stay_top, stay_rest = len(real_top & new_top), len(real_rest & new_rest)
        price = opens.loc[day]
        fresh = [s for s in rng.permutation(order) if s not in old and price[s] > 0]
        n = len(new_top) - stay_top - up
        next_top = top[:stay_top] + rest[stay_rest:stay_rest + up] + fresh[:n]
        next_rest = rest[:stay_rest] + top[stay_top:stay_top + down] + fresh[n:n + len(new_rest) - stay_rest - down]
        top, rest = list(rng.permutation(next_top)), list(rng.permutation(next_rest))
        chosen = set(top) | set(rest)
        out[day] = top + rest + [s for s in order if s not in chosen]
        real_top, real_rest = new_top, new_rest
    return out


def simulate(*args, **kwargs) -> dict:
    """Run `simulate_steps` on its own."""
    steps = simulate_steps(*args, **kwargs)
    try:
        next(steps)
        while True:
            steps.send(())
    except StopIteration as done:
        return done.value


def simulate_steps(opens: pd.DataFrame, closes: pd.DataFrame, orders: Dict[pd.Timestamp, List[str]], capital: float,
             charges, tax_cfg, plan: Optional[Dict[pd.Timestamp, Tuple[int, int]]] = None, seed: int = 0,
             slots: int = SLOTS["A"], sell_below: int = SELL_BELOW["A"], weights: Optional[List[float]] = None,
             no_buy: frozenset = frozenset(), cash_kept: float = 0.0, max_per_sector: Optional[int] = None,
             far: Optional[Dict[pd.Timestamp, set]] = None, weak: Optional[pd.DataFrame] = None, weak_daily: bool = False,
             deposits: Optional[Dict[pd.Timestamp, float]] = None, park: Optional[pd.DataFrame] = None, park_charges=None, park_tax: float = 0.0,
             park_share: Optional[float] = None, park_resets: frozenset = frozenset(), park_part: float = 1.0,
             stop_gap: Optional[pd.DataFrame] = None, use_stop: bool = True, risk: Optional[float] = None, max_weight: float = 1.0,
             add: Optional[dict] = None, loss_days: Optional[int] = None,
             take_profit: Optional[float] = None, take_daily: bool = True, take_again: bool = False, min_buy: float = 0.0, min_part: float = 0.0):
    """The momentum rules, or random picks when `plan` gives (sales, holdings afterwards) for each refresh.

    Stops before each refresh: yields the current holdings and is sent the stocks it may not buy (not used with `weights`).
    weak: True where the previous close was below the stock's average (day x stock). Such stocks are sold and not bought at a
    refresh, and with `weak_daily` also sold on any other day; that cash waits for the next refresh. Not used with `plan`.
    deposits: money added before the open of a day. The returned curve includes it, so `metrics` would count it as profit.
    park: a gold ETF that holds all the cash on the days where `on` is True (columns on, fill, close; same days as `closes`). It is bought
    after that day's sales and sold before the next purchases, at `fill`, with `park_charges`. Gains are taxed by `gold_etf_tax`
    with the slab rate `park_tax` %. Units are sold to pay tax. It is not in `held` or `closed`.
    park_part: buy it with this part of the money only, when a stay begins and when a late stock sale adds money. The rest stays cash.
    park_share: hold this share of the portfolio in `park` all the time instead (`on` is not used). It is set on `park_resets`, which are
    refreshes, by resizing every stock by the same factor; in between, stocks and gold do not exchange money, except for the tax.
    stop_gap: distance of the stop below the purchase price, as a share of it (day x stock, known before the open). The stop never moves.
    A holding that closed below it is sold at the next open, and not bought back that day; the cash waits for the next refresh.
    use_stop: False uses `stop_gap` for the sizes only.
    loss_days: sold in the same way once held for this many trading days if it closed below its purchase price.
    take_profit: sold in the same way once it closed at least this share above its purchase price (1.0: +100%), and not bought at the next refresh
    either, unless `take_again`. take_daily: False looks at it on the refreshes only, where another stock is bought the same day.
    min_buy, min_part: no purchase below this many rupees, or below this part of a normal purchase; the next rank is tried instead. Not for `add`.
    risk: buy for this share of the portfolio / stop_gap, at most `max_weight` of the portfolio, instead of 1/slots. When the cash left
    covers less than half of that, buying ends for the day. Not used with `plan` or `weights`.
    add: buy more of a holding whose previous close is at least `gain` above its last purchase price (None: whatever its price), `size` x
    1/slots of the portfolio each time, at most `times` times. Done at a refresh after the sales and before new stocks are bought, highest
    rank first; with `daily` on other days too. A new stock gets `first` x 1/slots. Buying ends for the day when the cash left covers less
    than half of a purchase. Stocks in `far` get no more. Not used with `plan`, `weights` or `risk`.
    """
    col = {s: i for i, s in enumerate(closes.columns)}
    dates, op, cl = closes.index, opens.to_numpy(), closes.ffill().to_numpy()
    rng, mult = np.random.default_rng(seed), buy_cost_multiplier(charges)
    book = CapitalGainsTaxBook(tax_cfg)
    cash, held, trades, closed, curve = capital, {}, [], [], []
    out = {"charges": 0.0, "tax": 0.0, "turnover": 0.0, "plan": {}, "buys": 0, "small_buys": 0, "past_top": 0, "off_plan": 0,
           "too_dear": 0, "cash_short": 0, "held": 0.0, "holdings": {}, "trims": 0, "top_ups": 0, "resize_cost": 0.0,
           "top_weight": 0.0, "sector_skips": 0, "far_skips": 0, "weak_sales": 0, "stock_trades": []}
    assert weak is None or (plan is None and not weights and weak.index.equals(dates) and weak.columns.equals(closes.columns))
    is_weak = None if weak is None else weak.to_numpy()
    assert park is None or park.index.equals(dates)
    assert stop_gap is None or (plan is None and not weights and stop_gap.index.equals(dates) and stop_gap.columns.equals(closes.columns))
    assert risk is None or stop_gap is not None
    assert add is None or (plan is None and not weights and risk is None)
    gaps = None if stop_gap is None else stop_gap.to_numpy()
    target_hit = lambda s: take_profit is not None and cl[i - 1, col[s]] >= held[s]["paid"] / held[s]["bought"] * (1 + take_profit)
    stop_hit = lambda s: target_hit(s) or ((gaps is not None and use_stop and cl[i - 1, col[s]] < held[s]["stop"])
                          or (loss_days is not None and i - 1 - held[s]["i"] >= loss_days and cl[i - 1, col[s]] < held[s]["paid"] / held[s]["bought"]))
    lots, out["park"], out["park_trades"] = [], [], []  # lots: [units, cost, day bought]
    in_park = lambda: sum(lot[0] for lot in lots)

    def trade_park(qty: int) -> None:
        """Buy (positive) or sell units of the fund."""
        nonlocal cash
        value = abs(qty) * park["fill"].iloc[i]
        fee = delivery_charges(value, "buy" if qty > 0 else "sell", park_charges).total
        gain, left = None if qty > 0 else 0.0, -qty
        cash += (-value if qty > 0 else value) - fee
        if qty > 0:
            lots.append([qty, value + fee, day])
        while left > 0:  # oldest units first
            n, cost, bought = lots[0]
            part = min(left, n)
            profit = (value - fee) * part / -qty - cost * part / n
            kind, rate = gold_etf_tax(bought, day, park_tax)
            book.record(day, kind, profit, rate)
            gain, left = gain + profit, left - part
            lots[0] = [n - part, cost * (1 - part / n), bought]
            if part == n:
                lots.pop(0)
        out["charges"] += fee
        out["turnover"] += value
        out["park_trades"].append({"day": day, "qty": qty, "price": park["fill"].iloc[i], "fee": fee, "gain": gain})

    def reset_park() -> None:
        """Bring the fund back to its share. Uses the refresh's `can_trade`."""
        fill, pot = park["fill"].iloc[i], portfolio_value()
        total = pot + in_park() * fill
        goal = int(total * park_share // fill)
        factor = (total - goal * fill) / pot
        if goal < in_park():
            trade_park(goal - in_park())
        for s in [s for s in can_trade if s in held]:
            n = int(held[s]["qty"] * abs(factor - 1))
            if factor < 1 and n:
                sell(s, n)
            elif factor > 1 and (n := min(n, share_count(np.inf, cash, price[s], mult))):
                buy(s, n)
        if (n := min(goal - in_park(), share_count(np.inf, cash, fill, buy_cost_multiplier(park_charges)))) > 0:
            trade_park(n)

    def taxable(lots: List[dict], value: float, fee, day: pd.Timestamp) -> List[Tuple[pd.Timestamp, str, float]]:
        """One gain per purchase. STT is not deductible."""
        qty = sum(lot["qty"] for lot in lots)
        return [(day, "LT" if is_long_term(lot["day"], day, tax_cfg.ltcg_holding_months) else "ST",
                 (value - (fee.total - fee.stt)) * lot["qty"] / qty - lot["cost"] - lot["deductible"]) for lot in lots]

    def sell(s: str, qty: int) -> None:
        nonlocal cash
        p, value = held[s], qty * price[s]
        fee = delivery_charges(value, "sell", charges)
        cash += value - fee.total
        out["charges"] += fee.total
        out["turnover"] += value
        gone, left = [], qty
        while left:  # oldest shares first
            lot = p["lots"][0]
            part = min(left, lot["qty"]) / lot["qty"]
            taken = {**lot, "qty": min(left, lot["qty"]), "cost": lot["cost"] * part, "deductible": lot["deductible"] * part, "fee": lot["fee"] * part}
            gone.append(taken)
            left -= taken["qty"]
            for k in ("qty", "cost", "deductible", "fee"):
                lot[k] -= taken[k]
            if not lot["qty"]:
                p["lots"].pop(0)
        out["stock_trades"].append({"day": day, "symbol": s, "qty": -qty, "price": price[s], "fee": fee.total,
                                    "gain": value - fee.total - sum(lot["cost"] + lot["fee"] for lot in gone)})
        for event in taxable(gone, value, fee, day):
            book.record(*event)
        p["qty"] -= qty
        p["got"] += value
        p["fee"] += fee.total
        if p["qty"]:
            out["trims"] += 1
            out["resize_cost"] += fee.total
            return
        pnl = p["got"] - p["paid"] - p["fee"]
        trades.append((pnl, (day - p["day"]).days))
        closed.append({"symbol": s, "bought": p["day"], "sold": day, "buy_price": p["paid"] / p["bought"],
                       "sell_price": price[s], "qty": p["bought"], "cost": p["paid"], "fees": p["fee"],
                       "pnl": pnl, "days": (day - p["day"]).days, "stopped": bool(stop_hit(s)), "buy_rank": p["rank"], "sell_rank": order.index(s) + 1})
        del held[s]

    def buy(s: str, qty: int) -> None:
        nonlocal cash
        cost = qty * price[s]
        fee = delivery_charges(cost, "buy", charges)
        cash -= cost + fee.total
        out["charges"] += fee.total
        out["turnover"] += cost
        if s in held:
            out["top_ups"] += 1
            out["resize_cost"] += fee.total
        else:
            out["buys"] += 1
            out["past_top"] += plan is None and order.index(s) >= slots
        p = held.setdefault(s, {"lots": [], "qty": 0, "bought": 0, "paid": 0.0, "got": 0.0, "fee": 0.0, "day": day, "i": i,
                                "rank": order.index(s) + 1, "stop": 0.0 if gaps is None else price[s] * (1 - gaps[i, col[s]])})
        p["last"] = price[s]
        p["lots"].append({"qty": qty, "cost": cost, "deductible": fee.total - fee.stt, "fee": fee.total, "day": day})
        out["stock_trades"].append({"day": day, "symbol": s, "qty": qty, "price": price[s], "fee": fee.total, "gain": None})
        p["qty"] += qty
        p["bought"] += qty
        p["paid"] += cost
        p["fee"] += fee.total

    def portfolio_value() -> float:
        return cash + sum(p["qty"] * (price[s] if price[s] > 0 else cl[i - 1, col[s]]) for s, p in held.items())

    def add_to_winners(blocked: set) -> None:
        target = portfolio_value() / slots * add["size"]
        for s in [s for s in order if s in held]:
            p = held[s]
            if (p.get("adds", 0) >= add["times"] or s in blocked or not price[s] > 0
                    or (add["gain"] is not None and cl[i - 1, col[s]] < p["last"] * (1 + add["gain"]))):
                continue
            if cash < target / 2:
                break
            if qty := share_count(target, cash, price[s], mult):
                buy(s, qty)
                p["adds"] = p.get("adds", 0) + 1

    skip = set()  # sold on the target since the last refresh
    no_more = set()  # the stocks that could not be bought at the last refresh
    assert not deposits or set(deposits) <= set(dates), "a deposit on a day without prices would be lost"
    for i, day in enumerate(dates):
        cash += (deposits or {}).get(day, 0.0)
        if i and fy_of(day) > fy_of(dates[i - 1]):
            due = book.settle_fy(fy_of(dates[i - 1])).tax
            cash -= due
            out["tax"] += due

        if lots and park_share is None and not park["on"].iloc[i]:
            trade_park(-in_park())
        elif lots and cash < 0:
            trade_park(-min(in_park(), int(np.ceil((park_charges.dp_charge_per_sell - cash) / park["fill"].iloc[i] / (2 - buy_cost_multiplier(park_charges))))))

        if day in orders:
            taken = yield held
            order = orders[day]
            price = {s: op[i, col[s]] for s in set(order) | set(held)}
            can_trade, before = [s for s in held if price[s] > 0], set(held)
            if weights:
                total = portfolio_value()
                goal = {s: share_count(total * w, np.inf, price[s], mult) for s, w in zip(order, weights) if price[s] > 0}
                out["too_dear"] += sum(q == 0 for q in goal.values())
                for s in can_trade:
                    if held[s]["qty"] > goal.get(s, 0):
                        sell(s, held[s]["qty"] - goal.get(s, 0))
                for s, q in goal.items():
                    need = q - (held[s]["qty"] if s in held else 0)
                    if need > 0:
                        qty = min(need, share_count(np.inf, cash, price[s], mult))
                        out["cash_short"] += qty < need
                        if qty:
                            buy(s, qty)
                total = portfolio_value()
                out["top_weight"] += sum(held[s]["qty"] * price[s] for s in order[:TOP]
                                         if s in held and price[s] > 0) / total / len(orders)
            else:
                if plan is None:
                    sells, buys, want = to_sell(can_trade, order, sell_below), order[:sell_below], slots
                    if weak is not None:
                        fallen = [s for s in can_trade if is_weak[i, col[s]] and s not in sells]
                        out["weak_sales"] += len(fallen)
                        sells, buys = sells + fallen, [s for s in buys if not is_weak[i, col[s]]]
                    stopped = [s for s in can_trade if stop_hit(s)]
                    sells, buys = sells + [s for s in stopped if s not in sells], [s for s in buys if s not in stopped and s not in skip]
                    skip = set()
                else:
                    n_sell, want = plan[day]
                    sells = list(rng.permutation(sorted(can_trade))[:n_sell])
                    buys = [s for s in rng.permutation(order) if s not in held]  # held now, so sold names stay out too
                if day in no_buy:
                    buys = []
                for s in sells:
                    sell(s, held[s]["qty"])
                if day in park_resets:
                    reset_park()
                if add:
                    no_more = (far or {}).get(day, set())
                    if day not in no_buy:
                        add_to_winners(no_more)
                total = portfolio_value()
                target, kept = total * (1 - cash_kept) / slots * (add["first"] if add else 1), total * cash_kept
                for s in buys:
                    if len(held) >= want:
                        break
                    if s in held or s in taken or not price[s] > 0:
                        continue
                    if far and s in far[day]:
                        out["far_skips"] += 1
                        continue
                    if max_per_sector and sum(SECTORS[h] == SECTORS[s] for h in held) >= max_per_sector:
                        out["sector_skips"] += 1
                        continue
                    if risk is not None:
                        if not gaps[i, col[s]] > 0:
                            continue
                        target = total * min(risk / gaps[i, col[s]], max_weight)
                        if cash - kept < target / 2:
                            break
                    if add and cash - kept < target / 2:
                        break
                    qty = share_count(target, cash - kept, price[s], mult)
                    if not qty:
                        out["cash_short" if share_count(target, target, price[s], mult) else "too_dear"] += 1
                        continue
                    if qty * price[s] < max(min_buy, min_part * target):
                        continue
                    out["small_buys"] += qty * price[s] < target / 2
                    buy(s, qty)
            out["plan"][day] = (len(before - set(held)), len(held))
            out["holdings"][day] = set(held)
            out["held"] += len(held) / len(orders)
            out["off_plan"] += plan is not None and out["plan"][day] != plan[day]
        elif weak_daily or gaps is not None or loss_days is not None or (take_profit is not None and take_daily) or (add and add.get("daily")):
            price = {s: op[i, col[s]] for s in held}
            for s in [s for s in held if weak_daily and is_weak[i, col[s]] and price[s] > 0]:
                out["weak_sales"] += 1
                sell(s, held[s]["qty"])
            for s in [s for s in held if stop_hit(s) and price[s] > 0]:
                if target_hit(s) and not take_again:
                    skip.add(s)
                sell(s, held[s]["qty"])
            if held and add and add.get("daily"):
                add_to_winners(no_more)

        if park is not None:
            sold_today = bool(out["stock_trades"]) and out["stock_trades"][-1]["day"] == day
            if (park_share is None and park["on"].iloc[i] and (park_part == 1 or not lots or sold_today)
                    and (qty := share_count(park_part * (cash + in_park() * park["fill"].iloc[i]) - in_park() * park["fill"].iloc[i], cash,
                                            park["fill"].iloc[i], buy_cost_multiplier(park_charges)))):
                trade_park(qty)
            out["park"].append((in_park() * park["close"].iloc[i], sum(lot[1] for lot in lots)))
        in_fund = out["park"][-1][0] if out["park"] else 0.0
        curve.append((cash + in_fund + sum(p["qty"] * cl[i, col[s]] for s, p in held.items()), cash))

    last = dates[-1]
    still_held, unsold = [], []
    for s, p in held.items():
        value, cost = p["qty"] * cl[-1, col[s]], sum(lot["cost"] for lot in p["lots"])
        still_held.append({"symbol": s, "bought": p["day"], "buy_price": cost / p["qty"], "last_price": cl[-1, col[s]],
                           "qty": p["qty"], "cost": cost, "value": value, "fees": p["fee"],
                           "pnl": p["got"] + value - p["paid"] - p["fee"]})
        unsold += taxable(p["lots"], value, delivery_charges(value, "sell", charges), last)
    for n, cost, bought in lots:
        value = n * park["close"].iloc[-1]
        kind, rate = gold_etf_tax(bought, last, park_tax)
        unsold.append((last, kind, value - delivery_charges(value, "sell", park_charges).total - cost, rate))
    if_sold = book.preview_fy(fy_of(last), unsold).tax
    due = book.settle_fy(fy_of(last)).tax
    curve[-1] = (curve[-1][0] - due, curve[-1][1] - due)
    out["tax"] += due
    out["tax_if_sold"] = max(if_sold - due, 0.0)
    return out | {"trades": trades, "closed": closed, "still_held": still_held, "curve": pd.DataFrame(curve, index=dates, columns=["equity", "cash"])}


def metrics(curve: pd.DataFrame, capital: float, trades: List[Tuple[float, int]]) -> dict:
    """Same formulas as PortfolioBacktester (6.5% risk-free, 252 days a year)."""
    eq = curve["equity"]
    excess = eq.pct_change().dropna() - (1.065 ** (1 / 252) - 1)
    sharpe = excess.mean() / excess.std() * 252 ** 0.5
    year_end = eq.groupby(eq.index.year).last()
    n = len(trades)
    return {"end": eq.iloc[-1], "cagr": ((eq.iloc[-1] / capital) ** (252 / len(eq)) - 1) * 100,
            "dd": (eq / eq.cummax() - 1).min() * 100, "sharpe": sharpe, "t": sharpe * YEARS ** 0.5,
            "win": sum(p > 0 for p, _ in trades) / n * 100 if n else np.nan, "per_year": n / YEARS,
            "hold": np.mean([d for _, d in trades]) if n else np.nan,
            "cash": (curve["cash"] / eq).mean() * 100, "min_cash": curve["cash"].min(),
            **{str(y): r * 100 for y, r in (year_end / year_end.shift(1, fill_value=capital) - 1).items()}}


def init(end: str = END, start: str = START, from_2017: bool = False) -> List[str]:
    """Load prices. from_2017: the longer files of scripts/extend_daily_history.py, for a start before 2020."""
    global CFG, DFS, OPENS, CLOSES, ORDERS, START, END, YEARS, INDEX_CSV
    if from_2017:
        INDEX_CSV = "../backtest-data/index-india/NIFTY500_INDEX_from_2017.csv"
    START, END, YEARS = start, end, (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25
    CFG = load_config(env_path=Path("no-such.env"))  # never read .env
    dfs = make_prod_bt(CFG, START, CFG.charges).load_universe_data(
        f"../backtest-data/stocks-nse/{'daily-from-2017' if from_2017 else 'daily'}")
    dfs = {s: d[d["dt"] <= END] for s, d in sorted(dfs.items())}
    dfs = {s: d for s, d in dfs.items() if len(d)}
    gap = {s: (d["open"] / d["close"].shift(1) - 1).abs().max() for s, d in dfs.items()}
    left_out = [s for s in dfs if gap[s] > JUMP]
    DFS = {s: d for s, d in dfs.items() if s not in left_out}
    closes, opens = (pd.DataFrame({s: d.set_index("dt")[c] for s, d in DFS.items()}).sort_index() for c in ("close", "open"))
    CLOSES, OPENS = closes.loc[START:].copy(), opens.loc[START:]
    CLOSES.iloc[0] = closes.ffill().loc[START:].iloc[0]  # keep the last known price at the start
    days = {False: refresh_dates(CLOSES.index), True: first_days(CLOSES.index, closes.index[0])}
    kinds = {v: (months, v in FIRST_DAY, partial(rank_per_volatility, volatility_months=PER_VOLATILITY[v]) if v in PER_VOLATILITY
                 else rank_stocks) for v, months in LOOKBACKS.items()}
    ranked = {(months, first, rank): {day: rank(closes, day, months) for day in days[first]}
              for months, first, rank in set(kinds.values())}
    ORDERS = {v: ranked[kind] for v, kind in kinds.items()}
    FAR.update({v: far_from_high(list(ORDERS[v]), limit) for v, limit in NEAR_HIGH.items()})
    SECTORS.update(pd.read_csv(CFG.files.universe_csv).set_index("Symbol")["Industry"])
    NO_BUY["F"] = below_average(index_prices()["close"], list(ORDERS["F"]))
    return left_out


def costs(slippage: bool, dp: float):
    """Charges config. Slippage goes in as brokerage, less the GST added to brokerage: exactly 0.1% of each side."""
    slip = SLIPPAGE_PCT / (1 + CFG.charges.gst_pct / 100) if slippage else 0.0
    return dataclasses.replace(CFG.charges, dp_charge_per_sell=dp, brokerage_pct=CFG.charges.brokerage_pct + slip)


def run_production(capital: float, charges, banned: Tuple[str, ...] = (), blocked=None, on_positions=None) -> dict:
    bt = make_prod_bt(CFG, START, charges)
    bt.end_date, bt.tax_cfg, bt.initial_capital = pd.Timestamp(END), CFG.tax, capital
    bt.blocked_symbols, bt.on_positions = blocked, on_positions
    return bt.run({s: d for s, d in DFS.items() if s not in banned})


def job(a: Tuple[str, str, float, bool, float, int]) -> dict:
    how, version, capital, slippage, dp, seed = a
    charges = costs(slippage, dp)
    if how == "Production":
        r = run_production(capital, charges)
        m = metrics(r["equity_df"], capital, [(t.pnl, t.holding_days) for t in r["closed_trades"]])
        assert np.allclose([m["end"], m["cagr"], m["dd"], m["sharpe"]],
                           [r["ending_equity"], r["cagr_pct"], r["max_drawdown_pct"], r["sharpe_ratio"]])
        extra = {"charges": r["total_charges"], "tax": r["total_tax"], "tax_if_sold": r["liquidation_tax_estimate"],
                 "turnover": r["buy_turnover"] + r["sell_turnover"]}
    else:
        if how == "Random" and version in WEIGHTS:
            r = simulate(OPENS, CLOSES, random_orders(ORDERS[version], OPENS, SLOTS[version], seed), capital, charges, CFG.tax,
                         **rules(version))
        else:
            r = simulate(OPENS, CLOSES, ORDERS[version], capital, charges, CFG.tax, **rules(version))
        if how == "Random" and version not in WEIGHTS:
            r = simulate(OPENS, CLOSES, ORDERS[version], capital, charges, CFG.tax, r["plan"], seed, **rules(version))
        m = metrics(r["curve"], capital, r["trades"])
        extra = {k: r[k] for k in ("charges", "tax", "tax_if_sold", "turnover", "buys", "small_buys", "past_top", "off_plan",
                                   "too_dear", "cash_short", "held", "trims", "top_ups", "resize_cost", "top_weight", "sector_skips", "far_skips")}
    slip_paid = extra.pop("turnover") * SLIPPAGE_PCT / 100 if slippage else 0.0
    extra["charges"] -= slip_paid
    return {"how": how, "capital": capital, "slippage": slippage, "dp": dp, "seed": seed, **m, **extra, "slip_paid": slip_paid}


def index_prices() -> pd.DataFrame:
    d = pd.read_csv(INDEX_CSV)
    d.index = pd.to_datetime(d["date"]).dt.tz_localize(None)
    return d.sort_index()


def index_curve(capital: float) -> pd.DataFrame:
    """Nifty 500 bought at the first open and held: no costs, tax or dividends."""
    d = index_prices().loc[START:END]
    return pd.DataFrame({"equity": capital * d["close"] / d["open"].iloc[0], "cash": 0.0})


def index_row(capital: float) -> dict:
    return {"how": "Nifty 500", **metrics(index_curve(capital), capital, [])}


def average_shared(a: Dict[pd.Timestamp, set], b: Dict[pd.Timestamp, set]) -> float:
    """Average number of stocks both hold after a refresh."""
    return float(np.mean([len(a[day] & b[day]) for day in a]))


def print_shared(letter: str, base: str, capital: float) -> None:
    runs = [[simulate(OPENS, CLOSES, ORDERS[v], capital, costs(True, dp), CFG.tax,
                      **rules(v))["holdings"] for v in (base, letter)] for dp in DP]
    shared = [average_shared(a, b) for a, b in runs]
    a, b = runs[len(runs) // 2]
    years = pd.Series({day: len(a[day] & b[day]) for day in a}).groupby(lambda d: d.year).mean()
    print(f"Holdings shared by version {base} and version {letter} after each refresh, with slippage: {np.median(shared):.1f} on average "
          f"({min(shared):.1f} to {max(shared):.1f} across runs). Middle run by year: "
          + ", ".join(f"{y} {v:.1f}" for y, v in years.items()))


def verdict(df: pd.DataFrame, index_end: float, version: str) -> Dict[str, bool]:
    a, prod, rand = (df[df["how"] == h] for h in (version, "Production", "Random"))
    end = a["end"].median()
    beaten = (rand["end"] < end).mean()
    return {
        "ends above the Nifty 500": bool(end > index_end),
        "ends above production": bool(end > prod["end"].median()),
        f"beats at least 95% of random runs (beat {beaten:.0%})": bool(beaten >= 0.95),
        f"worst fall at most {MAX_DD_EXTRA:g} points deeper than production":
            bool(a["dd"].median() >= prod["dd"].median() - MAX_DD_EXTRA),
    }


def summary(df: pd.DataFrame, index: dict) -> Tuple[List[str], List[List[str]]]:
    """Headers and rows of the median (range) table."""
    pct, num = (lambda v: f"{v:.1f}%"), (lambda v: f"{v:.2f}")
    fields = [("Ending value", "end", rs), ("CAGR", "cagr", pct), ("Max drawdown", "dd", pct), ("Sharpe", "sharpe", num),
              ("t score", "t", num), ("Win rate", "win", pct), ("Trades per year", "per_year", "{:.0f}".format),
              ("Average holding (days)", "hold", "{:.0f}".format), ("Charges", "charges", rs), ("Slippage", "slip_paid", rs),
              ("Tax", "tax", rs), ("Average cash", "cash", pct), ("Lowest cash", "min_cash", rs),
              ("Extra tax if all sold at the end", "tax_if_sold", rs)]
    fields += [(str(y), str(y), pct) for y in range(int(START[:4]), int(END[:4]) + 1)]
    groups = dict(list(df.groupby("how", sort=False)))
    rows = [[label] + [f"{f(g[k].median())} ({f(g[k].min())} to {f(g[k].max())})" if g[k].notna().any() else "-"
                       for g in groups.values()]
            + [f(index[k]) if pd.notna(index.get(k, np.nan)) else "-"] for label, k, f in fields]
    return ["Median (range)", *groups, "Nifty 500"], rows


def print_results(df: pd.DataFrame, index: dict, version: str, base: str) -> None:
    headers, rows = summary(df, index)
    print(tabulate(rows, headers=headers, tablefmt="github", disable_numparse=True))
    groups = dict(list(df.groupby("how", sort=False)))
    for name, g in groups.items():
        if name[-1] in WEIGHTS or (name == "Random" and version[-1] in WEIGHTS):
            m = g[["held", "buys", "trims", "top_ups", "resize_cost", "per_year", "too_dear", "cash_short", "top_weight"]].median()
            print(f"{name} (medians): {m['held']:.1f} stocks held after a refresh, {m['buys']:.0f} new buys, {m['per_year']:.0f} full "
                  f"sales a year, {m['trims'] / YEARS:.0f} trims a year, {m['top_ups'] / YEARS:.0f} top-ups a year. Trims and top-ups cost "
                  f"{rs(m['resize_cost'])} in charges and slippage. Top {TOP} were {m['top_weight']:.0%} of the portfolio after a refresh. "
                  f"Target below one share: {m['too_dear']:.0f} times ({m['too_dear'] / (len(ORDERS['A']) * SLOTS[version[-1]]):.0%} of targets). "
                  f"Buys cut short by cash: {m['cash_short']:.0f}")
        elif "Version" in name:
            m = g[["buys", "small_buys", "past_top", "too_dear", "cash_short", "held"]].median()
            print(f"{name} (medians): {m['held']:.1f} stocks held after a refresh, {m['buys']:.0f} buys, "
                  f"{m['small_buys']:.0f} under half the target amount, {m['past_top']:.0f} past rank {SLOTS[name[-1]]}. "
                  f"Not bought: {m['too_dear']:.0f} times one share cost more than the amount per stock "
                  f"({m['too_dear'] / (m['buys'] + m['too_dear'] + m['cash_short']):.0%} of tries), "
                  f"{m['cash_short']:.0f} times cash had run out"
                  + (f", {g['sector_skips'].median():.0f} times the sector was full" if name[-1] in MAX_PER_SECTOR else "")
                  + (f", {g['far_skips'].median():.0f} times it was too far below the 52-week high" if name[-1] in NEAR_HIGH else ""))
    if version != base:
        a, b = groups[base], groups[version]
        print(f"{version} minus {base} (medians): " + ", ".join(
            f"{label} {rs(b[k].median() - a[k].median(), sign=True)}"
            for label, k in (("ending value", "end"), ("charges", "charges"), ("slippage", "slip_paid"), ("tax", "tax"))))
    rand = groups["Random"]
    if version[-1] not in WEIGHTS:
        print(f"Random refreshes that missed {version}'s counts: {rand['off_plan'].sum():.0f} of {len(rand) * len(ORDERS[version[-1]])}")


def reset_every_january(a: pd.Series, b: pd.Series) -> pd.Series:
    """Value of two pots put back to half and half at the start of each calendar year, moving money for free."""
    total, out = a.iloc[0] + b.iloc[0], []
    before = None
    for _, days in a.groupby(a.index.year):
        x, y = a[days.index], b[days.index]
        start = (x.iloc[0], y.iloc[0]) if before is None else before
        out.append(total / 2 * (x / start[0] + y / start[1]))
        total, before = out[-1].iloc[-1], (x.iloc[-1], y.iloc[-1])
    return pd.concat(out)


half_production = lru_cache(None)(lambda capital, slippage, dp: run_production(capital, costs(slippage, dp)))


def run_unique(capital: float, charges, plan=None, seed: int = 0) -> Tuple[dict, dict]:
    """Version A (or random picks) and production side by side, never holding the same stock."""
    steps, mine = simulate_steps(OPENS, CLOSES, ORDERS["A"], capital, charges, CFG.tax, plan, seed), {}
    mine["held"] = next(steps)

    def on_positions(day: pd.Timestamp, live: set) -> None:
        if day in ORDERS["A"]:
            try:
                mine["held"] = steps.send(live)
            except StopIteration as done:
                mine["result"], mine["held"] = done.value, done.value["holdings"][day]
        assert not live & set(mine["held"])

    production = run_production(capital, charges, blocked=lambda day: mine["held"], on_positions=on_positions)
    return mine["result"], production


unique_halves = lru_cache(None)(lambda capital, slippage, dp: run_unique(capital, costs(slippage, dp)))


def job_split(a: Tuple[str, float, bool, float, int, bool]) -> List[dict]:
    """Half in version A (or its random picks), half in production."""
    how, capital, slippage, dp, seed, unique = a
    half, charges = capital / 2, costs(slippage, dp)
    if unique:
        m, p = unique_halves(half, slippage, dp)
        if how == "Random":
            m, p = run_unique(half, charges, m["plan"], seed)
    else:
        m, p = simulate(OPENS, CLOSES, ORDERS["A"], half, charges, CFG.tax), half_production(half, slippage, dp)
        if how == "Random":
            m = simulate(OPENS, CLOSES, ORDERS["A"], half, charges, CFG.tax, m["plan"], seed)
    mine, live = m["curve"], p["equity_df"][["equity", "cash"]]
    assert list(mine.index) == list(live.index)
    slip = (m["turnover"] + p["buy_turnover"] + p["sell_turnover"]) * SLIPPAGE_PCT / 100 if slippage else 0.0
    trades = m["trades"] + [(t.pnl, t.holding_days) for t in p["closed_trades"]]
    base = {"slippage": slippage, "dp": dp, "seed": seed, "a_share": mine["equity"].iloc[-1] / (mine + live)["equity"].iloc[-1],
            "correlation": mine["equity"].pct_change().corr(live["equity"].pct_change())}
    rows = [{**base, "how": how, **metrics(mine + live, capital, trades), "charges": m["charges"] + p["total_charges"] - slip,
             "slip_paid": slip, "tax": m["tax"] + p["total_tax"], "tax_if_sold": m["tax_if_sold"] + p["liquidation_tax_estimate"]}]
    if how != "Random":
        reset = pd.DataFrame({"equity": reset_every_january(mine["equity"], live["equity"]), "cash": np.nan})
        rows.append({**base, "how": "Reset every January", **metrics(reset, capital, [])})
    return rows


def split(unique: bool) -> None:
    init()
    capital, name = CFG.capital.total_capital, "Half and half"
    print(f"Half in version A, half in production, {'never the same stock' if unique else 'stocks may be in both'}, {START} to {END}, starting with {rs(capital)}. Stocks used: {len(DFS)}.")
    print("Today's stock list is used, so every stock result looks better than reality (survivorship bias).")
    whole = [(h, "A", capital, slip, dp, 0) for slip in (True, False) for h in ("Version A", "Production") for dp in DP]
    halves = [(name, capital, slip, dp, 0, unique) for slip in (True, False) for dp in DP]
    halves += [("Random", capital, slip, DP[i % len(DP)], i, unique) for slip in ((True,) if unique else (True, False))
               for i in range(SEEDS)]  # unique random runs each need a full production run, so only with slippage
    with get_context("spawn").Pool(8, initializer=init) as pool:
        halves.sort(key=lambda j: j[2:4])  # same costs together, so each production run is reused
        parts = pool.map_async(job_split, halves, chunksize=len(halves) // (2 * len(DP)) + 1)
        df = pd.DataFrame(pool.map(job, whole, chunksize=1) + [row for rows in parts.get() for row in rows])
    Path("reports").mkdir(exist_ok=True)
    df.to_csv(f"reports/monthly_momentum_split{'_unique' if unique else ''}.csv", index=False)
    index = index_row(capital)
    for slip, label in ((True, f"After charges, tax and {SLIPPAGE_PCT}% slippage per side"), (False, "Without slippage")):
        headers, rows = summary(df[df["slippage"] == slip], index)
        print(f"\n{label}\n" + tabulate(rows, headers=headers, tablefmt="github", disable_numparse=True))
    main_runs = df[df["slippage"]]
    med = main_runs.groupby("how").median(numeric_only=True)
    print()
    for h in (name, "Reset every January"):
        better = med.loc[h, "dd"] - med.loc["Version A", "dd"]
        ok = better >= DD_BETTER and med.loc[h, "end"] > med.loc["Production", "end"]
        print(f"{h}: " + "; ".join(f"{'pass' if v else 'FAIL'}: {k}" for k, v in verdict(main_runs, index["end"], h).items())
              + f". Worst fall {better:.1f} points smaller than version A's, {DD_BETTER:g} needed. AIM {'MET' if ok else 'MISSED'}")
    print(f"Version A's pot was {med.loc[name, 'a_share']:.0%} of the money at the end. "
          f"Daily returns of the two pots have a correlation of {med.loc[name, 'correlation']:.2f}")


def without_best_year(row: pd.Series) -> float:
    """Yearly return (%) over the other calendar years."""
    years = sorted(row[[str(y) for y in range(int(START[:4]), int(END[:4]) + 1)]] / 100 + 1)
    return (np.prod(years[:-1]) ** (1 / (len(years) - 1)) - 1) * 100


def top_five(gains: List[Tuple[str, float]]) -> Tuple[Tuple[str, ...], float]:
    """The 5 most profitable stocks and their share of the total profit."""
    total = pd.DataFrame(gains, columns=["symbol", "pnl"]).groupby("symbol")["pnl"].sum().sort_values(ascending=False)
    return tuple(total.index[:5]), total.iloc[:5].sum() / total.sum() * 100


def job_without_top_five(a: Tuple[str, str, float, float]) -> dict:
    """Run once, then again with that run's 5 most profitable stocks never bought."""
    how, version, capital, dp = a
    charges = costs(True, dp)
    if how == "Production":
        r = run_production(capital, charges)
        gains = [(t.symbol, t.pnl) for t in r["closed_trades"]]
        gains += [(s, p["qty"] * (CLOSES[s].ffill().iloc[-1] - p["entry_price"]) - p.get("buy_charges", 0.0))
                  for s, p in r["open_positions"].items()]
        assert np.isclose(sum(g for _, g in gains) - r["total_tax"], r["ending_equity"] - capital, rtol=1e-3)
        banned, share = top_five(gains)
        curve = run_production(capital, charges, banned)["equity_df"]
    else:
        r = simulate(OPENS, CLOSES, ORDERS[version], capital, charges, CFG.tax, **rules(version))
        banned, share = top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])
        orders = {day: [s for s in order if s not in banned] for day, order in ORDERS[version].items()}
        curve = simulate(OPENS, CLOSES, orders, capital, charges, CFG.tax, **rules(version))["curve"]
    m = metrics(curve, capital, [])
    return {"how": how, "dp": dp, "banned": ", ".join(banned), "share": share, "end": m["end"], "cagr": m["cagr"], "dd": m["dd"]}


def compare(end: str) -> None:
    """Versions A to E beside production, the Nifty 500 and each version's own random portfolios."""
    suffix = "" if end == COMPARE_END else "_all_data"
    left_out = init(end)
    capital = CFG.capital.total_capital
    names = {f"Version {v}": v for v in "ABCDE"}
    print(f"Versions A to E, {START} to {END}, {rs(capital)}, after charges, tax and {SLIPPAGE_PCT}% slippage per side. "
          f"Stocks used: {len(DFS)}. Left out: {', '.join(left_out)}")
    print("Today's stock list is used, so every stock result looks better than reality (survivorship bias).")
    runs = [(h, v, capital, dp) for h, v in [*names.items(), ("Production", "A")] for dp in DP]
    jobs = [(h, v, c, True, dp, 0) for h, v, c, dp in runs]
    rand_jobs = [("Random", v, capital, True, DP[i % len(DP)], i) for v in "ABCDE" for i in range(SEEDS)]
    with get_context("spawn").Pool(8, initializer=init, initargs=(end,)) as pool:
        less = pool.map_async(job_without_top_five, runs, chunksize=1)
        df = pd.DataFrame(pool.map(job, jobs + rand_jobs, chunksize=1))
        less = pd.DataFrame(less.get())
    df["version"] = [j[1] for j in jobs + rand_jobs]
    Path("reports").mkdir(exist_ok=True)
    df.to_csv(f"reports/monthly_momentum_compare{suffix}.csv", index=False)
    less.to_csv(f"reports/monthly_momentum_compare_without_top5{suffix}.csv", index=False)

    main_runs, rand, index = df[df["how"] != "Random"], df[df["how"] == "Random"], index_row(capital)
    headers, rows = summary(main_runs, index)
    for label, k, f in (("ending value", "end", rs), ("max drawdown", "dd", "{:.1f}%".format), ("t score", "t", "{:.2f}".format)):
        rows.append([f"Its random picks: {label}"] + [f"{f(g[k].median())} ({f(g[k].min())} to {f(g[k].max())})"
                                                     for _, g in rand.groupby("version")] + ["-", "-"])
    print(tabulate(rows, headers=headers, tablefmt="github", disable_numparse=True))

    results = {h: verdict(pd.concat([main_runs, rand[rand["version"] == v]]), index["end"], h) for h, v in names.items()}
    print()
    for h, res in results.items():
        print(f"{h}: {'PASS' if all(res.values()) else 'FAIL'}. " + "; ".join(f"{'pass' if ok else 'FAIL'}: {n}" for n, ok in res.items()))

    print("\nHow much depends on one year or five stocks (medians)")
    years = [str(y) for y in range(int(START[:4]), int(END[:4]) + 1)]
    rows = []
    for h, g in main_runs.groupby("how", sort=False):
        x = less[less["how"] == h]
        rows.append([h, g[years].median().idxmax(), f"{g['cagr'].median():.1f}%", f"{g.apply(without_best_year, axis=1).median():.1f}%",
                     f"{x['share'].median():.0f}%", rs(g["end"].median()), rs(x["end"].median()), f"{x['cagr'].median():.1f}%",
                     f"{x['dd'].median():.1f}%", x["banned"].iloc[len(DP) // 2]])
    best = max(years, key=lambda y: index[y])
    rows.append(["Nifty 500", best, f"{index['cagr']:.1f}%", f"{without_best_year(pd.Series(index)):.1f}%", "-", rs(index["end"]), "-", "-", "-", "-"])
    print(tabulate(rows, headers=["", "Best year", "CAGR", "Yearly return without it", "Top 5 stocks' share of profit", "Ending value",
                                  "Ending value without them", "CAGR without them", "Max drawdown without them", "Top 5 (middle run)"],
                   tablefmt="github", disable_numparse=True))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=tuple(SELL_BELOW), default="A")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--all-data", action="store_true", help="with --compare: run to the last date instead of 2024")
    ap.add_argument("--start", default=START, help="first day, YYYY-MM-DD; rankings still use earlier prices")
    ap.add_argument("--split", action="store_true", help="half in version A, half in production")
    ap.add_argument("--unique", action="store_true", help="with --split: a stock can be in one pot only")
    args = ap.parse_args()
    if args.split:
        return split(args.unique)
    if args.compare:
        return compare(END if args.all_data else COMPARE_END)
    letter = args.version
    version, base = f"Version {letter}", BASELINE.get(letter, "A")
    period = (END, args.start)
    suffix = "" if args.start == START else f"_from_{args.start}"
    left_out = init(*period)
    print(f"{version}, {START} to {END}. Stocks used: {len(DFS)}. Left out of every version: {', '.join(left_out)}")
    print("Today's stock list is used, so every stock result looks better than reality (survivorship bias).")
    shown = [(f"Version {v}", v) for v in sorted({base, letter})] + [("Production", letter)]
    capital = CFG.capital.total_capital
    capitals = (capital, LARGE_CAPITAL) if letter in "CE" else (capital,)
    jobs = [(h, v, c, slip, dp, 0) for c in capitals for slip in (True, False) for h, v in shown for dp in DP]
    jobs += [("Random", letter, c, slip, DP[i % len(DP)], i) for c in capitals for slip in (True, False) for i in range(SEEDS)]
    with get_context("spawn").Pool(8, initializer=init, initargs=period) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=1))
    Path("reports").mkdir(exist_ok=True)
    df.to_csv(f"reports/monthly_momentum_{letter}{suffix}.csv", index=False)
    for c in capitals:
        for slip, label in ((True, f"After charges, tax and {SLIPPAGE_PCT}% slippage per side"), (False, "Without slippage")):
            print(f"\nStarting with {rs(c)}. {label}")
            print_results(df[(df["capital"] == c) & (df["slippage"] == slip)], index_row(c), version, f"Version {base}")
        if letter != base and letter not in FIRST_DAY:  # needs the same refresh days
            print_shared(letter, base, c)
    main_runs, index = df[(df["capital"] == capital) & df["slippage"]], index_row(capital)
    res = verdict(main_runs, index["end"], version)
    print("\n" + "\n".join(f"{'PASS' if ok else 'FAIL'}: {name}" for name, ok in res.items()))
    print(f"{version.upper()}: {'PASS' if all(res.values()) else 'FAIL'}")
    if letter in "FGH":
        med = main_runs.groupby("how")[["dd", "end"]].median()
        better = med.loc[version, "dd"] - med.loc["Version A", "dd"]
        ok = better >= DD_BETTER and med.loc[version, "end"] > med.loc["Production", "end"]
        if letter == "F":
            print(f"Filter blocked buying at {len(NO_BUY['F'])} of {len(ORDERS['F'])} refreshes.")
        print(f"Worst fall {better:.1f} points smaller than version A's, {DD_BETTER:g} needed. AIM {'MET' if ok else 'MISSED'}")
    if letter in "VW":
        ends = main_runs[main_runs["how"].isin([version, "Version A"])].pivot(index="dp", columns="how", values="end")
        above = (ends[version] > ends["Version A"]).sum()
        print(f"Ends above version A in {above} of {len(ends)} runs. {'AIM MET' if above == len(ends) else 'AIM MISSED'}"
              + (" (its second part, 18 refresh days, is not run here)" if letter == "W" else ""))
    t = main_runs.loc[main_runs["how"] == version, "t"].median()
    print(f"t score {t:.2f} against {T_NEEDED}: {'clears it' if t >= T_NEEDED else 'could be luck'}")


if __name__ == "__main__":
    main()
