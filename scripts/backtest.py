"""
scripts/backtest.py
===================
Portfolio-level historical backtest simulator for the 50-Day Donchian Breakout
(Turtle System 2 + Stage 2 filter) across the Nifty 500 universe.

Simulates (parameters from config/settings.yaml):
  - Risk-based sizing, slot and sector caps, two-tier exits
  - Realistic execution: signal on Day T close, filled at Day T+1 open
  - Zerodha equity delivery (CNC) charges on every buy/sell (`charges:` in settings.yaml;
    disable with --no-charges)
  - Indian capital-gains tax (STCG/LTCG, set-off, carry-forward, exemption) paid from cash
    at each financial-year end (`tax:` in settings.yaml; disable with --no-tax)
  - Tie-breaking: top candidates by Breakout% * RVOL
"""

from __future__ import annotations

import argparse
import glob
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tabulate import tabulate

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.charges import ChargeBreakdown, buy_cost_multiplier, delivery_charges
from src.config import ChargesConfig, TaxConfig, load_config
from src.formatting import inr, rs
from src.tax import CapitalGainsTaxBook, fy_label, fy_of, is_long_term
from src.indicators import compute_indicators, exit_reason


@dataclass
class SimTrade:
    symbol: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    quantity: int
    invested: float
    exit_val: float
    pnl: float
    pnl_pct: float
    holding_days: int
    exit_reason: str
    remaining_margin: float = 0.0
    mfe_pct: float = 0.0
    mae_pct: float = 0.0
    mfe_pnl: float = 0.0
    mae_pnl: float = 0.0
    capture_ratio: float = 0.0
    gross_pnl: float = 0.0  # P&L before charges
    charges: float = 0.0    # Total buy + sell charges for this trade (pnl is net of these)


class PortfolioBacktester:
    def __init__(
        self,
        initial_capital: float = 100000.0,
        position_size: float = 10000.0,
        max_positions: int = 10,
        max_per_sector: int = 3,
        within_52w_pct: float = 10.0,
        entry_len: int = 50,
        exit_len: int = 20,
        use_market_regime: bool = True,
        index_ema_len: int = 50,
        max_loss_pct: float = 8.0,
        sizing_mode: str = "risk_pct",
        risk_per_trade_pct: float = 1.25,
        max_position_size_pct: float = 15.0,
        use_stage_2: bool = True,
        min_stock_price: float = 100.0,
        max_stock_price: Optional[float] = None,
        min_avg_volume: float = 50000,
        start_date: str = "2026-01-01",
        end_date: Optional[str] = None,
        exit_on_stage2_break: bool = True,
        profit_lock_threshold_pct: float = 25.0,
        profit_lock_ema_len: int = 20,
        partial_tp_enabled: bool = True,
        partial_tp_threshold_pct: float = 30.0,
        partial_tp_fraction: float = 0.5,
        max_loss_holding_days: int = 20,
        universe_csv: Optional[str] = None,
        allowed_symbols: Optional[List[str]] = None,
        charges_cfg: Optional[ChargesConfig] = None,
        tax_cfg: Optional[TaxConfig] = None,
        skip_entries: Optional[set] = None,
        breakeven_at_r: float = 0.0,
        breakeven_trigger: str = "close",
    ):
        # Research: once price reaches entry + k*R (R = entry - initial stop), exit on a close <= entry.
        # 0 = off (production). Trigger "close" uses the daily close, "high" the intraday high.
        self.breakeven_at_r = breakeven_at_r
        self.breakeven_trigger = breakeven_trigger
        # (symbol, signal date) pairs whose entry signal is ignored (research: event blackouts)
        self.skip_entries = skip_entries or set()
        # Research: a second pot run beside this one (off by default). `blocked_symbols(date)` gives stocks not to buy
        # at that open; `on_positions(date, symbols)` reports what is held after that open's trades.
        self.blocked_symbols = None
        self.on_positions = None
        # None => no capital-gains tax (pre-tax results)
        self.tax_cfg = tax_cfg if (tax_cfg is not None and tax_cfg.enabled) else None
        # None => frictionless (legacy research scripts); pass cfg.charges for realistic results
        self.charges_cfg = charges_cfg if (charges_cfg is not None and charges_cfg.enabled) else None
        self.buy_mult = buy_cost_multiplier(self.charges_cfg)
        self.initial_capital = initial_capital
        self.position_size = position_size
        self.max_positions = max_positions
        self.max_per_sector = max_per_sector
        self.within_52w_pct = within_52w_pct
        self.entry_len = entry_len
        self.exit_len = exit_len
        self.use_market_regime = use_market_regime
        self.index_ema_len = index_ema_len
        self.max_loss_pct = max_loss_pct
        self.sizing_mode = sizing_mode
        self.risk_per_trade_pct = risk_per_trade_pct
        self.max_position_size_pct = max_position_size_pct
        self.use_stage_2 = use_stage_2
        self.min_stock_price = min_stock_price
        self.min_avg_volume = min_avg_volume
        self.max_stock_price = max_stock_price if (max_stock_price is not None and max_stock_price > 0) else None
        self.exit_on_stage2_break = exit_on_stage2_break
        self.profit_lock_threshold_pct = profit_lock_threshold_pct
        self.profit_lock_ema_len = profit_lock_ema_len
        self.partial_tp_enabled = partial_tp_enabled
        self.partial_tp_threshold_pct = partial_tp_threshold_pct
        self.partial_tp_fraction = partial_tp_fraction
        self.max_loss_holding_days = max_loss_holding_days
        self.start_date = pd.to_datetime(start_date).tz_localize(None) if start_date else None
        self.end_date = pd.to_datetime(end_date).tz_localize(None) if end_date else None

        self.universe_csv = universe_csv
        target_csv = universe_csv if universe_csv else "data/nifty500.csv"
        if target_csv.lower() in ("nifty50", "data/nifty50.csv"):
            target_csv = "data/nifty50.csv"
        elif target_csv.lower() in ("nifty500", "data/nifty500.csv"):
            target_csv = "data/nifty500.csv"

        self.symbol_industry_map: Dict[str, str] = {}
        if os.path.exists(target_csv):
            try:
                df_u = pd.read_csv(target_csv)
                for _, r in df_u.iterrows():
                    self.symbol_industry_map[str(r["Symbol"]).strip()] = str(r["Industry"]).strip()
            except Exception:
                pass

        if allowed_symbols is not None:
            self.allowed_symbols = set(allowed_symbols)
        elif universe_csv and universe_csv.lower() not in ("data/nifty500.csv", "nifty500"):
            self.allowed_symbols = set(self.symbol_industry_map.keys())
        else:
            self.allowed_symbols = None

    def load_universe_data(self, cache_dir: str = "../backtest-data/stocks-nse/daily", symbols: Optional[List[str]] = None) -> Dict[str, pd.DataFrame]:
        """Load and precompute indicators for all cached stock candles."""
        files = glob.glob(os.path.join(cache_dir, "*.csv"))
        stock_dfs = {}
        filter_symbols = set(symbols) if symbols is not None else self.allowed_symbols

        for f in files:
            try:
                base = os.path.basename(f)
                sym = base.split("_")[0]
                if filter_symbols is not None and sym not in filter_symbols:
                    continue

                df = pd.read_csv(f)
                if len(df) < max(self.entry_len, self.exit_len) + 10:
                    continue

                # Standardize dates
                df["dt"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()  # Kite stamps some 2018 candles 09:15
                df = df.sort_values("dt").reset_index(drop=True)

                # Precompute indicators
                df = compute_indicators(
                    df,
                    entry_len=self.entry_len,
                    exit_len=self.exit_len,
                    lookback_52w=252,
                )
                stock_dfs[sym] = df
            except Exception:
                continue

        return stock_dfs

    def run(self, stock_dfs: Dict[str, pd.DataFrame]) -> Dict:
        """Run day-by-day chronological portfolio simulation."""
        # 1. Collect all unique trading dates across all stocks within start/end range
        all_dates = set()
        for df in stock_dfs.values():
            all_dates.update(df["dt"])

        sorted_dates = sorted(list(all_dates))
        if self.start_date:
            sorted_dates = [d for d in sorted_dates if d >= self.start_date]
        if self.end_date:
            sorted_dates = [d for d in sorted_dates if d <= self.end_date]

        if not sorted_dates:
            raise ValueError("No trading dates found in the specified backtest range.")

        # Load Nifty 500 Index for Market Regime Filter
        index_regime_map = {}
        index_csv = "../backtest-data/index-india/NIFTY500_INDEX.csv"

        if os.path.exists(index_csv) and self.use_market_regime:
            try:
                df_idx = pd.read_csv(index_csv)
                df_idx["dt"] = pd.to_datetime(df_idx["date"]).dt.tz_localize(None)
                df_idx = df_idx.sort_values("dt").reset_index(drop=True)
                df_idx["ema_50"] = df_idx["close"].ewm(span=self.index_ema_len, adjust=False).mean()
                for _, r in df_idx.iterrows():
                    index_regime_map[r["dt"]] = bool(r["close"] >= r["ema_50"])
            except Exception as e:
                print("Warning: Failed loading Nifty 500 index:", e)

        # Build quick date -> row lookup per stock
        stock_date_maps = {}
        for sym, df in stock_dfs.items():
            stock_date_maps[sym] = df.set_index("dt")

        # Portfolio state
        cash = self.initial_capital
        positions = {}  # sym -> {qty, entry_price, entry_date, entry_dt}
        closed_trades: List[SimTrade] = []
        equity_curve: List[Tuple[pd.Timestamp, float, float, int]] = []  # (date, total_equity, cash, num_positions)

        # Transaction charges ledger
        charges_total = ChargeBreakdown()
        charges_by_year: Dict[int, ChargeBreakdown] = {}
        turnover = {"buy": 0.0, "sell": 0.0}

        def _charge(value: float, side: str, dt: pd.Timestamp) -> ChargeBreakdown:
            chg = delivery_charges(value, side, self.charges_cfg)
            charges_total.add(chg)
            charges_by_year.setdefault(dt.year, ChargeBreakdown()).add(chg)
            turnover[side] += value
            return chg

        # Capital-gains tax ledger
        tax_book = CapitalGainsTaxBook(self.tax_cfg) if self.tax_cfg else None
        tax_payments: List[Tuple[pd.Timestamp, int, float]] = []  # (paid_on, fy, amount)
        last_fy = fy_of(sorted_dates[0])

        def _record_sale(pos: dict, qty_sold: int, proceeds: float, sell_bd: ChargeBreakdown, dt: pd.Timestamp) -> None:
            """Record a realised gain. STT is not deductible; other charges are (Sec 48)."""
            if tax_book is None or qty_sold <= 0:
                return
            orig_qty = max(pos.get("orig_qty", qty_sold), 1)
            buy_ded = pos.get("buy_ded", 0.0) * qty_sold / orig_qty
            sell_ded = sell_bd.total - sell_bd.stt
            gain = proceeds - qty_sold * pos["entry_price"] - buy_ded - sell_ded
            kind = "LT" if is_long_term(pos["entry_dt"], dt, self.tax_cfg.ltcg_holding_months) else "ST"
            tax_book.record(dt, kind, gain)

        # Pending orders for execution next day at open
        pending_exits = {}    # sym -> reason
        pending_partials = {} # sym -> fraction
        pending_entries = []  # list of (sym, close, score, low_20_prev)

        for current_idx, current_dt in enumerate(sorted_dates):
            date_str = current_dt.strftime("%Y-%m-%d")

            # Pay capital-gains tax for completed financial year(s) on the first trading day of a new FY
            cur_fy = fy_of(current_dt)
            if tax_book is not None and cur_fy > last_fy:
                for fy in range(last_fy, cur_fy):
                    fy_res = tax_book.settle_fy(fy)
                    if fy_res.tax > 0:
                        cash -= fy_res.tax
                        tax_payments.append((current_dt, fy, fy_res.tax))
            last_fy = cur_fy

            # ---------------------------------------------------------
            # Step A: Execute PENDING EXITS at Today's OPEN
            # ---------------------------------------------------------
            for sym, reason in list(pending_exits.items()):
                if sym in positions and sym in stock_date_maps:
                    stk_map = stock_date_maps[sym]
                    if current_dt in stk_map.index:
                        row = stk_map.loc[current_dt]
                        open_px = float(row["open"])
                        pos = positions.pop(sym)
                        rem_exit_val = open_px * pos["qty"]
                        sell_bd = _charge(rem_exit_val, "sell", current_dt)
                        sell_chg = sell_bd.total
                        _record_sale(pos, pos["qty"], rem_exit_val, sell_bd, current_dt)
                        trade_charges = pos.get("buy_charges", 0.0) + pos.get("partial_sell_charges", 0.0) + sell_chg
                        total_exit_val = rem_exit_val + pos.get("partial_exit_val", 0.0)
                        orig_invested = pos.get("orig_invested", pos["invested"])
                        gross_pnl = total_exit_val - orig_invested
                        pnl = gross_pnl - trade_charges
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

                        cash += rem_exit_val - sell_chg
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
                                gross_pnl=round(gross_pnl, 2),
                                charges=round(trade_charges, 2),
                            )
                        )
            pending_exits.clear()

            # Step A2: Execute PENDING PARTIAL PROFIT-TAKES at Today's OPEN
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
                                trim_bd = _charge(trim_val, "sell", current_dt)
                                trim_chg = trim_bd.total
                                _record_sale(pos, trim_qty, trim_val, trim_bd, current_dt)
                                cash += trim_val - trim_chg
                                pos["partial_sell_charges"] = pos.get("partial_sell_charges", 0.0) + trim_chg
                                pos["qty"] -= trim_qty
                                pos["invested"] = pos["qty"] * pos["entry_price"]
                                pos["partial_exit_val"] = pos.get("partial_exit_val", 0.0) + trim_val
                                pos["partial_taken"] = True
            pending_partials.clear()

            # ---------------------------------------------------------
            # Step B: Execute PENDING ENTRIES at Today's OPEN
            # ---------------------------------------------------------
            open_pos_val = sum(
                float(stock_date_maps[s].loc[current_dt]["open"]) * p["qty"]
                for s, p in positions.items()
                if s in stock_date_maps and current_dt in stock_date_maps[s].index
            )
            current_equity = cash + open_pos_val

            available_slots = self.max_positions - len(positions)
            blocked = self.blocked_symbols(current_dt) if self.blocked_symbols else ()
            for entry_item in pending_entries:
                if available_slots <= 0:
                    break
                sym = entry_item[0]
                low_20_prev = entry_item[3] if len(entry_item) > 3 else 0.0

                if sym in positions or sym in blocked or sym not in stock_date_maps:
                    continue

                # Sector Diversification Limit Check (Max N stocks per sector)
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
                        stop_px = max(low_20_prev, hard_stop_px)
                        risk_per_share = max(open_px - stop_px, open_px * 0.02)
                        risk_budget = current_equity * (self.risk_per_trade_pct / 100.0)
                        qty = int(risk_budget // risk_per_share)

                        # Cap single position allocation
                        max_alloc = current_equity * (self.max_position_size_pct / 100.0)
                        qty = min(qty, int(max_alloc // open_px))
                        qty = min(qty, int(cash // (open_px * self.buy_mult)))
                    else:
                        risk_per_share = open_px * self.max_loss_pct / 100.0
                        qty = min(int(self.position_size // open_px), int(cash // (open_px * self.buy_mult)))

                    if qty <= 0:
                        continue

                    invested = qty * open_px
                    buy_chg = delivery_charges(invested, "buy", self.charges_cfg).total
                    if cash >= invested + buy_chg:
                        buy_bd = _charge(invested, "buy", current_dt)
                        buy_chg = buy_bd.total
                        cash -= invested + buy_chg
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
                            "buy_charges": buy_chg,
                            "buy_ded": buy_bd.total - buy_bd.stt,  # tax-deductible part of buy charges
                            "partial_sell_charges": 0.0,
                            "risk_per_share": risk_per_share,
                            "be_armed": False,
                        }
                        available_slots -= 1
            pending_entries.clear()
            if self.on_positions:
                self.on_positions(current_dt, set(positions))

            # ---------------------------------------------------------
            # Step C: Evaluate TODAY'S SIGNALS on EOD CLOSE
            # ---------------------------------------------------------
            is_market_bullish = True
            if self.use_market_regime and index_regime_map:
                is_market_bullish = index_regime_map.get(current_dt, True)

            todays_candidates = []

            for sym, df_map in stock_date_maps.items():
                if current_dt not in df_map.index:
                    continue

                row = df_map.loc[current_dt]
                close = float(row["close"])
                high_20_prev = float(row.get(f"high_{self.entry_len}_prev", 0))
                low_20_prev = float(row.get(f"low_{self.exit_len}_prev", 0))
                dist_52w = float(row.get("dist_52w_high_pct", -999))
                rvol = float(row.get("rvol", 1.0))
                is_stage_2 = bool(row.get("is_stage_2", False))

                # 1. Check Exit for active positions (always evaluate exits regardless of regime)
                if sym in positions:
                    entry_px = positions[sym]["entry_price"]
                    unrealized_pnl_pct = ((close - entry_px) / entry_px) * 100.0
                    trading_days_held = current_idx - positions[sym].get("entry_trading_idx", current_idx)
                    reason = exit_reason(
                        close,
                        entry_px,
                        float(row.get("ema_20", 0)),
                        float(row.get("ema_50", 0)),
                        low_20_prev,
                        trading_days_held,
                        max_loss_pct=self.max_loss_pct,
                        max_loss_days=self.max_loss_holding_days,
                        profit_lock_pct=self.profit_lock_threshold_pct,
                        exit_on_stage2=self.exit_on_stage2_break,
                        exit_len=self.exit_len,
                    )

                    pos = positions[sym]
                    if self.breakeven_at_r > 0:
                        px = float(row["high"]) if self.breakeven_trigger == "high" else close
                        if px >= entry_px + self.breakeven_at_r * pos["risk_per_share"]:
                            pos["be_armed"] = True
                        if not reason and pos["be_armed"] and close <= entry_px:
                            reason = f"Break-even Stop ({self.breakeven_at_r:g}R armed)"

                    if reason:
                        pending_exits[sym] = reason
                    elif (
                        self.partial_tp_enabled
                        and not positions[sym].get("partial_taken", False)
                        and unrealized_pnl_pct >= self.partial_tp_threshold_pct
                        and positions[sym]["qty"] >= 2
                    ):
                        pending_partials[sym] = self.partial_tp_fraction

                # 2. Check Breakout Entry (ONLY when Nifty 500 is Bullish >= 50 EMA)
                elif is_market_bullish:
                    is_breakout = close > high_20_prev
                    passes_52w = dist_52w >= -self.within_52w_pct
                    passes_max_px = True if self.max_stock_price is None else (close <= self.max_stock_price)
                    is_liquid = close >= self.min_stock_price and passes_max_px and float(row.get("vol_sma_20", 0)) >= self.min_avg_volume
                    passes_stage2 = is_stage_2 if self.use_stage_2 else True

                    if is_breakout and passes_52w and is_liquid and passes_stage2 and high_20_prev > 0 and (sym, current_dt) not in self.skip_entries:
                        breakout_pct = ((close - high_20_prev) / high_20_prev) * 100.0
                        score = breakout_pct * max(rvol, 0.1)
                        todays_candidates.append((sym, close, score, low_20_prev))

            # Rank candidates by composite score and queue for next day open
            todays_candidates.sort(key=lambda x: x[2], reverse=True)
            pending_entries = todays_candidates

            # ---------------------------------------------------------
            # Step D: Mark-to-Market Portfolio Equity at Close
            # ---------------------------------------------------------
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

        # ---------------------------------------------------------
        # Final FY tax: accrue tax on the open (current) FY's realised gains,
        # and estimate extra tax if all open positions were sold at the last close.
        # ---------------------------------------------------------
        liquidation_tax = 0.0
        unrealised_gain = 0.0
        accrued_tax = 0.0
        if tax_book is not None and equity_curve:
            last_dt = sorted_dates[-1]
            liq_events = []
            for sym, pos in positions.items():
                if sym in stock_date_maps and last_dt in stock_date_maps[sym].index:
                    px = float(stock_date_maps[sym].loc[last_dt]["close"])
                    val = px * pos["qty"]
                    sbd = delivery_charges(val, "sell", self.charges_cfg)
                    g = val - pos["qty"] * pos["entry_price"] - pos.get("buy_ded", 0.0) * pos["qty"] / max(pos.get("orig_qty", 1), 1) - (sbd.total - sbd.stt)
                    unrealised_gain += g
                    kind = "LT" if is_long_term(pos["entry_dt"], last_dt, self.tax_cfg.ltcg_holding_months) else "ST"
                    liq_events.append((last_dt, kind, g))
            final_fy = fy_of(last_dt)
            with_liq = tax_book.preview_fy(final_fy, liq_events).tax
            fy_res = tax_book.settle_fy(final_fy)
            accrued_tax = fy_res.tax
            liquidation_tax = max(with_liq - accrued_tax, 0.0)
            if accrued_tax > 0:
                d, eq, c, n = equity_curve[-1]
                equity_curve[-1] = (d, eq - accrued_tax, c - accrued_tax, n)
                cash -= accrued_tax
                tax_payments.append((last_dt, final_fy, accrued_tax))

        # ---------------------------------------------------------
        # Final Summary & Statistics
        # ---------------------------------------------------------
        df_eq = pd.DataFrame(equity_curve, columns=["date", "equity", "cash", "positions"]).set_index("date")
        df_eq["peak"] = df_eq["equity"].cummax()
        df_eq["drawdown"] = (df_eq["equity"] - df_eq["peak"]) / df_eq["peak"] * 100.0

        ending_equity = df_eq["equity"].iloc[-1]
        total_return_pct = ((ending_equity - self.initial_capital) / self.initial_capital) * 100.0
        max_drawdown_pct = df_eq["drawdown"].min()
        max_drawdown_amount = (df_eq["peak"] - df_eq["equity"]).max()

        # Sharpe, Sortino, and Calmar Ratios (Rf = 6.5% annual)
        daily_returns = df_eq["equity"].pct_change().dropna()
        rf_daily = (1.0 + 0.065) ** (1.0 / 252.0) - 1.0
        excess_returns = daily_returns - rf_daily
        sharpe_ratio = float(excess_returns.mean() / excess_returns.std() * np.sqrt(252.0)) if excess_returns.std() > 0 else 0.0

        downside = excess_returns[excess_returns < 0]
        sortino_ratio = float(excess_returns.mean() / downside.std() * np.sqrt(252.0)) if len(downside) > 0 and downside.std() > 0 else 0.0

        n_days = max(len(df_eq), 1)
        ann_return = ((ending_equity / self.initial_capital) ** (252.0 / n_days) - 1.0) * 100.0
        calmar_ratio = abs(ann_return / max_drawdown_pct) if max_drawdown_pct != 0 else 0.0

        # Trade metrics
        total_trades = len(closed_trades)
        wins = [t for t in closed_trades if t.pnl > 0]
        losses = [t for t in closed_trades if t.pnl <= 0]
        win_rate = (len(wins) / total_trades * 100.0) if total_trades > 0 else 0.0

        gross_profit = sum(t.pnl for t in wins)
        gross_loss = abs(sum(t.pnl for t in losses))
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (999.0 if gross_profit > 0 else 0.0)

        avg_trade_pnl = (sum(t.pnl for t in closed_trades) / total_trades) if total_trades > 0 else 0.0
        avg_trade_pct = (sum(t.pnl_pct for t in closed_trades) / total_trades) if total_trades > 0 else 0.0
        avg_win_pct = (sum(t.pnl_pct for t in wins) / len(wins)) if wins else 0.0
        avg_loss_pct = (sum(t.pnl_pct for t in losses) / len(losses)) if losses else 0.0
        avg_holding = (sum(t.holding_days for t in closed_trades) / total_trades) if total_trades > 0 else 0.0

        best_trade = max(closed_trades, key=lambda t: t.pnl_pct) if closed_trades else None
        worst_trade = min(closed_trades, key=lambda t: t.pnl_pct) if closed_trades else None

        # MAE and MFE Metrics
        avg_mae_all = float(np.mean([t.mae_pct for t in closed_trades])) if closed_trades else 0.0
        avg_mae_win = float(np.mean([t.mae_pct for t in wins])) if wins else 0.0
        avg_mae_loss = float(np.mean([t.mae_pct for t in losses])) if losses else 0.0

        avg_mfe_all = float(np.mean([t.mfe_pct for t in closed_trades])) if closed_trades else 0.0
        avg_mfe_win = float(np.mean([t.mfe_pct for t in wins])) if wins else 0.0
        avg_mfe_loss = float(np.mean([t.mfe_pct for t in losses])) if losses else 0.0

        avg_capture_ratio = float(np.mean([t.capture_ratio for t in wins])) if wins else 0.0
        max_mae_winner = min([t.mae_pct for t in wins]) if wins else 0.0

        # Distribution of MAE in winning trades
        mae_win_under_2 = sum(1 for t in wins if t.mae_pct >= -2.0)
        mae_win_2_to_4 = sum(1 for t in wins if -4.0 <= t.mae_pct < -2.0)
        mae_win_4_to_6 = sum(1 for t in wins if -6.0 <= t.mae_pct < -4.0)
        mae_win_over_6 = sum(1 for t in wins if t.mae_pct < -6.0)

        # Monthly returns
        df_monthly = df_eq["equity"].resample("ME").last().to_frame()
        df_monthly["prev"] = df_monthly["equity"].shift(1).fillna(self.initial_capital)
        df_monthly["return_pct"] = ((df_monthly["equity"] - df_monthly["prev"]) / df_monthly["prev"]) * 100.0

        # Margin & Capital Allocation Analytics
        df_eq["invested_margin"] = df_eq["equity"] - df_eq["cash"]
        df_eq["margin_util_pct"] = (df_eq["invested_margin"] / df_eq["equity"]) * 100.0

        avg_invested_margin = float(df_eq["invested_margin"].mean())
        peak_invested_margin = float(df_eq["invested_margin"].max())
        avg_remaining_margin = float(df_eq["cash"].mean())
        min_remaining_margin = float(df_eq["cash"].min())
        avg_margin_util_pct = float(df_eq["margin_util_pct"].mean())
        peak_margin_util_pct = float(df_eq["margin_util_pct"].max())

        avg_trade_invested = float(np.mean([t.invested for t in closed_trades])) if closed_trades else 0.0
        avg_trade_remaining_margin = float(np.mean([t.remaining_margin for t in closed_trades])) if closed_trades else 0.0

        # Yearly summary (equity, return, charges paid, trades closed)
        yearly_rows = []
        prev_eq = self.initial_capital
        for dt, eq in df_eq["equity"].resample("YE").last().items():
            yr = dt.year
            chg = charges_by_year.get(yr, ChargeBreakdown()).total
            n_tr = sum(1 for t in closed_trades if t.exit_date.startswith(str(yr)))
            tax_paid = sum(a for d, _, a in tax_payments if d.year == yr)
            yearly_rows.append({"year": yr, "equity": eq, "return_pct": (eq / prev_eq - 1.0) * 100.0, "charges": chg, "tax": tax_paid, "trades": n_tr})
            prev_eq = eq
        df_yearly = pd.DataFrame(yearly_rows)

        total_charges = charges_total.total
        gross_trade_pnl = sum(t.gross_pnl for t in closed_trades)

        return {
            "start_date": sorted_dates[0].strftime("%Y-%m-%d"),
            "end_date": sorted_dates[-1].strftime("%Y-%m-%d"),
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
            "use_stage_2": self.use_stage_2,
            "min_stock_price": self.min_stock_price,
            "max_stock_price": self.max_stock_price,
            "total_trades": total_trades,
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "gross_profit": gross_profit,
            "gross_loss": gross_loss,
            "avg_trade_pnl": avg_trade_pnl,
            "avg_trade_pct": avg_trade_pct,
            "avg_win_pct": avg_win_pct,
            "avg_loss_pct": avg_loss_pct,
            "avg_holding_days": avg_holding,
            "best_trade": best_trade,
            "worst_trade": worst_trade,
            "avg_mae_all": avg_mae_all,
            "avg_mae_win": avg_mae_win,
            "avg_mae_loss": avg_mae_loss,
            "avg_mfe_all": avg_mfe_all,
            "avg_mfe_win": avg_mfe_win,
            "avg_mfe_loss": avg_mfe_loss,
            "avg_capture_ratio": avg_capture_ratio,
            "max_mae_winner": max_mae_winner,
            "mae_win_under_2": mae_win_under_2,
            "mae_win_2_to_4": mae_win_2_to_4,
            "mae_win_4_to_6": mae_win_4_to_6,
            "mae_win_over_6": mae_win_over_6,
            "avg_invested_margin": avg_invested_margin,
            "peak_invested_margin": peak_invested_margin,
            "avg_remaining_margin": avg_remaining_margin,
            "min_remaining_margin": min_remaining_margin,
            "avg_margin_util_pct": avg_margin_util_pct,
            "peak_margin_util_pct": peak_margin_util_pct,
            "avg_trade_invested": avg_trade_invested,
            "avg_trade_remaining_margin": avg_trade_remaining_margin,
            "closed_trades": closed_trades,
            "open_positions": positions,
            "equity_df": df_eq,
            "monthly_df": df_monthly,
            "yearly_df": df_yearly,
            "charges_enabled": self.charges_cfg is not None,
            "tax_enabled": tax_book is not None,
            "total_tax": sum(a for _, _, a in tax_payments),
            "tax_by_fy": tax_book.results if tax_book is not None else [],
            "tax_payments": tax_payments,
            "accrued_final_fy_tax": accrued_tax,
            "liquidation_tax_estimate": liquidation_tax,
            "open_unrealised_gain": unrealised_gain,
            "tax_loss_carry_forward": sum(l.amount for l in tax_book.carried) if tax_book is not None else 0.0,
            "total_charges": total_charges,
            "charges_breakdown": {k: getattr(charges_total, k) for k in charges_total.__dataclass_fields__},
            "buy_turnover": turnover["buy"],
            "sell_turnover": turnover["sell"],
            "gross_trade_pnl": gross_trade_pnl,
            "charges_pct_of_gross_profit": (total_charges / (ending_equity - self.initial_capital + total_charges) * 100.0)
            if (ending_equity - self.initial_capital + total_charges) > 0 else 0.0,
        }


def print_backtest_report(res: Dict) -> None:
    print("\n" + "=" * 70)
    print(" 📈 NIFTY 500 DONCHIAN BREAKOUT PORTFOLIO BACKTEST REPORT")
    print(f" Period: {res['start_date']} to {res['end_date']}")
    print(f" Charges: {'Zerodha equity delivery (CNC) charges INCLUDED' if res.get('charges_enabled') else 'NOT included (frictionless)'}")
    print(f" Tax:     {'Capital-gains tax (STCG/LTCG) INCLUDED, paid each April' if res.get('tax_enabled') else 'NOT included (pre-tax)'}")
    print("=" * 70)

    perf_data = [
        ["Initial Capital", f"{rs(res['initial_capital'], 2)}"],
        ["Ending Portfolio Value", f"{rs(res['ending_equity'], 2)}"],
        ["Net Profit (₹)", f"{rs(res['net_profit'], 2, sign=True)}"],
        ["Total Return (%)", f"{res['total_return_pct']:+.2f}%"],
        ["Annualized Return (CAGR)", f"{res.get('cagr_pct', 0.0):+.2f}%"],
        ["Max Drawdown (%)", f"{res['max_drawdown_pct']:.2f}% ({rs(res['max_drawdown_amount'], 2)})"],
        ["Sharpe Ratio (Rf=6.5%)", f"{res.get('sharpe_ratio', 0.0):.2f}"],
        ["Sortino Ratio", f"{res.get('sortino_ratio', 0.0):.2f}"],
        ["Calmar Ratio", f"{res.get('calmar_ratio', 0.0):.2f}"],
        ["Stage 2 Trend Filter", "ENABLED (Price > 50 EMA > 200 SMA)" if res.get("use_stage_2") else "DISABLED"],
        ["Min Stock Price Filter", f"≥ ₹{res.get('min_stock_price', 100.0):.0f}"],
        ["Max Stock Price Filter", f"≤ {rs(res['max_stock_price'])}" if res.get("max_stock_price") else "DISABLED (No Cap)"],
        ["Profit Factor", f"{res['profit_factor']:.2f}"],
        ["Total Closed Trades", f"{res['total_trades']}"],
        ["Winning Trades", f"{res['winning_trades']} ({res['win_rate']:.1f}%)"],
        ["Losing Trades", f"{res['losing_trades']} ({100 - res['win_rate']:.1f}%)"],
        ["Average Trade Return", f"{res['avg_trade_pct']:+.2f}% ({rs(res['avg_trade_pnl'], 2, sign=True)})"],
        ["Average Winner", f"{res['avg_win_pct']:+.2f}%"],
        ["Average Loser", f"{res['avg_loss_pct']:+.2f}%"],
        ["Win / Loss Ratio", f"{abs(res['avg_win_pct'] / res['avg_loss_pct']):.2f}" if res['avg_loss_pct'] != 0 else "N/A"],
        ["Average Holding Period", f"{res['avg_holding_days']:.1f} days"],
    ]
    print(tabulate(perf_data, tablefmt="fancy_grid"))

    # Transaction charges
    if res.get("charges_enabled"):
        bd = res["charges_breakdown"]
        labels = {"stt": "STT (0.1% buy & sell)", "exchange_txn": "NSE Transaction Charges", "sebi": "SEBI Turnover Fee",
                  "stamp_duty": "Stamp Duty (buy side)", "gst": "GST (18%)", "dp": "DP Charges (per sell)", "brokerage": "Brokerage"}
        chg_rows = [[labels[k], f"{rs(v, 2)}"] for k, v in bd.items() if v > 0 or k == "brokerage"]
        chg_rows += [
            ["TOTAL CHARGES PAID", f"{rs(res['total_charges'], 2)}"],
            ["Total Turnover (Buy + Sell)", f"{rs(res['buy_turnover'] + res['sell_turnover'], 2)}"],
            ["Charges as % of Profit Before Charges", f"{res['charges_pct_of_gross_profit']:.2f}%"],
        ]
        print("\n🧾 TRANSACTION CHARGES (ZERODHA EQUITY DELIVERY / CNC):")
        print(tabulate(chg_rows, headers=["Component", "Amount"], tablefmt="grid"))

    # Capital-gains tax by financial year
    if res.get("tax_enabled"):
        fy_rows = [[r.label, f"{rs(r.st_gains)}", f"{rs(r.st_losses)}", f"{rs(r.lt_gains)}", f"{rs(r.lt_losses)}",
                    f"{rs(r.bf_losses_used)}", f"{rs(r.exemption_used)}", f"{rs(r.taxable_st)}", f"{rs(r.taxable_lt)}",
                    f"{rs(r.tax)}", f"{rs(r.carry_forward)}"] for r in res["tax_by_fy"]]
        print("\n🏛️ CAPITAL-GAINS TAX BY FINANCIAL YEAR (incl. 4% cess; last FY accrued):")
        print(tabulate(fy_rows, headers=["FY", "ST Gains", "ST Losses", "LT Gains", "LT Losses", "B/F Used", "LTCG Exempt",
                                         "Taxable ST", "Taxable LT", "Tax", "Loss C/F"], tablefmt="grid"))
        print(f"   Total tax paid/accrued: {rs(res['total_tax'], 2)} | Tax if open positions sold at last close: "
              f"+{rs(res['liquidation_tax_estimate'], 2)} (unrealised gain {rs(res['open_unrealised_gain'], 2)})")

    # Yearly summary
    if "yearly_df" in res and not res["yearly_df"].empty:
        yr_rows = [[int(r.year), f"{rs(r.equity, 2)}", f"{r.return_pct:+.2f}%", f"{rs(r.charges, 2)}", f"{rs(r.tax, 2)}", int(r.trades)]
                   for r in res["yearly_df"].itertuples()]
        print("\n📆 YEARLY PERFORMANCE (calendar year; tax shown in the year it is paid):")
        print(tabulate(yr_rows, headers=["Year", "Year-End Equity", "Return", "Charges Paid", "Tax Paid", "Trades Closed"], tablefmt="grid"))

    # Margin & Capital Allocation Table
    margin_data = [
        ["Average Capital Invested (Active Margin)", f"{rs(res.get('avg_invested_margin', 0.0), 2)} ({res.get('avg_margin_util_pct', 0.0):.1f}%)"],
        ["Peak Capital Invested (Max Exposure)", f"{rs(res.get('peak_invested_margin', 0.0), 2)} ({res.get('peak_margin_util_pct', 0.0):.1f}%)"],
        ["Average Remaining Margin (Cash Cushion)", f"{rs(res.get('avg_remaining_margin', 0.0), 2)}"],
        ["Minimum Remaining Margin (Lowest Cash)", f"{rs(res.get('min_remaining_margin', 0.0), 2)}"],
        ["Average Invested Margin per Trade", f"{rs(res.get('avg_trade_invested', 0.0), 2)}"],
        ["Average Remaining Margin at Trade Entry", f"{rs(res.get('avg_trade_remaining_margin', 0.0), 2)}"],
    ]
    print("\n💰 MARGIN & CAPITAL ALLOCATION PROFILE:")
    print(tabulate(margin_data, headers=["Allocation Metric", "Value"], tablefmt="grid"))

    # MAE / MFE Analysis
    mae_mfe_data = [
        ["Average Peak Profit (MFE) — Winners", f"+{res.get('avg_mfe_win', 0.0):.2f}%"],
        ["Average Realized Profit — Winners", f"+{res['avg_win_pct']:.2f}%"],
        ["Exit Capture Efficiency (Realized / Peak MFE)", f"{res.get('avg_capture_ratio', 0.0):.1f}%"],
        ["Average Drawdown (MAE) — Winners", f"{res.get('avg_mae_win', 0.0):.2f}%"],
        ["Deepest Drawdown (Max MAE) in a Winning Trade", f"{res.get('max_mae_winner', 0.0):.2f}%"],
        ["Average Peak Profit (MFE) — Losers", f"+{res.get('avg_mfe_loss', 0.0):.2f}%"],
        ["Average Drawdown (MAE) — Losers", f"{res.get('avg_mae_loss', 0.0):.2f}%"],
    ]
    print("\n🎯 MAE / MFE (MAX ADVERSE & FAVORABLE EXCURSION) ANALYSIS:")
    print(tabulate(mae_mfe_data, headers=["Metric", "Value"], tablefmt="grid"))

    # MAE Distribution on Winners
    total_wins = max(res["winning_trades"], 1)
    mae_dist = [
        ["0% to -2% (Virtually No Drawdown)", f"{res.get('mae_win_under_2', 0)} trades ({res.get('mae_win_under_2', 0)/total_wins*100:.1f}%)"],
        ["-2% to -4% (Mild Pullback)", f"{res.get('mae_win_2_to_4', 0)} trades ({res.get('mae_win_2_to_4', 0)/total_wins*100:.1f}%)"],
        ["-4% to -6% (Normal Consolidation)", f"{res.get('mae_win_4_to_6', 0)} trades ({res.get('mae_win_4_to_6', 0)/total_wins*100:.1f}%)"],
        ["-6% to -8% (Deep Retest Near Stop)", f"{res.get('mae_win_over_6', 0)} trades ({res.get('mae_win_over_6', 0)/total_wins*100:.1f}%)"],
    ]
    print("\n📉 WINNER ADVERSE DRAWDOWN (MAE) DISTRIBUTION:")
    print(tabulate(mae_dist, headers=["Adverse Excursion (MAE) Range", "Winning Trades Count (%)"], tablefmt="grid"))

    if res["best_trade"]:
        bt = res["best_trade"]
        print(f"\n🌟 Best Trade:  {bt.symbol:<10} | {bt.pnl_pct:+.2f}% (+{rs(bt.pnl, 2)}) | {bt.entry_date} to {bt.exit_date} ({bt.holding_days}d)")
    if res["worst_trade"]:
        wt = res["worst_trade"]
        print(f"⚠️ Worst Trade: {wt.symbol:<10} | {wt.pnl_pct:+.2f}% ({rs(wt.pnl, 2)}) | {wt.entry_date} to {wt.exit_date} ({wt.holding_days}d)")

    # Monthly breakdown table
    monthly_rows = []
    for dt, row in res["monthly_df"].iterrows():
        m_str = dt.strftime("%B %Y")
        monthly_rows.append([m_str, f"{rs(row['equity'], 2)}", f"{row['return_pct']:+.2f}%"])
    print("\n📅 MONTHLY PERFORMANCE:")
    print(tabulate(monthly_rows, headers=["Month", "End Equity", "Monthly Return"], tablefmt="grid"))

    # Top 10 Trades
    print("\n🏆 TOP 10 WINNING TRADES:")
    top_trades = sorted(res["closed_trades"], key=lambda t: t.pnl, reverse=True)[:10]
    top_rows = [
        [t.symbol, t.entry_date, t.exit_date, f"₹{t.entry_price:.1f}", f"₹{t.exit_price:.1f}", t.quantity, f"{rs(t.invested, 1)}", f"{rs(t.remaining_margin, 1)}", f"{rs(t.pnl, 1, sign=True)}", f"{t.pnl_pct:+.1f}%", f"+{t.mfe_pct:.1f}%", f"{t.mae_pct:.1f}%", f"{t.holding_days}d"]
        for t in top_trades
    ]
    print(tabulate(top_rows, headers=["Symbol", "Entry", "Exit", "Buy Px", "Sell Px", "Qty", "Invested (₹)", "Rem Margin (₹)", "P&L (₹)", "P&L (%)", "Peak MFE", "Deep MAE", "Days"], tablefmt="grid"))
    print("=" * 70 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Backtest Nifty 500 Donchian Portfolio")
    parser.add_argument("--start", default="2026-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", default=None, help="End date (YYYY-MM-DD)")
    parser.add_argument("--entry-len", type=int, default=None, help="Donchian entry lookback length (default: from settings.yaml)")
    parser.add_argument("--within-52w", type=float, default=10.0, help="52W High threshold pct (default: 10.0)")
    parser.add_argument("--no-regime", action="store_true", help="Disable Nifty 500 Market Regime Filter")
    parser.add_argument("--max-loss", type=float, default=8.0, help="Maximum loss stop pct (default: 8.0)")
    parser.add_argument("--max-per-sector", type=int, default=None, help="Max stocks per sector (default: from settings.yaml)")
    parser.add_argument("--no-stage-2", action="store_true", help="Disable Stage 2 Trend Filter (Price > 50 EMA > 200 SMA)")
    parser.add_argument("--min-price", type=float, default=None, help="Minimum stock price (default: from settings.yaml)")
    parser.add_argument("--max-price", type=float, default=None, help="Maximum stock price (default: from settings.yaml; 0 to disable)")
    parser.add_argument("--no-charges", action="store_true", help="Exclude Zerodha delivery charges (frictionless)")
    parser.add_argument("--no-tax", action="store_true", help="Exclude capital-gains tax (pre-tax results)")
    parser.add_argument("--universe", default="data/nifty500.csv", help="Universe CSV or name ('nifty50', 'nifty500', path)")
    args = parser.parse_args()

    cfg = load_config()
    entry_len = args.entry_len if args.entry_len is not None else cfg.strategy.entry_len
    sector_limit = args.max_per_sector if args.max_per_sector is not None else cfg.capital.max_per_sector
    use_stage_2 = not args.no_stage_2 if args.no_stage_2 else getattr(cfg.filters, "stage_2_trend_enabled", True)
    min_stock_price = args.min_price if args.min_price is not None else getattr(cfg.filters, "min_stock_price", 100.0)
    if args.max_price is not None:
        max_stock_price = args.max_price if args.max_price > 0 else None
    else:
        max_stock_price = getattr(cfg.filters, "max_stock_price", None)

    backtester = PortfolioBacktester(
        initial_capital=cfg.capital.total_capital,
        position_size=cfg.capital.position_size,
        max_positions=cfg.capital.max_positions,
        max_per_sector=sector_limit,
        within_52w_pct=args.within_52w,
        entry_len=entry_len,
        exit_len=cfg.strategy.exit_len,
        use_market_regime=not args.no_regime,
        index_ema_len=cfg.market_regime.ema_len,
        max_loss_pct=args.max_loss,
        sizing_mode=cfg.capital.sizing_mode,
        risk_per_trade_pct=cfg.capital.risk_per_trade_pct,
        max_position_size_pct=cfg.capital.max_position_size_pct,
        use_stage_2=use_stage_2,
        min_stock_price=min_stock_price,
        max_stock_price=max_stock_price,
        min_avg_volume=cfg.filters.min_20d_avg_volume,
        exit_on_stage2_break=getattr(cfg.strategy, "exit_on_stage2_break", True),
        profit_lock_threshold_pct=getattr(cfg.strategy, "profit_lock_threshold_pct", 25.0),
        profit_lock_ema_len=getattr(cfg.strategy, "profit_lock_ema_len", 20),
        partial_tp_enabled=getattr(cfg.strategy, "partial_tp_enabled", True),
        partial_tp_threshold_pct=getattr(cfg.strategy, "partial_tp_threshold_pct", 30.0),
        partial_tp_fraction=getattr(cfg.strategy, "partial_tp_fraction", 0.5),
        max_loss_holding_days=getattr(cfg.strategy, "max_loss_holding_days", 20),
        universe_csv=args.universe,
        start_date=args.start,
        end_date=args.end,
        charges_cfg=None if args.no_charges else cfg.charges,
        tax_cfg=None if args.no_tax else cfg.tax,
    )

    print(f"Loading cached {args.universe} stock data...")
    stock_dfs = backtester.load_universe_data()
    print(f"Loaded {len(stock_dfs)} stocks with valid data. Running backtest simulation...")

    res = backtester.run(stock_dfs)
    print_backtest_report(res)


if __name__ == "__main__":
    main()
