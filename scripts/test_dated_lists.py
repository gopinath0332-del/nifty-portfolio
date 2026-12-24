"""
scripts/test_dated_lists.py
===========================
Research benchmark: the live monthly momentum strategy (version X, 20 stocks, sell below rank 100, checked on the 21st) choosing
from the index lists as they stood on each check day, instead of today's lists.

  venv/bin/python scripts/test_dated_lists.py    # writes reports/dated_lists.csv
Needs scripts/fetch_microcap.py, fetch_former_members.py and fetch_delisted.py once, and ../backtest-data/index-members-nse/.

  Nifty 500, MidSmallcap 400, Smallcap 250              members on the day of the check
  the same with "today"                                 the members of 2026-12-11 all along, as in every earlier test
A holding that has left the list is sold at the next check. One that stopped trading (mostly mergers) is sold at its last close.

Differences from the earlier tests, for every list here: a stock is not bought in the 12 months after an opening gap above 20%, the
live app's rule. The earlier tests removed such stocks from the start, which uses later knowledge and drops some collapses.
The runs of the 28 dates are repeated with the earlier rule (information only).

Fixed before running. MidSmallcap 400 or Smallcap 250 is better than the Nifty 500 only if it passes the six checks of
scripts/test_universe.py, all lists dated. The gap between a dated list and the same list of today is the effect of hindsight;
it has no pass mark.
"""

from __future__ import annotations

import argparse
import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs
from src.momentum import MAX_GAP, rank_per_volatility

STOCKS = "../backtest-data/stocks-nse/"
FOLDERS = ("daily", "daily-beyond-nifty500", "daily-former-nifty500")
MEMBERS = "../backtest-data/index-members-nse/"
FILES = {"Nifty 500": ("NIFTY500",), "MidSmallcap 400": ("NIFTYMIDCAP150", "NIFTYSMALLCAP250"), "Smallcap 250": ("NIFTYSMALLCAP250",)}
DATED = tuple(FILES)
NAMES = (*DATED, *(f"{n} today" for n in DATED))
CSV = Path("reports/dated_lists.csv")
SPELLS: Dict[str, pd.DataFrame] = {}
GAPPED: pd.DataFrame = None  # day x stock: an opening gap above 20% in the 12 months before the day
EVER_GAPPED: set = set()


def members(spells: pd.DataFrame, day: pd.Timestamp) -> set:
    """Stocks in the index on `day`: a spell includes its first day and not its last."""
    d = f"{day:%Y-%m-%d}"
    return set(spells.loc[(spells["start"] <= d) & (d < spells["end"]), "current_symbol"])


def init(start: str = mm.START) -> None:
    mm.init(start=start)
    days = mm.CLOSES.index
    for name, files in FILES.items():
        SPELLS[name] = pd.concat([pd.read_csv(f"{MEMBERS}{f}.csv") for f in files]).fillna({"end": "9999"})
    names = sorted({s for d in SPELLS.values() for s in d.loc[d["end"] > mm.START, "current_symbol"]})
    loader = mm.make_prod_bt(mm.CFG, mm.START, mm.CFG.charges)
    dfs = {}
    for folder in FOLDERS:
        dfs.update(loader.load_universe_data(STOCKS + folder, symbols=names))
    assert len(dfs) > 750, "prices are missing, see the top of this file"
    use_prices(dfs)
    assert mm.CLOSES.index.equals(days), "the added prices have other trading days"


def use_prices(dfs: Dict[str, pd.DataFrame]) -> None:
    """Make these stocks the ones every run sees, from mm.START to mm.END."""
    global GAPPED, EVER_GAPPED
    dfs = {s: d[d["dt"] <= mm.END].set_index("dt", drop=False) for s, d in sorted(dfs.items())}
    dfs = {s: d for s, d in dfs.items() if len(d)}
    mm.DFS = {s: d.reset_index(drop=True) for s, d in dfs.items()}
    closes, opens = (pd.DataFrame({s: d[c] for s, d in dfs.items()}).sort_index() for c in ("close", "open"))
    gap = pd.DataFrame({s: (d["open"] / d["close"].shift(1) - 1).abs() > MAX_GAP for s, d in dfs.items()}).reindex(closes.index).eq(True)
    EVER_GAPPED = set(gap.columns[gap.any()])
    GAPPED = gap.astype(float).rolling("365D", closed="left").max().gt(0).loc[mm.START:]
    for s, d in dfs.items():  # stopped trading: can still be sold at the last close
        opens.loc[opens.index > d.index[-1], s] = d["close"].iloc[-1]
    mm.CLOSES, mm.OPENS = closes.loc[mm.START:].copy(), opens.loc[mm.START:]
    mm.CLOSES.iloc[0] = closes.ffill().loc[mm.START:].iloc[0]


@lru_cache(maxsize=None)
def ranking(date: int) -> Dict[pd.Timestamp, List[str]]:
    return vr.orders_on(date, rank_per_volatility)


def orders_and_blocked(name: str, date: int, gone: set, old_gap_rule: bool = False, too_small: Dict[pd.Timestamp, set] = {},
                       more_checks: Dict[pd.Timestamp, List[str]] = {}) -> Tuple[dict, dict]:
    """The members' ranking with every other stock after it, so a holding that left is sold; and the stocks that may not be bought.

    more_checks: rankings on days besides the monthly ones.
    """
    today = name.endswith(" today")
    spells, orders, blocked = SPELLS[name.removesuffix(" today")], {}, {}
    for day, order in {**ranking(date), **more_checks}.items():
        allowed = members(spells, pd.Timestamp(mm.END) if today else day) - gone - (EVER_GAPPED if old_gap_rule else set()) - too_small.get(day, set())
        ranked = [s for s in order if s in allowed]
        rest = sorted(set(mm.DFS) - set(ranked))
        orders[day] = ranked + rest
        blocked[day] = set(rest) | (set() if old_gap_rule else set(GAPPED.columns[GAPPED.loc[day]]))
    return orders, blocked


def job(a: Tuple[str, int, str, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks), thinned (20% of the stocks missing), random or old gaps."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))

    def run(gone: set, **more) -> dict:
        orders, blocked = orders_and_blocked(name, date, gone, kind == "old gaps")
        return mm.simulate(mm.OPENS, mm.CLOSES, orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=20,
                           sell_below=mm.SELL_BELOW["X"], far=blocked, **more)

    r = run(gone)
    if kind == "without":
        r = run(set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    if kind == "random":
        r = run(gone, plan=r["plan"], seed=draw)
    trades = pd.DataFrame(r["closed"] + r["still_held"])
    now = members(SPELLS[name.removesuffix(" today")], pd.Timestamp(mm.END))
    left = trades[~trades["symbol"].isin(now)]
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "bought": len(trades), "left_since": len(left), "left_pnl": left["pnl"].sum()}


def report(df: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "held", "cash", "bought", "left_since", "left_pnl",
              *map(str, range(2020, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "left_pnl") else f"{v:.2f}"
    table = lambda rows, first="": print(tabulate(rows, headers=[first, *NAMES], tablefmt="github", disable_numparse=True))
    for title, g in ((f"{mm.START} to {mm.END}, day {uni.DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]), (f"Random picks, {mm.SEEDS} portfolios", part["random"])):
        by = g.groupby("name")
        print(f"\n{title}")
        table([[k, *(show(k, by[k].median()[n]) for n in NAMES)] for k in fields]
              + [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in NAMES)]])
    extra = [("without its 5 best stocks", part["without"]), ("0.5% slippage, dates 1 to 28", df[(df["slip"] == uni.HIGH_SLIPPAGE)]),
             ("earlier gap rule, dates 1 to 28", base[base["kind"] == "old gaps"])]
    print("\nEnding value, other runs")
    table([[k, *(rs(g.groupby("name")["end"].median()[n]) for n in NAMES)] for k, g in extra])
    print("\nEnding value by date")
    ends = dates.pivot(index="day", columns="name", values="end")
    table([[d, *(rs(ends.loc[d, n]) for n in NAMES)] for d in vr.DATES], "Date")
    print()
    for n in NAMES:
        real, luck = part["main"].groupby("name")["end"].median()[n], part["random"].loc[part["random"]["name"] == n, "end"]
        print(f"{n}: {rs(real)} beats {(luck < real).sum()} of {mm.SEEDS} random portfolios, {real / luck.median():.1f} times their middle")
    for n in DATED:
        print(f"{n}: today's list ends above the dated one on {ex.ahead(dates, f'{n} today', n)} of 28 dates and in "
              f"{ex.ahead(part['thinned'], f'{n} today', n)} of {vr.DRAWS} draws; dates by year "
              + ", ".join(f"{y} {ex.ahead(dates.assign(end=dates[str(y)]), f'{n} today', n)}" for y in range(2020, 2027)))
    for n in DATED[1:]:
        res = uni.checks(df[df["kind"] != "old gaps"], n)
        better = {k: ex.ahead(dates.assign(end=dates[k]), n, uni.LIVE) for k in ("sharpe", "dd")}
        print(f"\n{n} against {uni.LIVE}, both dated: {'BETTER' if all(res.values()) else 'NOT BETTER'} "
              f"(higher Sharpe on {better['sharpe']}, smaller worst fall on {better['dd']} of 28 dates)")
        for text, ok in res.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")


def main() -> None:
    init()  # fails here if prices are missing; a pool would restart its workers forever
    for n in DATED:
        out = []
        for y in range(2020, 2027):
            day = next(d for d in ranking(uni.DATE) if d.year == y)
            inside = members(SPELLS[n], day)
            out.append(f"{y}: {len(inside & set(ranking(uni.DATE)[day]))} of {len(inside)} (no prices: {len(inside - set(mm.DFS))})")
        print(f"{n}, members ranked at the first check of " + ", ".join(out))
    dps = [float(dp) for dp in mm.DP]
    jobs = [("main", d, n, s, ex.DP, -1) for d in vr.DATES for s in (0.1, uni.HIGH_SLIPPAGE) for n in NAMES]
    jobs += [("old gaps", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs += [("main", uni.DATE, n, 0.1, dp, -1) for dp in dps if dp != ex.DP for n in NAMES]
    jobs += [("without", uni.DATE, n, 0.1, dp, -1) for dp in dps for n in NAMES]
    jobs += [("thinned", uni.DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in NAMES]
    jobs += [("random", uni.DATE, n, 0.1, dps[i % 7], i) for i in range(mm.SEEDS) for n in NAMES]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=12))
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)
    report(df)


if __name__ == "__main__":
    argparse.ArgumentParser(description="See the top of this file.").parse_args()
    main()
