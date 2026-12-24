"""
scripts/test_circuit_filter.py
==============================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood, Rs 1 crore a day, from July 2021) that does not
buy stocks which are hard to sell: those in NSE's trade-to-trade series, or those often locked at their daily price limit.

  venv/bin/python scripts/test_circuit_filter.py [--count]    # writes reports/circuit_filter.csv; --count: only how many stocks each rule flags
Needs what scripts/test_dated_650.py needs, its reports/dated_650.csv, and scripts/build_next250.py once (NSE's daily files).

From the user's question about SIGMAADV: 8 days with one price all day in the last 126, and in the BE series. Rules, costs and kinds of
run are those of scripts/test_dated_650.py. A flagged stock is not bought and its place goes to the next rank; a holding is kept.
  no BE       its last trade before the check was in the BE or BZ series
  no locked   at least 5 days with one price all day (high = low) in the 126 trading days before the check
  neither     both rules

Fixed before running. A rule is better than the live 650 only if it passes the six checks of scripts/test_universe.py ("2020-2024" is
July 2021 to 2024 here), with 0.5% slippage for both in the last one. The worst fall is reported and not judged.
For information, on dates 1 to 28: 1, 3 and 10 days instead of 5; `neither` that also sells flagged holdings; and all four with stricter
trading ("limit"): no purchase at an open that was the day's high and about 5, 10 or 20% up, no sale at the reverse.
A sale that a locked day prevents waits for the next monthly check, which is harsher than trying again the next day.
"""

from __future__ import annotations

import argparse
import io
import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import build_next250 as nxt
from scripts import test_dated_650 as base650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs

LIVE, WINDOW, LOCKED_DAYS = "live 650", 126, 5
JUDGED = ("no BE", "no locked", "neither")
NAMES = (LIVE, *JUDGED)
OTHERS = {"no locked, 1 day": 1, "no locked, 3 days": 3, "no locked, 10 days": 10}
SELLS_TOO = "neither, sells too"
CSV = Path("reports/circuit_filter.csv")
BE: pd.DataFrame = None  # day x stock, True where the last trade before the day was in BE or BZ
LOCKED: pd.DataFrame = None  # day x stock, one-price days in the WINDOW before the day


def last_series_is_be(series: pd.DataFrame) -> pd.DataFrame:
    """Known before each day's open: the series of the last trade before it."""
    return series.ffill().shift(1).isin(["BE", "BZ"])


def locked_days(high: pd.DataFrame, low: pd.DataFrame) -> pd.DataFrame:
    """One-price days in the WINDOW trading days before each day."""
    return (high == low).astype(int).rolling(WINDOW, min_periods=1).sum().shift(1).fillna(0)


def flagged(name: str, day: pd.Timestamp) -> set:
    be, locked = BE.loc[day], LOCKED.loc[day] >= OTHERS.get(name, LOCKED_DAYS)
    hit = {LIVE: be & False, "no BE": be}.get(name, locked if name.startswith("no locked") else be | locked)
    return set(hit.index[hit])


def prices(column: str) -> pd.DataFrame:
    return pd.DataFrame({s: d.set_index("dt")[column] for s, d in mm.DFS.items()}).sort_index()


def build_flags() -> Tuple[pd.DataFrame, pd.DataFrame]:
    renames: Dict[str, list] = {}
    for old, new, day in pd.read_csv(io.BytesIO(nxt.get(nxt.RENAMES)))[["old_symbol", "new_symbol", "effective_date"]].itertuples(index=False):
        renames.setdefault(old, []).append((day, new))
    raw = nxt.load(renames)
    series = raw[raw["symbol"].isin(mm.DFS)].pivot(index="day", columns="symbol", values="series")
    series.index = pd.to_datetime(series.index)
    days, high = mm.OPENS.index, prices("high")
    be = last_series_is_be(series.reindex(index=high.index[high.index >= series.index[0]], columns=high.columns)).reindex(days)
    return be, locked_days(high, prices("low")).loc[days]


def init(be: pd.DataFrame = None, locked: pd.DataFrame = None) -> None:
    global BE, LOCKED
    base650.init()
    BE, LOCKED = (be, locked) if be is not None else build_flags()


def at_limit(opens: pd.DataFrame, extreme: pd.DataFrame, before: pd.DataFrame, side: int) -> pd.DataFrame:
    """Opened at the day's extreme, about 5, 10 or 20% from the last close (side 1: up, -1: down)."""
    move = side * (opens / before - 1) * 100
    return (opens == extreme) & sum((move - limit).abs() < 0.15 for limit in (5, 10, 20)).astype(bool)


def simulate(name: str, date: int, dp: float, gone: set = frozenset(), strict: bool = False) -> dict:
    opens, turnover = uni.tradable()
    flags = {d: flagged(name, d) for d in dated.ranking(date)}
    small = {d: set(turnover.columns[~(turnover.loc[d] >= base650.LIMIT)]) | (flags[d] if name == SELLS_TOO else set()) for d in flags}
    orders, blocked = dated.orders_and_blocked("650", date, gone, too_small=small)
    blocked = {d: b | flags[d] for d, b in blocked.items()}
    if strict:
        before = prices("close").ffill().shift(1).loc[opens.index]
        up, down = (at_limit(opens, prices(c).loc[opens.index], before, side) for c, side in (("high", 1), ("low", -1)))
        opens = opens.mask(down)
        blocked = {d: b | set(up.columns[up.loc[d]]) for d, b in blocked.items()}
    r = mm.simulate(opens, mm.CLOSES.ffill(), orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=20,
                    sell_below=mm.SELL_BELOW["X"], far=blocked)
    return r | {"orders": orders}


def stuck(r: dict) -> list:
    """Sales that a day without a normal open prevented: (day, stock, % change from that close to the price it was sold at or the last one)."""
    out = []
    for day, held in r["holdings"].items():
        for s in sorted(held - set(r["orders"][day][:mm.SELL_BELOW["X"]])):
            t = next(t for t in r["closed"] + r["still_held"] if t["symbol"] == s and t["bought"] <= day and t.get("sold", day) >= day)
            out.append((day, s, (t.get("sell_price", t.get("last_price")) / mm.CLOSES.ffill().at[day, s] - 1) * 100))
    return out


def job(a: Tuple[str, int, str, float, float, int]) -> Tuple[dict, list, list]:
    """One run, its trades and its prevented sales. kind: main, without (that run's 5 best stocks), thinned or limit."""
    kind, date, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = simulate(name, date, dp, gone, kind == "limit")
    if kind == "without":
        r = simulate(name, date, dp, set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    trades = [{"day": date, "symbol": t["symbol"], "bought": t["bought"], "pnl": t["pnl"],
               "pct": (t.get("sell_price", t.get("last_price")) / t["buy_price"] - 1) * 100,  # before costs: the fixed fee swamps a purchase of a few rupees
               "be": BE.at[t["bought"], t["symbol"]], "locked": LOCKED.at[t["bought"], t["symbol"]]} for t in r["closed"] + r["still_held"]]
    return {**ex.row(kind, date, name, r, dp, draw), "slip": slip, "bought": len(trades)}, trades, [(date, *x) for x in stuck(r)]


def count() -> None:
    """How many of the 100 best-ranked stocks each rule flags at the checks on the live date. No returns."""
    turnover, rows = uni.tradable()[1], []
    for day, order in dated.ranking(uni.DATE).items():
        inside = dated.members(dated.SPELLS["650"], day)
        top = [s for s in order if s in inside and turnover.at[day, s] >= base650.LIMIT][:100]
        rows.append([f"{day:%Y-%m-%d}", *(len(flagged(n, day) & set(top[:k])) for k in (100, 20) for n in (*JUDGED, *OTHERS))])
    names = [f"{n} (top {k})" for k in (100, 20) for n in (*JUDGED, *OTHERS)]
    d = pd.DataFrame(rows, columns=["check", *names]).set_index("check")
    print(d.groupby(d.index.str[:4]).mean().round(1).T.to_string())
    day = max(dated.ranking(uni.DATE))
    print(f"SIGMAADV at {day:%Y-%m-%d}: BE {BE.at[day, 'SIGMAADV']}, one-price days {LOCKED.at[day, 'SIGMAADV']:.0f}")


def same(df: pd.DataFrame) -> None:
    """The live rule's runs must equal reports/dated_650.csv."""
    keys = ["kind", "day", "slip", "dp", "draw"]
    pick = lambda d, n: d[(d["name"] == n) & d["kind"].isin(["main", "without", "thinned"])].round({"dp": 6}).set_index(keys)["end"]
    pair = pd.concat([pick(df, LIVE), pick(pd.read_csv(base650.CSV), base650.NOW)], axis=1, join="inner")
    assert len(pair) == len(pick(df, LIVE)) and np.allclose(*pair.to_numpy().T, atol=1), f"the live 650 no longer gives its earlier results:\n{pair}"
    print(f"{len(pair)} runs of the live 650 equal {base650.CSV}")


def report(df: pd.DataFrame, trades: pd.DataFrame, late: pd.DataFrame) -> None:
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    fields = ["end", "cagr", "dd", "sharpe", "win", "per_year", "held", "cash", "bought", *map(str, range(2021, 2027)), *ex.PERIODS]
    show = lambda k, v: rs(v) if k == "end" else f"{v:.2f}"
    table = lambda rows, heads: print(tabulate(rows, headers=heads, tablefmt="github", disable_numparse=True))
    for title, g in ((f"Day {uni.DATE}, median of 7 runs", part["main"]), ("Dates 1 to 28, median", dates),
                     (f"20% of the stocks missing, {vr.DRAWS} draws", part["thinned"]), ("Without each run's 5 best stocks", part["without"])):
        med = g.groupby("name")[fields].median()
        print(f"\n{title}")
        table([[k, *(show(k, med.loc[n, k]) for n in NAMES)] for k in fields], ["", *NAMES])
    print("\nDates 1 to 28, all rules. Ahead: of the live rule, of 28 dates")
    for title, g in (("normal", dates), ("limit", base[base["kind"] == "limit"])):
        rows = [[f"{n} ({title})", rs(m["end"].median()), f"{m['dd'].median():.1f}", f"{m['sharpe'].median():.2f}",
                 *(ex.ahead(g.assign(end=g[k]), n, LIVE) if n != LIVE else "-" for k in ("end", "dd", "sharpe"))] for n, m in g.groupby("name")]
        table(rows, ["", "End", "Worst fall", "Sharpe", "Ahead", "Smaller fall", "Higher Sharpe"])
    for n in JUDGED:
        res = uni.checks(df[df["kind"] != "limit"], n, LIVE, uni.HIGH_SLIPPAGE)
        better = {k: ex.ahead(dates.assign(end=dates[k]), n, LIVE) for k in ("dd", "sharpe", *map(str, range(2021, 2027)))}
        print(f"\n{n}: {'BETTER' if all(res.values()) else 'NOT BETTER'} (dates ahead of 28: {better})")
        for text, ok in res.items():
            print(f"  {'pass' if ok else 'FAIL'}: {text}")

    print("\nPurchases of the live rule, all 28 dates together (the dates overlap)")
    kinds = {"all": trades["pnl"].notna(), "in BE or BZ": trades["be"], f"{LOCKED_DAYS}+ one-price days": trades["locked"] >= LOCKED_DAYS}
    kinds["either"] = kinds["in BE or BZ"] | kinds[f"{LOCKED_DAYS}+ one-price days"]
    kinds["none of these"] = ~kinds["either"]
    rows = []
    for k, mask in kinds.items():
        t = trades[mask]
        best = t.groupby("symbol")["pnl"].sum().idxmax()
        rows.append([k, len(t), t["symbol"].nunique(), f"{(t['pnl'] > 0).mean() * 100:.0f}%", f"{t['pct'].median():.1f}%", f"{t['pct'].mean():.1f}%",
                     f"{t.loc[t['symbol'] != best, 'pct'].mean():.1f}% ({best})", f"{t['pct'].quantile(0.05):.0f}%", f"{t['pct'].min():.0f}%", rs(t["pnl"].sum() / 28)])
    table(rows, ["", "Purchases", "Stocks", "Winners", "Median", "Mean", "Mean without best", "Worst 5%", "Worst", "P&L per run"])
    print(f"\nSales prevented on a check day by the live rule: {len(late)} in 28 runs, {late['symbol'].nunique()} stocks; change until sold: "
          f"median {late['pct'].median():.1f}%, mean {late['pct'].mean():.1f}%, worst {late['pct'].min():.1f}%")
    print(late.sort_values("pct").drop_duplicates(["symbol", "check"]).head(12).to_string(index=False))


def main(only_count: bool) -> None:
    init()  # fails here if prices are missing; a pool would restart its workers forever
    assert BE.index.equals(mm.OPENS.index) and LOCKED.columns.equals(mm.OPENS.columns) and set(BE.columns) == set(mm.OPENS.columns)
    count()
    if only_count:
        return
    dps = [float(dp) for dp in mm.DP]
    jobs = [("main", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in (*NAMES, *OTHERS, SELLS_TOO)]
    jobs += [("main", d, n, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs += [("limit", d, n, 0.1, ex.DP, -1) for d in vr.DATES for n in NAMES]
    jobs += [("main", uni.DATE, n, 0.1, dp, -1) for dp in dps if dp != ex.DP for n in NAMES]
    jobs += [("without", uni.DATE, n, 0.1, dp, -1) for dp in dps for n in NAMES]
    jobs += [("thinned", uni.DATE, n, 0.1, ex.DP, i) for i in range(vr.DRAWS) for n in NAMES]
    with get_context("spawn").Pool(8, initializer=init, initargs=(BE, LOCKED)) as pool:
        out = pool.map(job, jobs, chunksize=12)
    df = pd.DataFrame([r for r, _, _ in out])
    df.to_csv(CSV, index=False)
    same(df)
    live = [o for o, j in zip(out, jobs) if j[0] == "main" and j[2:5] == (LIVE, 0.1, ex.DP)]
    report(df, pd.DataFrame([t for _, ts, _ in live for t in ts]),
           pd.DataFrame([x for _, _, xs in live for x in xs], columns=["day", "check", "symbol", "pct"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--count", action="store_true", help="only count the flagged stocks")
    main(ap.parse_args().count)
