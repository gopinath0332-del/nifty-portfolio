"""
scripts/test_add_to_winners.py
==============================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood) that buys more of a stock after it has gone up,
over ten years (December 2016 to December 2026). The user's idea; how much and when is what this looks for.

  venv/bin/python scripts/test_add_to_winners.py            # writes reports/add_to_winners.csv; run scripts/test_10yr.py first
  venv/bin/python scripts/test_add_to_winners.py --report   # prints the tables again from that file
Ranking, monthly check, selling below rank 100, costs, tax and the Rs 1 crore limit are unchanged.

Live has only about 2% in cash, so the money for more shares must come from somewhere. Two ways, chosen here and not by the user:
  full first   a new stock gets 1/20 of the portfolio as now. At the check, money from sales goes to the winners first and to new stocks
               after that, so fewer than 20 stocks are held.
  half first   a new stock gets only 1/40, and the rest of the money waits in cash for the winners.
A stock gets more when its last close is GAIN above its last purchase price: SIZE x 1/20 of the portfolio, at most TIMES times. It must still
be one the live rule could buy. Nothing is bought when the cash left covers less than half of the purchase.

Fixed before running. All 60 settings run on dates 1 to 28. The best is chosen on 2017 to 2021 alone: highest median return, averaged with
the next lower and higher GAIN so that a lone lucky value does not win, among those with a median worst fall at most 2 points deeper than
live's in those years. It is better than the live rule only if, in 2022 to 2026, it is ahead on at least 22 of 28 dates and its median worst
fall is at most 2 points deeper, and if it also passes the six checks of scripts/test_risk_sizing.py over the ten years.
For information: the choice made the other way round (on 2022 to 2026), and controls that show what causes the result, see `controls`.
Added after the first run: the same controls for the setting with the highest median over all ten years, which was picked by looking.
"""

from __future__ import annotations

import argparse
import sys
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
from scripts import test_risk_sizing as rk
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.test_weekly_cci import LIVE
from src.formatting import rs

GAINS, SIZES, TIMES, FIRST = (0.1, 0.2, 0.3, 0.5, 1.0), (0.25, 0.5, 1.0), (1, 3), {"full first": 1.0, "half first": 0.5}
SPLIT = "2021-12-31"  # the settings are chosen on the years up to here
CSV = Path("reports/add_to_winners.csv")


def label(way: str, gain: float, size: float, times: int) -> str:
    return f"{way}, +{gain * 100:.0f}%, {size:g} x 1/20, {times}x"


GRID = {label(w, g, s, t): {"add": {"first": f, "gain": g, "size": s, "times": t}}
        for w, f in FIRST.items() for g in GAINS for s in SIZES for t in TIMES}


def controls(name: str, held: float) -> Dict[str, dict]:
    """What to compare a setting with. held: the stocks it holds on average."""
    add = GRID[name]["add"]
    return {f"{name}, but whatever the price did": {"add": {**add, "gain": None}},
            f"{name}, but never more": {"add": {**add, "times": 0}},
            f"equal, {held:.0f} stocks, never more": {"slots": round(held)},
            f"{name}, but any day": {"add": {**add, "daily": True}}}


def largest_weight(r: dict) -> float:
    """Largest share of the portfolio in one stock on any day, in %."""
    t, eq = pd.DataFrame(r["stock_trades"]), r["curve"]["equity"]
    qty = t.pivot_table(index="day", columns="symbol", values="qty", aggfunc="sum").reindex(eq.index).fillna(0).cumsum()
    return float((qty * mm.CLOSES.ffill().loc[eq.index, qty.columns]).max(axis=1).div(eq).max() * 100)


def halves(equity: pd.Series, capital: float) -> dict:
    """Return and worst fall in % up to SPLIT and after it."""
    a, b = equity[:SPLIT], equity[SPLIT:]
    fall = lambda e: (e / e.cummax() - 1).min() * 100
    return {"early": (a.iloc[-1] / capital - 1) * 100, "late": (b.iloc[-1] / a.iloc[-1] - 1) * 100, "early_dd": fall(a), "late_dd": fall(b)}


def job(a: Tuple[str, int, str, dict, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks) or thinned (20% of the stocks missing)."""
    kind, date, name, more, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":  # the same stocks as in scripts/test_10yr.py
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    run = lambda gone: d650.simulate("650", date, d650.LIMIT, dp, gone, start=mm.START, **more)
    r = run(gone)
    if kind == "without":
        r = run(set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    best = pd.DataFrame(r["closed"] + r["still_held"]).groupby("symbol")["pnl"].sum()
    return {**ex.row(kind, date, name, r, dp, draw), **halves(r["curve"]["equity"], mm.CFG.capital.total_capital), "slip": slip,
            "adds": r["top_ups"], "bought": r["buys"], "weight": largest_weight(r), "best": best.idxmax(), "best_pnl": best.max(),
            "best_share": best.max() / best.sum() * 100}


def choose(med: pd.DataFrame, half: str = "early") -> str:
    """The setting to judge, from the medians by name, by the rule at the top of this file."""
    score = {}
    for way in FIRST:
        for size in SIZES:
            for times in TIMES:
                names = [label(way, g, size, times) for g in GAINS]
                for i, n in enumerate(names):
                    if med.loc[n, f"{half}_dd"] >= med.loc[LIVE, f"{half}_dd"] - rk.MAX_DEEPER:
                        score[n] = med.loc[names[max(i - 1, 0):i + 2], half].mean()
    assert score, "every setting falls too far"
    return max(score, key=score.get)


def main_dates(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["kind"] == "main") & (df["slip"] == 0.1) & (df["dp"] == ex.DP)]


def dates_ahead(dates: pd.DataFrame, name: str, field: str) -> int:
    return ex.ahead(dates.assign(end=dates[field]), name, LIVE)


def report(df: pd.DataFrame) -> None:
    dates = main_dates(df)
    med = dates.groupby("name").median(numeric_only=True)
    name = choose(med)
    table = lambda rows, head: print(tabulate(rows, headers=head, tablefmt="github", disable_numparse=True))
    print(f"\n{mm.START} to {mm.END}. Median of dates 1 to 28: ending value, worst fall, (dates of 28 above live)")
    print(f"{LIVE}: {rs(med.loc[LIVE, 'end'])}, {med.loc[LIVE, 'dd']:.1f}%")
    cell = lambda n: f"{rs(med.loc[n, 'end'])}, {med.loc[n, 'dd']:.1f}% ({dates_ahead(dates, n, 'end')})"
    table([[w, f"{s:g} x 1/20", t, *(cell(label(w, g, s, t)) for g in GAINS)] for w in FIRST for s in SIZES for t in TIMES],
          ["First purchase", "Size", "Times", *(f"+{g * 100:.0f}%" for g in GAINS)])
    grid = med.loc[list(GRID)]
    print(f"\nSettings above live: 2017-2021 {(grid['early'] > med.loc[LIVE, 'early']).sum()}, 2022-2026 {(grid['late'] > med.loc[LIVE, 'late']).sum()}, "
          f"both {((grid['early'] > med.loc[LIVE, 'early']) & (grid['late'] > med.loc[LIVE, 'late'])).sum()} of {len(grid)}. "
          f"Rank correlation of the two halves: {grid['early'].rank().corr(grid['late'].rank()):.2f}")
    other = choose(med, "late")
    print(f"Chosen on 2017-2021: {name}. Chosen on 2022-2026: {other}. Highest over all: {grid['end'].idxmax()}")
    names = list(dict.fromkeys([LIVE, name, *(n for n in med.index if n != LIVE and n not in GRID), other, grid["end"].idxmax()]))
    money = ("end", "charges", "tax", "best_pnl")
    show = lambda k, v: rs(v) if k in money else f"{v:.2f}"
    fields = ["end", "cagr", "dd", "sharpe", "early", "early_dd", "late", "late_dd", "win", "held", "cash", "bought", "adds", "weight", "charges", "tax",
              "best_pnl", "best_share", *map(str, range(2017, 2027))]
    rows = [[k, *(show(k, med.loc[n, k]) for n in names)] for k in fields]
    rows += [["lowest to highest end", *("{} to {}".format(*map(rs, dates.loc[dates["name"] == n, "end"].agg(["min", "max"]))) for n in names)],
             ["largest weight of any date", *(f"{dates.loc[dates['name'] == n, 'weight'].max():.1f}" for n in names)],
             ["best stock, most often", *(dates.loc[dates["name"] == n, "best"].mode()[0] for n in names)]]
    rows += [[f"dates ahead of live: {k}", "", *(dates_ahead(dates, n, k) for n in names[1:])] for k in ("end", "dd", "sharpe", "early", "late", "late_dd")]
    table(rows, ["", *names])
    both = pd.concat([rk.live(), df[df["name"] == name]])
    for kind, title in (("main", "The 21st, 7 runs"), ("thinned", "20% of the stocks missing"), ("without", "Without its 5 best stocks")):
        g = both[(both["kind"] == kind) & (both["slip"] == 0.1) & (both["day"] == uni.DATE)].groupby("name")
        print(f"{title}: " + "; ".join(f"{n} {rs(g['end'].median()[n])}, worst fall {g['dd'].median()[n]:.1f}%" for n in (LIVE, name)))
    late, fall = dates_ahead(dates, name, "late"), med["late_dd"]
    res = {f"2022-2026: ahead on at least {vr.DATES_NEEDED} of 28 dates ({late})": late >= vr.DATES_NEEDED,
           f"2022-2026: worst fall at most {rk.MAX_DEEPER:.0f} points deeper ({fall[name]:.1f}% against {fall[LIVE]:.1f}%)": bool(fall[name] >= fall[LIVE] - rk.MAX_DEEPER),
           **rk.checks(both, name)}
    print(f"\n{name} against the live rule: {'BETTER' if all(res.values()) else 'NOT BETTER'}, {sum(res.values())} of {len(res)}")
    for text, ok in res.items():
        print(f"  {'pass' if ok else 'FAIL'}: {text}")


def init() -> None:
    ten.init(ten.END)


def main() -> None:
    parser = argparse.ArgumentParser(description="See the top of this file.")
    parser.add_argument("--report", action="store_true", help="only print the tables again")
    args = parser.parse_args()
    init()  # fails here if prices are missing; a pool would restart its workers forever
    if args.report:
        return report(pd.read_csv(CSV))
    dps = [float(dp) for dp in mm.DP]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        run = lambda jobs: pd.DataFrame(pool.map(job, sorted(jobs, key=lambda j: j[1]), chunksize=4))
        df = run([("main", d, n, more, 0.1, ex.DP, -1) for d in vr.DATES for n, more in {LIVE: {}, **GRID}.items()])
        old, new = (main_dates(x).query("name == @LIVE").set_index("day")["end"] for x in (rk.live(), df))
        assert (old - new).abs().max() < 1, f"{ten.CSV} is out of date"
        med = main_dates(df).groupby("name").median(numeric_only=True)
        name, top = choose(med), med.loc[list(GRID), "end"].idxmax()
        more, others = GRID[name], controls(name, med.loc[name, "held"]) | controls(top, med.loc[top, "held"])
        jobs = [("main", d, n, m, 0.1, ex.DP, -1) for d in vr.DATES for n, m in others.items()]
        jobs += [("main", d, name, more, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES]
        jobs += [("main", uni.DATE, name, more, 0.1, dp, -1) for dp in dps if dp != ex.DP]
        jobs += [("without", uni.DATE, name, more, 0.1, dp, -1) for dp in dps]
        jobs += [("thinned", uni.DATE, name, more, 0.1, ex.DP, i) for i in range(vr.DRAWS)]
        df = pd.concat([df, run(jobs)])
    df.to_csv(CSV, index=False)
    report(df)


if __name__ == "__main__":
    main()
