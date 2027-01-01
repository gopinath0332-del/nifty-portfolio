"""
scripts/test_min_purchase.py
============================
Research benchmark: which minimum purchase size is best for the live monthly momentum strategy (650 stocks, lists as they stood)? December
2016 to December 2026.

  venv/bin/python scripts/test_min_purchase.py [--report]    # writes reports/min_purchase*.csv; --report prints them again
Needs what scripts/test_10yr.py needs. Everything else in the live rules is unchanged.

Why: live spends the last rupees on a 20th stock. On a purchase of Rs 8 the fixed fee of about Rs 15 per sale is a loss of more than 100%.
Rule: a purchase that would be smaller than the minimum is not made and the next rank is tried. Money left over waits for the next monthly
check. The minimum is in rupees (Rs 500 to 8,000) or a part of a normal purchase, which is 1/20 of the portfolio (10% to 80%). The first
stays fixed while the portfolio grows, the second grows with it. 17 settings.

Fixed before running. The highest of 17 results is partly luck, so one of each kind is chosen on 2017-2021 and tested on 2022-2026, as in
scripts/test_profit_target.py (median growth of the dates 1 to 28, averaged with the neighbours). Marks: the nine of
scripts/test_breakout_exits.py, a tenth (ahead of live in 2022-2026 on at least 22 of 28 dates) and the user's aim (no purchase loses more
than it cost, in any run). Rs 5,000 is judged too, because the user named it. The verdict is the user's.
"""

from __future__ import annotations

import argparse
import sys
from functools import partial
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from tabulate import tabulate

from scripts import test_breakout_exits as be
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.test_profit_target import EARLY, LATE, choose, with_halves
from src.formatting import rs

RUPEES = {rs(v): {"min_buy": float(v)} for v in (500, *range(1000, 9000, 1000))}
PARTS = {f"{k}%": {"min_part": k / 100} for k in range(10, 90, 10)}
RULES = {**RUPEES, **PARTS}
NAMED = rs(5000)
CASH = tuple(be.CASH)[:1]  # enough for the same-cash comparison
CSV, TRADES = Path("reports/min_purchase.csv"), Path("reports/min_purchase_trades.csv")


def rules(name: str) -> dict:
    """Arguments of the simulator for a rule."""
    return RULES[name] if name in RULES else be.exits(name)


def report(df: pd.DataFrame, trades: pd.DataFrame) -> None:
    df = with_halves(df)
    dates = df[(df["kind"] == "main") & (df["slip"] == 0.1) & (df["dp"] == ex.DP)]
    thin, dear = df[df["kind"] == "thinned"], df[(df["kind"] == "main") & (df["slip"] == uni.HIGH_SLIPPAGE)]
    table = lambda rows, heads: print(tabulate(rows, headers=heads, tablefmt="github", disable_numparse=True))
    med, beyond = dates.groupby("name").median(numeric_only=True), df.groupby("name")["beyond_100"].sum()
    ahead = lambda g, n, k: "" if n == be.LIVE else ex.ahead(g.assign(end=g[k]), n, be.LIVE)
    print(f"{mm.START} to {mm.END}, {rs(mm.CFG.capital.total_capital)} at the start. Median of dates 1 to 28; dates ahead of live in brackets")
    table([[n, *(f"{rs(med.loc[n, k])} ({ahead(dates, n, k)})" for k in ("end", "net")), f"{med.loc[n, 'cagr']:.1f}", f"{med.loc[n, 'dd']:.1f} ({ahead(dates, n, 'dd')})",
            f"{med.loc[n, 'sharpe']:.2f}", *(f"{med.loc[n, k]:.0f}% ({ahead(dates, n, k)})" for k in (EARLY, LATE)),
            ahead(thin, n, "end"), rs(thin[thin["name"] == n]["end"].median()), ahead(dear, n, "end"), f"{med.loc[n, 'bought']:.0f}", f"{med.loc[n, 'win']:.0f}%", f"{med.loc[n, 'avg_trade']:.1f}%",
            f"{med.loc[n, 'held']:.1f}", f"{med.loc[n, 'cash']:.1f}", f"{med.loc[n, 't']:.2f}", f"{med.loc[n, 't_gap']:.2f}", beyond[n]] for n in (be.LIVE, *RULES)],
          ["Minimum", "End", "Net", "CAGR", "Worst fall", "Sharpe", EARLY, LATE, "Of 90 draws", "Median draw", "0.5% slippage", "Bought", "Win", "Average", "Held", "Cash", "t", "t of gap", "Lost > 100%"])
    print("\nBy year, median")
    table([[n, *(f"{med.loc[n, y]:.0f}" for y in be.YEARS)] for n in (be.LIVE, *RULES)], ["", *be.YEARS])

    chosen = []
    for kind, names in (("rupees", list(RUPEES)), ("part", list(PARTS))):
        early, late, whole = (med.loc[names, k] for k in (EARLY, LATE, "end"))
        chosen.append(choose(early))
        print(f"\n{kind}: chosen on {EARLY} {chosen[-1]}, which ranks {int(late.rank(ascending=False)[chosen[-1]])} of {len(names)} in {LATE}. Hindsight: highest over ten years "
              f"{whole.idxmax()}, averaged with its neighbours {choose(whole)}. Rank correlation between the halves {early.rank().corr(late.rank()):.2f}")
        best = lambda g: g[g["name"].isin(names)].pivot(index=["day", "draw"], columns="name", values="end")[names].idxmax(axis=1).value_counts().to_dict()
        print(f"Highest by date: {best(dates)}\nHighest by draw with missing stocks: {best(thin)}")
    for n in dict.fromkeys((*chosen, NAMED)):
        res = be.marks(df, n) | {f"ahead in {LATE} on at least {vr.DATES_NEEDED} dates ({ahead(dates, n, LATE)})": ahead(dates, n, LATE) >= vr.DATES_NEEDED,
                                 f"no purchase loses more than it cost ({beyond[n]}, live {beyond[be.LIVE]}, all runs)": beyond[n] == 0}
        print(f"\n{n}: {sum(res.values())} of {len(res)} marks met")
        for text, ok in res.items():
            print(f"  {'met   ' if ok else 'MISSED'}: {text}")
        g = trades[trades["name"] == n]
        print(f"Top 10 stocks on the 21st, daily candles (picked after the test: hindsight). All {len(g)} purchases:")
        table([[s, len(x), f"{(x['pnl'] > 0).mean() * 100:.0f}%", f"{x['pct'].mean():.1f}%", rs(x["pnl"].sum()), rs(x["pnl"].sum() - x["pnl"].nlargest(2).sum())]
               for s in g.groupby("symbol")["pnl"].sum().nlargest(10).index for x in [g[g["symbol"] == s]]],
              ["Stock", "Trades", "Winners", "Average", "Profit after costs", "Without its best 2 trades"])


def main(only_report: bool) -> None:
    be.init()
    if not only_report:
        every, dps = (be.LIVE, *RULES), [float(dp) for dp in mm.DP]
        jobs = [("main", d, (*every, *CASH), 0.1, ex.DP, -1) for d in vr.DATES] + [("main", d, every, uni.HIGH_SLIPPAGE, ex.DP, -1) for d in vr.DATES]
        jobs += [("main", uni.DATE, every, 0.1, dp, -1) for dp in dps if dp != ex.DP] + [("without", uni.DATE, every, 0.1, dp, -1) for dp in dps]
        jobs += [("thinned", uni.DATE, every, 0.1, ex.DP, i) for i in range(vr.DRAWS)]
        with get_context("spawn").Pool(8, initializer=be.init) as pool:
            out = pool.map(partial(be.job, rules=rules), sorted(jobs, key=lambda j: j[1]), chunksize=1)
        pd.DataFrame([r for rows, _ in out for r in rows]).to_csv(CSV, index=False)
        pd.DataFrame([t for _, ts in out for t in ts]).to_csv(TRADES, index=False)
    report(pd.read_csv(CSV), pd.read_csv(TRADES))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--report", action="store_true", help="only print the saved results")
    main(ap.parse_args().report)
