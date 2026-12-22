"""
scripts/test_size_and_cutoff.py
===============================
Research benchmark: number of stocks and sell cutoff together, for the live monthly momentum strategy (20 stocks, sell
below rank 50).

  venv/bin/python scripts/test_size_and_cutoff.py   # writes reports/size_and_cutoff.csv
  venv/bin/python scripts/test_size_and_cutoff.py --follow-up   # after the grid
  venv/bin/python scripts/portfolio_size_html.py    # shows it in reports/portfolio_size.html

Same rules, costs and 18 refresh days as scripts/test_portfolio_size.py. Buying also stops at the cutoff. Kinds of run:
main, without (the 5 stocks that made the most money across all pairs on that day are never bought) and thinned (a
random 20% of the stocks do not exist, 90 pairs).

Fixed before running. The candidate is the pair with the highest median ending value. It replaces 20 / 50 only if:
  1. the next size and the next cutoff on each side also have a higher median than 20 / 50
  2. it ends above 20 / 50 on at least 14 of the 18 days
  3. its median return is above that of 20 / 50 in 2020-2024 and also in 2025-2026
  4. its median is still above that of 20 / 50 in the `without` runs
Information only: the thinned runs, the worst fall, and how the best pair of 2020-2024 did in 2025-2026.

--follow-up was added after seeing the grid, because selling later won at every size. Holding longer also gains most from
using today's stock list. It writes reports/size_and_cutoff_follow_up.csv with four kinds of run:
  main     also cutoffs of 200, 300 and 500 (almost never sell), and day 0, the live refresh day (last Monday)
  random   random stocks with the same number of sales and holdings each month, 5 draws per day. If these gain as much
           from selling later, the ranking is not the reason
  free     no charges, slippage or tax, to see how much of the gain is lower costs
  early    2018-06-04 to 2019-12-31, a period this grid did not use (prices start in June 2017)
"""

from __future__ import annotations

import dataclasses
import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_monthly_momentum as mm
from scripts import test_portfolio_size as ps
from src.formatting import rs

SIZES = [10, 12, 15, 20, 25, 30, 35, 40]
CUTOFFS = [30, 40, 50, 60, 75, 100, 125, 150]
PAIRS = [(n, c) for n in SIZES for c in CUTOFFS if c >= n]
LIVE = (20, 50)
CSV = Path("reports/size_and_cutoff.csv")
FOLLOW_CSV = Path("reports/size_and_cutoff_follow_up.csv")
FOLLOW_PAIRS = [(n, c) for n in (10, 15, 20, 30) for c in (50, 75, 100, 150, 200, 300, 500)]
EARLY = ("2019-12-31", "2018-06-04", True)  # arguments of mm.init


def job(day: int) -> List[dict]:
    """Every pair and kind on one refresh day."""
    orders, rows, shares = ps.orders_for(day), [], []
    for n, c in PAIRS:
        row, r = ps.run("main", day, orders, n, cutoff=c)
        gains = pd.DataFrame(r["closed"] + r["still_held"]).groupby("symbol")["pnl"].sum()
        shares.append(gains / gains.sum())
        rows.append({**row, "top5_share": shares[-1].nlargest(5).sum() * 100})
    banned = set(pd.concat(shares, axis=1).fillna(0).mean(axis=1).nlargest(5).index)
    allowed = {d: [s for s in order if s not in banned] for d, order in orders.items()}
    rows += [ps.run("without", day, allowed, n, cutoff=c)[0] for n, c in PAIRS]
    stocks = sorted(mm.DFS)
    for draw in range(ps.DRAWS):
        gone = set(np.random.default_rng([day, draw]).choice(stocks, int(len(stocks) * ps.MISSING), replace=False))
        thinned = {d: [s for s in order if s not in gone] for d, order in orders.items()}
        rows += [{**ps.run("thinned", day, thinned, n, cutoff=c)[0], "draw": draw} for n, c in PAIRS]
    return rows


def follow_job(a: Tuple[str, int]) -> List[dict]:
    kind, day = a
    orders, rows, capital = ps.orders_for(day), [], mm.CFG.capital.total_capital
    for n, c in FOLLOW_PAIRS:
        base = {"kind": kind, "day": day, "size": n, "cutoff": c}
        args, size = (mm.OPENS, mm.CLOSES, orders, capital), {"slots": n, "sell_below": c}
        charges, tax = mm.costs(True, ps.DP), mm.CFG.tax
        if kind == "free":
            charges, tax = dataclasses.replace(charges, enabled=False), dataclasses.replace(tax, cess_pct=-100.0)  # the tax book has no off switch
        r = mm.simulate(*args, charges, tax, **size)
        if kind != "random":
            rows.append({**base, **mm.metrics(r["curve"], capital, r["trades"]), "tax": r["tax"], "charges": r["charges"]})
            continue
        for draw in range(ps.DRAWS):
            x = mm.simulate(*args, charges, tax, r["plan"], 100 * day + draw, **size)
            rows.append({**base, "draw": draw, **mm.metrics(x["curve"], capital, x["trades"])})
    return rows


def follow_up() -> None:
    parts = []
    for kinds, period in ((("main", "random", "free"), ()), (("early",), EARLY)):
        mm.init(*period)  # fails here if the prices are missing; a pool would restart its workers forever
        with get_context("spawn").Pool(8, initializer=mm.init, initargs=period) as pool:
            parts += pool.map(follow_job, [(k, d) for k in kinds for d in (0, *ps.DAYS)], chunksize=1)
    df = pd.DataFrame([row for rows in parts for row in rows])
    df.to_csv(FOLLOW_CSV, index=False)
    for kind in ("main", "random", "free", "early"):
        x = df[(df["kind"] == kind) & (df["day"] > 0)]
        med, days = x.groupby(["size", "cutoff"]).median(numeric_only=True), x.assign(draw=x["draw"].fillna(0))
        ends = days.pivot(index=["day", "draw"], columns=["size", "cutoff"], values="end")
        won = ends.gt(ends[LIVE], axis=0).mean()
        print(f"\n{kind}: median ending value, yearly growth, worst fall, share of runs above 20 / 50")
        print(tabulate([[n, *(f"{rs(med.loc[(n, c), 'end'])} {med.loc[(n, c), 'cagr']:.1f}% {med.loc[(n, c), 'dd']:.0f}% {won[(n, c)]:.0%}"
                              for c in sorted({c for _, c in FOLLOW_PAIRS}))] for n in sorted({n for n, _ in FOLLOW_PAIRS})],
                       headers=["Stocks", *(f"below {c}" for c in sorted({c for _, c in FOLLOW_PAIRS}))], tablefmt="github", disable_numparse=True))
    monday = df[(df["kind"] == "main") & (df["day"] == 0)].set_index(["size", "cutoff"])
    print("\nLast Monday (one run): " + ", ".join(f"{n} / {c} {rs(monday.loc[(n, c), 'end'])}" for n, c in FOLLOW_PAIRS))


def medians(df: pd.DataFrame, kind: str) -> pd.DataFrame:
    return df[df["kind"] == kind].drop(columns=["kind", "draw"]).groupby(["size", "cutoff"]).median()


def ahead(df: pd.DataFrame, kind: str) -> pd.Series:
    """Share of the paired runs in which each pair ends above the live one."""
    ends = df[df["kind"] == kind].fillna({"draw": 0}).pivot(index=["day", "draw"], columns=["size", "cutoff"], values="end")
    return ends.gt(ends[LIVE], axis=0).mean()


def neighbours(pair: Tuple[int, int]) -> List[Tuple[int, int]]:
    """The next size and the next cutoff on each side."""
    i, j = SIZES.index(pair[0]), CUTOFFS.index(pair[1])
    near = [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]
    found = [(SIZES[a], CUTOFFS[b]) for a, b in near if 0 <= a < len(SIZES) and 0 <= b < len(CUTOFFS)]
    return [p for p in found if p in PAIRS]


def checks(df: pd.DataFrame, pair: Tuple[int, int]) -> Dict[str, bool]:
    med, less, live = medians(df, "main"), medians(df, "without")["end"], "%d / %d" % LIVE
    days = round(ahead(df, "main")[pair] * len(ps.DAYS))
    near = neighbours(pair)
    return {
        f"The pairs next to it ({', '.join('%d / %d' % p for p in near)}) also beat {live}": all(med.loc[p, "end"] > med.loc[LIVE, "end"] for p in near),
        f"Ends above {live} on at least {ps.DAYS_NEEDED} of {len(ps.DAYS)} days (did on {days})": days >= ps.DAYS_NEEDED,
        f"Better than {live} in 2020-2024 and also in 2025-2026": all(med.loc[pair, p] > med.loc[LIVE, p] for p in ps.PERIODS),
        f"Still better than {live} without the 5 best stocks": bool(less[pair] > less[LIVE]),
    }


def main() -> None:
    if "--follow-up" in sys.argv[1:]:
        return follow_up()
    mm.init()
    with get_context("spawn").Pool(8, initializer=mm.init) as pool:
        df = pd.DataFrame([row for rows in pool.imap(job, ps.DAYS, chunksize=1) for row in rows])
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)
    med = medians(df, "main")
    show = lambda title, s, f: print(f"\n{title}\n" + tabulate(  # noqa: E731
        [[n, *(f(s[(n, c)]) if (n, c) in PAIRS else "" for c in CUTOFFS)] for n in SIZES],
        headers=["Stocks", *(f"below {c}" for c in CUTOFFS)], tablefmt="github", disable_numparse=True))
    print(f"{mm.START} to {mm.END}, {len(PAIRS)} pairs, medians of {len(ps.DAYS)} refresh days, after all costs.")
    show("Ending value", med["end"], rs)
    show("Days above 20 / 50", ahead(df, "main") * len(ps.DAYS), "{:.0f}".format)
    show("Worst fall", med["dd"], "{:.1f}%".format)
    show("Sharpe", med["sharpe"], "{:.2f}".format)
    show("Sales a year", med["per_year"], "{:.0f}".format)
    show("Without the 5 best stocks", medians(df, "without")["end"], rs)
    show("20% missing: share of 90 pairs above 20 / 50", ahead(df, "thinned"), "{:.0%}".format)
    for p in ps.PERIODS:
        show(f"Return {p}", med[p], "{:.0f}%".format)
    best = med["end"].idxmax()
    result = checks(df, best)
    print(f"\nHighest median: {best}")
    print("\n".join(f"{'PASS' if ok else 'FAIL'}: {k}" for k, ok in result.items()))
    print("ANSWER:", best if all(result.values()) else "keep 20 / 50")
    print("Pairs that pass all four checks:", [p for p in PAIRS if p != LIVE and all(checks(df, p).values())])
    early, late = ps.PERIODS
    first = med[early].idxmax()
    print(f"Best pair of {early}: {first}. In {late} it was number {int(med[late].rank(ascending=False)[first])} of {len(PAIRS)}: "
          f"{med.loc[first, late]:.0f}% against {med.loc[LIVE, late]:.0f}% for 20 / 50")


if __name__ == "__main__":
    main()
