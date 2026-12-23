"""
scripts/test_exit_rank.py
=========================
Research benchmark: the live monthly momentum strategy (version X, 20 stocks, checked on the 21st) selling below rank 50, 75
or 100 (live).

  venv/bin/python scripts/test_exit_rank.py    # writes reports/exit_rank.csv
  venv/bin/python scripts/test_exit_rank.py --missing 22    # missing-stocks test only; writes reports/exit_rank_missing_22.csv

Same rules, costs and kinds of run as scripts/test_volatility_rank.py --date 21; only the sell cutoff changes. Buying also stops
at the cutoff. The "100" runs must equal the X runs in reports/volatility_rank_date_21.csv.

Fixed before running. 50 or 75 is better than 100 only if it ends higher in 7 of 7 runs on the 21st, in 2020-2024 and also in
2025-2026, without each run's own 5 best stocks, in at least 70 of 90 draws with a random 20% of the stocks missing, and on at
least 22 of the 28 dates of the month. Sharpe and worst fall are reported, not judged.

--missing D was added after seeing those results, when D = 22 with rank 50 looked best of the dates 15 to 25. In each of 90 draws
the same random 20% of the stocks is missing from every version, on day D and on the 21st. Fixed before running: rank 50 on
day D must end higher in at least 70 of 90 draws, against rank 100 on day D and against the live rule (rank 100 on the 21st).
"""

from __future__ import annotations

import argparse
import sys
from functools import partial
from multiprocessing import get_context
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_volatility_rank as vr
from src.formatting import rs

DATE, LIVE = 21, "100"
NAMES = ("50", "75", LIVE)
CSV = Path("reports/exit_rank.csv")


def set_rules() -> None:
    """Every name needs X's ranking: job_date silently falls back to version L's for a name missing from RANK."""
    rank = partial(mm.rank_per_volatility, months=mm.LOOKBACKS["X"], volatility_months=mm.PER_VOLATILITY["X"])
    ex.RULES = {n: (int(n), None) for n in NAMES}
    ex.RANK.update({n: rank for n in NAMES})


def init() -> None:
    mm.init()
    set_rules()


def job_missing(a: Tuple[int, int]) -> List[dict]:
    """One draw: every cutoff on day `date` and on the 21st, without the same random 20% of the stocks."""
    date, draw = a
    stocks, rows = sorted(mm.DFS), []
    gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    for day in sorted({date, DATE}):
        orders = {d: [s for s in order if s not in gone] for d, order in vr.orders_on(day, ex.RANK[LIVE]).items()}
        rows += [ex.row("thinned", day, n, ex.run(n, orders), draw=draw) for n in NAMES]
    return rows


def missing(date: int) -> None:
    init()
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame([r for rows in pool.map(job_missing, [(date, i) for i in range(vr.DRAWS)], chunksize=2) for r in rows])
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV.with_name(f"exit_rank_missing_{date}.csv"), index=False)
    by = df.groupby(["day", "name"])
    print(tabulate([[d, n, rs(g["end"].median()), rs(g["end"].quantile(0.1)), rs(g["end"].min()), rs(g["end"].max()), f"{g['dd'].median():.1f}%",
                     f"{g['dd'].min():.1f}%", f"{g['sharpe'].median():.2f}", f"{g['per_year'].median():.0f}", *(f"{g[p].median():.0f}%" for p in ex.PERIODS)]
                    for (d, n), g in ((k, by.get_group(k)) for k in ((d, n) for d in sorted({date, DATE}) for n in NAMES))],
                   headers=["Date", "Rank", "Median end", "Worst tenth", "Lowest", "Highest", "Worst fall", "Deepest", "Sharpe", "Trades a year", *ex.PERIODS],
                   tablefmt="github", disable_numparse=True))
    ends = df.pivot(index="draw", columns=["day", "name"], values="end")
    for day, name in ((d, n) for d in sorted({date, DATE}) for n in NAMES if (d, n) != (date, "50")):
        won, ratio = int((ends[(date, "50")] > ends[(day, name)]).sum()), (ends[(date, "50")] / ends[(day, name)]).median()
        verdict = f" {'pass' if won >= ex.DRAWS_NEEDED else 'FAIL'}" if name == LIVE else ""
        print(f"rank 50 on day {date} ends above rank {name} on day {day} in {won} of {vr.DRAWS} draws, median ratio {ratio:.2f}{verdict}")


def main() -> None:
    init()  # fails here if the prices are missing; a pool would restart its workers forever
    jobs = [("main", d, n, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs += [("main", DATE, n, float(dp), -1) for dp in mm.DP if float(dp) != ex.DP for n in NAMES]
    jobs += [(kind, DATE, n, float(dp), -1) for kind in ("without", "no CUPID") for dp in mm.DP for n in NAMES]
    jobs += [("thinned", DATE, n, ex.DP, i) for i in range(vr.DRAWS) for n in NAMES]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(vr.job_date, jobs, chunksize=2))
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)

    part = {k: g[g["day"] == DATE] for k, g in df.groupby("kind")}
    dates = df[(df["kind"] == "main") & (df["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "hold", "cash", "charges", "tax", *map(str, range(2020, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "charges", "tax") else f"{v:.2f}"
    for title, g in ((f"{mm.START} to {mm.END}, day {DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"Day {DATE}, 20% of the stocks missing, median of {vr.DRAWS} draws", part["thinned"])):
        by = g.groupby("name")
        rows = [[k, *(show(k, by[k].median()[n]) for n in NAMES)] for k in fields]
        rows += [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in NAMES)],
                 ["deepest fall", *(f"{by['dd'].min()[n]:.2f}" for n in NAMES)]]
        print(f"\n{title}\n" + tabulate(rows, headers=["", *NAMES], tablefmt="github", disable_numparse=True))
    wide = {k: dates.pivot(index="day", columns="name", values=k) for k in ("end", "sharpe", "dd")}
    print("\n" + tabulate([[d, *(rs(wide["end"].loc[d, n]) for n in NAMES), *(f"{wide['dd'].loc[d, n]:.1f}%" for n in NAMES)] for d in vr.DATES],
                          headers=["Date", *NAMES, *(f"{n} worst fall" for n in NAMES)], tablefmt="github", disable_numparse=True))
    print()
    for kind in ("without", "no CUPID"):
        print(f"{kind}, day {DATE}: " + ", ".join(f"{n} {rs(v)}" for n, v in part[kind].groupby("name")["end"].median()[list(NAMES)].items()))

    med, less = (part[k].groupby("name").median(numeric_only=True) for k in ("main", "without"))
    for name in NAMES[:-1]:
        runs, draws, days = (ex.ahead(g, name, LIVE) for g in (part["main"], part["thinned"], dates))
        better = {k: int((wide[k][name] > wide[k][LIVE]).sum()) for k in ("sharpe", "dd")}
        print(f"\n{name} against {LIVE} (higher Sharpe on {better['sharpe']} and smaller worst fall on {better['dd']} of {len(vr.DATES)} dates)")
        for text, ok in {f"higher in 7 of 7 runs ({runs})": runs == 7,
                         "higher in 2020-2024 and also in 2025-2026": all(med.loc[name, p] > med.loc[LIVE, p] for p in ex.PERIODS),
                         "higher without its 5 best stocks": less.loc[name, "end"] > less.loc[LIVE, "end"],
                         f"higher in at least {ex.DRAWS_NEEDED} of {vr.DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
                         f"higher on at least {vr.DATES_NEEDED} of {len(vr.DATES)} dates ({days})": days >= vr.DATES_NEEDED}.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--missing", type=int, choices=vr.DATES, metavar="1-28", help="only the missing-stocks test, on this day of the month")
    args = ap.parse_args()
    missing(args.missing) if args.missing else main()
