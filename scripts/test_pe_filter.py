"""
scripts/test_pe_filter.py
=========================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood, Rs 1 crore a day) that does not buy the stocks
with the highest P/E, from May 2024.

  venv/bin/python scripts/test_pe_filter.py [--count]    # writes reports/pe_filter.csv; --count: only how many stocks the rule flags
Needs what scripts/test_dated_650.py needs, and scripts/fetch_pe.py once.

From the user's question whether valuation can be part of the live strategy. The P/E is NSE's "adjusted P/E" as published on the evenings
before the check, so nothing is known too early. NSE has no such files before 30 April 2024: about 31 checks per run. Median of the last 5
files, because on the day of a split or bonus NSE's P/E is too high by the split factor, for one or two days.
  live 650       no valuation rule
  no dear fifth  no purchase of a stock whose P/E is in the highest fifth of the stocks that may be bought that day (members of the 650 above
                 the trading limit); its place goes to the next rank; a holding is kept. THE RULE THAT IS JUDGED
A stock without a P/E may be bought: many make a loss, but NSE also leaves out some profitable ones (ABBOTINDIA).
For information: the highest tenth, three tenths and half; no purchase without a P/E; also selling flagged holdings; and the opposite
rule, no purchase of the lowest fifth.

Fixed before running. Eight pass marks: the six of scripts/test_universe.py ("2020-2024" is May to December 2024 here) with 0.5% slippage for
both in the last one; the median worst fall of dates 1 to 28 is not deeper than live's; and on the 21st the rule ends above at least 95 of 100
runs that block as many random stocks of the top 100 at each check. The verdict is the user's.
"""

from __future__ import annotations

import argparse
import io
import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import build_next250 as nxt
from scripts import fetch_delisted as fd
from scripts import test_dated_650 as base650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.build_microcap_lists import latest_name
from scripts.fetch_pe import FIRST, OUT
from src.formatting import rs

LIVE, RULE, RANDOM = "live 650", "no dear fifth", "random"
SHARES = {RULE: 0.2, "no dear tenth": 0.1, "no dear three tenths": 0.3, "no dear half": 0.5}
NO_PE, SELLS_TOO, NO_CHEAP = "no stock without P/E", "no dear fifth, sells too", "no cheap fifth"
NAMES = (LIVE, *SHARES, NO_PE, SELLS_TOO, NO_CHEAP)
FILES_USED, MAX_AGE, SEEDS, SEEDS_NEEDED = 5, 10, 100, 95  # MAX_AGE in calendar days
CSV = Path("reports/pe_filter.csv")
PE: pd.DataFrame = None  # evening x stock, adjusted P/E


def read_pe(folder: Path, renames: Dict[str, List[Tuple[str, str]]]) -> pd.DataFrame:
    """NSE's files under each company's latest symbol."""
    rows = {}
    for f in sorted(folder.glob("*.csv")):
        d = pd.read_csv(f, keep_default_na=False, header=0, names=["symbol", "pe", "adjusted"])
        d["symbol"] = d["symbol"].str.strip().map(lambda s: latest_name(s, f.stem, renames)).replace(fd.OLD_NAMES)
        rows[pd.Timestamp(f.stem)] = pd.to_numeric(d.drop_duplicates("symbol", keep="last").set_index("symbol")["adjusted"], errors="coerce")
    return pd.DataFrame(rows).T.sort_index()


def known_pe(pe: pd.DataFrame, day: pd.Timestamp) -> pd.Series:
    """Median of the last files before `day`."""
    past = pe.loc[pe.index < day].tail(FILES_USED)
    assert len(past) and (day - past.index[-1]).days <= MAX_AGE, f"no recent P/E file before {day:%Y-%m-%d}"
    return past.median()


def flagged(name: str, pe: pd.Series, eligible: set) -> set:
    """Stocks of `eligible` that the rule does not buy."""
    pe = pe.reindex(sorted(eligible))
    if name == LIVE:
        return set()
    if name == NO_PE:
        return set(pe.index[pe.isna()])
    if name == NO_CHEAP:
        return set(pe.index[pe < pe.quantile(0.2)])
    return set(pe.index[pe > pe.quantile(1 - SHARES.get(name, SHARES[RULE]))])


def init(pe: pd.DataFrame = None) -> None:
    global PE
    base650.START = FIRST
    base650.init()
    if pe is None:
        renames: Dict[str, List[Tuple[str, str]]] = {}
        for old, new, day in pd.read_csv(io.BytesIO(nxt.get(nxt.RENAMES)))[["old_symbol", "new_symbol", "effective_date"]].itertuples(index=False):
            renames.setdefault(old, []).append((day, new))
        pe = read_pe(OUT, renames)
    PE = pe


@lru_cache(maxsize=None)
def checks_of(date: int) -> Dict[pd.Timestamp, Tuple[List[str], pd.Series]]:
    """Per check: the stocks that may be bought, best first, and the P/E of every stock."""
    turnover, out = uni.tradable()[1], {}
    for day, order in dated.ranking(date).items():
        inside = dated.members(dated.SPELLS["650"], day) & set(turnover.columns[turnover.loc[day] >= base650.LIMIT])
        out[day] = [s for s in order if s in inside], known_pe(PE, day)
    return out


def simulate(name: str, date: int, dp: float, gone: set = frozenset(), seed: int = -1) -> dict:
    opens, turnover = uni.tradable()
    flags, rng = {}, np.random.default_rng([date, max(seed, 0)])
    for day, (order, pe) in checks_of(date).items():
        flags[day] = flagged(RULE if name == RANDOM else name, pe, set(order))
        if name == RANDOM:
            top = order[:mm.SELL_BELOW["X"]]
            flags[day] = set(rng.choice(top, len(flags[day] & set(top)), replace=False))
    small = {d: set(turnover.columns[~(turnover.loc[d] >= base650.LIMIT)]) | (f if name == SELLS_TOO else set()) for d, f in flags.items()}
    orders, blocked = dated.orders_and_blocked("650", date, gone, too_small=small)
    return mm.simulate(opens, mm.CLOSES.ffill(), orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=20,
                       sell_below=mm.SELL_BELOW["X"], far={d: b | flags[d] for d, b in blocked.items()})


def job(a: Tuple[str, int, Tuple[str, ...], float, float, int]) -> Tuple[List[dict], List[dict]]:
    """The runs of several rules on one setting, and their trades. kind: main, without (each run's 5 best stocks), thinned or random."""
    kind, date, names, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone, rows, trades, daily = set(), [], [], {}
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    for name in names:
        r = simulate(name, date, dp, gone, draw)
        if kind == "without":
            r = simulate(name, date, dp, set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
        daily[name] = r["curve"]["equity"].pct_change().dropna()
        gap = daily[name] - daily[names[0]]
        rows.append({**ex.row(kind, date, name, r, dp, draw), "slip": slip, "skips": r["far_skips"],
                     "t_gap": gap.mean() / gap.std() * len(gap) ** 0.5 if gap.std() > 0 else np.nan})
        if kind == "main":
            trades += [{"name": name, "day": date, "slip": slip, "dp": dp, "symbol": t["symbol"], "pnl": t["pnl"],
                        "pct": t["pnl"] / t["cost"] * 100, "open": "sold" not in t} for t in r["closed"] + r["still_held"]]
    return rows, trades


def groups(date: int) -> pd.DataFrame:
    """Check x P/E group: return from the open of this check to the next, less the average of all top-100 stocks of the check."""
    opens, days, rows = mm.OPENS.ffill(), list(checks_of(date)), {}
    for day, after in zip(days, days[1:]):
        order, pe = checks_of(date)[day]
        gapped = set(dated.GAPPED.columns[dated.GAPPED.loc[day]])
        top = [s for s in order[:mm.SELL_BELOW["X"]] if s not in gapped]
        got = (opens.loc[after, top] / opens.loc[day, top] - 1) * 100
        edges = pe.reindex(order).quantile([0.2, 0.4, 0.6, 0.8]).to_numpy()
        label = pe.reindex(top).map(lambda v: "no P/E" if np.isnan(v) else f"fifth {np.searchsorted(edges, v) + 1}")
        rows[day] = {**(got - got.mean()).groupby(label).mean(), **{f"n {k}": n for k, n in label.value_counts().items()}}
    return pd.DataFrame(rows).T


def count() -> None:
    """How many stocks the rule flags at the checks on the live date. No returns."""
    rows = []
    for day, (order, pe) in checks_of(uni.DATE).items():
        dear, own = flagged(RULE, pe, set(order)), pe.reindex(order)
        rows.append([f"{day:%Y-%m-%d}", len(order), int(own.isna().sum()), f"{own.median():.0f}", f"{own.quantile(0.8):.0f}",
                     *(len(dear & set(order[:k])) for k in (100, 20)), int(own[:100].isna().sum())])
    print(tabulate(rows, headers=["Check", "May be bought", "No P/E", "Median P/E", "Limit", "Flagged in top 100", "in top 20", "No P/E in top 100"]))


def marks(df: pd.DataFrame, name: str = RULE) -> Dict[str, bool]:
    res = uni.checks(df[df["kind"] != RANDOM], name, LIVE, uni.HIGH_SLIPPAGE)
    main = df[(df["kind"] == "main") & (df["slip"] == 0.1) & (df["dp"] == ex.DP)]
    fall = main.groupby("name")["dd"].median()
    end = main.loc[(main["day"] == uni.DATE) & (main["name"] == name), "end"].iloc[0]
    luck = int((df.loc[df["kind"] == RANDOM, "end"] < end).sum())
    return {**res, f"median worst fall not deeper ({fall[name]:.1f}% against {fall[LIVE]:.1f}%)": bool(fall[name] >= fall[LIVE]),
            f"above at least {SEEDS_NEEDED} of {SEEDS} random blocks ({luck})": luck >= SEEDS_NEEDED}


def report(df: pd.DataFrame, trades: pd.DataFrame) -> None:
    table = lambda rows, heads: print(tabulate(rows, headers=heads, tablefmt="github", disable_numparse=True))
    base = df[df["slip"] == 0.1]
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    years = [str(y) for y in range(2024, 2027)]
    fields = ["end", "cagr", "dd", "sharpe", "t", "t_gap", "win", "per_year", "hold", "cash", "tax", "skips", *years]
    show = lambda k, v: rs(v) if k in ("end", "tax") else f"{v:.2f}"
    for title, g in ((f"Day {uni.DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]), ("Without each run's 5 best stocks", part["without"])):
        names = [n for n in NAMES if n in set(g["name"])]
        med = g.groupby("name")[fields].median()
        print(f"\n{title}")
        table([[k, *(show(k, med.loc[n, k]) for n in names)] for k in fields], ["", *names])
    print("\nDates of 28 on which each rule is ahead of live")
    table([[n, *(ex.ahead(dates.assign(end=dates[k]), n, LIVE) for k in ("end", "dd", "sharpe", *years))] for n in NAMES[1:]],
          ["", "End", "Smaller fall", "Sharpe", *years])
    luck = part[RANDOM]["end"]
    print(f"\nRandom blocks: median {rs(luck.median())}, {rs(luck.min())} to {rs(luck.max())}, worst fall {part[RANDOM]['dd'].median():.1f}%")
    index = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500 index: {rs(index['end'])}, CAGR {index['cagr']:.1f}%, worst fall {index['dd']:.1f}%")
    res = marks(df)
    print(f"\n{RULE}: {sum(res.values())} of {len(res)} marks met")
    for text, ok in res.items():
        print(f"  {'met   ' if ok else 'MISSED'}: {text}")

    print("\nReturn until the next check by P/E group, top-100 stocks, in points above the average of them all")
    by_date = {d: groups(d) for d in vr.DATES}
    t = lambda s: s.mean() / s.std() * s.count() ** 0.5
    table([[k, f"{by_date[uni.DATE][f'n {k}'].fillna(0).mean():.0f}", f"{by_date[uni.DATE][k].mean():+.2f}", f"{t(by_date[uni.DATE][k]):.2f}",
            f"{np.median([g[k].mean() for g in by_date.values()]):+.2f}", f"{np.median([t(g[k]) for g in by_date.values()]):.2f}",
            sum(g[k].mean() > 0 for g in by_date.values())] for k in (*(f"fifth {i}" for i in range(1, 6)), "no P/E")],
          ["Group (5 = highest P/E)", "Stocks", "21st", "t", "Median of 28 dates", "t", "Dates above 0"])

    one = trades[(trades["day"] == uni.DATE) & (trades["slip"] == 0.1) & (trades["dp"] == ex.DP)]
    for n in (LIVE, RULE):
        g = one[one["name"] == n]
        print(f"\nTop 10 stocks, {n}, the 21st, daily candles with a monthly check (picked after the test: hindsight). "
              f"All {len(g)} purchases: {(g['pnl'] > 0).mean() * 100:.0f}% winners, average {g['pct'].mean():.1f}%, {int(g['open'].sum())} still open")
        best = g.groupby("symbol")["pnl"].sum().nlargest(10).index
        table([[s, len(x), f"{(x['pnl'] > 0).mean() * 100:.0f}%", f"{x['pct'].mean():.1f}%", rs(x["pnl"].sum()), rs(x["pnl"].sum() - x["pnl"].nlargest(2).sum())]
               for s in best for x in [g[g["symbol"] == s]]], ["Stock", "Trades", "Winners", "Average", "Profit after costs", "Without its best 2 trades"])


def main(only_count: bool) -> None:
    init()  # fails here if data is missing; a pool would restart its workers forever
    count()
    if only_count:
        return
    mine, theirs = simulate(LIVE, uni.DATE, ex.DP), base650.simulate("650", uni.DATE, base650.LIMIT, ex.DP, start=FIRST)
    assert mine["curve"].equals(theirs["curve"]), "without a rule this must be the live strategy"
    dps, both = [float(dp) for dp in mm.DP], (LIVE, RULE)
    jobs = [("main", d, NAMES, 0.1, ex.DP, -1) for d in vr.DATES] + [("main", d, both, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES]
    jobs += [("main", uni.DATE, both, 0.1, dp, -1) for dp in dps if dp != ex.DP] + [("without", uni.DATE, both, 0.1, dp, -1) for dp in dps]
    jobs += [("thinned", uni.DATE, both, 0.1, ex.DP, i) for i in range(vr.DRAWS)]
    jobs += [(RANDOM, uni.DATE, (RANDOM,), 0.1, ex.DP, i) for i in range(SEEDS)]
    with get_context("spawn").Pool(8, initializer=init, initargs=(PE,)) as pool:
        out = pool.map(job, jobs, chunksize=4)
    df, trades = pd.DataFrame([r for rows, _ in out for r in rows]), pd.DataFrame([t for _, ts in out for t in ts])
    df.to_csv(CSV, index=False)
    report(df, trades)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--count", action="store_true", help="only count the flagged stocks")
    main(ap.parse_args().count)
