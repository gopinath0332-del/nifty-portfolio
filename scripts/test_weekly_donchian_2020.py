"""
scripts/test_weekly_donchian_2020.py
====================================
Fetches native Weekly (interval="week") and Daily (interval="day") candles
directly from Zerodha Kite Connect (no daily-to-weekly stitching) and
backtests from 2020-01-01 to Present:

  1. Daily Baseline (50/20 Donchian, daily indicators)
  2. Weekly Donchian (22/20, all indicators on native weekly timeframe)
  3. Weekly Donchian (5/5, all indicators on native weekly timeframe)

All strategies use identical portfolio & risk rules from config/settings.yaml:
  - Capital: ₹2,00,000 | Risk/Trade: 1.25% | Max Position: 15% | Max Slots: 10 | Max/Sector: 3
  - 52W High Filter: Within 10% | Stage 2: Close > 50 EMA > 200 SMA | Min Price: ₹100
  - Market Regime: Nifty 500 >= 50 EMA
  - Exits: -8% Hard Stop | 20-bar Tenure Loss Cut | +25% Profit Lock (< 20 EMA) |
           Stage 2 Breakdown (< 50 EMA) | Donchian Low Fallback | Partial TP Disabled
"""

from __future__ import annotations

import argparse
import glob
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from kiteconnect import KiteConnect
from tabulate import tabulate

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.backtest import PortfolioBacktester, SimTrade
from src.config import AppConfig, load_config
from src.indicators import compute_indicators
from src.kite_client import get_kite_client
from src.universe import UniverseManager


def fetch_chunked_candles(
    kite: KiteConnect,
    token: int,
    start_dt: datetime,
    end_dt: datetime,
    interval: str,
    chunk_days: int = 1800,
) -> List[dict]:
    """Fetch historical candles in <2000-day chunks as required by Kite Connect."""
    all_records: List[dict] = []
    cur_start = start_dt

    while cur_start <= end_dt:
        cur_end = min(cur_start + timedelta(days=chunk_days), end_dt)
        # Align weekly chunk end to Sunday so Monday-aligned weeks never split
        if interval == "week" and cur_end < end_dt:
            days_to_sunday = (6 - cur_end.weekday()) % 7
            if cur_start + timedelta(days=chunk_days + days_to_sunday) - cur_start <= timedelta(days=1950):
                cur_end = min(cur_end + timedelta(days=days_to_sunday), end_dt)

        for attempt in range(1, 4):
            try:
                time.sleep(0.35)
                recs = kite.historical_data(
                    instrument_token=token,
                    from_date=cur_start.strftime("%Y-%m-%d"),
                    to_date=cur_end.strftime("%Y-%m-%d"),
                    interval=interval,
                    continuous=False,
                    oi=False,
                )
                if recs:
                    all_records.extend(recs)
                break
            except Exception as e:
                err_msg = str(e)
                if "Too many requests" in err_msg or "429" in err_msg:
                    time.sleep(1.5 * attempt)
                elif attempt == 3:
                    raise
                else:
                    time.sleep(0.8 * attempt)

        cur_start = cur_end + timedelta(days=1)

    return all_records


def records_to_df(records: List[dict]) -> pd.DataFrame:
    """Convert Kite historical_data records into a deduplicated, sorted OHLCV DataFrame."""
    df = pd.DataFrame(records)
    cols = [c for c in ["date", "open", "high", "low", "close", "volume"] if c in df.columns]
    df = df[cols].copy()
    df["_dt_key"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
    df = df.drop_duplicates(subset=["_dt_key"], keep="last").sort_values("_dt_key").drop(columns=["_dt_key"]).reset_index(drop=True)
    return df


def fetch_exchange_data(cfg: AppConfig, kite: KiteConnect) -> None:
    """Fetch fresh native weekly (2016-present) and daily (2019-present) candles from Kite."""
    um = UniverseManager(cfg, kite)
    universe = um.get_stocks_with_tokens(refresh_cache=False)
    print(f"Loaded {len(universe)} Nifty 500 stocks with mapped instrument tokens.")

    now = datetime.now()
    weekly_start = datetime(2016, 1, 4)  # Monday; gives full 200-week SMA warmup by 2020-01-01
    daily_start = datetime(2019, 1, 1)   # Gives full 200-day SMA & 52W warmup by 2020-01-01

    weekly_dir = Path("data/cache/weekly_candles")
    daily_dir = Path("data/cache/daily_candles")
    weekly_dir.mkdir(parents=True, exist_ok=True)
    daily_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch Nifty 500 Index (Weekly & Daily)
    idx_token = cfg.market_regime.index_token
    print(f"\nFetching NIFTY 500 Index (token={idx_token}) native weekly & daily candles from Kite...")
    idx_w = fetch_chunked_candles(kite, idx_token, weekly_start, now, interval="week")
    if idx_w:
        df_iw = records_to_df(idx_w)
        df_iw.to_csv("data/cache/NIFTY500_INDEX_weekly.csv", index=False)
        print(f"  [Index Weekly] {len(df_iw)} bars ({df_iw['date'].iloc[0]} -> {df_iw['date'].iloc[-1]})")

    idx_d = fetch_chunked_candles(kite, idx_token, daily_start, now, interval="day")
    if idx_d:
        df_id = records_to_df(idx_d)
        df_id.to_csv("data/cache/NIFTY500_INDEX.csv", index=False)
        print(f"  [Index Daily]  {len(df_id)} bars ({df_id['date'].iloc[0]} -> {df_id['date'].iloc[-1]})")

    # 2. Fetch all Nifty 500 stocks
    total = len(universe)
    w_ok = 0
    d_ok = 0
    errors = 0
    t0 = time.time()

    print(f"\nFetching native weekly & daily candles for {total} stocks from Zerodha Kite...")
    for idx, stock in enumerate(universe, 1):
        sym = stock.symbol
        token = stock.instrument_token
        if not token:
            continue

        try:
            w_recs = fetch_chunked_candles(kite, token, weekly_start, now, interval="week")
            if w_recs:
                records_to_df(w_recs).to_csv(weekly_dir / f"{sym}_{token}.csv", index=False)
                w_ok += 1

            d_recs = fetch_chunked_candles(kite, token, daily_start, now, interval="day")
            if d_recs:
                records_to_df(d_recs).to_csv(daily_dir / f"{sym}_{token}.csv", index=False)
                d_ok += 1
        except Exception as e:
            errors += 1
            print(f"  [{idx}/{total}] Error fetching {sym}: {e}")

        if idx % 25 == 0 or idx == total:
            elapsed = time.time() - t0
            eta = (elapsed / idx) * (total - idx)
            print(f"  [{idx}/{total}] Weekly={w_ok}, Daily={d_ok}, Errors={errors} | Elapsed={elapsed:.0f}s | ETA={eta:.0f}s")

    print(f"Exchange fetch complete in {time.time() - t0:.1f}s (Weekly={w_ok}/{total}, Daily={d_ok}/{total}, Errors={errors}).\n")


class WeeklyPortfolioBacktester(PortfolioBacktester):
    """
    Runs the exact same strategy rules as PortfolioBacktester, but natively
    on weekly candles (interval="week") with weekly indicators (52w high,
    20w avg volume, 20w/50w EMA, 200w SMA, 50w EMA index regime) and
    proper 52-weeks/year annualization for CAGR, Sharpe, and Sortino.
    """

    def load_weekly_universe_data(
        self,
        cache_dir: str = "data/cache/weekly_candles",
        symbols: Optional[List[str]] = None,
    ) -> Dict[str, pd.DataFrame]:
        files = glob.glob(os.path.join(cache_dir, "*.csv"))
        stock_dfs: Dict[str, pd.DataFrame] = {}
        filter_symbols = set(symbols) if symbols is not None else self.allowed_symbols

        for f in files:
            try:
                base = os.path.basename(f)
                sym = base.split("_")[0]
                if filter_symbols is not None and sym not in filter_symbols:
                    continue

                df = pd.read_csv(f)
                if len(df) < max(self.entry_len, self.exit_len) + 5:
                    continue

                df["dt"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
                df = df.sort_values("dt").drop_duplicates(subset=["dt"], keep="last").reset_index(drop=True)

                df = compute_indicators(
                    df,
                    entry_len=self.entry_len,
                    exit_len=self.exit_len,
                    lookback_52w=52,
                    atr_len=14,
                )
                stock_dfs[sym] = df
            except Exception:
                continue

        return stock_dfs

    def run_weekly(self, stock_dfs: Dict[str, pd.DataFrame], index_csv: str = "data/cache/NIFTY500_INDEX_weekly.csv") -> Dict:
        """Run bar-by-bar weekly chronological portfolio simulation."""
        all_dates = set()
        for df in stock_dfs.values():
            all_dates.update(df["dt"])

        sorted_dates = sorted(list(all_dates))
        if self.start_date:
            sorted_dates = [d for d in sorted_dates if d >= self.start_date]
        if self.end_date:
            sorted_dates = [d for d in sorted_dates if d <= self.end_date]

        if not sorted_dates:
            raise ValueError("No weekly dates found in the specified backtest range.")

        # Load Nifty 500 Weekly Index for Market Regime Filter (Close >= 50-Week EMA)
        index_regime_map: Dict[pd.Timestamp, bool] = {}
        if os.path.exists(index_csv) and self.use_market_regime:
            df_idx = pd.read_csv(index_csv)
            df_idx["dt"] = pd.to_datetime(df_idx["date"]).dt.tz_localize(None).dt.normalize()
            df_idx = df_idx.sort_values("dt").drop_duplicates(subset=["dt"], keep="last").reset_index(drop=True)
            df_idx["ema_50"] = df_idx["close"].ewm(span=self.index_ema_len, adjust=False).mean()
            for _, r in df_idx.iterrows():
                index_regime_map[r["dt"]] = bool(r["close"] >= r["ema_50"])

        stock_date_maps = {sym: df.set_index("dt") for sym, df in stock_dfs.items()}

        cash = self.initial_capital
        positions: Dict[str, dict] = {}
        closed_trades: List[SimTrade] = []
        equity_curve: List[Tuple[pd.Timestamp, float, float, int]] = []

        pending_exits: Dict[str, str] = {}
        pending_partials: Dict[str, float] = {}
        pending_entries: List[Tuple[str, float, float, float]] = []

        for current_idx, current_dt in enumerate(sorted_dates):
            date_str = current_dt.strftime("%Y-%m-%d")

            # Step A: Execute PENDING EXITS at this week's OPEN
            for sym, reason in list(pending_exits.items()):
                if sym in positions and sym in stock_date_maps:
                    stk_map = stock_date_maps[sym]
                    if current_dt in stk_map.index:
                        row = stk_map.loc[current_dt]
                        open_px = float(row["open"])
                        pos = positions.pop(sym)
                        rem_exit_val = open_px * pos["qty"]
                        total_exit_val = rem_exit_val + pos.get("partial_exit_val", 0.0)
                        orig_invested = pos.get("orig_invested", pos["invested"])
                        pnl = total_exit_val - orig_invested
                        pnl_pct = (pnl / orig_invested) * 100.0 if orig_invested > 0 else 0.0
                        holding_days = (current_dt - pos["entry_dt"]).days

                        peak_h = max(pos.get("peak_high", pos["entry_price"]), open_px)
                        trough_l = min(pos.get("trough_low", pos["entry_price"]), open_px)
                        mfe_pct = ((peak_h - pos["entry_price"]) / pos["entry_price"]) * 100.0
                        mae_pct = ((trough_l - pos["entry_price"]) / pos["entry_price"]) * 100.0
                        orig_qty = pos.get("orig_qty", pos["qty"])
                        mfe_pnl = (peak_h - pos["entry_price"]) * orig_qty
                        mae_pnl = (trough_l - pos["entry_price"]) * orig_qty
                        capture_ratio = (pnl / mfe_pnl * 100.0) if mfe_pnl > 0 and pnl > 0 else 0.0

                        cash += rem_exit_val
                        closed_trades.append(
                            SimTrade(
                                symbol=sym,
                                entry_date=pos["entry_date"],
                                exit_date=date_str,
                                entry_price=pos["entry_price"],
                                exit_price=open_px,
                                quantity=orig_qty,
                                invested=orig_invested,
                                exit_val=total_exit_val,
                                pnl=pnl,
                                pnl_pct=pnl_pct,
                                holding_days=holding_days,
                                exit_reason=reason,
                                remaining_margin=round(pos.get("remaining_margin", 0.0), 2),
                                mfe_pct=round(mfe_pct, 2),
                                mae_pct=round(mae_pct, 2),
                                mfe_pnl=round(mfe_pnl, 2),
                                mae_pnl=round(mae_pnl, 2),
                                capture_ratio=round(capture_ratio, 1),
                            )
                        )
            pending_exits.clear()

            # Step A2: Execute PENDING PARTIAL PROFIT-TAKES at this week's OPEN
            for sym, frac in list(pending_partials.items()):
                if sym in positions and sym in stock_date_maps:
                    pos = positions[sym]
                    if not pos.get("partial_taken", False) and pos["qty"] >= 2:
                        stk_map = stock_date_maps[sym]
                        if current_dt in stk_map.index:
                            open_px = float(stk_map.loc[current_dt]["open"])
                            trim_qty = int(pos["qty"] * frac)
                            if 0 < trim_qty < pos["qty"]:
                                trim_val = trim_qty * open_px
                                cash += trim_val
                                pos["qty"] -= trim_qty
                                pos["invested"] = pos["qty"] * pos["entry_price"]
                                pos["partial_exit_val"] = pos.get("partial_exit_val", 0.0) + trim_val
                                pos["partial_taken"] = True
            pending_partials.clear()

            # Step B: Execute PENDING ENTRIES at this week's OPEN
            open_pos_val = sum(
                float(stock_date_maps[s].loc[current_dt]["open"]) * p["qty"]
                for s, p in positions.items()
                if s in stock_date_maps and current_dt in stock_date_maps[s].index
            )
            current_equity = cash + open_pos_val

            available_slots = self.max_positions - len(positions)
            for entry_item in pending_entries:
                if available_slots <= 0:
                    break
                sym = entry_item[0]
                low_exit_prev = entry_item[3] if len(entry_item) > 3 else 0.0

                if sym in positions or sym not in stock_date_maps:
                    continue

                sec = self.symbol_industry_map.get(sym, "Unknown")
                if self.max_per_sector > 0:
                    sec_count = sum(1 for p in positions.values() if p.get("industry") == sec)
                    if sec_count >= self.max_per_sector:
                        continue

                stk_map = stock_date_maps[sym]
                if current_dt in stk_map.index:
                    row = stk_map.loc[current_dt]
                    open_px = float(row["open"])
                    if open_px <= 0:
                        continue

                    if self.sizing_mode == "risk_pct":
                        hard_stop_px = open_px * (1.0 - self.max_loss_pct / 100.0)
                        stop_px = max(low_exit_prev, hard_stop_px)
                        risk_per_share = max(open_px - stop_px, open_px * 0.02)
                        risk_budget = current_equity * (self.risk_per_trade_pct / 100.0)
                        qty = int(risk_budget // risk_per_share)

                        max_alloc = current_equity * (self.max_position_size_pct / 100.0)
                        qty = min(qty, int(max_alloc // open_px))
                        qty = min(qty, int(cash // open_px))
                    else:
                        qty = int(self.position_size // open_px)

                    if qty <= 0:
                        continue

                    invested = qty * open_px
                    if cash >= invested:
                        cash -= invested
                        positions[sym] = {
                            "qty": qty,
                            "orig_qty": qty,
                            "entry_price": open_px,
                            "entry_date": date_str,
                            "entry_dt": current_dt,
                            "entry_trading_idx": current_idx,
                            "invested": invested,
                            "orig_invested": invested,
                            "partial_exit_val": 0.0,
                            "partial_taken": False,
                            "remaining_margin": cash,
                            "industry": sec,
                            "peak_high": open_px,
                            "trough_low": open_px,
                        }
                        available_slots -= 1
            pending_entries.clear()

            # Step C: Evaluate THIS WEEK'S SIGNALS on Weekly CLOSE
            is_market_bullish = True
            if self.use_market_regime and index_regime_map:
                is_market_bullish = index_regime_map.get(current_dt, True)

            todays_candidates = []
            for sym, df_map in stock_date_maps.items():
                if current_dt not in df_map.index:
                    continue

                row = df_map.loc[current_dt]
                close = float(row["close"])
                high_entry_prev = float(row.get(f"high_{self.entry_len}_prev", 0))
                low_exit_prev = float(row.get(f"low_{self.exit_len}_prev", 0))
                dist_52w = float(row.get("dist_52w_high_pct", -999))
                rvol = float(row.get("rvol", 1.0))
                is_stage_2 = bool(row.get("is_stage_2", False))

                if sym in positions:
                    entry_px = positions[sym]["entry_price"]
                    unrealized_pnl_pct = ((close - entry_px) / entry_px) * 100.0
                    ema_20 = float(row.get("ema_20", 0))
                    ema_50 = float(row.get("ema_50", 0))
                    bars_held = current_idx - positions[sym].get("entry_trading_idx", current_idx)

                    if self.max_loss_pct > 0 and close <= entry_px * (1.0 - self.max_loss_pct / 100.0):
                        pending_exits[sym] = f"Hard Stop (-{self.max_loss_pct:.0f}%)"
                    elif self.max_loss_holding_days > 0 and bars_held >= self.max_loss_holding_days and unrealized_pnl_pct < 0:
                        pending_exits[sym] = f"Tenure Loss Cut ({bars_held}w held, P&L {unrealized_pnl_pct:.1f}%)"
                    elif self.profit_lock_threshold_pct > 0 and unrealized_pnl_pct >= self.profit_lock_threshold_pct and ema_20 > 0 and close < ema_20:
                        pending_exits[sym] = f"Profit Lock (+{unrealized_pnl_pct:.1f}% & Close < {self.profit_lock_ema_len}W EMA)"
                    elif self.exit_on_stage2_break and ema_50 > 0 and close < ema_50:
                        pending_exits[sym] = "Stage 2 Breakdown (Close < 50W EMA)"
                    elif close < low_exit_prev:
                        pending_exits[sym] = f"{self.exit_len}-Week Low Breakdown"
                    elif (
                        self.partial_tp_enabled
                        and not positions[sym].get("partial_taken", False)
                        and unrealized_pnl_pct >= self.partial_tp_threshold_pct
                        and positions[sym]["qty"] >= 2
                    ):
                        pending_partials[sym] = self.partial_tp_fraction

                elif is_market_bullish:
                    is_breakout = close > high_entry_prev
                    passes_52w = dist_52w >= -self.within_52w_pct
                    passes_max_px = True if self.max_stock_price is None else (close <= self.max_stock_price)
                    is_liquid = close >= self.min_stock_price and passes_max_px and float(row.get("vol_sma_20", 0)) >= 50000
                    passes_stage2 = is_stage_2 if self.use_stage_2 else True

                    if is_breakout and passes_52w and is_liquid and passes_stage2 and high_entry_prev > 0:
                        breakout_pct = ((close - high_entry_prev) / high_entry_prev) * 100.0
                        score = breakout_pct * max(rvol, 0.1)
                        todays_candidates.append((sym, close, score, low_exit_prev))

            todays_candidates.sort(key=lambda x: x[2], reverse=True)
            pending_entries = todays_candidates

            # Step D: Mark-to-Market Portfolio Equity at Weekly Close
            open_pos_value = 0.0
            for sym, pos in positions.items():
                if sym in stock_date_maps and current_dt in stock_date_maps[sym].index:
                    row_stk = stock_date_maps[sym].loc[current_dt]
                    pos["peak_high"] = max(pos.get("peak_high", pos["entry_price"]), float(row_stk["high"]))
                    pos["trough_low"] = min(pos.get("trough_low", pos["entry_price"]), float(row_stk["low"]))
                    c = float(row_stk["close"])
                    open_pos_value += c * pos["qty"]
                else:
                    open_pos_value += pos["invested"]

            total_equity = cash + open_pos_value
            equity_curve.append((current_dt, total_equity, cash, len(positions)))

        # Final Summary & Statistics (52 weeks/year annualization)
        df_eq = pd.DataFrame(equity_curve, columns=["date", "equity", "cash", "positions"]).set_index("date")
        df_eq["peak"] = df_eq["equity"].cummax()
        df_eq["drawdown"] = (df_eq["equity"] - df_eq["peak"]) / df_eq["peak"] * 100.0

        ending_equity = float(df_eq["equity"].iloc[-1])
        total_return_pct = ((ending_equity - self.initial_capital) / self.initial_capital) * 100.0
        max_drawdown_pct = float(df_eq["drawdown"].min())
        max_drawdown_amount = float((df_eq["peak"] - df_eq["equity"]).max())

        weekly_returns = df_eq["equity"].pct_change().dropna()
        rf_weekly = (1.0 + 0.065) ** (1.0 / 52.0) - 1.0
        excess = weekly_returns - rf_weekly
        sharpe_ratio = float(excess.mean() / excess.std() * np.sqrt(52.0)) if excess.std() > 0 else 0.0
        downside = excess[excess < 0]
        sortino_ratio = float(excess.mean() / downside.std() * np.sqrt(52.0)) if len(downside) > 0 and downside.std() > 0 else 0.0

        cal_years = max((sorted_dates[-1] - sorted_dates[0]).days / 365.25, 1.0 / 52.0)
        ann_return = ((ending_equity / self.initial_capital) ** (1.0 / cal_years) - 1.0) * 100.0
        calmar_ratio = abs(ann_return / max_drawdown_pct) if max_drawdown_pct != 0 else 0.0

        total_trades = len(closed_trades)
        wins = [t for t in closed_trades if t.pnl > 0]
        losses = [t for t in closed_trades if t.pnl <= 0]
        win_rate = (len(wins) / total_trades * 100.0) if total_trades > 0 else 0.0

        gross_profit = sum(t.pnl for t in wins)
        gross_loss = abs(sum(t.pnl for t in losses))
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (999.0 if gross_profit > 0 else 0.0)

        avg_win_pct = (sum(t.pnl_pct for t in wins) / len(wins)) if wins else 0.0
        avg_loss_pct = (sum(t.pnl_pct for t in losses) / len(losses)) if losses else 0.0
        avg_holding = (sum(t.holding_days for t in closed_trades) / total_trades) if total_trades > 0 else 0.0

        df_eq["invested_margin"] = df_eq["equity"] - df_eq["cash"]
        avg_margin = float(df_eq["invested_margin"].mean())
        avg_margin_pct = float((df_eq["invested_margin"] / df_eq["equity"] * 100.0).mean())

        return {
            "start_date": sorted_dates[0].strftime("%Y-%m-%d"),
            "end_date": sorted_dates[-1].strftime("%Y-%m-%d"),
            "bars": len(sorted_dates),
            "initial_capital": self.initial_capital,
            "ending_equity": ending_equity,
            "net_profit": ending_equity - self.initial_capital,
            "total_return_pct": total_return_pct,
            "cagr_pct": ann_return,
            "max_drawdown_pct": max_drawdown_pct,
            "max_drawdown_amount": max_drawdown_amount,
            "sharpe_ratio": sharpe_ratio,
            "sortino_ratio": sortino_ratio,
            "calmar_ratio": calmar_ratio,
            "total_trades": total_trades,
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "avg_win_pct": avg_win_pct,
            "avg_loss_pct": avg_loss_pct,
            "avg_holding_days": avg_holding,
            "avg_margin_util_pct": avg_margin_pct,
            "avg_margin": avg_margin,
            "closed_trades": closed_trades,
            "equity_df": df_eq,
        }


def run_comparison(start_date: str = "2020-01-01") -> None:
    cfg = load_config()
    common_kwargs = dict(
        initial_capital=cfg.capital.total_capital,
        position_size=cfg.capital.position_size,
        max_positions=cfg.capital.max_positions,
        max_per_sector=cfg.capital.max_per_sector,
        within_52w_pct=cfg.filters.within_52w_high_pct,
        use_market_regime=cfg.market_regime.enabled,
        index_ema_len=cfg.market_regime.ema_len,
        max_loss_pct=cfg.strategy.max_loss_stop_pct,
        sizing_mode=cfg.capital.sizing_mode,
        risk_per_trade_pct=cfg.capital.risk_per_trade_pct,
        max_position_size_pct=cfg.capital.max_position_size_pct,
        use_stage_2=cfg.filters.stage_2_trend_enabled,
        min_stock_price=cfg.filters.min_stock_price,
        max_stock_price=cfg.filters.max_stock_price,
        exit_on_stage2_break=cfg.strategy.exit_on_stage2_break,
        profit_lock_threshold_pct=cfg.strategy.profit_lock_threshold_pct,
        profit_lock_ema_len=cfg.strategy.profit_lock_ema_len,
        partial_tp_enabled=cfg.strategy.partial_tp_enabled,
        partial_tp_threshold_pct=cfg.strategy.partial_tp_threshold_pct,
        partial_tp_fraction=cfg.strategy.partial_tp_fraction,
        max_loss_holding_days=cfg.strategy.max_loss_holding_days,
        start_date=start_date,
    )

    print("Running Daily Baseline (50/20)...")
    daily_bt = PortfolioBacktester(entry_len=cfg.strategy.entry_len, exit_len=cfg.strategy.exit_len, **common_kwargs)
    daily_dfs = daily_bt.load_universe_data("data/cache/daily_candles")
    res_daily = daily_bt.run(daily_dfs)

    print("Running Weekly Donchian (22/20)...")
    w22_bt = WeeklyPortfolioBacktester(entry_len=22, exit_len=20, **common_kwargs)
    w22_dfs = w22_bt.load_weekly_universe_data("data/cache/weekly_candles")
    res_w22 = w22_bt.run_weekly(w22_dfs)

    print("Running Weekly Donchian (5/5)...")
    w5_bt = WeeklyPortfolioBacktester(entry_len=5, exit_len=5, **common_kwargs)
    w5_dfs = w5_bt.load_weekly_universe_data("data/cache/weekly_candles")
    res_w5 = w5_bt.run_weekly(w5_dfs)

    # Print comparison matrix
    rows = [
        ["Date Range", f"{res_daily['start_date']} -> {res_daily['end_date']}", f"{res_w22['start_date']} -> {res_w22['end_date']}", f"{res_w5['start_date']} -> {res_w5['end_date']}"],
        ["Starting Capital", f"₹{res_daily['initial_capital']:,.0f}", f"₹{res_w22['initial_capital']:,.0f}", f"₹{res_w5['initial_capital']:,.0f}"],
        ["Ending Equity", f"₹{res_daily['ending_equity']:,.2f}", f"₹{res_w22['ending_equity']:,.2f}", f"₹{res_w5['ending_equity']:,.2f}"],
        ["Net Profit", f"₹{res_daily['net_profit']:+,.2f}", f"₹{res_w22['net_profit']:+,.2f}", f"₹{res_w5['net_profit']:+,.2f}"],
        ["Total Return (%)", f"{res_daily['total_return_pct']:+.2f}%", f"{res_w22['total_return_pct']:+.2f}%", f"{res_w5['total_return_pct']:+.2f}%"],
        ["CAGR (%)", f"{res_daily['cagr_pct']:+.2f}%", f"{res_w22['cagr_pct']:+.2f}%", f"{res_w5['cagr_pct']:+.2f}%"],
        ["Max Drawdown (%)", f"{res_daily['max_drawdown_pct']:.2f}%", f"{res_w22['max_drawdown_pct']:.2f}%", f"{res_w5['max_drawdown_pct']:.2f}%"],
        ["Sharpe Ratio", f"{res_daily['sharpe_ratio']:.2f}", f"{res_w22['sharpe_ratio']:.2f}", f"{res_w5['sharpe_ratio']:.2f}"],
        ["Sortino Ratio", f"{res_daily['sortino_ratio']:.2f}", f"{res_w22['sortino_ratio']:.2f}", f"{res_w5['sortino_ratio']:.2f}"],
        ["Calmar Ratio", f"{res_daily['calmar_ratio']:.2f}", f"{res_w22['calmar_ratio']:.2f}", f"{res_w5['calmar_ratio']:.2f}"],
        ["Total Trades (W/L)", f"{res_daily['total_trades']} ({res_daily['winning_trades']}W/{res_daily['losing_trades']}L)", f"{res_w22['total_trades']} ({res_w22['winning_trades']}W/{res_w22['losing_trades']}L)", f"{res_w5['total_trades']} ({res_w5['winning_trades']}W/{res_w5['losing_trades']}L)"],
        ["Win Rate (%)", f"{res_daily['win_rate']:.2f}%", f"{res_w22['win_rate']:.2f}%", f"{res_w5['win_rate']:.2f}%"],
        ["Profit Factor", f"{res_daily['profit_factor']:.2f}", f"{res_w22['profit_factor']:.2f}", f"{res_w5['profit_factor']:.2f}"],
        ["Avg Winner (%)", f"+{res_daily['avg_win_pct']:.2f}%", f"+{res_w22['avg_win_pct']:.2f}%", f"+{res_w5['avg_win_pct']:.2f}%"],
        ["Avg Loser (%)", f"{res_daily['avg_loss_pct']:.2f}%", f"{res_w22['avg_loss_pct']:.2f}%", f"{res_w5['avg_loss_pct']:.2f}%"],
        ["Avg Holding (Days)", f"{res_daily['avg_holding_days']:.1f}d", f"{res_w22['avg_holding_days']:.1f}d", f"{res_w5['avg_holding_days']:.1f}d"],
        ["Avg Margin Used (%)", f"{res_daily['avg_margin_util_pct']:.1f}%", f"{res_w22['avg_margin_util_pct']:.1f}%", f"{res_w5['avg_margin_util_pct']:.1f}%"],
    ]

    print("\n" + "=" * 95)
    print("2020-PRESENT COMPARISON: DAILY BASELINE (50/20) vs WEEKLY (22/20) vs WEEKLY (5/5)")
    print("=" * 95)
    print(tabulate(rows, headers=["Metric", "Daily Baseline (50/20)", "Weekly (22/20)", "Weekly (5/5)"], tablefmt="grid"))

    # Year-by-year breakdown
    print("\nYEAR-BY-YEAR RETURN COMPARISON:")
    yr_rows = []
    d_yr = res_daily["equity_df"]["equity"].resample("YE").last()
    w22_yr = res_w22["equity_df"]["equity"].resample("YE").last()
    w5_yr = res_w5["equity_df"]["equity"].resample("YE").last()
    all_years = sorted(set(d_yr.index.year) | set(w22_yr.index.year) | set(w5_yr.index.year))

    def _yr_rets(series: pd.Series) -> Dict[int, float]:
        prev = cfg.capital.total_capital
        out = {}
        for dt, val in series.items():
            out[dt.year] = ((val - prev) / prev) * 100.0
            prev = val
        return out

    dr = _yr_rets(d_yr)
    w22r = _yr_rets(w22_yr)
    w5r = _yr_rets(w5_yr)
    for y in all_years:
        yr_rows.append([
            str(y),
            f"{dr.get(y, 0.0):+.2f}%",
            f"{w22r.get(y, 0.0):+.2f}%",
            f"{w5r.get(y, 0.0):+.2f}%",
        ])
    print(tabulate(yr_rows, headers=["Year", "Daily (50/20)", "Weekly (22/20)", "Weekly (5/5)"], tablefmt="grid"))

    # Save summary CSV
    summary_df = pd.DataFrame(rows, columns=["Metric", "Daily_50_20", "Weekly_22_20", "Weekly_5_5"])
    summary_df.to_csv("data/cache/weekly_22_20_vs_5_5_2020_results.csv", index=False)
    print("\nSaved summary to data/cache/weekly_22_20_vs_5_5_2020_results.csv")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch native weekly/daily data from Kite and compare 2020+ backtests")
    parser.add_argument("--skip-fetch", action="store_true", help="Skip Kite fetch if already fetched")
    parser.add_argument("--start", default="2020-01-01", help="Backtest start date (default: 2020-01-01)")
    args = parser.parse_args()

    cfg = load_config()
    if not args.skip_fetch:
        kite = get_kite_client(cfg, validate=True)
        if not kite:
            print("Error: Kite authentication failed.")
            sys.exit(1)
        fetch_exchange_data(cfg, kite)

    run_comparison(start_date=args.start)


if __name__ == "__main__":
    main()
