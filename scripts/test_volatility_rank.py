"""
scripts/test_volatility_rank.py
===============================
Research benchmark: monthly momentum version L (live when this was run) with stocks ranked by return per unit of volatility.

  venv/bin/python scripts/test_volatility_rank.py    # writes reports/volatility_rank.csv
  venv/bin/python scripts/test_volatility_rank.py --date 21    # L and X only, checked on the 21st; writes reports/volatility_rank_date_21.csv
  venv/bin/python scripts/test_volatility_rank.py --date 0 --start 2024-01-01    # last Monday, fresh start on a later day

Same rules, costs, kinds of run and five checks as scripts/test_ema_exit.py, with L as the only comparison.
  L              average percentile of the 1, 3, 6 and 12-month returns, the live ranking until 2026-12-23
  R              (3-month + 6-month + 9-month return) / 3-month volatility, the user's formula. Volatility is the standard
                 deviation of daily returns; making it yearly would multiply every score by the same number
  returns only   the same sum without the division, to show which half of the formula matters. Information only
  X              (3-month + 6-month + 9-month + 12-month return) / 4-month volatility, the user's second formula. Added after
                 seeing R's result, with the same checks
  X returns only   X without the division. Information only
All keep 20 stocks, sell below rank 100 and need 12 months of prices, so they choose from the same stocks. The settings and
checks were fixed before running. Random portfolios: scripts/test_monthly_momentum.py --version R and --version X.

--date D: check on day D of the calendar month, or the next trading day (0 = the last Monday). Both versions are also run on every date from the 1st to
the 28th, to show whether D is a lucky one. Fixed before running: X is better than L on D only if it ends higher in 7 of 7 runs,
in 2020-2024 and also in 2025-2026, without each run's own 5 best stocks, in at least 70 of 90 draws with a random 20% of the
stocks missing, and on at least 22 of the 28 dates. Sharpe and worst fall are reported, not judged.
"""

from __future__ import annotations

import argparse
import sys
from functools import partial
from multiprocessing import get_context
from pathlib import Path
from typing import Callable, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from src.formatting import rs
from src.momentum import rank_stocks

DATES, DATES_NEEDED, DRAWS = range(1, 29), 22, 90


def init(start: str = mm.START) -> None:
    mm.init(start=start)
    ex.RULES = {name: (mm.SELL_BELOW["L"], None) for name in ("L", "R", "returns only", "X", "X returns only")}
    for version, plain in (("R", "returns only"), ("X", "X returns only")):
        rank = partial(mm.rank_per_volatility, months=mm.LOOKBACKS[version], volatility_months=mm.PER_VOLATILITY[version])
        ex.RANK.update({version: rank, plain: partial(rank, divide=False)})


def on_date(calendar: pd.DatetimeIndex, date: int, history_start: pd.Timestamp) -> List[pd.Timestamp]:
    """Day `date` of each month, or the next trading day, when the trading day before it has 12 months of prices."""
    out = []
    for month in pd.period_range(calendar[0], calendar[-1], freq="M"):
        i = calendar.searchsorted(month.to_timestamp() + pd.Timedelta(days=date - 1))
        if 0 < i < len(calendar) and calendar[i - 1] - pd.DateOffset(months=12) >= history_start:
            out.append(calendar[i])
    return out


def orders_on(date: int, rank: Callable[[pd.DataFrame, pd.Timestamp], List[str]]) -> Dict[pd.Timestamp, List[str]]:
    """Ranking at every check on day `date` of the month (0 = last Monday)."""
    closes = pd.DataFrame({s: d.set_index("dt")["close"] for s, d in mm.DFS.items()}).sort_index()
    return {d: rank(closes, d) for d in (on_date(mm.CLOSES.index, date, closes.index[0]) if date else mm.ORDERS["L"])}


def job_date(a: Tuple[str, int, str, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks), no CUPID or thinned (a random 20% of the stocks missing)."""
    kind, date, name, dp, draw = a
    orders = orders_on(date, ex.RANK.get(name, rank_stocks))
    gone = {"CUPID"} if kind == "no CUPID" else set()
    if kind == "without":
        r = ex.run(name, orders, dp)
        gone = set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0])
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = ex.run(name, {d: [s for s in order if s not in gone] for d, order in orders.items()}, dp)
    return ex.row(kind, date, name, r, dp, draw)


def report_date(date: int, start: str) -> None:
    names = ("L", "X")
    jobs = [("main", d, n, ex.DP, -1) for d in sorted({date, *DATES}) for n in names]
    jobs += [("main", date, n, float(dp), -1) for dp in mm.DP if float(dp) != ex.DP for n in names]
    jobs += [(kind, date, n, float(dp), -1) for kind in ("without", "no CUPID") for dp in mm.DP for n in names]
    jobs += [("thinned", date, n, ex.DP, i) for i in range(DRAWS) for n in names]
    with get_context("spawn").Pool(8, initializer=init, initargs=(start,)) as pool:
        df = pd.DataFrame(pool.map(job_date, jobs, chunksize=2))
    df.to_csv(f"reports/volatility_rank_date_{date}{'' if start == mm.START else '_from_' + start}.csv", index=False)

    part = {k: g[g["day"] == date] for k, g in df.groupby("kind")}
    dates = df[(df["kind"] == "main") & (df["dp"] == ex.DP) & (df["day"] > 0)]
    med, less = (part[k].groupby("name").median(numeric_only=True) for k in ("main", "without"))
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "hold", "tax", *map(str, range(int(start[:4]), 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "tax") else f"{v:.2f}"
    for title, g in ((f"From {start}, checked on {'the last Monday' if not date else f'day {date}'}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates)):
        by = g.groupby("name")
        rows = [[k, *(show(k, by[k].median()[n]) for n in names)] for k in fields]
        rows += [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in names)],
                 ["deepest fall", *(f"{by['dd'].min()[n]:.2f}" for n in names)]]
        print(f"\n{title}\n" + tabulate(rows, headers=["", *names], tablefmt="github", disable_numparse=True))
    print()
    for kind in ("without", "no CUPID", "thinned"):
        print(f"{kind}, day {date}: " + ", ".join(f"{n} {rs(v)}" for n, v in part[kind].groupby("name")["end"].median().items()))
    wide = {k: dates.pivot(index="day", columns="name", values=k) for k in ("end", "sharpe", "dd")}
    print("\n" + tabulate([[d, *(rs(wide["end"].loc[d, n]) for n in names), *(f"{wide['dd'].loc[d, n]:.1f}%" for n in names)] for d in DATES],
                          headers=["Date", "L", "X", "L worst fall", "X worst fall"], tablefmt="github", disable_numparse=True))
    for k in ("sharpe", "dd"):
        draws = part["thinned"].pivot(index="draw", columns="name", values=k)
        print(f"X has the better {k} on {(wide[k]['X'] > wide[k]['L']).sum()} of {len(DATES)} dates and in {(draws['X'] > draws['L']).sum()} of {DRAWS} draws")
    runs, draws, days = (ex.ahead(g, "X", "L") for g in (part["main"], part["thinned"], dates))
    for text, ok in {f"higher in 7 of 7 runs ({runs})": runs == 7,
                     "higher up to 2024 and also in 2025-2026": all(med.loc["X", p] > med.loc["L", p] for p in ex.PERIODS),
                     "higher without its 5 best stocks": less.loc["X", "end"] > less.loc["L", "end"],
                     f"higher in at least {ex.DRAWS_NEEDED} of {DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
                     f"higher on at least {DATES_NEEDED} of {len(DATES)} dates ({days})": days >= DATES_NEEDED}.items():
        print(f"  {'pass' if ok else 'FAIL'}: {text}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", type=int, choices=range(29), metavar="0-28", help="compare L and X on this day of the month (0 = last Monday)")
    ap.add_argument("--start", default=mm.START, help="with --date: first day, YYYY-MM-DD; rankings still use earlier prices")
    args = ap.parse_args()
    if args.date is not None:
        sys.exit(report_date(args.date, args.start))
    if args.start != mm.START:
        ap.error("--start needs --date")
    ex.report(init, Path("reports/volatility_rank.csv"), ("R", "X"), ("L",))
