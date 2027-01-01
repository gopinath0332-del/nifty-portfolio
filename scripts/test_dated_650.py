"""
scripts/test_dated_650.py
=========================
Research benchmark: the live monthly momentum strategy (version X, 20 stocks, sell below rank 100, checked on the 21st) choosing
from MidSmallcap 400 + Microcap 250 (650 stocks) as those lists stood on each check day, from July 2021.

  venv/bin/python scripts/test_dated_650.py    # writes reports/dated_650.csv
Needs what scripts/test_dated_lists.py needs, plus scripts/build_microcap_lists.py and, with --microcap, scripts/fetch_former_members.py
and scripts/fetch_delisted.py once.

NSE launched the Microcap 250 in May 2021, so there is no earlier list and the 2020 crash is not covered. Rules and costs are those of
scripts/test_dated_lists.py. Added here, for every list: no trade on a day with one price all day (probably at the circuit limit),
and a trading limit as in scripts/test_universe.py --follow-up. A stock is bought only if its median daily turnover over the 126
trading days before the check was at least that many crore; smaller ones are ranked after all others, so a holding that falls below
the limit is normally sold.

Fixed before running. The question is whether 650 with a limit of Rs 1 crore a day is better than the live list, the Nifty 500 without
a limit. It is only if it passes the six checks of scripts/test_universe.py ("2020-2024" is July 2021 to 2024 here). MidSmallcap 400
and Smallcap 500 (here Smallcap 250 + Microcap 250, close to NSE's index of that name) with the same limit are judged the same way,
for information. Limits of 0 and Rs 5 crore, and today's lists, are shown for dates 1 to 28 only.

Added later on 2026-12-24, after 650 went live, and fixed before running: 750, the 650 and the Nifty 500 together. The Nifty 500 already
holds the MidSmallcap 400, so this only adds the 100 largest companies. It is judged against the live 650, both with the Rs 1 crore
limit, by the same six checks, but with 0.5% slippage for both in the last one, as large companies do not cost more to trade.
"""

from __future__ import annotations

import argparse
import sys
from functools import partial
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs

START, LIMIT, LIMITS = "2021-06-30", 1, (0, 1, 5)  # the first checks are in July 2021; Rs crore a day
MIN_BUY: Dict[str, float] = {}  # list -> smallest purchase in rupees; empty for the research, set by scripts/live_650_report.py --from-2016
MID, SMALL, MICRO = "NIFTYMIDCAP150", "NIFTYSMALLCAP250", "NIFTYMICROCAP250"
FILES = {"Nifty 500": ("NIFTY500",), "650": (MID, SMALL, MICRO), "750": (MID, SMALL, MICRO, "NIFTY500"), "MidSmallcap 400": (MID, SMALL),
         "Smallcap 500": (SMALL, MICRO), "Microcap 250": (MICRO,)}
CSV = Path("reports/dated_650.csv")


def label(name: str, limit: int) -> str:
    return f"{name}, {limit} crore" if limit else name


JUDGED = tuple(label(n, LIMIT) for n in ("650", "MidSmallcap 400", "Smallcap 500"))
NOW, WITH_LARGE = label("650", LIMIT), label("750", LIMIT)  # live since 2026-12-24, and the same with the 100 largest
NAMES = (uni.LIVE, *JUDGED, WITH_LARGE)


def init() -> None:
    dated.FILES, dated.FOLDERS = FILES, (*dated.FOLDERS, "daily-former-microcap250")
    dated.init(START)


def simulate(name: str, date: int, limit: int, dp: float, gone: set = frozenset(), start: str = START, more_checks: dict = {},
             slots: int = 20, **more) -> dict:
    """One run on a list as it stood, leaving out the stocks in `gone`, with a fresh start on `start`. Needs init().

    more_checks: rankings on days besides the monthly ones.
    """
    more = {"min_buy": MIN_BUY.get(name, 0.0), **more}
    opens, turnover = uni.tradable()
    small = {d: set(turnover.columns[~(turnover.loc[d] >= limit)]) for d in (*dated.ranking(date), *more_checks)} if limit else {}
    orders, blocked = dated.orders_and_blocked(name, date, gone, too_small=small, more_checks=more_checks)
    orders = {d: o for d, o in orders.items() if d >= pd.Timestamp(start)}
    return mm.simulate(opens.loc[start:], mm.CLOSES.ffill().loc[start:], orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=slots,
                       sell_below=mm.SELL_BELOW["X"], far=blocked, **more)


def job(a: Tuple[str, int, str, int, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks), thinned (20% of the stocks missing) or random."""
    kind, date, name, limit, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    run = partial(simulate, name, date, limit, dp, start=mm.START)

    r = run(gone)
    if kind == "without":
        r = run(set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    if kind == "random":
        r = run(gone, plan=r["plan"], seed=draw)
    trades = pd.DataFrame(r["closed"] + r["still_held"])
    micro = [s in dated.members(dated.SPELLS["Microcap 250"], d) for s, d in zip(trades["symbol"], trades["bought"])]
    large = [s not in dated.members(dated.SPELLS["650"], d) for s, d in zip(trades["symbol"], trades["bought"])]
    return {**ex.row(kind, date, label(name, limit), r, dp, draw), "slip": slip, "bought": len(trades), "micro": np.mean(micro) * 100,
            "micro_pnl": trades.loc[micro, "pnl"].sum(), "large": np.mean(large) * 100, "large_pnl": trades.loc[large, "pnl"].sum(),
            "pnl": trades["pnl"].sum(), "best": trades.groupby("symbol")["pnl"].sum().max()}


def report(df: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "held", "cash", "bought", "micro", "micro_pnl", "large", "large_pnl", "pnl", "best",
              *map(str, range(2021, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "micro_pnl", "large_pnl", "pnl", "best") else f"{v:.2f}"
    table = lambda rows, first, names: print(tabulate(rows, headers=[first, *names], tablefmt="github", disable_numparse=True))
    for title, g in ((f"{START} to {mm.END}, day {uni.DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]), (f"Random picks, {mm.SEEDS} portfolios", part["random"])):
        by = g.groupby("name")
        print(f"\n{title}")
        table([[k, *(show(k, by[k].median()[n]) for n in NAMES)] for k in fields]
              + [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in NAMES)]], "", NAMES)
    print("\nDates 1 to 28 by list and limit, median. Ahead: dates above the live list")
    med = dates.groupby("name")[["end", "cagr", "dd", "sharpe", *ex.PERIODS]].median()
    table([[n, rs(m["end"]), *(f"{m[k]:.1f}" for k in ("cagr", "dd")), f"{m['sharpe']:.2f}", *(f"{m[k]:.0f}" for k in ex.PERIODS),
            "-" if n == uni.LIVE else ex.ahead(dates, n, uni.LIVE)] for n, m in med.iterrows()],
          "List", ("End", "CAGR", "Worst fall", "Sharpe", *ex.PERIODS, "Ahead"))
    print("\nEnding value by date")
    ends = dates.pivot(index="day", columns="name", values="end")
    table([[d, *(rs(ends.loc[d, n]) for n in NAMES)] for d in vr.DATES], "Date", NAMES)
    print("\nWithout each run's 5 best stocks: " + ", ".join(f"{n}: {rs(v)}" for n, v in part["without"].groupby("name")["end"].median().items()))
    real = part["main"].groupby("name")["end"].median()
    for n in NAMES:
        luck = part["random"].loc[part["random"]["name"] == n, "end"]
        print(f"{n}: {rs(real[n])} beats {(luck < real[n]).sum()} of {mm.SEEDS} random portfolios, {real[n] / luck.median():.1f} times their middle")
    index = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500 index: {rs(index['end'])}, CAGR {index['cagr']:.1f}%, worst fall {index['dd']:.1f}%")
    for n, live, slip in (*((n, uni.LIVE, 0.1) for n in JUDGED), (WITH_LARGE, NOW, uni.HIGH_SLIPPAGE)):
        res = uni.checks(df, n, live, slip)
        better = {k: ex.ahead(dates.assign(end=dates[k]), n, live) for k in ("sharpe", "dd", *map(str, range(2021, 2027)), *ex.PERIODS)}
        print(f"\n{n} against {live}: {'BETTER' if all(res.values()) else 'NOT BETTER'} (dates ahead of 28: {better})")
        for text, ok in res.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")


def main() -> None:
    init()  # fails here if prices are missing; a pool would restart its workers forever
    turnover, rank = uni.tradable()[1], dated.ranking(uni.DATE)
    for n in FILES:
        out = []
        for y in range(2021, 2027):
            day = next(d for d in rank if d.year == y)
            inside = dated.members(dated.SPELLS[n], day)
            big = [s for s in rank[day] if s in inside and turnover.at[day, s] >= LIMIT]
            out.append(f"{y}: {len(big)} of {len(inside & set(rank[day]))} ranked ({len(inside)} members, no prices {len(inside - set(mm.DFS))})")
        print(f"{n}, above Rs {LIMIT} crore at the first check of " + ", ".join(out))
    dps, live = [float(dp) for dp in mm.DP], (uni.LIVE, 0)
    judged = [live, *((n.split(",")[0], LIMIT) for n in NAMES[1:])]
    grid = [(n, f) for n in FILES for f in LIMITS]
    jobs = [("main", d, *x, 0.1, ex.DP, -1) for d in vr.DATES for x in (*grid, ("650 today", LIMIT), ("Nifty 500 today", 0))]
    jobs += [("main", d, *x, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES for x in judged]
    jobs += [("main", uni.DATE, *x, 0.1, dp, -1) for dp in dps if dp != ex.DP for x in judged]
    jobs += [("without", uni.DATE, *x, 0.1, dp, -1) for dp in dps for x in judged]
    jobs += [("thinned", uni.DATE, *x, 0.1, ex.DP, i) for i in range(vr.DRAWS) for x in judged]
    jobs += [("random", uni.DATE, *x, 0.1, dps[i % 7], i) for i in range(mm.SEEDS) for x in judged]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=12))
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)
    report(df)


if __name__ == "__main__":
    argparse.ArgumentParser(description="See the top of this file.").parse_args()
    main()
