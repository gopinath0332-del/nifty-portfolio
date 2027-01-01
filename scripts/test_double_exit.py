"""
scripts/test_double_exit.py
===========================
Research benchmark: the live monthly momentum strategy (650 stocks, lists as they stood) that also sells a stock once it has doubled, over
ten years (December 2016 to December 2026).

  venv/bin/python scripts/test_double_exit.py [--report]    # writes reports/double_exit*.csv; --report prints them again
Needs what scripts/test_10yr.py needs. Ranking, monthly check, selling below rank 100, sizes, costs, tax and the Rs 1 crore limit are unchanged.

From the user's idea: "if any stock reached 100% profit, close that stock and allocate the position for the next stock on the next
rebalance day". Fixed before running:
  +100%   a close at least 100% above the purchase price (before costs) sells the stock at the next open. The cash waits for the next monthly
          check, which buys the next stock in the ranking and not the one just sold. From the check after that it can be bought again.
For information only, not judged:
  +100%, back at once    the same, but the next check may buy the same stock again
  +100%, monthly         looked at only on the monthly check; sold, and replaced by another stock, on the same day
  +50% and +200%         the first rule with another target
The runs, the same-cash comparison with live and the nine pass marks are those of scripts/test_breakout_exits.py. The verdict is the user's.
Also shown: what live's stocks did after they had doubled, until live sold them, against live's whole portfolio over the same days.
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

DOUBLE = "+100%"
EXTRA = {"+100%, back at once": {"take_profit": 1.0, "take_again": True}, "+100%, monthly": {"take_profit": 1.0, "take_daily": False},
         "+50%": {"take_profit": 0.5}, "+200%": {"take_profit": 2.0}}
RULES = {DOUBLE: {"take_profit": 1.0}, **EXTRA}
CSV, TRADES, AFTER = (Path(f"reports/double_exit{part}.csv") for part in ("", "_trades", "_after"))


def rules(name: str) -> dict:
    """Arguments of the simulator for a rule."""
    return RULES[name] if name in RULES else be.exits(name)


def after_double(date: int) -> List[dict]:
    """Live's stocks that doubled: the gain from the next open until live sold them, and that of live's portfolio over the same days."""
    r = d650.simulate("650", date, d650.LIMIT, ex.DP, start=mm.START)
    closes, opens, equity = mm.CLOSES.ffill(), uni.tradable()[0], r["curve"]["equity"]
    both, rows = r["closed"] + r["still_held"], []
    for t in both:
        s, end = t["symbol"], t.get("sold", closes.index[-1])
        price = closes.loc[t["bought"]:end, s]
        price = price[price.index < end]  # sold at the open: that day's close came later
        hit = price.index[price >= 2 * t["buy_price"]]
        later = opens.loc[hit[0]:end, s].iloc[1:].dropna() if len(hit) else []
        if not len(later):
            continue
        day = later.index[0]
        start = equity[equity.index < day].iloc[-1]
        rows.append({"day": date, "symbol": s, "doubled": day, "open": "sold" not in t, "days": (end - day).days,
                     "stock": (t.get("sell_price", t.get("last_price")) / later.iloc[0] - 1) * 100,
                     "portfolio": (equity[end] / start - 1) * 100, "pnl": t["pnl"], "all_pnl": sum(x["pnl"] for x in both), "bought_in_all": len(both)})
    return rows


def report_after(df: pd.DataFrame) -> None:
    by = df.groupby("day")
    med = lambda f: by.apply(f, include_groups=False).median()
    print("\nLive's stocks after they had doubled, median of dates 1 to 28")
    print(tabulate([["Purchases that doubled", f"{med(len):.0f} of {by['bought_in_all'].first().median():.0f}"],
                    ["Their share of live's whole profit", f"{med(lambda g: g['pnl'].sum() / g['all_pnl'].iloc[0]) * 100:.0f}%"],
                    ["Days until live sold them, average", f"{med(lambda g: g['days'].mean()):.0f}"],
                    ["Gain in that time, average / median", f"{med(lambda g: g['stock'].mean()):.1f}% / {med(lambda g: g['stock'].median()):.1f}%"],
                    ["The same, live's portfolio", f"{med(lambda g: g['portfolio'].mean()):.1f}% / {med(lambda g: g['portfolio'].median()):.1f}%"],
                    ["Went higher", f"{med(lambda g: (g['stock'] > 0).mean()) * 100:.0f}%"],
                    ["Did better than the portfolio", f"{med(lambda g: (g['stock'] > g['portfolio']).mean()) * 100:.0f}%"],
                    ["Doubled again after that", f"{med(lambda g: (g['stock'] >= 100).mean()) * 100:.0f}%"],
                    ["Average gain without the 3 best", f"{med(lambda g: g['stock'].sort_values().iloc[:-3].mean()):.1f}%"]], tablefmt="github"))


def main(only_report: bool) -> None:
    be.main(only_report, (DOUBLE,), tuple(EXTRA), rules, CSV, TRADES)
    if not only_report:
        with get_context("spawn").Pool(8, initializer=be.init) as pool:
            pd.DataFrame([r for rows in pool.map(after_double, vr.DATES) for r in rows]).to_csv(AFTER, index=False)
    report_after(pd.read_csv(AFTER))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="See the top of this file.")
    ap.add_argument("--report", action="store_true", help="only print the saved results")
    main(ap.parse_args().report)
