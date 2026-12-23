"""
scripts/test_portfolio_size.py
==============================
Research benchmark: how many stocks should the live monthly momentum strategy (version A) hold?

  venv/bin/python scripts/test_portfolio_size.py    # writes reports/portfolio_size.csv
  venv/bin/python scripts/portfolio_size_html.py    # writes reports/portfolio_size.html

Only the number of stocks changes (5 to 50). Each new stock gets portfolio value / that number. Rules, costs and tax are
those of scripts/test_monthly_momentum.py, after 0.1% slippage per side. Kinds of run:
  main     version A's sell rule (below rank 50), Rs 2,00,000
  scaled   sells below rank 2.5 x the number of stocks, the same proportion as 50 is to 20
  large    Rs 10,00,000, so that fewer shares are too dear
  without  the 5 stocks that made the most money across all sizes on that refresh day are never bought
Each kind is run on the live refresh day (day 0, the last Monday) and on the 1st to 18th trading day of the month. The
main kind is also run with 7 slightly different DP charges on the last Monday.

Fixed before running. The candidate is the size with the highest median ending value over the 18 days (main runs). It
replaces 20 only if all of these hold, otherwise the answer is to keep 20:
  1. the sizes just below and above it also have a higher median than 20
  2. it ends above 20 on at least 14 of the 18 days
  3. its median return is above 20's in 2020-2024 and also in 2025-2026
  4. its median is still above 20's in the `without` runs
Worst fall is reported but not judged: the user dropped that limit on 2026-12-22.

Added after seeing those results, so it is information and not a fifth check:
  thinned  a random 20% of the stocks do not exist, 5 draws for each of the 18 days (90 pairs). Check 4 is hard on small
           portfolios by design; this shows how often a size beats 20 when the winners are left to chance.
"""

from __future__ import annotations

import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_monthly_momentum as mm
from src.formatting import rs
from src.momentum import rank_stocks

SIZES = [*range(5, 31), 35, 40, 45, 50]
LIVE = 20
DAYS = range(1, 19)
DAYS_NEEDED = 14
DRAWS, MISSING = 5, 0.20  # thinned runs: draws per day, share of the stocks removed
DP = float(mm.DP[len(mm.DP) // 2])
CSV = Path("reports/portfolio_size.csv")
PERIODS = {"2020-2024": range(2020, 2025), "2025-2026": range(2025, 2027)}


def nth_days(calendar: pd.DatetimeIndex, n: int, history_start: pd.Timestamp) -> List[pd.Timestamp]:
    """The n-th trading day of each month whose previous trading day has 12 months of prices before it."""
    out = []
    for _, days in calendar.to_series().groupby(calendar.to_period("M")):
        if len(days) >= n:
            i = calendar.get_loc(days.iloc[n - 1])
            if i and calendar[i - 1] - pd.DateOffset(months=12) >= history_start:
                out.append(calendar[i])
    return out


def orders_for(day: int, rank: Callable[[pd.DataFrame, pd.Timestamp], List[str]] = rank_stocks) -> Dict[pd.Timestamp, List[str]]:
    """Ranking at every refresh on the `day`-th trading day of the month (0 = last Monday)."""
    closes = pd.DataFrame({s: d.set_index("dt")["close"] for s, d in mm.DFS.items()}).sort_index()
    days = nth_days(mm.CLOSES.index, day, closes.index[0]) if day else mm.ORDERS["A"]
    return {d: rank(closes, d) for d in days}


def run(kind: str, day: int, orders: dict, size: int, dp: float = DP,
        cutoff: Optional[int] = None) -> Tuple[dict, dict]:
    capital = mm.LARGE_CAPITAL if kind == "large" else mm.CFG.capital.total_capital
    cutoff = cutoff or (int(size * 2.5) if kind == "scaled" else mm.SELL_BELOW["A"])
    r = mm.simulate(mm.OPENS, mm.CLOSES, orders, capital, mm.costs(True, dp), mm.CFG.tax, slots=size, sell_below=cutoff)
    m = mm.metrics(r["curve"], capital, r["trades"])
    row = {"kind": kind, "day": day, "size": size, "cutoff": cutoff, "dp": dp, "capital": capital, **m,
           "after_exit": m["end"] - r["tax_if_sold"],
           **{k: r[k] for k in ("held", "buys", "too_dear", "charges", "tax")}}
    for name, years in PERIODS.items():
        row[name] = (np.prod([1 + m[str(y)] / 100 for y in years]) - 1) * 100
    return row, r


def job(day: int) -> List[dict]:
    """Every kind and size on one refresh day."""
    orders, rows, shares = orders_for(day), [], []
    for size in SIZES:
        row, r = run("main", day, orders, size)
        gains = pd.DataFrame(r["closed"] + r["still_held"]).groupby("symbol")["pnl"].sum()
        shares.append(gains / gains.sum())
        row["top5_share"] = shares[-1].nlargest(5).sum() * 100
        rows.append(row)
    banned = set(pd.concat(shares, axis=1).fillna(0).mean(axis=1).nlargest(5).index)
    allowed = {d: [s for s in order if s not in banned] for d, order in orders.items()}
    for size in SIZES:
        rows += [run("scaled", day, orders, size)[0], run("large", day, orders, size)[0],
                 {**run("without", day, allowed, size)[0], "banned": ", ".join(sorted(banned))}]
        if day == 0:
            rows += [run("main", day, orders, size, float(dp))[0] for dp in mm.DP if float(dp) != DP]
    stocks = sorted(mm.DFS)
    for draw in range(DRAWS if day else 0):
        gone = set(np.random.default_rng([day, draw]).choice(stocks, int(len(stocks) * MISSING), replace=False))
        thinned = {d: [s for s in order if s not in gone] for d, order in orders.items()}
        rows += [{**run("thinned", day, thinned, size)[0], "draw": draw} for size in SIZES]
    return rows


def by_size(df: pd.DataFrame, kind: str) -> pd.DataFrame:
    """Medians over the 18 refresh days."""
    g = df[(df["kind"] == kind) & (df["day"] > 0)].drop(columns=["kind", "banned", "draw"])
    return g.groupby("size").median()


def days_ahead(df: pd.DataFrame, kind: str, base: int = LIVE) -> pd.Series:
    """Number of the 18 days on which each size ends above `base` stocks."""
    ends = df[(df["kind"] == kind) & (df["day"] > 0)].pivot(index="day", columns="size", values="end")
    return ends.gt(ends[base], axis=0).sum()


def thinned_wins(df: pd.DataFrame, base: int = LIVE) -> pd.Series:
    """Share of the 90 thinned pairs in which each size ends above `base` stocks."""
    ends = df[df["kind"] == "thinned"].pivot(index=["day", "draw"], columns="size", values="end")
    return ends.gt(ends[base], axis=0).mean()


def judge(df: pd.DataFrame) -> Tuple[int, Dict[str, bool]]:
    """The candidate size and the four checks from the top of this file."""
    med, less = by_size(df, "main"), by_size(df, "without")
    best, sizes = int(med["end"].idxmax()), list(med.index)
    i = sizes.index(best)
    near = [n for n in sizes[max(i - 1, 0):i + 2] if n != best]
    ahead = days_ahead(df, "main")[best]
    return best, {
        f"The sizes next to it ({' and '.join(map(str, near))}) also beat {LIVE}": bool((med.loc[near, "end"] > med.loc[LIVE, "end"]).all()),
        f"Ends above {LIVE} on at least {DAYS_NEEDED} of {len(DAYS)} days (did on {ahead})": bool(ahead >= DAYS_NEEDED),
        f"Better than {LIVE} in 2020-2024 and also in 2025-2026": all(med.loc[best, p] > med.loc[LIVE, p] for p in PERIODS),
        f"Still better than {LIVE} without the 5 best stocks": bool(less.loc[best, "end"] > less.loc[LIVE, "end"]),
    }


def main() -> None:
    mm.init()
    with get_context("spawn").Pool(8, initializer=mm.init) as pool:
        df = pd.DataFrame([row for rows in pool.imap(job, [0, *DAYS], chunksize=1) for row in rows])
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)

    print(f"{mm.START} to {mm.END}, {len(mm.DFS)} stocks, after charges, tax and slippage. Medians of {len(DAYS)} refresh days.")
    med = by_size(df, "main")
    monday = df[(df["kind"] == "main") & (df["day"] == 0)].groupby("size")["end"].median()
    others = {k: by_size(df, k)["end"] for k in ("scaled", "large", "without", "thinned")}
    ahead, wins = days_ahead(df, "main"), thinned_wins(df)
    print(tabulate([[n, rs(r["end"]), f"{r['cagr']:.1f}%", f"{r['dd']:.1f}%", f"{r['sharpe']:.2f}", ahead[n], *(f"{r[p]:.0f}%" for p in PERIODS),
                     f"{r['held']:.1f}", f"{r['top5_share']:.0f}%", rs(monday[n]), *(rs(o[n]) for o in others.values()), f"{wins[n]:.0%}"]
                    for n, r in med.iterrows()],
                   headers=["Stocks", "Ending value", "CAGR", "Worst fall", "Sharpe", f"Days above {LIVE}", *PERIODS, "Held", "Top 5 share",
                            "Last Monday (7 runs)", "Scaled cutoff", "From Rs 10L", "Without 5 best", "20% missing", f"Beats {LIVE} then"], tablefmt="github", disable_numparse=True))
    best, checks = judge(df)
    print(f"\nHighest median: {best} stocks")
    print("\n".join(f"{'PASS' if ok else 'FAIL'}: {k}" for k, ok in checks.items()))
    print(f"ANSWER: {best if all(checks.values()) else f'keep {LIVE}'}")


if __name__ == "__main__":
    main()
