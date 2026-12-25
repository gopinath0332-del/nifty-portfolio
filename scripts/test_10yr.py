"""
scripts/test_10yr.py
====================
Research benchmark: Nifty 500 or 650 stocks (MidSmallcap 400 + Microcap 250) for the live monthly momentum strategy, over ten years
(December 2016 to December 2026), on the lists as they stood on each check day.

  venv/bin/python scripts/test_10yr.py    # writes reports/ten_years.csv
Needs scripts/build_10yr_data.py (raw, lists, prices) once. Rules, costs and the Rs 1 crore limit for 650 are those of scripts/test_dated_650.py.

NSE launched the Microcap 250 in May 2021. Before July 2021 a stand-in is used (scripts/build_10yr_data.py lists): the 250 largest companies
by market value outside the Nifty 500, renewed twice a year. "650 stand-in" uses it all along, to see whether it flatters the result.

Fixed before running. 2021 to 2026 led to the choice of 650, so only the new years, 12 December 2016 to 30 June 2021 as a separate test,
can confirm it. 650 passes there only if, against the Nifty 500:
  1. it ends higher in 7 of 7 runs on the 21st           2. it ends higher on at least 22 of the dates 1 to 28
  3. and in at least 70 of 90 draws with 20% of the stocks missing          4. and without each run's own 5 best stocks
  5. and on at least 22 dates with 0.5% slippage against 0.1%               6. its median worst fall is at most 2 points deeper
650 is CONFIRMED if it passes all six and is also ahead on at least 22 dates over the ten years, and the stand-in does not end more than 10%
above the official list from July 2021 (median of the dates). The NIFTY 500 IS BETTER if it is ahead in the new years on at least 22 dates and
in at least 70 draws. Anything else is UNDECIDED, and the live list stays.
"""

from __future__ import annotations

import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, Tuple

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
from src.config import load_config
from src.formatting import rs

START, SWITCH, OFFICIAL, END = "2016-12-12", "2021-06-30", "2021-07-01", "2026-12-11"
PRICES, INDEX = "../backtest-data/stocks-nse/daily-10yr", "../backtest-data/index-india/NIFTY500_INDEX_from_2015.csv"
LISTS = {"Nifty 500": 0, "650": 1, "650 stand-in": 1, "MidSmallcap 400": 1, "Nifty 500, 1 crore": 1}  # name -> limit in Rs crore a day
SPANS = {"new years": (START, SWITCH), "ten years": (START, END), "since 2021": (SWITCH, END)}
LIVE, IDEA, MAX_DEEPER, MAX_FLATTERED = "Nifty 500", "650", 2.0, 1.10
CSV = Path("reports/ten_years.csv")


def spliced(standin: pd.DataFrame, official: pd.DataFrame, day: str = OFFICIAL) -> pd.DataFrame:
    """The stand-in's memberships before `day` and the official ones from then on."""
    a, b = standin[standin["start"] < day].copy(), official[official["end"] > day].copy()
    a["end"], b["start"] = a["end"].clip(upper=day), b["start"].clip(lower=day)
    return pd.concat([a, b], ignore_index=True)


def init(end: str) -> None:
    mm.START, mm.END, mm.INDEX_CSV = START, end, INDEX
    mm.YEARS = (pd.Timestamp(end) - pd.Timestamp(START)).days / 365.25
    mm.CFG = load_config(env_path=Path("no-such.env"))  # never read .env
    read = lambda n: pd.read_csv(f"{dated.MEMBERS}{n}.csv").fillna({"end": "9999"})
    mid_small, standin = pd.concat([read(d650.MID), read(d650.SMALL)]), read("MICROCAP_STANDIN")
    micro = spliced(standin, read(d650.MICRO))
    dated.SPELLS.update({"Nifty 500": read("NIFTY500"), "MidSmallcap 400": mid_small, "650 stand-in": pd.concat([mid_small, standin]),
                         "650": pd.concat([mid_small, micro]), "Microcap 250": micro})
    dated.SPELLS["Nifty 500, 1 crore"] = dated.SPELLS["Nifty 500"]
    names = sorted({s for d in dated.SPELLS.values() for s in d.loc[d["end"] > START, "current_symbol"]})
    dfs = mm.make_prod_bt(mm.CFG, START, mm.CFG.charges).load_universe_data(PRICES, symbols=names)
    assert len(dfs) > 0.97 * len(names), f"prices for {len(dfs)} of {len(names)} companies, see the top of this file"
    dated.use_prices(dfs)
    days = mm.index_prices().loc[START:end].index
    other = [f"{d:%Y-%m-%d}" for d in mm.CLOSES.index.symmetric_difference(days)]
    assert other == ["2020-01-07"], f"other trading days than the index, which only lacks 2020-01-07: {other[:9]}"


def job(a: Tuple[str, str, int, str, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks) or thinned (20% of the stocks missing)."""
    span, kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    run = lambda gone: d650.simulate(name, date, LISTS[name], dp, gone, start=SPANS[span][0])
    r = run(gone)
    if kind == "without":
        r = run(set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    best = pd.DataFrame(r["closed"] + r["still_held"]).groupby("symbol")["pnl"].sum()
    return {"span": span, **ex.row(kind, date, name, r, dp, draw), "slip": slip, "best": best.idxmax(), "best_pnl": best.max()}


def checks(df: pd.DataFrame) -> Dict[str, bool]:
    """The six checks on the runs of one span."""
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    main = df[(df["kind"] == "main") & (df["dp"] == ex.DP)]
    dates = main[main["slip"] == 0.1]
    dear = pd.concat([main[(main["name"] == IDEA) & (main["slip"] == uni.HIGH_SLIPPAGE)], dates[dates["name"] == LIVE]])
    runs, days, draws, dear_days = (ex.ahead(g, IDEA, LIVE) for g in (part["main"], dates, part["thinned"], dear))
    less, fall = part["without"].groupby("name")["end"].median(), dates.groupby("name")["dd"].median()
    return {f"higher in 7 of 7 runs on the 21st ({runs})": runs == 7,
            f"higher on at least {vr.DATES_NEEDED} of 28 dates ({days})": days >= vr.DATES_NEEDED,
            f"higher in at least {ex.DRAWS_NEEDED} of {vr.DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
            f"higher without its 5 best stocks ({rs(less[IDEA])} against {rs(less[LIVE])})": bool(less[IDEA] > less[LIVE]),
            f"higher on at least {vr.DATES_NEEDED} dates with {uni.HIGH_SLIPPAGE}% slippage ({dear_days})": dear_days >= vr.DATES_NEEDED,
            f"worst fall at most {MAX_DEEPER:.0f} points deeper ({fall[IDEA]:.1f}% against {fall[LIVE]:.1f}%)": bool(fall[IDEA] >= fall[LIVE] - MAX_DEEPER)}


def verdict(new_checks: Dict[str, bool], days_new: int, draws_new: int, days_all: int, flattered: float) -> str:
    """days and draws: how often 650 ended above the Nifty 500, out of 28 and 90."""
    if all(new_checks.values()) and days_all >= vr.DATES_NEEDED and flattered <= MAX_FLATTERED:
        return "650 CONFIRMED"
    if 28 - days_new >= vr.DATES_NEEDED and vr.DRAWS - draws_new >= ex.DRAWS_NEEDED:
        return "THE NIFTY 500 IS BETTER"
    return "UNDECIDED, the live list stays"


def report(df: pd.DataFrame) -> None:
    table = lambda rows, head: print(tabulate(rows, headers=head, tablefmt="github", disable_numparse=True))
    of = lambda g, name: g[g["name"] == name]
    ahead, base = {}, df[(df["kind"] == "main") & (df["slip"] == 0.1)]
    for span, (start, end) in SPANS.items():
        runs = base[base["span"] == span]
        dates, day = runs[runs["dp"] == ex.DP], runs[runs["day"] == uni.DATE]
        names = [n for n in LISTS if n in set(dates["name"])]
        years = [str(y) for y in range(int(start[:4]) + 1, int(end[:4]) + 1)]
        show = lambda k, v: rs(v) if k in ("end", "best_pnl", "tax") else f"{v:.2f}"
        print(f"\n{span}: {start} to {end}, {rs(mm.CFG.capital.total_capital)} at the start. Median of dates 1 to 28")
        table([[k, *(show(k, of(dates, n)[k].median()) for n in names)] for k in ("end", "cagr", "dd", "sharpe", "per_year", "tax", "best_pnl", *years)]
              + [["lowest to highest end", *(f"{rs(of(dates, n)['end'].min())} to {rs(of(dates, n)['end'].max())}" for n in names)],
                 ["deepest fall of any date", *(f"{of(dates, n)['dd'].min():.1f}" for n in names)],
                 ["the 21st: end, median of its runs", *(rs(of(day, n)["end"].median()) for n in names)],
                 ["the 21st: worst fall", *(f"{of(day, n)['dd'].median():.1f}" for n in names)],
                 ["best stock, most often", *(of(dates, n)["best"].mode()[0] for n in names)]], [""] + names)
        mm.START, mm.END, mm.INDEX_CSV = start, end, INDEX
        i = mm.index_row(mm.CFG.capital.total_capital)
        print(f"Nifty 500 index, no costs or dividends: {rs(i['end'])}, {i['cagr']:.1f}% a year, worst fall {i['dd']:.1f}%")
        ahead[span] = {k: ex.ahead(dates.assign(end=dates[k]), IDEA, LIVE) for k in ("end", "dd", "sharpe", *years)}
        print(f"Dates of 28 on which 650 is ahead of the Nifty 500: {ahead[span]}")
    late = base[(base["span"] == "since 2021") & (base["dp"] == ex.DP)].groupby("name")["end"].median()
    flattered = late["650 stand-in"] / late["650"]
    print(f"\nSince July 2021 the stand-in ends at {flattered:.2f} times the official list")
    result = {span: checks(df[df["span"] == span]) for span in ("new years", "ten years")}
    for span, res in result.items():
        print(f"\n650 against the Nifty 500, {span}{'' if span == 'new years' else ' (information)'}: {sum(res.values())} of 6")
        for text, ok in res.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")
    draws = ex.ahead(df[(df["span"] == "new years") & (df["kind"] == "thinned")], IDEA, LIVE)
    print(f"\nVERDICT: {verdict(result['new years'], ahead['new years']['end'], draws, ahead['ten years']['end'], flattered)}")


def main() -> None:
    init(END)  # fails here if prices are missing; a pool would restart its workers forever
    for n in LISTS:
        rank = dated.ranking(uni.DATE)
        shown = [next(d for d in rank if d.year == y and (y > 2016 or d.month == 12)) for y in range(2016, 2027, 2)]
        inside = {d: dated.members(dated.SPELLS[n], d) for d in shown}
        print(f"{n}, members with a rank: " + ", ".join(f"{d:%b %Y} {len(inside[d] & set(rank[d]))} of {len(inside[d])}" for d in shown), flush=True)
    dps, both, out = [float(dp) for dp in mm.DP], (LIVE, IDEA), []
    for end in (SWITCH, END):
        jobs = []
        for span in (s for s, (_, e) in SPANS.items() if e == end):
            jobs += [(span, "main", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in LISTS if n != "650 stand-in" or span == "since 2021"]
            if span != "since 2021":
                jobs += [(span, "main", d, IDEA, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES]
                jobs += [(span, "thinned", uni.DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in both]
                jobs += [(span, "without", uni.DATE, n, 0.1, dp, -1) for dp in dps for n in both]
            jobs += [(span, "main", uni.DATE, n, 0.1, dp, -1) for dp in dps if dp != ex.DP for n in both]
        with get_context("spawn").Pool(8, initializer=init, initargs=(end,)) as pool:
            out += pool.map(job, sorted(jobs, key=lambda j: j[2]), chunksize=4)
    df = pd.DataFrame(out)
    CSV.parent.mkdir(exist_ok=True)
    df.to_csv(CSV, index=False)
    report(df)


if __name__ == "__main__":
    main()
