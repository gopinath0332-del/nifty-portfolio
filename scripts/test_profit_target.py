"""
scripts/test_profit_target.py
=============================
Research benchmark: which profit target is best for the live monthly momentum strategy (650 stocks, lists as they stood)? December 2016 to
December 2026. Follows scripts/test_double_exit.py, where +100% on the monthly check came closest to live.

  venv/bin/python scripts/test_profit_target.py [--report]    # writes reports/profit_target*.csv; --report prints them again
Needs what scripts/test_10yr.py needs. Everything else in the live rules is unchanged.

Rule: on the monthly check, a stock whose previous close is at least the target above its purchase price (before costs) is sold, and another
stock is bought the same day. The one sold is not bought back that day. 20 targets, from +20% to +500%.

Fixed before running. The highest of 20 results is partly luck, so the target is chosen on 2017-2021 and tested on 2022-2026:
  chosen    the highest growth in 2017-2021 (median of the dates 1 to 28), averaged with the next lower and next higher target, so that a
            lone spike does not win
  marks     the nine of scripts/test_breakout_exits.py against live, and a tenth: ahead of live in 2022-2026 on at least 22 of 28 dates
The highest target over all ten years is shown too, as hindsight. "net" also takes off the tax due if the open positions were sold: live
puts off more tax than a rule with a target. The live rules were chosen on 2020-2026, so only the target is new to 2022-2026. The verdict is
the user's.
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
from src.formatting import rs

TARGETS = {f"+{k}%": k / 100 for k in (*range(20, 160, 10), 175, 200, 250, 300, 400, 500)}
CASH = tuple(be.CASH)[:3]  # enough for the same-cash comparison
EARLY, LATE = "2017-2021", "2022-2026"
CSV, TRADES = Path("reports/profit_target.csv"), Path("reports/profit_target_trades.csv")


def rules(name: str) -> dict:
    """Arguments of the simulator for a rule."""
    return {"take_profit": TARGETS[name], "take_daily": False} if name in TARGETS else be.exits(name)


def with_halves(df: pd.DataFrame) -> pd.DataFrame:
    growth = lambda years: ((1 + df[years] / 100).prod(axis=1) - 1) * 100
    return df.assign(**{EARLY: growth(be.YEARS[:5]), LATE: growth(be.YEARS[5:])})


def choose(growth: pd.Series) -> str:
    """The target with the highest growth, averaged with its neighbours. growth: in the order of the targets."""
    return growth.rolling(3, center=True, min_periods=2).mean().idxmax()


def report(df: pd.DataFrame, trades: pd.DataFrame) -> None:
    df = with_halves(df)
    dates = df[(df["kind"] == "main") & (df["slip"] == 0.1) & (df["dp"] == ex.DP)]
    thin, dear = df[df["kind"] == "thinned"], df[(df["kind"] == "main") & (df["slip"] == uni.HIGH_SLIPPAGE)]
    table = lambda rows, heads: print(tabulate(rows, headers=heads, tablefmt="github", disable_numparse=True))
    med = dates.groupby("name").median(numeric_only=True)
    ahead = lambda g, n, k: "" if n == be.LIVE else ex.ahead(g.assign(end=g[k]), n, be.LIVE)
    print(f"{mm.START} to {mm.END}, {rs(mm.CFG.capital.total_capital)} at the start. Median of dates 1 to 28; dates ahead of live in brackets")
    table([[n, *(f"{rs(med.loc[n, k])} ({ahead(dates, n, k)})" for k in ("end", "net")), f"{med.loc[n, 'cagr']:.1f}", f"{med.loc[n, 'dd']:.1f} ({ahead(dates, n, 'dd')})",
            f"{med.loc[n, 'sharpe']:.2f}", *(f"{med.loc[n, k]:.0f}% ({ahead(dates, n, k)})" for k in (EARLY, LATE)),
            ahead(thin, n, "end"), ahead(dear, n, "end"), f"{med.loc[n, 'stopped']:.0f}", f"{med.loc[n, 'bought']:.0f}", f"{med.loc[n, 'win']:.0f}%",
            f"{med.loc[n, 'avg_trade']:.1f}%", f"{med.loc[n, 'cash']:.1f}", f"{med.loc[n, 't']:.2f}", f"{med.loc[n, 't_gap']:.2f}"] for n in (be.LIVE, *TARGETS)],
          ["Target", "End", "Net", "CAGR", "Worst fall", "Sharpe", EARLY, LATE, "Of 90 draws", "0.5% slippage", "Sold on target", "Bought", "Win", "Average", "Cash", "t", "t of gap"])
    print("\nBy year, median")
    table([[n, *(f"{med.loc[n, y]:.0f}" for y in be.YEARS)] for n in (be.LIVE, *TARGETS)], ["", *be.YEARS])

    names = list(TARGETS)
    early, late, whole = (med.loc[names, k] for k in (EARLY, LATE, "end"))
    chosen = choose(early)
    print(f"\nChosen on {EARLY}: {chosen}. Highest without averaging: {early.idxmax()}. It ranks {int(late.rank(ascending=False)[chosen])} of {len(names)} in {LATE}")
    print(f"Hindsight: highest in {LATE} {late.idxmax()}; over ten years {whole.idxmax()}, averaged with its neighbours {choose(whole)}")
    print(f"Rank correlation of the targets between {EARLY} and {LATE}: {early.rank().corr(late.rank()):.2f}")
    best = lambda g, k: g[g["name"].isin(names)].pivot(index=["day", "draw"], columns="name", values=k)[names].idxmax(axis=1).value_counts().to_dict()
    print(f"Highest target by date: {best(dates, 'end')}\nHighest target by draw with missing stocks: {best(thin, 'end')}")
    for n in dict.fromkeys((chosen, choose(whole), whole.idxmax())):
        res = be.marks(df, n) | {f"ahead in {LATE} on at least {vr.DATES_NEEDED} dates ({ahead(dates, n, LATE)})": ahead(dates, n, LATE) >= vr.DATES_NEEDED}
        print(f"\n{n}{'' if n == chosen else ' (hindsight)'}: {sum(res.values())} of {len(res)} marks met")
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
        every, dps = (be.LIVE, *TARGETS), [float(dp) for dp in mm.DP]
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
