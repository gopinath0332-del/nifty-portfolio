"""
scripts/test_event_blackout.py
==============================
Research benchmark: skip new entries that would be filled shortly BEFORE an event ("wait until
after the event") vs. the production strategy.

  --events bonus    (default) NSE corporate-actions export ../backtest-data/stocks-nse/events/corporate_actions.csv, purposes
                    containing "bonus"/"split", event day = EX-DATE.
  --events results  NSE board-meetings export ../backtest-data/stocks-nse/events/corporate-board-meetings.csv, purposes containing
                    "Financial Results", event day = trading day AFTER the meeting (results are often
                    released during/after market hours, so a fill on the meeting day is still pre-event).
                    The export starts 2024-01, so the 5Y horizon is skipped.
 A signal on Day T fills at T+1 open,
so "Skip N" ignores a signal when its fill day lands in the N trading days before the ex-date.
A fill ON the ex-date is already after the event and is allowed.

Candles are Kite back-adjusted, so the event itself never moves prices in the backtest: this
measures whether pre-event breakouts (announcement run-ups) perform worse than other breakouts.

Each horizon is a 3-run ensemble (DP charge -0.5 / 0 / +0.5) with Zerodha charges, pre-tax.
"""

from __future__ import annotations

import argparse
import dataclasses
import statistics
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from tabulate import tabulate

from scripts.test_turtle_classic import DP_DELTAS, END, HORIZONS, make_prod_bt
from src.config import load_config
from src.formatting import rs



def load_events(kind: str, symbols: Set[str]) -> List[Tuple[str, pd.Timestamp]]:
    csv, pattern, col, shift = {
        "bonus": ("../backtest-data/stocks-nse/events/corporate_actions.csv", "bonus|split", "EX-DATE", 0),
        "results": ("../backtest-data/stocks-nse/events/corporate-board-meetings.csv", "financial results", "MEETING DATE", 1),
    }[kind]
    ev = pd.read_csv(csv, encoding="utf-8-sig")
    ev.columns = [c.strip() for c in ev.columns]
    ev = ev[ev["PURPOSE"].str.contains(pattern, case=False, na=False) & ev["SYMBOL"].isin(symbols)]
    # +1 calendar day: searchsorted then lands on the next trading day after the meeting
    ex = pd.to_datetime(ev[col], format="%d-%b-%Y", errors="coerce") + pd.Timedelta(days=shift)
    return sorted({(s, d) for s, d in zip(ev["SYMBOL"], ex) if pd.notna(d)})


def blocked_signals(dfs: Dict[str, pd.DataFrame], events, n: int) -> Set[Tuple[str, pd.Timestamp]]:
    out = set()
    for sym, ex in events:
        dates = dfs[sym]["dt"].reset_index(drop=True)
        ex_idx = int(dates.searchsorted(ex))  # first trading day on/after the ex-date
        # fill index F in [ex_idx - n, ex_idx - 1]  <=>  signal index T = F - 1
        for t in range(max(0, ex_idx - n - 1), max(0, ex_idx - 1)):
            out.add((sym, dates[t]))
    return out


def pre_event_trade_stats(trades, events, dfs, n: int) -> Tuple[dict, dict]:
    """Split a run's closed trades into 'filled within n days before an ex-date' vs the rest."""
    ex_by_sym: Dict[str, List[pd.Timestamp]] = {}
    for s, d in events:
        ex_by_sym.setdefault(s, []).append(d)

    def is_pre(t) -> bool:
        dates = dfs[t.symbol]["dt"].reset_index(drop=True)
        f = int(dates.searchsorted(pd.Timestamp(t.entry_date[:10])))
        return any(0 < int(dates.searchsorted(ex)) - f <= n for ex in ex_by_sym.get(t.symbol, []))

    def stats(ts) -> dict:
        if not ts:
            return {"n": 0, "wr": 0.0, "avg": 0.0, "pnl": 0.0}
        return {"n": len(ts), "wr": 100.0 * sum(t.pnl > 0 for t in ts) / len(ts),
                "avg": statistics.mean(t.pnl_pct for t in ts), "pnl": sum(t.pnl for t in ts)}

    pre = [t for t in trades if is_pre(t)]
    rest = [t for t in trades if not is_pre(t)]
    return stats(pre), stats(rest)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", choices=("bonus", "results"), default="bonus")
    ap.add_argument("--windows", default="5,10,20", help="comma-separated blackout windows (trading days)")
    ap.add_argument("--horizon", help="run only this horizon, e.g. 'Last 2Y'")
    args = ap.parse_args()
    kind, windows = args.events, [int(w) for w in args.windows.split(",")]
    horizons = HORIZONS if kind == "bonus" else HORIZONS[:-1]  # results data starts 2024-01
    horizons = [h for h in horizons if args.horizon in (None, h[0])]
    cfg = load_config()
    loader = make_prod_bt(cfg, HORIZONS[-1][1], cfg.charges)
    dfs = loader.load_universe_data()
    events = load_events(kind, set(dfs))
    cap = cfg.capital.total_capital
    print(f"Loaded {len(dfs)} stocks, {len(events)} {kind} events in the universe. "
          f"Capital {rs(cap)}, Zerodha charges on, pre-tax, data to {END}.\n", flush=True)

    # Data sanity (bonus/split only): an ex-date gap of < -30% in the cache means unadjusted bars (cache appended after the event)
    gaps = []
    for sym, ex in events if kind == "bonus" else []:
        d = dfs[sym].set_index("dt")["close"]
        before, after = d[d.index < ex], d[d.index >= ex]
        if len(before) and len(after) and after.iloc[0] / before.iloc[-1] < 0.7:
            gaps.append(f"{sym} {ex.date()} ({(after.iloc[0] / before.iloc[-1] - 1) * 100:+.0f}%)")
    print(f"Unadjusted ex-date gaps in cache: {len(gaps)} {gaps[:10]}\n", flush=True)

    variants = [("Production", set())] + [(f"Skip {n}d pre-event", blocked_signals(dfs, events, n)) for n in windows]
    for name, blk in variants[1:]:
        print(f"  {name}: {len(blk)} (symbol, signal-day) pairs blocked", flush=True)
    print()

    rows, base_runs = [], []
    for h_name, start in horizons:
        for v_name, blk in variants:
            runs = []
            for d in DP_DELTAS:
                ch = dataclasses.replace(cfg.charges, dp_charge_per_sell=cfg.charges.dp_charge_per_sell + d)
                bt = make_prod_bt(cfg, start, ch)
                bt.skip_entries = blk
                runs.append(bt.run(dfs))
            if h_name == horizons[-1][0] and v_name == "Production":
                base_runs = runs
            med = statistics.median(r["ending_equity"] for r in runs)
            mid = runs[1]
            rows.append({
                "Horizon": h_name, "Variant": v_name, "Median end": rs(med),
                "Range": f"{rs(min(r['ending_equity'] for r in runs))}–{rs(max(r['ending_equity'] for r in runs))}",
                "Median ret": f"{(med / cap - 1) * 100:+.1f}%", "CAGR": f"{mid['cagr_pct']:.1f}%",
                "Max DD": f"{statistics.median(r['max_drawdown_pct'] for r in runs):.1f}%",
                "PF": f"{mid['profit_factor']:.2f}", "WR": f"{mid['win_rate']:.1f}%", "Trades": mid["total_trades"],
            })
            print(f"  {h_name:<9} {v_name:<20} median {rs(med):>12} | DD {rows[-1]['Max DD']} | trades {mid['total_trades']}", flush=True)

    print()
    print(tabulate(rows, headers="keys", tablefmt="github"))

    print(f"\nProduction {horizons[-1][0]} trades (DP +0): filled within N days before an event vs all others")
    trade_rows = []
    for n in windows:
        pre, rest = pre_event_trade_stats(base_runs[1]["closed_trades"], events, dfs, n)
        for label, s in ((f"Pre-event ≤{n}d", pre), (f"Others (vs ≤{n}d)", rest)):
            trade_rows.append({"Group": label, "Trades": s["n"], "Win rate": f"{s['wr']:.1f}%",
                               "Avg P&L %": f"{s['avg']:+.2f}%", "Total P&L": rs(s["pnl"], sign=True)})
    print(tabulate(trade_rows, headers="keys", tablefmt="github"))


if __name__ == "__main__":
    main()
