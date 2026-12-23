"""
scripts/test_ema_exit.py
========================
Research benchmark: monthly momentum that also sells a stock closing below its own 200-day EMA.

  venv/bin/python scripts/test_ema_exit.py    # writes reports/ema_exit.csv

Rules, costs and tax are those of scripts/test_monthly_momentum.py: 20 stocks, 0.1% slippage per side, Rs 2,00,000.
  A            sell below rank 50 (no EMA rule)
  L            sell below rank 100 (no EMA rule), the live rule
  50 daily     A, and sell at the next open after any close below the 200 EMA; the cash waits for the next monthly check
  50 monthly   A, and at the monthly check also sell stocks whose last close was below the 200 EMA
  100 daily, 100 monthly   the same added to L. Information only: not part of the question
With an EMA rule, a stock below its EMA is not bought either, otherwise it would be bought straight back.

Each is run on the last Monday (day 0) with 7 slightly different DP charges, on the 1st to 18th trading day of the month,
on the same days with each run's own 5 best stocks never bought, and with a random 20% of the stocks missing (90 draws).

Fixed before running. "50 daily" or "50 monthly" is better than L (and, reported separately, than A) only if all hold:
  1. it ends higher in 7 of 7 runs on the last Monday
  2. it ends higher on at least 14 of the 18 other days
  3. its median return over those days is higher in 2020-2024 and also in 2025-2026
  4. its median over those days is higher without the 5 best stocks
  5. it ends higher in at least 70 of the 90 draws with missing stocks
Worst fall is reported but not judged: the user dropped that limit on 2026-12-22.
No random portfolios are run: they test the ranking, which does not change here.
"""

from __future__ import annotations

import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Callable, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_monthly_momentum as mm
from scripts.test_portfolio_size import DAYS, DAYS_NEEDED, DP, DRAWS, MISSING, PERIODS, orders_for
from src.formatting import rs
from src.momentum import rank_stocks

EMA = 200
RULES = {"A": (50, None), "L": (100, None), "50 daily": (50, "daily"), "50 monthly": (50, "monthly"),
         "100 daily": (100, "daily"), "100 monthly": (100, "monthly")}  # name -> (worst rank kept, when the EMA is checked)
JUDGED = ("50 daily", "50 monthly")
DRAWS_NEEDED = 70
CSV = Path("reports/ema_exit.csv")
RANK: Dict[str, Callable] = {}  # rule name -> its ranking function, when it is not the live one
WEAK: Dict[str, pd.DataFrame] = {}  # rule name -> day x stock, True where the stock must be sold


def below_ema(dfs: Dict[str, pd.DataFrame], calendar: pd.DatetimeIndex, span: int = EMA) -> pd.DataFrame:
    """True where the stock's last close before the day was below its EMA. False until it has `span` closes."""
    gap = pd.DataFrame({s: d.set_index("dt")["close"] - d.set_index("dt")["close"].ewm(span=span, adjust=False, min_periods=span).mean()
                        for s, d in dfs.items()}).sort_index()
    return (gap.ffill().shift(1) < 0).loc[calendar]


def init() -> None:
    mm.init()
    weak = below_ema(mm.DFS, mm.CLOSES.index)[mm.CLOSES.columns]
    WEAK.update({name: weak for name, (_, when) in RULES.items() if when})


def run(name: str, orders: dict, dp: float = DP) -> dict:
    cutoff, when = RULES[name]
    return mm.simulate(mm.OPENS, mm.CLOSES, orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=20,
                       sell_below=cutoff, weak=WEAK.get(name), weak_daily=when == "daily")


def row(kind: str, day: int, name: str, r: dict, dp: float = DP, draw: int = -1) -> dict:
    m = mm.metrics(r["curve"], mm.CFG.capital.total_capital, r["trades"])
    return {"kind": kind, "day": day, "name": name, "dp": dp, "draw": draw, **m,
            **{k: r[k] for k in ("weak_sales", "held", "charges", "tax")},
            **{p: (np.prod([1 + m[str(y)] / 100 for y in years if str(y) in m]) - 1) * 100 for p, years in PERIODS.items()}}


def job(day: int) -> List[dict]:
    """Every rule on one refresh day."""
    orders, rows = {name: orders_for(day, RANK.get(name, rank_stocks)) for name in RULES}, []
    without = lambda name, gone: {d: [s for s in order if s not in gone] for d, order in orders[name].items()}
    for name in RULES:
        r = run(name, orders[name])
        best, _ = mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])
        rows += [row("main", day, name, r), row("without", day, name, run(name, without(name, best))),
                 row("no CUPID", day, name, run(name, without(name, {"CUPID"})))]
        if day == 0:
            rows += [row("main", day, name, run(name, orders[name], float(dp)), float(dp)) for dp in mm.DP if float(dp) != DP]
    stocks = sorted(mm.DFS)
    for draw in range(DRAWS if day else 0):
        gone = set(np.random.default_rng([day, draw]).choice(stocks, int(len(stocks) * MISSING), replace=False))
        rows += [row("thinned", day, name, run(name, without(name, gone)), draw=draw) for name in RULES]
    return rows


def ahead(df: pd.DataFrame, name: str, base: str) -> int:
    """Number of paired runs in which `name` ends above `base`."""
    ends = df.pivot(index=["day", "dp", "draw"], columns="name", values="end")
    return int((ends[name] > ends[base]).sum())


def judge(df: pd.DataFrame, name: str, base: str) -> Dict[str, bool]:
    """The five checks from the top of this file."""
    kind = {k: g[g["day"] > 0] for k, g in df.groupby("kind")}
    monday = df[(df["kind"] == "main") & (df["day"] == 0)]
    med, less = (kind[k].groupby("name")[["end", *PERIODS]].median() for k in ("main", "without"))
    runs, days, draws = ahead(monday, name, base), ahead(kind["main"], name, base), ahead(kind["thinned"], name, base)
    return {f"higher in 7 of 7 runs on the last Monday ({runs})": runs == 7,
            f"higher on at least {DAYS_NEEDED} of {len(DAYS)} other days ({days})": days >= DAYS_NEEDED,
            "higher in 2020-2024 and also in 2025-2026": all(med.loc[name, p] > med.loc[base, p] for p in PERIODS),
            "higher without its 5 best stocks": bool(less.loc[name, "end"] > less.loc[base, "end"]),
            f"higher in at least {DRAWS_NEEDED} of {len(DAYS) * DRAWS} draws with missing stocks ({draws})": draws >= DRAWS_NEEDED}


def report(init: Callable[[], None], csv: Path, judged: Tuple[str, ...], bases: Tuple[str, ...], signal: str = "") -> None:
    """Run every rule in RULES on every refresh day and print the comparison. Also used by test_supertrend_exit.py and test_volatility_rank.py.

    signal: name of the exit signal, empty when the rules differ in their ranking instead.
    """
    init()
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame([r for rows in pool.imap(job, [0, *DAYS], chunksize=1) for r in rows])
    csv.parent.mkdir(exist_ok=True)
    df.to_csv(csv, index=False)

    pct = lambda k: lambda g: f"{g[k].median():.1f}%"
    money = lambda g: rs(g["end"].median())
    years = [str(y) for y in range(2020, 2027)]
    fields = [("Ending value", money), ("Range", lambda g: f"{rs(g['end'].min())} to {rs(g['end'].max())}"), ("CAGR", pct("cagr")),
              ("Worst fall", pct("dd")), ("Unluckiest worst fall", lambda g: f"{g['dd'].min():.1f}%"),
              *((k, lambda g, c=c: f"{g[c].median():.2f}") for k, c in (("Sharpe", "sharpe"), ("t score", "t"))),
              ("Win rate", pct("win")), *((k, lambda g, c=c: f"{g[c].median():.0f}") for k, c in (
                  ("Trades per year", "per_year"), ("Average holding (days)", "hold"), *([(f"Sales made by the {signal} rule", "weak_sales")] if signal else []))),
              ("Average cash", pct("cash")), *((k, pct(k)) for k in (*years, *PERIODS))]
    print(f"{mm.START} to {mm.END}, {len(mm.DFS)} stocks, {rs(mm.CFG.capital.total_capital)}, after charges, tax and slippage. Medians.")
    index = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500: {rs(index['end'])}, CAGR {index['cagr']:.1f}%, worst fall {index['dd']:.1f}%")
    for title, part in (("Last Monday, 7 runs", df[(df["kind"] == "main") & (df["day"] == 0)]),
                        ("18 other refresh days", df[(df["kind"] == "main") & (df["day"] > 0)])):
        groups = dict(list(part.groupby("name")))
        print(f"\n{title}\n" + tabulate([[label, *(f(groups[n]) for n in RULES)] for label, f in fields],
                                        headers=["", *RULES], tablefmt="github", disable_numparse=True))
    print("\nEnding value in the other tests")
    rows = []
    for kind in ("without", "no CUPID", "thinned"):
        for label, part in (("last Monday", df["day"] == 0), ("other days", df["day"] > 0)):
            groups = dict(list(df[(df["kind"] == kind) & part].groupby("name")))
            if groups:
                rows.append([f"{kind}, {label}", *(money(groups[n]) for n in RULES)])
    other = df[df["day"] > 0]
    rows += [[f"{kind}: ahead of {base}", *("-" if n == base else ahead(other[other["kind"] == kind], n, base) for n in RULES)]
             for kind in ("main", "without", "no CUPID", "thinned") for base in bases]
    print(tabulate(rows, headers=["", *RULES], tablefmt="github", disable_numparse=True))
    for base in bases:
        for name in judged:
            res = judge(df, name, base)
            print(f"\n{name} against {base}: {'BETTER' if all(res.values()) else 'NOT BETTER'}\n"
                  + "\n".join(f"  {'pass' if ok else 'FAIL'}: {k}" for k, ok in res.items()))


if __name__ == "__main__":
    report(init, CSV, JUDGED, ("L", "A"), "EMA")
