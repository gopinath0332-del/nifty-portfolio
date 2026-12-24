"""
scripts/test_gold_share.py
==========================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood, from July 2021) with a fixed 20 to 50% of the
portfolio in gold (GOLDBEES), against the weekly Supertrend filter of scripts/test_regime_filter.py. Judged on the worst fall.

  venv/bin/python scripts/test_gold_share.py      # writes reports/gold_share.csv; run scripts/test_regime_filter.py first
  venv/bin/python scripts/gold_share_report.py    # the HTML report, after it

  20% to 50% gold   gold is bought with that share at the first check, and brought back to it at the first check of each year by resizing every
                    stock by the same factor. In between the two do not exchange money, and new stocks get 1/20 of the stock part.
  cash, gold        the filter: out of all stocks during a weekly sell signal, in cash or in gold
Gold prices, charges, slippage and the 30% slab are those of scripts/test_regime_filter.py. Gold held long enough is taxed as long term
(src/tax.py, gold_etf_tax). Units are sold to pay the April tax. "Sold" is the ending value less the tax due if everything were sold that
day: a fixed share carries years of untaxed gold gains and the filter does not, so profit is compared on it.

Fixed before this run, but after a rough version of it (no tax on gold, 28 dates) had shown the likely order, so not a blind test.
A share is better than the filter with gold only if all hold:
  1. its worst fall is smaller in 7 of 7 runs on the 21st
  2. ... on at least 22 of the 28 dates
  3. ... in at least 70 of 90 draws with a random 20% of the stocks missing
  4. ... at the median of the dates in July 2021 to 2024 and also in 2025-2026, each period on its own
  5. ... on at least 22 of the 28 dates on the Nifty 500 as it stood from January 2020, which includes the crash
  6. its "sold" value, median of the dates, is at least 95% of the filter's
Each share and the filter are judged against the live strategy in the same way. For information, on dates 1 to 28: 0.5% slippage; gold never
reset, or reset in July; and "weak gold", the same daily moves but with gold growing 8% a year, about its pace from 2015 to mid-2021.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_dated_650 as d650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_regime_filter as rf
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs

LIVE, FILTER = rf.LIVE, "gold"
SHARES = {f"{w}% gold": w / 100 for w in (20, 30, 40, 50)}
NAMES = (LIVE, "cash", FILTER, *SHARES)
PERIODS = {"2021-2024": (None, "2024"), "2025-2026": ("2025", None)}
WEAK_GROWTH, KEEP = 0.08, 0.95
CSV = Path("reports/gold_share.csv")


def resets(checks: List[pd.Timestamp], how: str) -> frozenset:
    """The checks at which gold is set to its share: the first one, then the first from January (or July) of each year."""
    month = {"January": 1, "July": 7, "never": None}[how]
    return frozenset({checks[0], *(d for d in checks if d.month == month)})


@lru_cache(maxsize=None)
def weak_gold() -> pd.DataFrame:
    """The same daily moves around a growth of 8% a year."""
    g = rf.gold_prices()
    years = (g.index - g.index[0]).days / 365.25
    growth = (g["close"].iloc[-1] / g["close"].iloc[0]) ** (1 / years[-1])
    return g.mul(((1 + WEAK_GROWTH) / growth) ** years, axis=0)


def simulate(name: str, date: int, dp: float, gone: set = frozenset(), how: str = "January", weak: bool = False, universe: str = "650",
             limit: int = d650.LIMIT) -> dict:
    gold = weak_gold() if weak else rf.gold_prices()
    if name not in SHARES:
        return rf.simulate(name, date, dp, gone, universe=universe, limit=limit, gold=gold)
    checks = sorted(d for d in dated.ranking(date) if d >= pd.Timestamp(mm.START))
    return d650.simulate(universe, date, limit, dp, gone, mm.START, park=gold, park_charges=dataclasses.replace(mm.costs(True, dp), stt_pct=0.0),
                         park_tax=rf.SLAB, park_share=SHARES[name], park_resets=resets(checks, how))


def falls(equity: pd.Series) -> Dict[str, float]:
    """Falls in %: average, share of days more than 20% below the peak, and the worst within each period on its own."""
    fall = lambda e: (e / e.cummax() - 1) * 100  # noqa: E731
    return {"avg_fall": fall(equity).mean(), "over_20": (fall(equity) < -20).mean() * 100, **{f"dd {p}": fall(equity.loc[a:b]).min() for p, (a, b) in PERIODS.items()}}


def job(a: Tuple[str, int, str, float, float, int]) -> dict:
    """One run. kind: main, thinned, without (its 5 best stocks), crash, weak, or never / July (when gold is reset)."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    more, gone = {"universe": uni.LIVE, "limit": 0} if kind == "crash" else {"how": kind} if kind in ("never", "July") else {"weak": kind == "weak"}, set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = simulate(name, date, dp, gone, **more)
    if kind == "without":
        r = simulate(name, date, dp, set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    equity = r["curve"]["equity"]
    in_gold = sum(v for v, _ in r["park"]) / equity.sum() * 100 if r["park"] else 0.0
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "sold": equity.iloc[-1] - r["tax_if_sold"], "in_gold": in_gold, **falls(equity)}


def smaller(df: pd.DataFrame, name: str, base: str) -> int:
    """Paired runs in which `name` has the smaller worst fall."""
    return ex.ahead(df.assign(end=df["dd"]), name, base)


def judge(df: pd.DataFrame, name: str, base: str) -> Dict[str, bool]:
    """The six checks from the top of this file."""
    d = df[df["slip"] == 0.1]
    kind = {k: g for k, g in d.groupby("kind")}
    dates, runs = kind["main"][kind["main"]["dp"] == ex.DP], kind["main"][kind["main"]["day"] == uni.DATE]
    med = dates.groupby("name")[["sold", *(f"dd {p}" for p in PERIODS)]].median()
    n = [smaller(g, name, base) for g in (runs, dates, kind["thinned"], kind["crash"])]
    return {f"smaller in 7 of 7 runs ({n[0]})": n[0] == 7, f"smaller on at least 22 of 28 dates ({n[1]})": n[1] >= 22,
            f"smaller in at least 70 of 90 draws ({n[2]})": n[2] >= 70,
            "smaller in 2021-2024 and also in 2025-2026": all(med.loc[name, f"dd {p}"] > med.loc[base, f"dd {p}"] for p in PERIODS),
            f"smaller on at least 22 of 28 dates with the 2020 crash ({n[3]})": n[3] >= 22,
            f"keeps {med.loc[name, 'sold'] / med.loc[base, 'sold']:.1%} of the sold value (at least 95%)": bool(med.loc[name, "sold"] >= KEEP * med.loc[base, "sold"])}


def report(df: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    groups = {"The 21st, 7 runs": base[(base["kind"] == "main") & (base["day"] == uni.DATE)], "Dates 1 to 28": dates, "20% missing, 90 draws": base[base["kind"] == "thinned"],
              "Without its 5 best stocks": base[base["kind"] == "without"], "0.5% slippage": df[df["slip"] == uni.HIGH_SLIPPAGE], "From 2020, Nifty 500": base[base["kind"] == "crash"],
              "Weak gold": base[base["kind"] == "weak"], "Never reset": base[base["kind"] == "never"], "Reset in July": base[base["kind"] == "July"]}
    fields = ["end", "sold", "cagr", "dd", "avg_fall", "over_20", "sharpe", "tax", "charges", "in_gold", *(f"dd {p}" for p in PERIODS), *map(str, range(2020, 2027))]
    for title, g in groups.items():
        med = g.groupby("name")[[f for f in fields if f in g]].median().dropna(axis=1)
        names = [n for n in NAMES if n in med.index]
        rows = [[k, *(rs(med.loc[n, k]) if k in ("end", "sold", "tax", "charges") else f"{med.loc[n, k]:.2f}" for n in names)] for k in med]
        for b in (LIVE, FILTER):
            if b in names:
                rows += [[f"smaller fall than {b}", *("-" if n == b else smaller(g, n, b) for n in names)],
                         [f"sold above {b}", *("-" if n == b else ex.ahead(g.assign(end=g["sold"]), n, b) for n in names)]]
        print(f"\n{title}\n" + tabulate(rows, headers=["median", *names], tablefmt="github", disable_numparse=True))
    for b, names in ((FILTER, SHARES), (LIVE, ("cash", FILTER, *SHARES))):
        for n in names:
            res = judge(df, n, b)
            print(f"\n{n} against {b}: {'BETTER' if all(res.values()) else 'NOT BETTER'}\n" + "\n".join(f"  {'pass' if ok else 'FAIL'}: {k}" for k, ok in res.items()))


def same(df: pd.DataFrame) -> None:
    """The live and filter runs must equal reports/regime_filter.csv."""
    keys = ["name", "kind", "day", "slip", "dp", "draw"]
    pick = lambda d: d[d["name"].isin(rf.NAMES) & d["kind"].isin(["main", "without", "thinned"])].round({"dp": 6}).set_index(keys)[["end", "dd"]]  # noqa: E731
    old = pick(pd.read_csv(rf.CSV)).reindex(pick(df).index)
    assert np.allclose(old["end"], pick(df)["end"], atol=1) and np.allclose(old["dd"], pick(df)["dd"], atol=1e-4), "the filter no longer gives its earlier results"
    print(f"{len(old)} runs of the live strategy and the filter equal {rf.CSV}")


def main() -> None:
    dps = [float(dp) for dp in mm.DP]
    jobs = [(k, d, n, s, ex.DP, -1) for d in vr.DATES for k, names, s in (
        ("main", NAMES, 0.1), ("main", NAMES, uni.HIGH_SLIPPAGE), ("weak", NAMES, 0.1), ("never", SHARES, 0.1), ("July", SHARES, 0.1)) for n in names]
    jobs += [("main", uni.DATE, n, 0.1, dp, -1) for dp in dps if dp != ex.DP for n in NAMES]
    jobs += [("without", uni.DATE, n, 0.1, dp, -1) for dp in dps for n in NAMES]
    jobs += [("thinned", uni.DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in NAMES]
    crash = [("crash", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs.sort(key=lambda j: j[1])  # a worker ranks each date only once
    with get_context("spawn").Pool(7, initializer=d650.init) as pool, get_context("spawn").Pool(2, initializer=rf.init_2020) as pool_2020:
        parts = [pool.map_async(job, jobs, chunksize=15), pool_2020.map_async(job, crash, chunksize=7)]
        df = pd.DataFrame([r for p in parts for r in p.get()])
    df.to_csv(CSV, index=False)
    same(df)
    report(df)


if __name__ == "__main__":
    argparse.ArgumentParser(description="See the top of this file.").parse_args()
    main()
