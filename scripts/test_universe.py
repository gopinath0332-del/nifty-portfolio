"""
scripts/test_universe.py
========================
Research benchmark: the live monthly momentum strategy (version X, 20 stocks, sell below rank 100, checked on the 21st) choosing
from other stock lists than the Nifty 500.

  venv/bin/python scripts/test_universe.py    # writes reports/universe.csv; needs scripts/fetch_microcap.py once
  venv/bin/python scripts/universe_html.py    # the report, after both runs of this script

  Nifty 500        the live list
  MidSmallcap 400  the Nifty 500 without its 100 largest companies
  Microcap 250     the 250 companies after the Nifty 500
  650              MidSmallcap 400 and Microcap 250 together, the user's idea
  Smallcap 500     added on 2026-12-24 after the other results, with the same pass mark. Close to Smallcap 250 and Microcap 250
                   together, but not the same: 9 microcaps are not in it and 9 stocks are in none of the other lists
Same rules, costs and kinds of run as scripts/test_exit_rank.py; only the list changes. The Nifty 500 runs must equal the "100" runs
in reports/exit_rank.csv.

Fixed before running. A list is better than the Nifty 500 only if it ends higher in 7 of 7 runs on the 21st, in 2020-2024 and also in
2025-2026, without each run's own 5 best stocks, in at least 70 of 90 draws with a random 20% of the stocks missing, on at
least 22 of the 28 dates of the month, and on at least 22 of them when it pays 0.5% slippage per side and the Nifty 500 pays 0.1%
(smaller companies cost more to trade). Sharpe and worst fall are reported, not judged.

All lists are today's: companies that fell out are missing, and ones that grew into them are included from the start. That helps
small companies most. Random portfolios with the same number of trades, from the same list, show how much of a result it explains.

--follow-up (writes reports/universe_follow_up.csv) was added after the 650 list passed, to try to break that result. No trade is
possible on a day with one price all day, and a stock is bought only if its median daily turnover over the 126 trading days before
the check was at least Rs 0, 1, 5 or 10 crore, so companies that were still tiny then cannot be bought. Stocks below
the limit are ranked after all others, so they take no place in the top 100 and a holding that falls below it is normally sold. "750" is the Nifty 500 and
Microcap 250 together: it separates adding microcaps from dropping the 100 largest companies. Information only, no pass mark.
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
from scripts import test_volatility_rank as vr
from src.formatting import rs
from src.momentum import rank_per_volatility

DATE, LIVE, IDEA = 21, "Nifty 500", "650"
NAMES = (LIVE, "MidSmallcap 400", "Microcap 250", IDEA, "Smallcap 500")
SLIPPAGES, HIGH_SLIPPAGE = (0.3, 0.5, 1.0), 0.5
MORE_DIR = "../backtest-data/stocks-nse/daily-beyond-nifty500"
CSV = Path("reports/universe.csv")
FLOORS, FLOOR_DAYS = (0, 1, 5, 10), 126  # follow-up: Rs crore a day
LISTS: Dict[str, set] = {}


def symbols(name: str) -> set:
    return set(pd.read_csv(f"data/{name}.csv")["Symbol"])


def init() -> None:
    """mm.init() for the Nifty 500, then the other stocks added on the same trading days and with the same gap rule."""
    mm.init()
    mid, micro, small = (symbols(n) for n in ("niftymidsmallcap400", "niftymicrocap250", "niftysmallcap500"))
    LISTS.update({LIVE: set(mm.DFS), "MidSmallcap 400": mid, "Microcap 250": micro, IDEA: mid | micro, "750": set(mm.DFS) | micro, "Smallcap 500": small})
    dfs = mm.make_prod_bt(mm.CFG, mm.START, mm.CFG.charges).load_universe_data(MORE_DIR, symbols=sorted(micro | small))
    assert len(dfs) > 200, "run scripts/fetch_microcap.py first"
    dfs = {s: d[d["dt"] <= mm.END] for s, d in sorted(dfs.items())}
    dfs = {s: d for s, d in dfs.items() if len(d) and (d["open"] / d["close"].shift(1) - 1).abs().max() <= mm.JUMP}
    mm.DFS = {**mm.DFS, **dfs}
    closes, opens = (pd.DataFrame({s: d.set_index("dt")[c] for s, d in mm.DFS.items()}).sort_index() for c in ("close", "open"))
    days = mm.CLOSES.index
    mm.CLOSES, mm.OPENS = closes.loc[mm.START:].copy(), opens.loc[mm.START:]
    mm.CLOSES.iloc[0] = closes.ffill().loc[mm.START:].iloc[0]
    assert mm.CLOSES.index.equals(days), "the added prices have other trading days"


def missing_stocks(date: int, draw: int) -> set:
    """A random 20% of the stocks. The few that are only in the Smallcap 500 are drawn apart, so the other lists keep their draws."""
    stocks = sorted(set(mm.DFS) & LISTS["750"])
    extra = sorted(set(mm.DFS) - LISTS["750"])
    gone = np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False)
    return {*gone, *np.array(extra)[np.random.default_rng([date, draw, 1]).random(len(extra)) < ex.MISSING]}


@lru_cache(maxsize=None)
def ranking(date: int) -> Dict[pd.Timestamp, List[str]]:
    """Version X's score of a stock does not depend on the other stocks, so one ranking of all of them serves every list."""
    return vr.orders_on(date, rank_per_volatility)


def job(a: Tuple[str, int, str, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks), no CUPID, thinned (20% of the stocks missing) or random."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = {"CUPID"} if kind == "no CUPID" else set()
    if kind == "thinned":
        gone = missing_stocks(date, draw)

    def run(gone: set, **more) -> dict:
        orders = {d: [s for s in order if s in LISTS[name] and s not in gone] for d, order in ranking(date).items()}
        return mm.simulate(mm.OPENS, mm.CLOSES, orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=20,
                           sell_below=mm.SELL_BELOW["X"], **more)

    r = run(gone)
    if kind == "without":
        r = run(set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    if kind == "random":
        r = run(gone, plan=r["plan"], seed=draw)
    fills = [(t["symbol"], t[k]) for t in r["closed"] + r["still_held"] for k in ("bought", "sold") if k in t]
    bars = [mm.DFS[s].set_index("dt").loc[day] for s, day in fills] if kind == "main" else []
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "fills": len(bars),
            "locked": sum(b["high"] == b["low"] for b in bars),  # one price all day: probably at the circuit limit
            "turnover": np.median([b["close"] * b["volume"] for b in bars]) if bars else np.nan,
            "micro": np.mean([s in LISTS["Microcap 250"] for s, _ in fills]) * 100}


def checks(df: pd.DataFrame, name: str, live: str = LIVE, live_slippage: float = 0.1) -> Dict[str, bool]:
    """The pass mark from the top of this file, against the list `live`, which pays `live_slippage` in the last check."""
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == DATE] for k, g in base.groupby("kind")}
    med, less = (part[k].groupby("name")[["end", *ex.PERIODS]].median() for k in ("main", "without"))
    dates = df[(df["kind"] == "main") & (df["dp"] == ex.DP)]
    dear = pd.concat([dates[(dates["name"] == name) & (dates["slip"] == HIGH_SLIPPAGE)],
                      dates[(dates["name"] == live) & (dates["slip"] == live_slippage)]])
    runs, draws = ex.ahead(part["main"], name, live), ex.ahead(part["thinned"], name, live)
    days, dear_days = ex.ahead(dates[dates["slip"] == 0.1], name, live), ex.ahead(dear, name, live)
    return {f"higher in 7 of 7 runs ({runs})": runs == 7,
            "higher in 2020-2024 and also in 2025-2026": all(med.loc[name, p] > med.loc[live, p] for p in ex.PERIODS),
            "higher without its 5 best stocks": bool(less.loc[name, "end"] > less.loc[live, "end"]),
            f"higher in at least {ex.DRAWS_NEEDED} of {vr.DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
            f"higher on at least {vr.DATES_NEEDED} of {len(vr.DATES)} dates ({days})": days >= vr.DATES_NEEDED,
            f"the same with {HIGH_SLIPPAGE}% slippage against the live list's {live_slippage}% ({dear_days})": dear_days >= vr.DATES_NEEDED}


@lru_cache(maxsize=None)
def tradable() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Opening prices without the days that had one price all day, and each stock's median turnover up to the day before, in Rs crore."""
    frames = {s: d.set_index("dt") for s, d in mm.DFS.items()}
    locked = pd.DataFrame({s: d["high"] == d["low"] for s, d in frames.items()}).reindex_like(mm.OPENS).eq(True)
    turnover = pd.DataFrame({s: d["close"] * d["volume"] for s, d in frames.items()}).sort_index()
    return mm.OPENS.mask(locked), turnover.rolling(FLOOR_DAYS, min_periods=FLOOR_DAYS // 2).median().shift(1) / 1e7


def job_follow_up(a: Tuple[str, int, str, int, int]) -> dict:
    kind, date, name, floor, draw = a
    opens, turnover = tradable()
    gone = set() if draw < 0 else missing_stocks(date, draw)
    orders = {d: [s for s in order if s in LISTS[name] and s not in gone] for d, order in ranking(date).items()}
    small = {d: {s for s in order if not turnover.at[d, s] >= floor} for d, order in orders.items()}
    orders = {d: sorted(order, key=small[d].__contains__) for d, order in orders.items()}  # stable: the small ones go last
    r = mm.simulate(opens, mm.CLOSES, orders, mm.CFG.capital.total_capital, mm.costs(True, ex.DP), mm.CFG.tax, slots=20,
                    sell_below=mm.SELL_BELOW["X"], far=small)
    day = next(iter(orders))
    return {**ex.row(kind, date, name, r, draw=draw), "floor": floor, "allowed_2020": len(orders[day]) - len(small[day])}


def follow_up() -> None:
    init()
    names = (LIVE, IDEA, "750", "Smallcap 500")
    jobs = [("main", d, n, f, -1) for d in vr.DATES for f in FLOORS for n in names]
    jobs += [("thinned", DATE, n, f, i) for i in range(vr.DRAWS) for f in FLOORS for n in names]
    with get_context("spawn").Pool(6, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job_follow_up, jobs, chunksize=12))
    df.to_csv(CSV.with_name("universe_follow_up.csv"), index=False)
    rows = []
    for floor, g in df.groupby("floor"):
        dates, thin = g[g["kind"] == "main"], g[g["kind"] == "thinned"]
        for n in names:
            m = dates[dates["name"] == n]
            rows.append([floor, n, int(m["allowed_2020"].median()), rs(m["end"].median()), f"{m['dd'].median():.1f}%", f"{m['sharpe'].median():.2f}",
                         *(f"{m[p].median():.0f}%" for p in ex.PERIODS),
                         *("-" if n == LIVE else ex.ahead(part.assign(end=part[k]), n, LIVE) for part, k in
                           ((dates, "end"), (thin, "end"), (dates, "2020-2024"), (dates, "2025-2026")))])
    print(tabulate(rows, headers=["Crore a day", "List", "Allowed in January 2020", "Median end, 28 dates", "Worst fall", "Sharpe", *ex.PERIODS, "Dates ahead",
                                  f"Draws ahead of {vr.DRAWS}", "Dates ahead 2020-2024", "Dates ahead 2025-2026"], tablefmt="github", disable_numparse=True))


def main() -> None:
    init()  # fails here if the prices are missing; a pool would restart its workers forever
    first = pd.Series({s: d["dt"].iloc[0] for s, d in mm.DFS.items()})
    for n in NAMES:
        have = first[first.index.isin(LISTS[n])]
        print(f"{n}: {len(have)} stocks used, ranked in January " + ", ".join(
            f"{y}: {(have <= f'{y - 1}-01-21').sum()}" for y in range(2020, 2027)))
    dps = [float(dp) for dp in mm.DP]
    jobs = [("main", d, n, s, ex.DP, -1) for d in vr.DATES for s in (0.1, HIGH_SLIPPAGE) for n in NAMES]
    jobs += [("main", DATE, n, s, dp, -1) for s in (0.1, *SLIPPAGES) for dp in dps for n in NAMES
             if dp != ex.DP or s not in (0.1, HIGH_SLIPPAGE)]
    jobs += [(kind, DATE, n, 0.1, dp, -1) for kind in ("without", "no CUPID") for dp in dps for n in NAMES]
    jobs += [("thinned", DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in NAMES]
    jobs += [("random", DATE, n, 0.1, dps[i % 7], i) for i in range(mm.SEEDS) for n in NAMES]
    with get_context("spawn").Pool(6, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=8))
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)
    report(df)


def report(df: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "hold", "held", "cash", "charges", "tax", "fills", "locked", "turnover",
              "micro", *map(str, range(2020, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "charges", "tax", "turnover") else f"{v:.2f}"
    table = lambda rows, first="": print(tabulate(rows, headers=[first, *NAMES], tablefmt="github", disable_numparse=True))
    for title, g in ((f"{mm.START} to {mm.END}, day {DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"Day {DATE}, 20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]),
                     (f"Random picks from the list, {mm.SEEDS} portfolios", part["random"])):
        by = g.groupby("name")
        print(f"\n{title}")
        table([[k, *(show(k, by[k].median()[n]) for n in NAMES)] for k in fields if by[k].median().notna().all()]
              + [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in NAMES)],
                 ["deepest fall", *(f"{by['dd'].min()[n]:.2f}" for n in NAMES)]])
    print("\nEnding value by date")
    ends = dates.pivot(index="day", columns="name", values="end")
    table([[d, *(rs(ends.loc[d, n]) for n in NAMES)] for d in vr.DATES], "Date")
    print("\nEnding value by slippage per side: day 21 (7 runs), then dates 1 to 28")
    main_runs = df[df["kind"] == "main"]
    rows = [[f"{s}%", *(rs(v) for v in main_runs[(main_runs["day"] == DATE) & (main_runs["slip"] == s)].groupby("name")["end"].median()[list(NAMES)])]
            for s in (0.1, *SLIPPAGES)]
    rows += [[f"{s}%, dates", *(rs(v) for v in main_runs[(main_runs["dp"] == ex.DP) & (main_runs["slip"] == s)].groupby("name")["end"].median()[list(NAMES)])]
             for s in (0.1, HIGH_SLIPPAGE)]
    table(rows, "Slippage")
    print()
    for kind in ("without", "no CUPID"):
        print(f"{kind}, day {DATE}: " + ", ".join(f"{n} {rs(v)}" for n, v in part[kind].groupby("name")["end"].median()[list(NAMES)].items()))
    real = part["main"].groupby("name")["end"].median()
    for n in NAMES:
        luck = part["random"].loc[part["random"]["name"] == n, "end"]
        print(f"{n}: {rs(real[n])} beats {(luck < real[n]).sum()} of {mm.SEEDS} random portfolios, {real[n] / luck.median():.1f} times their middle")
    index = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500 index: {rs(index['end'])}, CAGR {index['cagr']:.1f}%, worst fall {index['dd']:.1f}%")
    for name in NAMES[1:]:
        res = checks(df, name)
        better = {k: ex.ahead(dates.assign(end=dates[k]), name, LIVE) for k in ("sharpe", "dd")}
        print(f"\n{name} against {LIVE}: {'BETTER' if all(res.values()) else 'NOT BETTER'} "
              f"(higher Sharpe on {better['sharpe']}, smaller worst fall on {better['dd']} of {len(vr.DATES)} dates)")
        for text, ok in res.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--follow-up", action="store_true", help="only the runs that try to break the result")
    follow_up() if ap.parse_args().follow_up else main()
