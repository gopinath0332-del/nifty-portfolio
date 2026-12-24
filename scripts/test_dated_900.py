"""
scripts/test_dated_900.py
=========================
Research benchmark: the live monthly momentum strategy choosing from 900 stocks, the live 650 (MidSmallcap 400 + Microcap 250) and the
250 most traded companies below them, on lists as they stood, from July 2021.

  venv/bin/python scripts/test_dated_900.py    # writes reports/dated_900.csv
Needs what scripts/test_dated_650.py needs, plus scripts/build_next250.py once.

The question comes from the Nifty 1000: the Nifty 500, the Microcap 250 and 250 smaller companies. Its 100 largest companies were
rejected on 2026-12-24 (750 in scripts/test_dated_650.py), so only the 250 are new. NSE has no list of them before November 2026;
scripts/build_next250.py explains the stand-in, which is rebuilt every month. Rules, costs and kinds of run are those of
scripts/test_dated_650.py.

Fixed before running. 900 is better than the live 650, both bought only above Rs 1 crore a day, only if it passes the six checks of
scripts/test_universe.py ("2020-2024" is July 2021 to 2024 here). In the last one 900 pays 0.5% slippage and 650 pays 0.1%, the rule
used whenever smaller companies were added; 0.5% for both is shown for information. So are limits of 0 and Rs 5 crore, on dates 1 to 28.
The runs with missing stocks and the random picks draw from a longer list of companies than in reports/dated_650.csv, so only the
other runs of the 650 must equal that file; the script stops if they do not.

--follow-up (prints only, no pass mark) was added while the first run was going, after a look at the trades of five dates showed that
one stock, CUPID, made more than half of the extra companies' profit. Both lists without CUPID, on dates 1 to 28 and with 20% of the
stocks missing; and the 250 changed only at the end of March and September from the trading up to January and July, as NSE does.
"""

from __future__ import annotations

import argparse
import sys
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_dated_650 as base650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs

LIVE, WIDER = "650, 1 crore", "900, 1 crore"
NAMES = (LIVE, WIDER)
FILES = {"650": base650.FILES["650"], "900": (*base650.FILES["650"], "NEXT250_BY_TURNOVER"), "Microcap 250": base650.FILES["Microcap 250"]}
CSV = Path("reports/dated_900.csv")


def init() -> None:
    dated.FILES, dated.FOLDERS = FILES, (*dated.FOLDERS, "daily-former-microcap250", "daily-next250")
    dated.init(base650.START)


def half_yearly() -> pd.DataFrame:
    """The 250 as chosen on 1 February and 1 August, in force from 1 April and 1 October. Until October 2021: the first list."""
    d, out = pd.read_csv(f"{dated.MEMBERS}NEXT250_BY_TURNOVER.csv").fillna({"end": "9999"}), []
    for start in pd.date_range("2021-04-01", mm.END, freq="6MS"):
        chosen = max(start - pd.DateOffset(months=2), pd.Timestamp("2021-07-01"))
        out += [(s, f"{start:%Y-%m-%d}", f"{start + pd.DateOffset(months=6):%Y-%m-%d}") for s in sorted(dated.members(d, chosen))]
    return pd.DataFrame(out, columns=["current_symbol", "start", "end"])


def init_follow_up() -> None:
    init()
    dated.SPELLS["900 half-yearly"] = pd.concat([dated.SPELLS["650"], half_yearly()])


def job_follow_up(a: tuple) -> dict:
    name, date, no_cupid, draw = a
    gone = {"CUPID"} if no_cupid else set()
    if draw >= 0:
        stocks = sorted(mm.DFS)
        gone |= set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = base650.simulate(name, date, base650.LIMIT, ex.DP, gone)
    return {**ex.row("thinned" if draw >= 0 else "main", date, name, r, draw=draw), "no_cupid": no_cupid}


def follow_up() -> None:
    names = ("650", "900", "900 half-yearly")
    jobs = [(n, d, c, -1) for d in vr.DATES for c in (False, True) for n in names]
    jobs += [(n, uni.DATE, c, i) for i in range(vr.DRAWS) for c in (False, True) for n in names]
    with get_context("spawn").Pool(10, initializer=init_follow_up) as pool:
        df = pd.DataFrame(pool.map(job_follow_up, jobs, chunksize=6))
    rows = []
    for (no_cupid, name), g in df.groupby(["no_cupid", "name"]):
        both, dates = df[df["no_cupid"] == no_cupid], g[g["kind"] == "main"]
        ahead = lambda kind, k="end": "-" if name == "650" else ex.ahead(both[both["kind"] == kind].assign(end=both[k]), name, "650")
        rows.append([f"{name}{', no CUPID' if no_cupid else ''}", rs(dates.loc[dates["day"] == uni.DATE, "end"].iloc[0]), rs(dates["end"].median()),
                     f"{dates['cagr'].median():.1f}%", f"{dates['dd'].median():.1f}%", f"{dates['sharpe'].median():.2f}", ahead("main"), ahead("thinned"),
                     *(f"{dates[p].median():.0f}% ({ahead('main', p)})" for p in ex.PERIODS)])
    print(tabulate(rows, headers=["", f"Day {uni.DATE}", "Median, 28 dates", "CAGR", "Worst fall", "Sharpe", "Dates ahead of 28", f"Draws ahead of {vr.DRAWS}",
                                  *(f"{p} (dates ahead)" for p in ex.PERIODS)], tablefmt="github", disable_numparse=True))


def main() -> None:
    init()  # fails here if prices are missing; a pool would restart its workers forever
    turnover, rank = uni.tradable()[1], dated.ranking(uni.DATE)
    for n in ("650", "900"):
        out = []
        for y in range(2021, 2027):
            day = next(d for d in rank if d.year == y)
            inside = dated.members(dated.SPELLS[n], day)
            big = [s for s in rank[day] if s in inside and turnover.at[day, s] >= base650.LIMIT]
            out.append(f"{y}: {len(big)} of {len(inside & set(rank[day]))} ranked ({len(inside)} members, no prices {len(inside - set(mm.DFS))})")
        print(f"{n}, above Rs {base650.LIMIT} crore at the first check of " + ", ".join(out), flush=True)
    dps, both = [float(dp) for dp in mm.DP], (("650", 1), ("900", 1))
    jobs = [("main", d, n, f, 0.1, ex.DP, -1) for d in vr.DATES for n in ("650", "900") for f in base650.LIMITS]
    jobs += [("main", d, *x, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES for x in both]
    jobs += [("main", uni.DATE, *x, 0.1, dp, -1) for dp in dps if dp != ex.DP for x in both]
    jobs += [("without", uni.DATE, *x, 0.1, dp, -1) for dp in dps for x in both]
    jobs += [("thinned", uni.DATE, *x, 0.1, ex.DP, i) for i in range(vr.DRAWS) for x in both]
    jobs += [("random", uni.DATE, *x, 0.1, dps[i % 7], i) for i in range(mm.SEEDS) for x in both]
    with get_context("spawn").Pool(10, initializer=init) as pool:
        df = pd.DataFrame(pool.map(base650.job, jobs, chunksize=8))
    df.to_csv(CSV, index=False)
    same(df)
    report(df)


def same(df: pd.DataFrame) -> None:
    """The 650's runs that do not depend on the longer list must equal reports/dated_650.csv."""
    keys = ["kind", "day", "name", "slip", "dp"]
    pick = lambda d: d[d["name"].str.startswith("650") & ~d["name"].str.contains("today") & d["kind"].isin(["main", "without"])].round({"dp": 6}).set_index(keys)["end"]
    pair = pd.concat([pick(df), pick(pd.read_csv(base650.CSV))], axis=1, join="inner")
    assert len(pair) > 100 and np.allclose(*pair.to_numpy().T, atol=1), f"the live 650 no longer gives its earlier results:\n{pair}"
    print(f"{len(pair)} runs of the 650 equal {base650.CSV}")


def report(df: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    # large: bought while not in the 650, so here the 250 extra companies
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "held", "cash", "bought", "large", "large_pnl", "pnl", "best",
              *map(str, range(2021, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k in ("end", "large_pnl", "pnl", "best") else f"{v:.2f}"
    table = lambda rows, first="": print(tabulate(rows, headers=[first, *NAMES], tablefmt="github", disable_numparse=True))
    for title, g in ((f"{base650.START} to {mm.END}, day {uni.DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]), (f"Random picks, {mm.SEEDS} portfolios", part["random"])):
        by = g.groupby("name")
        print(f"\n{title}")
        table([[k.replace("large", "extra"), *(show(k, by[k].median()[n]) for n in NAMES)] for k in fields]
              + [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in NAMES)]])
    print("\nEnding value by date")
    ends = dates.pivot(index="day", columns="name", values="end")
    table([[d, *(rs(ends.loc[d, n]) for n in NAMES)] for d in vr.DATES], "Date")
    print()
    for limit in base650.LIMITS:
        a, b = (base650.label(n, limit) for n in ("650", "900"))
        print(f"Limit {limit} crore, dates 1 to 28: 650 {rs(ends[a].median())}, 900 {rs(ends[b].median())}, ahead on {ex.ahead(dates, b, a)}")
    dear = df[(df["slip"] == uni.HIGH_SLIPPAGE)]
    print(f"0.5% slippage for both: {', '.join(f'{n} {rs(v)}' for n, v in dear.groupby('name')['end'].median().items())}, ahead on {ex.ahead(dear, WIDER, LIVE)}")
    print("Without each run's 5 best stocks: " + ", ".join(f"{n} {rs(v)}" for n, v in part["without"].groupby("name")["end"].median().items()))
    for n in NAMES:
        real, luck = part["main"].groupby("name")["end"].median()[n], part["random"].loc[part["random"]["name"] == n, "end"]
        print(f"{n}: {rs(real)} beats {(luck < real).sum()} of {mm.SEEDS} random portfolios, {real / luck.median():.1f} times their middle")
    res = uni.checks(df, WIDER, LIVE)
    better = {k: ex.ahead(dates.assign(end=dates[k]), WIDER, LIVE) for k in ("sharpe", "dd", *map(str, range(2021, 2027)), *ex.PERIODS)}
    print(f"\n{WIDER} against {LIVE}: {'BETTER' if all(res.values()) else 'NOT BETTER'} (dates ahead of 28: {better})")
    for text, ok in res.items():
        print(f"  {'pass' if ok else 'FAIL'}: {text}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--follow-up", action="store_true", help="without CUPID, and with the 250 changed twice a year")
    follow_up() if ap.parse_args().follow_up else main()
