"""
scripts/test_min_price_1000.py
=============================
Benchmarking the Turtle System 2 Trend-Following Strategy:
Baseline (min_stock_price >= ₹100) vs. High-Price Stocks Only (min_stock_price >= ₹1,000)
across 4 horizons using cached Nifty 500 daily candles:
  - 2026 YTD (2026-01-01 to 2026-11-26)
  - Last 12 Months (2025-11-26 to 2026-11-26)
  - Last 2 Years (2024-11-26 to 2026-11-26)
  - Last 5 Years (2021-11-26 to 2026-11-26)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from tabulate import tabulate

from src.config import load_config
from scripts.backtest import PortfolioBacktester

HORIZONS = [
    ("2026 YTD", "2026-01-01", "2026-11-26"),
    ("Last 12M", "2025-11-26", "2026-11-26"),
    ("Last 2Y", "2024-11-26", "2026-11-26"),
    ("Last 5Y", "2021-11-26", "2026-11-26"),
]

VARIANTS = [
    ("Baseline (>=₹100)", 100.0),
    ("Above ₹1000", 1000.0),
]


def run_benchmark() -> None:
    cfg = load_config()

    print("=" * 78)
    print("  NIFTY 500 BACKTEST: BASELINE (>= ₹100) vs. STOCKS ABOVE ₹1,000")
    print("=" * 78)
    print(
        f"Capital: ₹{cfg.capital.total_capital:,.0f} | Max Pos: {cfg.capital.max_positions} | "
        f"Risk/Trade: {cfg.capital.risk_per_trade_pct}% | Max Pos Cap: {cfg.capital.max_position_size_pct}% "
        f"(₹{cfg.capital.total_capital * cfg.capital.max_position_size_pct / 100:,.0f})"
    )

    loader = PortfolioBacktester(
        entry_len=cfg.strategy.entry_len,
        exit_len=cfg.strategy.exit_len,
        universe_csv=cfg.files.universe_csv,
    )
    dfs = loader.load_universe_data()
    print(f"Loaded {len(dfs)} stocks from {cfg.files.universe_csv}.\n", flush=True)

    # Universe price distribution snapshot on latest bar
    latest_closes = [float(df["close"].iloc[-1]) for sym, df in dfs.items() if sym != "__NIFTY500__" and not df.empty]
    above_100 = sum(1 for c in latest_closes if c >= 100.0)
    above_1000 = sum(1 for c in latest_closes if c >= 1000.0)
    above_30000 = sum(1 for c in latest_closes if c > cfg.capital.total_capital * cfg.capital.max_position_size_pct / 100.0)
    print(
        f"Latest Universe Snapshot ({len(latest_closes)} stocks): "
        f">= ₹100: {above_100} | >= ₹1,000: {above_1000} ({above_1000 / len(latest_closes) * 100:.1f}%) | "
        f"> 15% Slot Cap (₹{cfg.capital.total_capital * cfg.capital.max_position_size_pct / 100:,.0f}): {above_30000}\n",
        flush=True,
    )

    results = []

    for h_name, start, end in HORIZONS:
        print(f"--- Horizon: {h_name} ({start} to {end}) ---", flush=True)
        for v_name, min_px in VARIANTS:
            bt = PortfolioBacktester(
                initial_capital=cfg.capital.total_capital,
                position_size=cfg.capital.position_size,
                max_positions=cfg.capital.max_positions,
                max_per_sector=cfg.capital.max_per_sector,
                within_52w_pct=cfg.filters.within_52w_high_pct,
                entry_len=cfg.strategy.entry_len,
                exit_len=cfg.strategy.exit_len,
                use_market_regime=cfg.market_regime.enabled,
                index_ema_len=cfg.market_regime.ema_len,
                max_loss_pct=cfg.strategy.max_loss_stop_pct,
                sizing_mode=cfg.capital.sizing_mode,
                risk_per_trade_pct=cfg.capital.risk_per_trade_pct,
                max_position_size_pct=cfg.capital.max_position_size_pct,
                use_stage_2=cfg.filters.stage_2_trend_enabled,
                min_stock_price=min_px,
                max_stock_price=cfg.filters.max_stock_price,
                exit_on_stage2_break=cfg.strategy.exit_on_stage2_break,
                profit_lock_threshold_pct=cfg.strategy.profit_lock_threshold_pct,
                profit_lock_ema_len=cfg.strategy.profit_lock_ema_len,
                partial_tp_enabled=cfg.strategy.partial_tp_enabled,
                partial_tp_threshold_pct=cfg.strategy.partial_tp_threshold_pct,
                partial_tp_fraction=cfg.strategy.partial_tp_fraction,
                max_loss_holding_days=cfg.strategy.max_loss_holding_days,
                start_date=start,
                end_date=end,
                universe_csv=cfg.files.universe_csv,
            )
            res = bt.run(dfs)
            wl_ratio = abs(res["avg_win_pct"] / res["avg_loss_pct"]) if res["avg_loss_pct"] != 0 else 0.0

            row = {
                "Variant": v_name,
                "Horizon": h_name,
                "Ending Equity": f"₹{res['ending_equity']:,.2f}",
                "Net Profit": f"₹{res['net_profit']:+,.2f}",
                "Total Return %": f"{res['total_return_pct']:+.2f}%",
                "CAGR %": f"{res.get('cagr_pct', 0.0):.2f}%",
                "Max DD %": f"{res['max_drawdown_pct']:.2f}%",
                "Profit Factor": f"{res['profit_factor']:.2f}",
                "Sharpe": f"{res.get('sharpe_ratio', 0.0):.2f}",
                "Sortino": f"{res.get('sortino_ratio', 0.0):.2f}",
                "Calmar": f"{res.get('calmar_ratio', 0.0):.2f}",
                "Trades": res["total_trades"],
                "Win Rate %": f"{res.get('win_rate', 0.0):.1f}%",
                "W/L Ratio": f"{wl_ratio:.2f}x",
                "Avg Win %": f"{res.get('avg_win_pct', 0.0):+.2f}%",
                "Avg Loss %": f"{res.get('avg_loss_pct', 0.0):.2f}%",
                "Avg Hold": f"{res.get('avg_holding_days', 0.0):.1f}d",
                "Avg Util %": f"{res.get('avg_margin_util_pct', 0.0):.1f}%",
            }
            results.append(row)

            print(
                f"  [{v_name:<18}] Eq: ₹{res['ending_equity']:>10,.0f} | "
                f"Ret: {res['total_return_pct']:>+7.2f}% | CAGR: {res.get('cagr_pct', 0.0):>5.2f}% | "
                f"DD: {res['max_drawdown_pct']:>6.2f}% | PF: {res['profit_factor']:>4.2f} | "
                f"Sharpe: {res.get('sharpe_ratio', 0.0):>4.2f} | Trades: {res['total_trades']:>3} "
                f"(WR: {res.get('win_rate', 0.0):>4.1f}%) | Util: {res.get('avg_margin_util_pct', 0.0):>4.1f}%",
                flush=True,
            )

    df_res = pd.DataFrame(results)
    out_csv = "data/cache/min_price_1000_comparison.csv"
    df_res.to_csv(out_csv, index=False)
    print(f"\nSaved full comparison table to {out_csv}\n")
    print(tabulate(df_res, headers="keys", tablefmt="grid", showindex=False))


if __name__ == "__main__":
    run_benchmark()
