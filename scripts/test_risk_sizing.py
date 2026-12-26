"""
scripts/test_risk_sizing.py
===========================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood) that risks 2% of the portfolio on each purchase
instead of putting 1/20 of it in each stock, over ten years (December 2016 to December 2026).

  venv/bin/python scripts/test_risk_sizing.py    # writes reports/risk_sizing.csv; run scripts/test_10yr.py first
Needs what scripts/test_10yr.py needs. Ranking, monthly check, selling below rank 100, costs, tax and the Rs 1 crore limit are unchanged.

Risk needs a stop-loss, and the live strategy has none, so this was chosen here and not by the user:
  stop     purchase price less 2 x ATR (average true range of the 20 days before the purchase, in % of the price). It never moves. A stock
           that closes below it is sold at the next open; the cash waits for the next monthly check.
  size     2% of the portfolio / (purchase price - stop). Highest rank first, at most 20 stocks, no borrowing. When the cash left covers
           less than half of the next purchase, buying ends for that check.
The top 20 stocks have a median ATR of 4.2% (measured before running), so a stop is about 8% away and a purchase about 24% of the
portfolio: the cash is used up after about 4 stocks.

Fixed before running. "2% risk" is better than the live rule (its runs are in reports/ten_years.csv) only if it passes all six:
  1. it ends higher in 7 of 7 runs on the 21st           2. it ends higher on at least 22 of the dates 1 to 28
  3. and in at least 70 of 90 draws with 20% of the stocks missing          4. and without each run's own 5 best stocks
  5. and on at least 22 dates with 0.5% slippage for both                   6. its median worst fall is at most 2 points deeper
For information, on dates 1 to 28, to see what comes from the stop, the sizes and the smaller number of stocks: see NAMES.
"""

from __future__ import annotations

import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_10yr as ten
from scripts import test_dated_650 as d650
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.test_weekly_cci import HALVES, LIVE, halves, live_runs
from src.formatting import rs

IDEA, ATR_DAYS, MAX_DEEPER = "2% risk", 20, 2.0
NAMES = {  # name -> (ATRs to the stop, or None; arguments of the simulator)
    IDEA: (2, {"risk": 0.02}),
    "2% risk, never sold at the stop": (2, {"risk": 0.02, "use_stop": False}),
    "equal, 4 stocks, no stop": (None, {"slots": 4}),
    "equal, 20 stocks, with the stop": (2, {}),
    "2% risk, stop 3 ATR": (3, {"risk": 0.02}),
    "2% risk, at most 15% a stock": (2, {"risk": 0.02, "max_weight": 0.15}),
    "0.5% risk": (2, {"risk": 0.005}),
    "0.5% risk, never sold at the stop": (2, {"risk": 0.005, "use_stop": False}),
}
CSV = Path("reports/risk_sizing.csv")


def atr_share(high: pd.DataFrame, low: pd.DataFrame, close: pd.DataFrame, days: int = ATR_DAYS) -> pd.DataFrame:
    """Average true range of the `days` days before each day, as a share of the last close before it."""
    before = close.ffill().shift(1)
    true_range = np.maximum(high, before) - np.minimum(low, before)
    return (true_range.rolling(days, min_periods=days // 2).mean() / close.ffill()).shift(1)


@lru_cache(maxsize=None)
def atr() -> pd.DataFrame:
    high, low, close = (pd.DataFrame({s: d.set_index("dt")[c] for s, d in mm.DFS.items()}).sort_index() for c in ("high", "low", "close"))
    return atr_share(high, low, close).loc[mm.CLOSES.index, mm.CLOSES.columns]


def simulate(name: str, date: int, dp: float, gone: set = frozenset()) -> dict:
    stop, more = NAMES[name]
    return d650.simulate("650", date, d650.LIMIT, dp, gone, start=mm.START, stop_gap=None if stop is None else stop * atr(), **more)


def job(a: Tuple[str, int, str, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks) or thinned (20% of the stocks missing)."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":  # the same stocks as in scripts/test_10yr.py
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = simulate(name, date, dp, gone)
    if kind == "without":
        r = simulate(name, date, dp, set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    trades = pd.DataFrame(r["closed"] + r["still_held"])
    pot = trades["bought"].map(r["curve"]["equity"])  # that day's close, near enough to the open
    size, stopped = trades["cost"] / pot * 100, trades["stopped"].eq(True)
    loss, best = trades["pnl"][stopped] / pot[stopped] * 100, trades.groupby("symbol")["pnl"].sum()
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "size": size.median(), "largest": size.max(), "bought": len(trades),
            "stopped": stopped.sum(), "stop_result": loss.median(), "stop_worst": loss.min(), "best": best.idxmax(), "best_pnl": best.max()}


def checks(df: pd.DataFrame, idea: str = IDEA) -> Dict[str, bool]:
    """The pass mark from the top of this file. df: runs of the idea and of the live rule."""
    base, main = df[df["slip"] == 0.1], df[(df["kind"] == "main") & (df["dp"] == ex.DP)]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = main[main["slip"] == 0.1]
    runs, days, draws, dear = (ex.ahead(g, idea, LIVE) for g in (part["main"], dates, part["thinned"], main[main["slip"] == uni.HIGH_SLIPPAGE]))
    less, fall = part["without"].groupby("name")["end"].median(), dates.groupby("name")["dd"].median()
    return {f"higher in 7 of 7 runs on the 21st ({runs})": runs == 7,
            f"higher on at least {vr.DATES_NEEDED} of 28 dates ({days})": days >= vr.DATES_NEEDED,
            f"higher in at least {ex.DRAWS_NEEDED} of {vr.DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
            f"higher without its 5 best stocks ({rs(less[idea])} against {rs(less[LIVE])})": bool(less[idea] > less[LIVE]),
            f"higher on at least {vr.DATES_NEEDED} dates with {uni.HIGH_SLIPPAGE}% slippage ({dear})": dear >= vr.DATES_NEEDED,
            f"worst fall at most {MAX_DEEPER:.0f} points deeper ({fall[idea]:.1f}% against {fall[LIVE]:.1f}%)": bool(fall[idea] >= fall[LIVE] - MAX_DEEPER)}


def live() -> pd.DataFrame:
    """The live rule's runs, with those at 0.5% slippage that `live_runs` leaves out."""
    d = pd.read_csv(ten.CSV)
    dear = d[(d["span"] == "ten years") & (d["name"] == "650") & (d["slip"] == uni.HIGH_SLIPPAGE)].assign(name=LIVE)
    return pd.concat([live_runs(), halves(dear)])


def report(df: pd.DataFrame) -> None:
    df = pd.concat([live(), halves(df)])
    base = df[(df["kind"] == "main") & (df["slip"] == 0.1)]
    dates, names = base[base["dp"] == ex.DP], [LIVE, *NAMES]
    money = ("end", "charges", "tax", "best_pnl")
    show = lambda k, v: "" if pd.isna(v) else rs(v) if k in money else f"{v:.2f}"
    fields = ["end", "cagr", "dd", "sharpe", "win", "per_year", "hold", "held", "cash", "size", "largest", "bought", "stopped", "stop_result", "stop_worst",
              "charges", "tax", "best_pnl", *map(str, range(2017, 2027)), *HALVES]
    print(f"\n{mm.START} to {mm.END}, {rs(mm.CFG.capital.total_capital)} at the start. Median of dates 1 to 28")
    of = {n: dates[dates["name"] == n] for n in names}
    rows = [[k, *(show(k, g[k].median()) for g in of.values())] for k in fields]
    rows += [["lowest to highest end", *(f"{rs(g['end'].min())} to {rs(g['end'].max())}" for g in of.values())],
             ["deepest fall", *(f"{g['dd'].min():.1f}" for g in of.values())],
             ["largest purchase of any date", *(show("", g["largest"].max()) for g in of.values())],
             ["best stock, most often", *(g["best"].mode()[0] for g in of.values())]]
    rows += [[f"dates ahead of live: {k}", "", *(ex.ahead(dates.assign(end=dates[k]), n, LIVE) for n in NAMES)] for k in ("end", "dd", "sharpe", *HALVES)]
    print(tabulate(rows, headers=["", *names], tablefmt="github", disable_numparse=True))
    for kind, title in (("main", "The 21st, 7 runs"), ("thinned", "20% of the stocks missing"), ("without", "Without its 5 best stocks")):
        g = df[(df["kind"] == kind) & (df["slip"] == 0.1) & (df["day"] == uni.DATE)].groupby("name")
        print(f"{title}: " + "; ".join(f"{n} {rs(g['end'].median()[n])} ({rs(g['end'].min()[n])} to {rs(g['end'].max()[n])}), worst fall {g['dd'].median()[n]:.1f}%"
                                       for n in (LIVE, IDEA)))
    i = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500 index, no costs or dividends: {rs(i['end'])}, {i['cagr']:.1f}% a year, worst fall {i['dd']:.1f}%")
    res = checks(df[df["name"].isin([IDEA, LIVE])])
    print(f"\n{IDEA} against the live rule: {'BETTER' if all(res.values()) else 'NOT BETTER'}, {sum(res.values())} of 6")
    for text, ok in res.items():
        print(f"  {'pass' if ok else 'FAIL'}: {text}")


def init() -> None:
    ten.init(ten.END)


def main() -> None:
    init()  # fails here if prices are missing; a pool would restart its workers forever
    old = live_runs().query("kind == 'main' and day == @uni.DATE and dp == @ex.DP")["end"].iloc[0]
    now = ten.job(("ten years", "main", uni.DATE, "650", 0.1, ex.DP, -1))["end"]
    assert abs(old - now) < 1, f"{ten.CSV} is out of date: {old} against {now}"
    dps = [float(dp) for dp in mm.DP]
    jobs = [("main", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs += [("main", d, IDEA, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES]
    jobs += [("main", uni.DATE, IDEA, 0.1, dp, -1) for dp in dps if dp != ex.DP]
    jobs += [("without", uni.DATE, IDEA, 0.1, dp, -1) for dp in dps]
    jobs += [("thinned", uni.DATE, IDEA, 0.1, ex.DP, i) for i in range(vr.DRAWS)]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, sorted(jobs, key=lambda j: j[1]), chunksize=4))
    df.to_csv(CSV, index=False)
    report(df)


if __name__ == "__main__":
    main()
