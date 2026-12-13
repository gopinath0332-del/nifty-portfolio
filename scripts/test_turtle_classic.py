"""
scripts/test_turtle_classic.py
==============================
Research benchmark: the original Turtle Trading rules vs. the production strategy.

Turtle rules (original 1983 rules; the Groww article omits most numbers):
  - N = 20-day ATR (Wilder). Unit = floor(1% of equity / N) shares.
  - System 1: enter on Close > 20-day high; skip if the previous S1 breakout in that stock would
    have been a winner, unless it is also a 55-day breakout (failsafe). Exit on Close < 10-day low.
  - System 2: enter on Close > 55-day high (no skip rule). Exit on Close < 20-day low.
  - Stop: 2N below the latest fill; every add raises the stop for the whole position.
  - Pyramiding: +1 unit each time Close >= last fill + 0.5N, max 4 units per stock.
  - Limits: 6 units per sector ("closely correlated"), 12 units total (one direction).

Forced adaptations for NSE cash delivery (CNC): long only, no leverage (cash caps every buy).
Kept from production for a like-for-like universe: Nifty 500, price >= ₹100, 20D avg volume >= 50,000.
Same execution convention as the app: signals on Day T close, fills at Day T+1 open.
Same-day candidates are filled strongest breakout first (Turtles had no ranking rule).

Each horizon is a 3-run ensemble (DP charge -0.5 / 0 / +0.5) with Zerodha charges, pre-tax.
"""

from __future__ import annotations

import dataclasses
import statistics
import sys
from pathlib import Path
from typing import Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts.backtest import PortfolioBacktester
from src.charges import buy_cost_multiplier, delivery_charges
from src.config import load_config
from src.formatting import rs

END = "2026-12-11"
HORIZONS = [
    ("2026 YTD", "2026-01-01"),
    ("Last 12M", "2025-12-11"),
    ("Last 2Y", "2024-12-11"),
    ("Last 5Y", "2021-12-11"),
]
DP_DELTAS = (-0.5, 0.0, 0.5)
SYSTEMS = {1: (20, 10), 2: (55, 20)}  # system -> (entry channel, exit channel)


def add_turtle_columns(df: pd.DataFrame) -> pd.DataFrame:
    """N and Donchian channels of the PREVIOUS bars (no lookahead)."""
    prev_close = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()], axis=1).max(axis=1)
    out = df.copy()
    out["N"] = tr.ewm(alpha=1 / 20, min_periods=20, adjust=False).mean()
    for n in (20, 55):
        out[f"t_hi{n}"] = df["high"].rolling(n).max().shift(1)
    for n in (10, 20):
        out[f"t_lo{n}"] = df["low"].rolling(n).min().shift(1)
    out["t_vol20"] = df["volume"].rolling(20).mean()
    return out


def run_turtle(
    dfs: Dict[str, pd.DataFrame],
    sectors: Dict[str, str],
    system: int,
    capital: float,
    start: str,
    end: str,
    charges_cfg=None,
    min_price: float = 100.0,
    min_volume: float = 50000,
) -> dict:
    entry_n, exit_n = SYSTEMS[system]
    start_dt, end_dt = pd.Timestamp(start), pd.Timestamp(end)
    # sym -> {date: row tuple}; rows before `start` are kept so channels/phantoms are warm
    bars = {s: {r.dt: r for r in d.itertuples(index=False)} for s, d in dfs.items()}
    dates = sorted({dt for d in dfs.values() for dt in d["dt"] if dt <= end_dt})

    cash = capital
    pos: Dict[str, dict] = {}
    phantom: Dict[str, dict] = {}  # S1 skip rule: hypothetical last breakout trade per stock
    last_win: Dict[str, Optional[bool]] = {}
    exits, adds, entries = set(), set(), []
    trades, curve = [], []

    buy_mult = buy_cost_multiplier(charges_cfg)

    def fee(value: float, side: str) -> float:
        return delivery_charges(value, side, charges_cfg).total if charges_cfg else 0.0

    for dt in dates:
        live = dt >= start_dt
        if live:
            # 1. exits at open
            for s in exits:
                b = bars[s].get(dt)
                if b is None or s not in pos:
                    continue
                p = pos.pop(s)
                val = p["qty"] * b.open
                cost = val - fee(val, "sell")
                cash += cost
                trades.append({"pnl": cost - p["cost"], "days": (dt - p["entry_dt"]).days})
            exits.clear()

            equity = cash + sum(p["qty"] * bars[s][dt].open for s, p in pos.items() if dt in bars[s])
            units_total = sum(p["units"] for p in pos.values())

            def buy(b, qty: int) -> int:
                nonlocal cash
                qty = min(qty, int(cash // (b.open * buy_mult)))
                if qty <= 0:
                    return 0
                val = qty * b.open
                cash -= val + fee(val, "buy")
                return qty

            # 2. pyramid adds at open (before new entries)
            for s in adds:
                b, p = bars[s].get(dt), pos.get(s)
                if b is None or p is None or p["units"] >= 4 or units_total >= 12:
                    continue
                if sum(q["units"] for k, q in pos.items() if sectors.get(k) == sectors.get(s)) >= 6:
                    continue
                q = buy(b, p["unit_qty"])
                if q:
                    p["qty"] += q
                    p["cost"] += q * b.open + fee(q * b.open, "buy")
                    p["units"] += 1
                    p["last_fill"] = b.open
                    p["stop"] = b.open - 2 * p["N"]
                    units_total += 1
            adds.clear()

            # 3. new entries at open
            for s in [e[0] for e in sorted(entries, key=lambda x: -x[1])]:
                b = bars[s].get(dt)
                if b is None or s in pos or units_total >= 12:
                    continue
                if sum(q["units"] for k, q in pos.items() if sectors.get(k) == sectors.get(s)) >= 6:
                    continue
                n = b.N
                unit_qty = int(equity * 0.01 // n) if n > 0 else 0
                q = buy(b, unit_qty)
                if q:
                    pos[s] = {"qty": q, "cost": q * b.open + fee(q * b.open, "buy"), "units": 1, "unit_qty": unit_qty,
                              "N": n, "last_fill": b.open, "stop": b.open - 2 * n, "entry_dt": dt}
                    units_total += 1
            entries = []

        # 4. signals on today's close
        for s, bm in bars.items():
            b = bm.get(dt)
            if b is None or not (b.N > 0) or np.isnan(b.t_hi55):
                continue
            breakout = b.close > getattr(b, f"t_hi{entry_n}")
            if system == 1:
                ph = phantom.get(s)
                if ph and (b.close < ph["stop"] or b.close < b.t_lo10):
                    last_win[s] = b.close > ph["entry"]
                    phantom.pop(s)
                allowed = breakout and (not last_win.get(s) or b.close > b.t_hi55)
                if breakout and s not in phantom:
                    phantom[s] = {"entry": b.close, "stop": b.close - 2 * b.N}
            else:
                allowed = breakout
            if not live:
                continue
            p = pos.get(s)
            if p:
                if b.close < p["stop"] or b.close < getattr(b, f"t_lo{exit_n}"):
                    exits.add(s)
                elif p["units"] < 4 and b.close >= p["last_fill"] + 0.5 * p["N"]:
                    adds.add(s)
            elif allowed and b.close >= min_price and b.t_vol20 >= min_volume:
                hi = getattr(b, f"t_hi{entry_n}")
                entries.append((s, (b.close - hi) / hi))

        if live:
            mtm = cash + sum(p["qty"] * bars[s][dt].close if dt in bars[s] else p["cost"] for s, p in pos.items())
            curve.append((dt, mtm, cash))

    eq = pd.Series([c[1] for c in curve], index=[c[0] for c in curve])
    dd = ((eq - eq.cummax()) / eq.cummax() * 100).min()
    wins = [t["pnl"] for t in trades if t["pnl"] > 0]
    losses = [-t["pnl"] for t in trades if t["pnl"] <= 0]
    util = np.mean([(m - c) / m * 100 for _, m, c in curve])
    return {
        "ending_equity": float(eq.iloc[-1]),
        "cagr_pct": ((eq.iloc[-1] / capital) ** (252 / len(eq)) - 1) * 100,
        "max_drawdown_pct": float(dd),
        "profit_factor": sum(wins) / sum(losses) if losses else 999.0,
        "win_rate": len(wins) / len(trades) * 100 if trades else 0.0,
        "total_trades": len(trades),
        "avg_holding_days": float(np.mean([t["days"] for t in trades])) if trades else 0.0,
        "avg_margin_util_pct": float(util),
    }


def make_prod_bt(cfg, start: str, charges) -> PortfolioBacktester:
    s, c, f = cfg.strategy, cfg.capital, cfg.filters
    return PortfolioBacktester(
        initial_capital=c.total_capital, position_size=c.position_size, max_positions=c.max_positions,
        max_per_sector=c.max_per_sector, within_52w_pct=f.within_52w_high_pct, entry_len=s.entry_len,
        exit_len=s.exit_len, use_market_regime=cfg.market_regime.enabled, index_ema_len=cfg.market_regime.ema_len,
        max_loss_pct=s.max_loss_stop_pct, sizing_mode=c.sizing_mode, risk_per_trade_pct=c.risk_per_trade_pct,
        max_position_size_pct=c.max_position_size_pct, use_stage_2=f.stage_2_trend_enabled,
        min_stock_price=f.min_stock_price, max_stock_price=f.max_stock_price, min_avg_volume=f.min_20d_avg_volume,
        exit_on_stage2_break=s.exit_on_stage2_break, profit_lock_threshold_pct=s.profit_lock_threshold_pct,
        profit_lock_ema_len=s.profit_lock_ema_len, partial_tp_enabled=s.partial_tp_enabled,
        partial_tp_threshold_pct=s.partial_tp_threshold_pct, partial_tp_fraction=s.partial_tp_fraction,
        max_loss_holding_days=s.max_loss_holding_days, universe_csv=cfg.files.universe_csv,
        start_date=start, end_date=END, charges_cfg=charges,
    )


def main() -> None:
    cfg = load_config()
    loader = make_prod_bt(cfg, HORIZONS[-1][1], cfg.charges)
    dfs = loader.load_universe_data()
    tdfs = {s: add_turtle_columns(d) for s, d in dfs.items()}
    cap = cfg.capital.total_capital
    print(f"Loaded {len(dfs)} stocks. Capital {rs(cap)}, Zerodha charges on, pre-tax.\n", flush=True)

    rows = []
    for h_name, start in HORIZONS:
        for v_name in ("Production", "Turtle S1 (20/10)", "Turtle S2 (55/20)"):
            runs = []
            for d in DP_DELTAS:
                ch = dataclasses.replace(cfg.charges, dp_charge_per_sell=cfg.charges.dp_charge_per_sell + d)
                if v_name == "Production":
                    runs.append(make_prod_bt(cfg, start, ch).run(dfs))
                else:
                    runs.append(run_turtle(tdfs, loader.symbol_industry_map, int(v_name[8]), cap, start, END, ch,
                                           cfg.filters.min_stock_price, cfg.filters.min_20d_avg_volume))
            med = statistics.median(r["ending_equity"] for r in runs)
            mid = runs[1]
            rows.append({
                "Horizon": h_name, "Variant": v_name, "Median end": rs(med),
                "Range": f"{rs(min(r['ending_equity'] for r in runs))}–{rs(max(r['ending_equity'] for r in runs))}",
                "Median ret": f"{(med / cap - 1) * 100:+.1f}%", "CAGR": f"{mid['cagr_pct']:.1f}%",
                "Max DD": f"{statistics.median(r['max_drawdown_pct'] for r in runs):.1f}%",
                "PF": f"{mid['profit_factor']:.2f}", "WR": f"{mid['win_rate']:.1f}%", "Trades": mid["total_trades"],
                "Hold": f"{mid['avg_holding_days']:.0f}d", "Util": f"{mid['avg_margin_util_pct']:.0f}%",
            })
            print(f"  {h_name:<9} {v_name:<18} median {rs(med):>12} | DD {rows[-1]['Max DD']}", flush=True)

    print()
    print(tabulate(rows, headers="keys", tablefmt="github"))


if __name__ == "__main__":
    main()
