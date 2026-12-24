"""
scripts/test_nifty1000.py
=========================
Backtest of the live monthly momentum strategy on all 1,000 stocks of the Nifty 1000, against the live 650 stocks, over five years.

  venv/bin/python scripts/fetch_nifty1000.py     # once: NSE's list and fresh prices of all its stocks
  venv/bin/python scripts/test_nifty1000.py      # writes reports/nifty1000.csv (2 minutes)
  venv/bin/python scripts/nifty1000_report.py    # writes reports/nifty1000_vs_live.html

Both choose the 20 best by version X, sell below rank 100, check on the 21st and pay charges, tax and 0.1% slippage a side, as live.
Two ways to choose the stocks, each with its own prices:
  official   NSE's list of 2026-12-24 and the live app's lists of that day, all the way back, on the fresh prices only, to 2026-12-23. This is the test
             that was asked for. It uses hindsight: a company is on the list today partly because it grew.
  as it was  the members on each check day, so nothing is known in advance. The Nifty 1000 started in November 2026, so its 250 smallest
             companies are the stand-in of scripts/build_next250.py. The fresh prices again, and the older folders only for companies that
             have since left the list or been delisted. Ends on 2026-12-11.
No stock is left out for an earlier result. As live, a stock is bought only above Rs 1 crore a day, not in the 12 months after an opening
gap above 20%, and only with 12 months of prices. "650" and "1000"
without "1 crore" drop that rule (information only; the 650 was added after the first run, for a fair comparison).

Fixed before running. Each way gets its own verdict: 1000 is better than the live 650 there only if it passes the six checks of
scripts/test_universe.py ("2020-2024" is December 2021 to 2024 here; 1000 pays 0.5% slippage against 0.1% in the last check).
Hindsight can help the two lists by different amounts, so a lead on the official lists alone does not show what to expect. For
information: every date of the month without that run's single best stock.
"""

from __future__ import annotations

import sys
from functools import partial
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import fetch_nifty1000 as fetch
from scripts import test_dated_650 as d650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.fetch_delisted import TRUSTS
from src.config import load_config
from src.formatting import rs

START, END = "2021-12-23", "2026-12-23"  # Zerodha's closes of the 24th were not final when downloaded
OFFICIAL, AS_IT_WAS = "official", "as it was"
LIVE, WIDE, LIVE_NO_LIMIT, WIDE_NO_LIMIT = "650, 1 crore", "1000, 1 crore", "650", "1000"
LISTS = {LIVE: ("650", 1), WIDE: ("1000", 1), LIVE_NO_LIMIT: ("650", 0), WIDE_NO_LIMIT: ("1000", 0)}
CSV = Path("reports/nifty1000.csv")


def official_lists() -> dict:
    """Today's members: all 1,000, and the live app's stocks (it leaves out property trusts and NSE's placeholders)."""
    live = pd.concat(pd.read_csv(f"data/{n}.csv") for n in ("niftymidsmallcap400", "niftymicrocap250"))
    live = live[~live["Symbol"].str.startswith("DUMMY") & (live["Series"] != "RR")]
    return {"1000": set(pd.read_csv(fetch.LIST)["Symbol"].str.strip()), "650": set(live["Symbol"]), "Nifty 500": uni.symbols("nifty500")}


def init(way: str) -> None:
    dated.ranking.cache_clear()
    uni.tradable.cache_clear()
    if way == AS_IT_WAS:
        mm.INDEX_CSV = "../backtest-data/index-india/NIFTY500_INDEX.csv"
        dated.FILES = {"650": d650.FILES["650"], "1000": (*d650.FILES["750"], "NEXT250_BY_TURNOVER"), "Nifty 500": ("NIFTY500",)}
        dated.FOLDERS = ("daily", "daily-beyond-nifty500", "daily-former-nifty500", "daily-former-microcap250", "daily-next250", fetch.OUT.name)
        dated.init(START)
        return
    mm.CFG = load_config(env_path=Path("no-such.env"))  # never read .env
    mm.START, mm.END, mm.INDEX_CSV = START, END, str(fetch.INDEX)
    mm.YEARS = (pd.Timestamp(mm.END) - pd.Timestamp(START)).days / 365.25
    lists = official_lists()
    dated.SPELLS.clear()
    dated.SPELLS.update({n: pd.DataFrame({"current_symbol": sorted(s), "start": "1900-01-01", "end": "9999"}) for n, s in lists.items()})
    dfs = mm.make_prod_bt(mm.CFG, START, mm.CFG.charges).load_universe_data(str(fetch.OUT), symbols=sorted(lists["1000"]))
    assert len(list(fetch.OUT.glob("*.csv"))) == len(lists["1000"]), "a stock has no prices, run scripts/fetch_nifty1000.py"
    dated.use_prices(dfs)
    index = mm.index_prices().loc[START:mm.END].index.normalize()
    assert mm.CLOSES.index.equals(index), f"days that differ from the index: {mm.CLOSES.index.symmetric_difference(index).tolist()}"


def group(symbol: str, day: pd.Timestamp) -> str:
    """The part of the 1,000 a stock belonged to on that day."""
    if symbol in dated.members(dated.SPELLS["650"], day):
        return "Live 650"
    if symbol in dated.members(dated.SPELLS["Nifty 500"], day):
        return "100 largest"
    return "Property trusts" if symbol in TRUSTS else "250 smaller"


def job(a: tuple) -> dict:
    """One run. kind: main, without (its 5 best stocks), no best (its best stock), thinned (20% of the stocks missing) or random."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    run, gone = partial(d650.simulate, LISTS[name][0], date, LISTS[name][1], dp, start=START), set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = run(gone)
    trades = pd.DataFrame(r["closed"] + r["still_held"])
    best = trades.groupby("symbol")["pnl"].sum()
    if kind in ("without", "no best"):
        r = run(set(best.nlargest(5 if kind == "without" else 1).index))
    if kind == "random":
        r = run(gone, plan=r["plan"], seed=draw)
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "best_stock": best.idxmax(), "best": best.max()}


def jobs() -> list:
    dps, both = [float(dp) for dp in mm.DP], (LIVE, WIDE)
    out = [("main", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in LISTS]
    out += [("main", d, n, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES for n in both]
    out += [("no best", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in both]
    out += [(kind, uni.DATE, n, 0.1, dp, -1) for kind in ("main", "without") for dp in dps if kind == "without" or dp != ex.DP for n in both]
    out += [("thinned", uni.DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in both]
    return out + [("random", uni.DATE, n, 0.1, dps[i % 7], i) for i in range(mm.SEEDS) for n in both]


def coverage() -> list:
    """For the first check of each year: members, with prices, with 12 months of prices, and above the trading limit."""
    turnover, rank, out = uni.tradable()[1], dated.ranking(uni.DATE), []
    for y in range(2022, 2027):
        day = next(d for d in rank if d.year == y)
        for n in ("650", "1000"):
            inside = dated.members(dated.SPELLS[n], day)
            ranked = inside & set(rank[day])
            out.append([f"{day:%b %Y}", n, len(inside), sum(mm.DFS[s]["dt"].iloc[0] < day for s in inside & set(mm.DFS)), len(ranked),
                        sum(turnover.at[day, s] >= d650.LIMIT for s in ranked)])
    return out


def report(df: pd.DataFrame, way: str) -> None:
    base = df[df["slip"] == 0.1]
    on_day = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "t", "win", "per_year", "hold", "cash", *map(str, range(2022, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k == "end" else f"{v:.2f}"
    for title, g in ((f"day {uni.DATE}, median of 7 runs", on_day["main"]), ("dates 1 to 28, median", dates)):
        med = g.groupby("name")[fields].median()
        print(f"\n{way}, {title}\n" + tabulate([[k, *(show(k, med.at[n, k]) for n in LISTS)] for k in fields], headers=["", *LISTS],
                                               tablefmt="github", disable_numparse=True))
    for kind, g in (("without its 5 best stocks", on_day["without"]), ("20% of the stocks missing", on_day["thinned"]), ("random picks", on_day["random"]),
                    ("without its best stock, 28 dates", base[base["kind"] == "no best"])):
        print(f"{kind}: " + ", ".join(f"{n} {rs(v)}" for n, v in g.groupby("name")["end"].median().items()) + f", 1000 ahead in {ex.ahead(g, WIDE, LIVE)} of {len(g) // 2}")
    print("best stock of each date:", dates.groupby("name")["best_stock"].value_counts().to_dict())
    print("dates ahead:", {k: ex.ahead(dates.assign(end=dates[k]), WIDE, LIVE) for k in ("end", "sharpe", "dd", *map(str, range(2022, 2027)), *ex.PERIODS)})
    print(f"without the trading limit, dates 1 to 28: 1000 ahead of 650 on {ex.ahead(dates, WIDE_NO_LIMIT, LIVE_NO_LIMIT)}")
    res = uni.checks(df, WIDE, LIVE)
    print(f"{way}: 1000 is {'BETTER' if all(res.values()) else 'NOT BETTER'}\n" + "\n".join(f"  {'pass' if ok else 'FAIL'}: {k}" for k, ok in res.items()))


def main() -> None:
    out = []
    for way in (OFFICIAL, AS_IT_WAS):
        init(way)  # fails here if prices are missing; a pool would restart its workers forever
        if way == OFFICIAL:
            print("Listed too recently to be used at all (under 60 days):", ", ".join(sorted(official_lists()["1000"] - set(mm.DFS))) or "none")
        print(f"\n{way}, {mm.START} to {mm.END}, {len(mm.DFS)} stocks with prices\n" + tabulate(
            coverage(), headers=["First check", "List", "Members", "Listed", "Ranked (12 months)", "Above ₹1 crore"], tablefmt="github"), flush=True)
        with get_context("spawn").Pool(10, initializer=init, initargs=(way,)) as pool:
            df = pd.DataFrame(pool.map(job, jobs(), chunksize=8))
        report(df, way)
        out.append(df.assign(way=way))
    pd.concat(out).to_csv(CSV, index=False)


if __name__ == "__main__":
    main()
