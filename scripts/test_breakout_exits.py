"""
scripts/test_breakout_exits.py
==============================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood) that also uses the exits of the old breakout
strategy, over ten years (December 2016 to December 2026).

  venv/bin/python scripts/test_breakout_exits.py [--report]    # writes reports/breakout_exits*.csv; --report prints them again
Needs what scripts/test_10yr.py needs. Ranking, monthly check, selling below rank 100, sizes, costs, tax and the Rs 1 crore limit are unchanged.

From the user's question. Each exit is checked on every close and sold at the next open; the cash waits for the next monthly check:
  -8% stop      closed more than 8% below the purchase price
  50 EMA        closed below its 50-day EMA. Such a stock is not bought either, or it would be sold again the next day
  20-day loss   held for 20 trading days or more and closed below the purchase price
  all three     whichever comes first
A stock sold at a monthly check is not bought back that day; at a later check it can be. The settings are those in config/settings.yaml and
nothing was tuned here. The breakout strategy's other exits (profit lock, 20-day low) were not asked for and are not used.
For information: the 50 EMA looked at only on the monthly check, and "live, x% cash": live that never invests x% of the portfolio.
These show whether a smaller fall comes from the exit or only from holding more cash: each run is compared with live at the same average
cash on the same date, read off between the two nearest x.

Fixed before running. Nine pass marks for each of the four, against live. The verdict is the user's.
  Worst fall   1. smaller on at least 22 of the dates 1 to 28     2. smaller than live at the same average cash on at least 22 dates
               3. the median ending value is at least 95% of live's
  Profit       4. higher in 7 of 7 runs on the 21st               5. higher on at least 22 of the dates 1 to 28
               6. and in at least 70 of 90 draws with 20% of the stocks missing      7. and without each run's own 5 best stocks
               8. and on at least 22 dates with 0.5% slippage for both
               9. t of the daily gap to live, median of the dates, above 3.66 (the bar of the last studies, for the many ideas tried)
2017-2019 is shown on its own: it is the only part that chose neither these exits nor the live rules.
"""

from __future__ import annotations

import argparse
import sys
from functools import lru_cache, partial
from multiprocessing import get_context
from pathlib import Path
from typing import Callable, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_10yr as ten
from scripts import test_dated_650 as d650
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs

LIVE, STOP, EMA, LOSS, ALL, MONTHLY = "live", "-8% stop", "50 EMA", "20-day loss", "all three", "50 EMA, monthly"
STOP_PCT, EMA_DAYS, LOSS_DAYS = 0.08, 50, 20
JUDGED = (STOP, EMA, LOSS, ALL)
CASH = {f"live, {k}% cash": k / 100 for k in (*range(10, 90, 10), 85, 90, 95)}
YEARS = [str(y) for y in range(2017, 2027)]
PARTS = {"2017-2019": YEARS[:3], "2020-2026": YEARS[3:]}
KEEP, T_BAR = 0.95, 3.66
CSV, TRADES = Path("reports/breakout_exits.csv"), Path("reports/breakout_exits_trades.csv")


@lru_cache(maxsize=None)
def below_ema() -> pd.DataFrame:
    return ex.below_ema(mm.DFS, mm.CLOSES.index, EMA_DAYS)[mm.CLOSES.columns]


def exits(name: str) -> dict:
    """Arguments of the simulator for a rule."""
    out = {"cash_kept": CASH[name]} if name in CASH else {}
    if name in (STOP, ALL):
        out["stop_gap"] = pd.DataFrame(STOP_PCT, index=mm.CLOSES.index, columns=mm.CLOSES.columns)
    if name in (EMA, ALL, MONTHLY):
        out |= {"weak": below_ema(), "weak_daily": name != MONTHLY}
    if name in (LOSS, ALL):
        out["loss_days"] = LOSS_DAYS
    return out


def job(a: Tuple[str, int, Tuple[str, ...], float, float, int], rules: Callable[[str], dict] = exits) -> Tuple[List[dict], List[dict]]:
    """The runs of several rules on one setting, live first, and their trades. kind: main, without (each run's 5 best stocks) or thinned."""
    kind, date, names, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone, rows, trades, daily = set(), [], [], {}
    if kind == "thinned":  # the same stocks as in scripts/test_10yr.py
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([date, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    for name in names:
        run = lambda gone: d650.simulate("650", date, d650.LIMIT, dp, gone, start=mm.START, **rules(name))
        r = run(gone)
        if kind == "without":
            r = run(set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
        daily[name] = r["curve"]["equity"].pct_change().dropna()
        gap = daily[name] - daily[LIVE]
        both = r["closed"] + r["still_held"]
        early = [t for t in r["closed"] if t["sold"] not in r["plan"]]
        checks = sorted(r["plan"])
        after = {(t["symbol"], next((c for c in checks if c > t["sold"]), None)) for t in early}
        rows.append({**ex.row(kind, date, name, r, dp, draw), "slip": slip, "net": r["curve"]["equity"].iloc[-1] - r["tax_if_sold"], "t_gap": gap.mean() / gap.std() * len(gap) ** 0.5 if gap.std() > 0 else np.nan,
                     "avg_trade": np.mean([t["pnl"] / t["cost"] * 100 for t in both]), "bought": len(both), "beyond_100": sum(t["pnl"] < -t["cost"] for t in both), "early": len(early), "stopped": sum(t["stopped"] for t in r["closed"]),
                     "early_result": np.median([t["pnl"] / t["cost"] * 100 for t in early]) if early else np.nan,
                     "bought_back": sum((t["symbol"], t["bought"]) in after for t in both)})
        if kind == "main" and date == uni.DATE and slip == 0.1 and dp == ex.DP:
            trades += [{"name": name, "symbol": t["symbol"], "pnl": t["pnl"], "pct": t["pnl"] / t["cost"] * 100, "open": "sold" not in t} for t in both]
    return rows, trades


def same_cash(dates: pd.DataFrame, name: str, field: str) -> pd.Series:
    """Per date: `field` of live with the average cash that `name` had, read off between the "live, x% cash" runs. Less cash than live: live."""
    controls = dates[dates["name"].isin([LIVE, *CASH])]
    out = {}
    for day, g in controls.groupby("day"):
        g = g.sort_values("cash")
        cash = dates.loc[(dates["name"] == name) & (dates["day"] == day), "cash"].iloc[0]
        assert cash <= g["cash"].iloc[-1], f"{name}, {day}: no control with {cash:.1f}% cash"
        out[day] = np.interp(cash, g["cash"], g[field])
    return pd.Series(out)


def marks(df: pd.DataFrame, name: str) -> Dict[str, bool]:
    """The pass marks from the top of this file."""
    base, main = df[df["slip"] == 0.1], df[(df["kind"] == "main") & (df["dp"] == ex.DP)]
    dates, need = main[main["slip"] == 0.1], vr.DATES_NEEDED
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    med = dates.groupby("name")[["end", "t_gap"]].median()
    own = dates[dates["name"] == name].set_index("day")["dd"]
    fall, fair = ex.ahead(dates.assign(end=dates["dd"]), name, LIVE), int((own > same_cash(dates, name, "dd")).sum())
    kept, t = med.loc[name, "end"] / med.loc[LIVE, "end"], med.loc[name, "t_gap"]
    runs, days, draws, dear = (ex.ahead(g, name, LIVE) for g in (part["main"], dates, part["thinned"], main[main["slip"] == uni.HIGH_SLIPPAGE]))
    less = part["without"].groupby("name")["end"].median()
    return {f"smaller worst fall on at least {need} of 28 dates ({fall})": fall >= need,
            f"smaller worst fall than live with the same cash on at least {need} dates ({fair})": fair >= need,
            f"keeps at least {KEEP:.0%} of live's ending value ({kept:.0%})": bool(kept >= KEEP),
            f"higher in 7 of 7 runs on the 21st ({runs})": runs == 7,
            f"higher on at least {need} of 28 dates ({days})": days >= need,
            f"higher in at least {ex.DRAWS_NEEDED} of {vr.DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
            f"higher without its 5 best stocks ({rs(less[name])} against {rs(less[LIVE])})": bool(less[name] > less[LIVE]),
            f"higher on at least {need} dates with {uni.HIGH_SLIPPAGE}% slippage ({dear})": dear >= need,
            f"t of the gap to live above {T_BAR} ({t:.2f})": bool(t > T_BAR)}


def report(df: pd.DataFrame, trades: pd.DataFrame, judged: Tuple[str, ...] = JUDGED, extra: Tuple[str, ...] = (MONTHLY,)) -> None:
    df = df.assign(**{p: (np.prod([1 + df[y] / 100 for y in years], axis=0) - 1) * 100 for p, years in PARTS.items()})
    table = lambda rows, heads: print(tabulate(rows, headers=heads, tablefmt="github", disable_numparse=True))
    show = lambda k, v: rs(v) if k in ("end", "charges", "tax") else f"{v:.2f}"
    dates = df[(df["kind"] == "main") & (df["slip"] == 0.1) & (df["dp"] == ex.DP)]
    names = [LIVE, *judged, *extra]
    fields = ["end", "cagr", "dd", "sharpe", "t", "t_gap", "bought", "win", "avg_trade", "hold", "early", "stopped", "weak_sales", "early_result", "bought_back", "held", "cash",
              "charges", "tax", *YEARS, *PARTS]
    med = dates.groupby("name")[fields].median()
    print(f"{mm.START} to {mm.END}, {rs(mm.CFG.capital.total_capital)} at the start, after charges, tax and slippage. Median of dates 1 to 28")
    by = dates.groupby("name")
    table([[k, *(show(k, med.loc[n, k]) for n in names)] for k in fields]
          + [["lowest to highest end", *(f"{rs(by['end'].min()[n])} to {rs(by['end'].max()[n])}" for n in names)],
             ["deepest fall", *(f"{by['dd'].min()[n]:.1f}" for n in names)]], ["", *names])
    print("\nDates of 28 ahead of live")
    table([[n, *(ex.ahead(dates.assign(end=dates[k]), n, LIVE) for k in ("end", "dd", "sharpe", *YEARS, *PARTS))] for n in names[1:]],
          ["", "End", "Smaller fall", "Sharpe", *YEARS, *PARTS])
    print("\nLive with the same average cash, median of the dates")
    table([[n, rs(med.loc[n, "end"]), rs(same_cash(dates, n, "end").median()), f"{med.loc[n, 'dd']:.1f}", f"{same_cash(dates, n, 'dd').median():.1f}",
            f"{med.loc[n, 'cash']:.1f}"] for n in judged], ["", "End", "End, live same cash", "Fall", "Fall, live same cash", "Cash %"])
    table([[n, *(show(k, med.loc[n, k]) for k in ("cash", "end", "dd"))] for n in CASH], ["", "Average cash %", "End", "Fall"])
    for kind, title in (("main", "The 21st, 7 runs"), ("thinned", "20% of the stocks missing"), ("without", "Without its 5 best stocks")):
        g = df[(df["kind"] == kind) & (df["slip"] == 0.1) & (df["day"] == uni.DATE) & df["name"].isin([LIVE, *judged])].groupby("name")
        print(f"\n{title}: " + "; ".join(f"{n} {rs(g['end'].median()[n])}, {g['dd'].median()[n]:.1f}%" for n in (LIVE, *judged)))
    i = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500 index, no costs or dividends: {rs(i['end'])}, {i['cagr']:.1f}% a year, worst fall {i['dd']:.1f}%")
    for n in judged:
        res = marks(df, n)
        print(f"\n{n}: {sum(res.values())} of {len(res)} marks met")
        for text, ok in res.items():
            print(f"  {'met   ' if ok else 'MISSED'}: {text}")
    for n in (LIVE, *judged):
        g = trades[trades["name"] == n]
        print(f"\nTop 10 stocks, {n}, the 21st, daily candles (picked after the test: hindsight). All {len(g)} purchases: "
              f"{(g['pnl'] > 0).mean() * 100:.0f}% winners, average {g['pct'].mean():.1f}%, {int(g['open'].sum())} still open")
        best = g.groupby("symbol")["pnl"].sum().nlargest(10).index
        table([[s, len(x), f"{(x['pnl'] > 0).mean() * 100:.0f}%", f"{x['pct'].mean():.1f}%", rs(x["pnl"].sum()), rs(x["pnl"].sum() - x["pnl"].nlargest(2).sum())]
               for s in best for x in [g[g["symbol"] == s]]], ["Stock", "Trades", "Winners", "Average", "Profit after costs", "Without its best 2 trades"])


def init() -> None:
    ten.init(ten.END)


def main(only_report: bool, judged: Tuple[str, ...] = JUDGED, extra: Tuple[str, ...] = (MONTHLY,), rules: Callable[[str], dict] = exits,
         csv: Path = CSV, trades_csv: Path = TRADES) -> None:
    """Run and report. The arguments are for scripts/test_double_exit.py."""
    init()  # fails here if prices are missing; a pool would restart its workers forever
    if not only_report:
        saved = pd.read_csv(ten.CSV).query("span == 'ten years' and kind == 'main' and name == '650' and slip == 0.1 and day == @uni.DATE and dp == @ex.DP")["end"].iloc[0]
        now = d650.simulate("650", uni.DATE, d650.LIMIT, ex.DP, start=mm.START)["curve"]["equity"].iloc[-1]
        assert abs(saved - now) < 1, f"live is not what {ten.CSV} says: {saved} against {now}"
        dps, five = [float(dp) for dp in mm.DP], (LIVE, *judged)
        jobs = [("main", d, (LIVE, n), 0.1, ex.DP, -1) for d in vr.DATES for n in (*judged, *extra, *CASH)]
        jobs += [("main", d, five, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES]
        jobs += [("main", uni.DATE, five, 0.1, dp, -1) for dp in dps if dp != ex.DP] + [("without", uni.DATE, five, 0.1, dp, -1) for dp in dps]
        jobs += [("thinned", uni.DATE, five, 0.1, ex.DP, i) for i in range(vr.DRAWS)]
        with get_context("spawn").Pool(8, initializer=init) as pool:
            out = pool.map(partial(job, rules=rules), sorted(jobs, key=lambda j: j[1]), chunksize=4)
        key = ["kind", "day", "name", "slip", "dp", "draw"]
        pd.DataFrame([r for rows, _ in out for r in rows]).drop_duplicates(key).to_csv(csv, index=False)
        # live is run beside every rule on the 21st: keep its trades once
        t = pd.concat([pd.DataFrame(ts).assign(run=i) for i, (_, ts) in enumerate(out) if ts])
        t[t["run"] == t.groupby("name")["run"].transform("min")].drop(columns="run").to_csv(trades_csv, index=False)
    report(pd.read_csv(csv), pd.read_csv(trades_csv), judged, extra)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--report", action="store_true", help="only print the saved results")
    main(ap.parse_args().report)
