"""
scripts/test_breakeven_stop.py
==============================
Research benchmark: move the stop to break-even once the trade is up 1R, vs. production.

R = entry open - initial stop (max(20D low[1], -8% hard stop), floored at 2% of entry), the same
distance production uses for risk sizing. Once armed, a close <= entry price exits at the next
open (EOD rules like every other exit, so a gap can fill below entry). Variants:
  1R close : armed when a daily CLOSE reaches entry + 1R
  1R high  : armed when the intraday HIGH reaches entry + 1R (the usual "price touched 1R")
  2R close : sensitivity check, armed at entry + 2R on close

Each horizon is a 3-run ensemble (DP charge -0.5 / 0 / +0.5) with Zerodha charges, pre-tax.
"""

from __future__ import annotations

import dataclasses
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tabulate import tabulate

from scripts.test_turtle_classic import DP_DELTAS, END, HORIZONS, make_prod_bt
from src.config import load_config
from src.formatting import rs

VARIANTS = [("Production", 0.0, "close"), ("BE @ 1R close", 1.0, "close"),
            ("BE @ 1R high", 1.0, "high"), ("BE @ 2R close", 2.0, "close")]


def main() -> None:
    cfg = load_config()
    dfs = make_prod_bt(cfg, HORIZONS[-1][1], cfg.charges).load_universe_data()
    cap = cfg.capital.total_capital
    print(f"Loaded {len(dfs)} stocks. Capital {rs(cap)}, Zerodha charges on, pre-tax, data to {END}.\n", flush=True)

    rows = []
    for h_name, start in HORIZONS:
        for v_name, k, trig in VARIANTS:
            runs = []
            for d in DP_DELTAS:
                ch = dataclasses.replace(cfg.charges, dp_charge_per_sell=cfg.charges.dp_charge_per_sell + d)
                bt = make_prod_bt(cfg, start, ch)
                bt.breakeven_at_r, bt.breakeven_trigger = k, trig
                runs.append(bt.run(dfs))
            med = statistics.median(r["ending_equity"] for r in runs)
            mid = runs[1]
            be_exits = sum(t.exit_reason.startswith("Break-even") for t in mid["closed_trades"])
            rows.append({
                "Horizon": h_name, "Variant": v_name, "Median end": rs(med),
                "Range": f"{rs(min(r['ending_equity'] for r in runs))}–{rs(max(r['ending_equity'] for r in runs))}",
                "Median ret": f"{(med / cap - 1) * 100:+.1f}%", "CAGR": f"{mid['cagr_pct']:.1f}%",
                "Max DD": f"{statistics.median(r['max_drawdown_pct'] for r in runs):.1f}%",
                "PF": f"{mid['profit_factor']:.2f}", "WR": f"{mid['win_rate']:.1f}%", "Trades": mid["total_trades"],
                "BE exits": be_exits, "Hold": f"{mid['avg_holding_days']:.0f}d",
            })
            print(f"  {h_name:<9} {v_name:<14} median {rs(med):>12} | DD {rows[-1]['Max DD']} | BE exits {be_exits}", flush=True)

    print()
    print(tabulate(rows, headers="keys", tablefmt="github"))


if __name__ == "__main__":
    main()
