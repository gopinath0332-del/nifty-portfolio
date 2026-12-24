"""
scripts/test_regime_filter.py
=============================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood, Rs 1 crore a day, from July 2021) that leaves the
market while the Nifty 500 is in the sell state of its weekly Supertrend (ATR 1, multiplier 2.5), and holds gold (GOLDBEES) meanwhile.

  venv/bin/python scripts/test_regime_filter.py    # writes reports/regime_filter.csv; run scripts/test_dated_650.py first
  venv/bin/python scripts/regime_filter_report.py  # the HTML report, after it
Needs what scripts/test_dated_650.py needs and scripts/fetch_etf.py once.

The user's idea. Rules, costs and kinds of run are those of scripts/test_dated_650.py. Added here:
  signal     known after the last close of the week (Monday to Sunday, so special weekend sessions count), traded at the next open
  sell       every stock is sold at that open; one that cannot trade is tried again each day. The monthly checks buy nothing
  buy        at the first open after a buy signal the best 20 are bought from a fresh ranking; monthly checks go on as before
  cash       the money waits as cash and earns nothing
  gold       the money buys GOLDBEES after the stocks are sold, and all of it is sold before the stocks are bought again
Gold trades at the day's open, or at the close when the open is more than 3% from both the previous and that day's close (bad data,
see the README of the data folder). It pays the same charges and slippage as shares, without STT. Every gain is short term and taxed at
30% plus cess, the highest slab; the user's own slab is not known. Units are sold to pay the April tax.

Fixed before running. "cash" or "gold" is better than the live rule only if it passes the six checks of scripts/test_universe.py
("2020-2024" is July 2021 to 2024 here), with 0.5% slippage for both in the last one. Worst fall and Sharpe are reported, not judged.
For information, on dates 1 to 28: buying back only at the next monthly check, gold traded at the close, gold taxed at 20%, and Supertrend
(1, 2), (1, 3) and (10, 3). On the 21st: 100 runs in which the same signal is moved by a random number of days, which shows whether its
timing matters. "2020": the same three rules on the Nifty 500 as it stood, without a trading limit, from January 2020, to include the crash.

The signal changes only about twelve times, on the same days in every run, so the 28 dates are far from independent.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, NamedTuple, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_dated_650 as d650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.test_chartink_supertrend import compute_supertrend
from src.formatting import rs
from src.momentum import rank_per_volatility

GOLD_CSV = "../backtest-data/etf-nse/daily/GOLDBEES_3693569.csv"
SETTING, SLAB, BAD_OPEN = (1, 2.5), 30.0, 0.03
CSV = Path("reports/regime_filter.csv")
CRASH_START = "2020-01-01"


class Rule(NamedTuple):
    gold: bool
    setting: Tuple[int, float] = SETTING
    wait: bool = False  # buy back at the next monthly check
    at_close: bool = False  # trade gold at the close
    tax: float = SLAB
    part: float = 1.0  # of the money that buys gold; the rest stays cash


LIVE, JUDGED = "live 650", ("cash", "gold")
NAMES = (LIVE, *JUDGED)
RULES = {"cash": Rule(False), "gold": Rule(True), "cash, buy back at the check": Rule(False, wait=True), "gold, buy back at the check": Rule(True, wait=True),
         "gold, traded at the close": Rule(True, at_close=True), "gold, taxed at 20%": Rule(True, tax=20.0),
         **{f"{k} {s}": Rule(k == "gold", s) for s in ((1, 2.0), (1, 3.0), (10, 3.0)) for k in JUDGED}}

# Half in gold, half in cash: run by scripts/half_gold_report.py. Kept out of RULES, which main() runs
HALF = {"half gold": Rule(True, part=0.5), **{f"half gold {s}": Rule(True, s, part=0.5) for s in ((1, 2.0), (1, 3.0), (10, 3.0))}}


def in_sell_state(index: pd.DataFrame, calendar: pd.DatetimeIndex, period: int, multiplier: float) -> pd.Series:
    """True on the days before which the last finished week closed on the sell side of the Supertrend."""
    week = index.resample("W-SUN").agg({"high": "max", "low": "min", "close": "last"}).dropna()  # labelled with the Sunday
    sell = compute_supertrend(week, period, multiplier)["supertrend_dir"] < 0
    return pd.Series(sell.astype(float).reindex(calendar - pd.Timedelta(days=1), method="ffill").to_numpy() == 1, index=calendar)


def until_next_check(off: pd.Series, checks: List[pd.Timestamp]) -> pd.Series:
    """Stay out after a buy signal until the next monthly check."""
    out, now = [], False
    for day, sell in off.items():
        now = sell or (now and day not in checks)
        out.append(now)
    return pd.Series(out, index=off.index)


def buy_back_days(off: pd.Series, checks: List[pd.Timestamp]) -> List[pd.Timestamp]:
    """First day back in stocks, once the strategy has started."""
    back = ~off & off.shift(1, fill_value=False)
    return [d for d in off.index[back] if d > min(checks)]


def gold_fill(gold: pd.DataFrame) -> pd.Series:
    """The open, or the close where the open is far from both closes around it."""
    bad = ((gold["open"] / gold["close"].shift(1) - 1).abs() > BAD_OPEN) & ((gold["open"] / gold["close"] - 1).abs() > BAD_OPEN)
    return gold["open"].mask(bad, gold["close"])


@lru_cache(maxsize=None)
def gold_prices() -> pd.DataFrame:
    d = pd.read_csv(GOLD_CSV)
    d.index = pd.to_datetime(d["date"]).dt.tz_localize(None).dt.normalize()
    d["fill"] = gold_fill(d)
    assert (~mm.CLOSES.index.isin(d.index)).sum() <= 2, "gold prices are missing on trading days"  # 2018-11-07 and 2019-05-07: no gold trades then
    return d[["open", "close", "fill"]].reindex(mm.CLOSES.index, method="ffill")


@lru_cache(maxsize=None)
def signal(setting: Tuple[int, float]) -> pd.Series:
    return in_sell_state(mm.index_prices().loc[:mm.END], mm.CLOSES.index, *setting)


@lru_cache(maxsize=None)
def rank_on(day: pd.Timestamp) -> List[str]:
    return rank_per_volatility(pd.DataFrame({s: d.set_index("dt")["close"] for s, d in mm.DFS.items()}).sort_index(), day)


def state(rule: Rule, date: int, shift: int = 0) -> pd.Series:
    """True on the days the strategy is out of stocks. shift: move the signal by that many trading days, end to start."""
    off = signal(rule.setting)
    off = pd.Series(np.roll(off, shift), index=off.index)
    return until_next_check(off, list(dated.ranking(date))) if rule.wait else off


def simulate(name: str, date: int, dp: float, gone: set = frozenset(), shift: int = 0, universe: str = "650", limit: int = d650.LIMIT,
             gold: pd.DataFrame = None) -> dict:
    if name == LIVE:
        return d650.simulate(universe, date, limit, dp, gone, mm.START)
    rule = (RULES | HALF)[name]
    off, checks = state(rule, date, shift), list(dated.ranking(date))
    more = {}
    if rule.gold:
        gold, charges = gold_prices() if gold is None else gold, dataclasses.replace(mm.costs(True, dp), stt_pct=0.0)
        more = {"park": pd.DataFrame({"on": off, "fill": gold["close" if rule.at_close else "fill"], "close": gold["close"]}),
                "park_charges": charges, "park_tax": rule.tax, "park_part": rule.part}
    weak = pd.DataFrame(np.repeat(off.to_numpy()[:, None], mm.CLOSES.shape[1], axis=1), index=off.index, columns=mm.CLOSES.columns)
    return d650.simulate(universe, date, limit, dp, gone, mm.START, more_checks={d: rank_on(d) for d in buy_back_days(off, checks)},
                         weak=weak, weak_daily=True, **more) | {"off": off}


def job(a: Tuple[str, int, str, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks), thinned (20% of the stocks missing), moved (draw = days) or 2020."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    more, gone = {"universe": uni.LIVE, "limit": 0} if kind == "2020" else {}, set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = simulate(name, date, dp, gone, draw if kind == "moved" else 0, **more)
    if kind == "without":
        r = simulate(name, date, dp, set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "out": r["off"].mean() * 100 if "off" in r else 0.0,
            "gold_pnl": sum(t["gain"] or 0.0 for t in r["park_trades"])}


def init_2020() -> None:
    dated.init(CRASH_START)


def same(df: pd.DataFrame) -> None:
    """The live rule's runs must equal reports/dated_650.csv."""
    keys = ["kind", "day", "slip", "dp", "draw"]
    pick = lambda d, n: d[(d["name"] == n) & d["kind"].isin(["main", "without", "thinned"])].round({"dp": 6}).set_index(keys)["end"]
    pair = pd.concat([pick(df, LIVE), pick(pd.read_csv(d650.CSV), d650.NOW)], axis=1, join="inner")
    assert len(pair) == len(pick(df, LIVE)) and np.allclose(*pair.to_numpy().T, atol=1), f"the live 650 no longer gives its earlier results:\n{pair}"
    print(f"{len(pair)} runs of the live 650 equal {d650.CSV}")


def report(df: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "win", "per_year", "charges", "tax", "gold_pnl", "out", "cash", *map(str, range(2021, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "charges", "tax", "gold_pnl") else f"{v:.2f}"
    table = lambda rows, heads: print(tabulate(rows, headers=heads, tablefmt="github", disable_numparse=True))
    for title, g in ((f"Day {uni.DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates[dates["name"].isin(NAMES)]),
                     (f"20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]), ("Without each run's 5 best stocks", part["without"]),
                     ("Nifty 500 as it stood, from January 2020, dates 1 to 28", df[df["kind"] == "2020"])):
        years = [*fields[:11], "2020", *fields[11:]] if "2020," in title else fields
        med = g.groupby("name")[years].median()
        print(f"\n{title}")
        table([[k, *(show(k, med.loc[n, k]) for n in NAMES)] for k in years], ["", *NAMES])
        if "Dates" in title or "2020," in title:
            print({n: {k: ex.ahead(g.assign(end=g[k]), n, LIVE) for k in ("end", "dd", "sharpe", *years[years.index("cash") + 1:])} for n in JUDGED}, "dates ahead of 28")
    print("\nDates 1 to 28, all rules")
    table([[n, rs(g["end"].median()), *(f"{g[k].median():.1f}" for k in ("cagr", "dd")), f"{g['sharpe'].median():.2f}", f"{g['out'].median():.0f}%",
            *(ex.ahead(dates.assign(end=dates[k]), n, LIVE) if n != LIVE else "-" for k in ("end", "dd", "sharpe"))]
           for n, g in ((n, dates[dates["name"] == n]) for n in (LIVE, *RULES))],
          ["", "End", "CAGR", "Worst fall", "Sharpe", "Out", "Ahead", "Smaller fall", "Higher Sharpe"])
    for n in JUDGED:
        moved, real = part["moved"][part["moved"]["name"] == n], part["main"][part["main"]["name"] == n].median(numeric_only=True)
        print(f"\n{n}: the real signal beats {(moved['end'] < real['end']).sum()} of {len(moved)} moved signals (median {rs(moved['end'].median())}); "
              f"smaller worst fall than {(moved['dd'] < real['dd']).sum()} (median {moved['dd'].median():.1f}%)")
        res = uni.checks(df[df["kind"].isin(["main", "without", "thinned"])], n, LIVE, uni.HIGH_SLIPPAGE)
        print(f"{n}: {'BETTER' if all(res.values()) else 'NOT BETTER'}")
        for text, ok in res.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")


def main() -> None:
    d650.init()  # fails here if prices are missing; a pool would restart its workers forever
    gold, off = gold_prices(), signal(SETTING)
    print("Signal changes:")
    for day in off.index[off != off.shift(1, fill_value=False)]:
        g = gold.loc[day]
        print(f"  {day:%a %Y-%m-%d} {'SELL stocks' if off[day] else 'BUY stocks '} gold open {g['open']}, close {g['close']}, used {g['fill']}")
    dps = [float(dp) for dp in mm.DP]
    jobs = [("main", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in (LIVE, *RULES)]
    jobs += [("main", d, n, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs += [("main", uni.DATE, n, 0.1, dp, -1) for dp in dps if dp != ex.DP for n in NAMES]
    jobs += [("without", uni.DATE, n, 0.1, dp, -1) for dp in dps for n in NAMES]
    jobs += [("thinned", uni.DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in NAMES]
    shifts = np.random.default_rng(0).choice(np.arange(20, len(off) - 20), 100, replace=False)
    jobs += [("moved", uni.DATE, n, 0.1, ex.DP, int(k)) for k in shifts for n in JUDGED]
    with get_context("spawn").Pool(8, initializer=d650.init) as pool:
        rows = pool.map(job, jobs, chunksize=6)
    with get_context("spawn").Pool(8, initializer=init_2020) as pool:
        rows += pool.map(job, [("2020", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in NAMES], chunksize=3)
    df = pd.DataFrame(rows)
    df.to_csv(CSV, index=False)
    same(df)
    report(df)


if __name__ == "__main__":
    argparse.ArgumentParser(description="See the top of this file.").parse_args()
    main()
