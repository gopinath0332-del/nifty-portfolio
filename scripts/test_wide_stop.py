"""
scripts/test_wide_stop.py
=========================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood) that also sells a stock once it is 45% down, over
ten years (December 2016 to December 2026).

  venv/bin/python scripts/test_wide_stop.py [--report]    # writes reports/wide_stop*.csv; --report prints them again
Needs what scripts/test_10yr.py needs. Ranking, monthly check, selling below rank 100, sizes, costs, tax and the Rs 1 crore limit are unchanged.

From the user's idea: "if a stock gain is -45%, sell the stock and keep it as cash and wait for the next rebalance day". Fixed before running:
  -45%    a close more than 45% below the purchase price (before costs) sells the stock at the next open. The cash waits for the next monthly
          check. A stock sold at a check is not bought back that day; at a later check it can be, if it still ranks high enough.
For information only, not judged: the same with -25%, -35% and -55%, because 45 is one number out of many.
The runs, the same-cash comparison with live and the nine pass marks are those of scripts/test_breakout_exits.py. The verdict is the user's.
Also shown: every purchase of live that fell that far, and whether live got a better or a worse price by waiting.
"""

from __future__ import annotations

import argparse
import sys
from multiprocessing import get_context
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from tabulate import tabulate

from scripts import test_breakout_exits as be
from scripts import test_dated_650 as d650
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr

STOP = "-45%"
STOPS = {"-25%": 0.25, "-35%": 0.35, STOP: 0.45, "-55%": 0.55}
CSV, TRADES, AFTER = (Path(f"reports/wide_stop{part}.csv") for part in ("", "_trades", "_after"))


def rules(name: str) -> dict:
    """Arguments of the simulator for a rule."""
    if name not in STOPS:
        return be.exits(name)
    return {"stop_gap": pd.DataFrame(STOPS[name], index=mm.CLOSES.index, columns=mm.CLOSES.columns)}


def after_stop(date: int) -> List[dict]:
    """Live's purchases that closed below the stop: result at the next open against the result live got. Before costs."""
    r = d650.simulate("650", date, d650.LIMIT, ex.DP, start=mm.START)
    closes, opens, rows = mm.CLOSES.ffill(), uni.tradable()[0], []
    for t in r["closed"] + r["still_held"]:
        s, end = t["symbol"], t.get("sold", closes.index[-1])
        price = closes.loc[t["bought"]:end, s]
        if "sold" in t:
            price = price[price.index < end]  # sold at the open: that day's close came later
        hit = price.index[price < t["buy_price"] * (1 - STOPS[STOP])]
        later = opens.loc[hit[0]:end, s].iloc[1:] if len(hit) else pd.Series(dtype=float)
        later = later[later > 0]
        if len(later):
            rows.append({"day": date, "symbol": s, "bought": t["bought"], "stop_sale": later.index[0], "live_sale": t.get("sold"),
                         "stop": (later.iloc[0] / t["buy_price"] - 1) * 100, "live": (t.get("sell_price", t.get("last_price")) / t["buy_price"] - 1) * 100})
    return rows


def report_after(df: pd.DataFrame) -> None:
    earlier = pd.to_datetime(df["stop_sale"]) < pd.to_datetime(df["live_sale"]).fillna(pd.Timestamp.max)
    print(f"\nLive's purchases that closed more than 45% down, dates 1 to 28: {len(df)}, {len(df) / 28:.1f} a run. Live sold {(~earlier).sum()} of them at the same open.")
    df = df[earlier]
    print(f"The other {len(df)}: the stop got a better price in {(df['stop'] > df['live']).sum()}. Average result {df['stop'].mean():.1f}% with the stop, {df['live'].mean():.1f}% live")
    by = df.groupby("symbol").agg(runs=("day", "nunique"), stop=("stop", "mean"), live=("live", "mean"))
    print(tabulate(by.sort_values("runs", ascending=False).round(1), headers=["Stock", "Of 28 runs", "Result with the stop %", "Result live %"], tablefmt="github"))
    print("\nThe 21st\n" + tabulate(df[df["day"] == uni.DATE].drop(columns="day").round(1), headers="keys", tablefmt="github", showindex=False))


def main(only_report: bool) -> None:
    be.CASH = {k: v for k, v in be.CASH.items() if v <= 0.2}  # this stop holds little cash, so the fuller controls are never read
    be.main(only_report, (STOP,), tuple(n for n in STOPS if n != STOP), rules, CSV, TRADES)
    if not only_report:
        with get_context("spawn").Pool(8, initializer=be.init) as pool:
            pd.DataFrame([r for rows in pool.map(after_stop, vr.DATES) for r in rows]).to_csv(AFTER, index=False)
    report_after(pd.read_csv(AFTER))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--report", action="store_true", help="only print the saved results")
    main(ap.parse_args().report)
