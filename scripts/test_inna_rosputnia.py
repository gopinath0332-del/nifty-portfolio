"""
scripts/test_inna_rosputnia.py
==============================
Multi-Horizon Benchmark: Testing Inna Rosputnia's Quantitative & Macro-Flow Ideas
against the Nifty 500 Baseline Engine.

Tested Variants (on top of Baseline 50D Donchian + Stage 2 + 52W<=10% + Price>=100):
  1. Baseline: Current production config (partial_tp=False, 1.25% risk, 15% cap).
  2. R1_ProGo_Filter: Larry Williams / Rosputnia ProGo accumulation filter
     (EMA14((Close-Open)/Close) > EMA14((Open-PrevClose)/PrevClose) and > 0).
  3. R2_ProGo_Rank: Keep all Baseline entries, but boost candidate ranking score
     using ProGo institutional flow spread.
  4. R3_POIV_Proxy: Equity proxy for POIV (CMF(20) > 0 and OBV > EMA20(OBV)).
  5. R4_Extension_Guard: Mathematical overextension cap ((Close - EMA20)/ATR14 <= 3.0).
  6. R5_ATR_Sizing: Volatility-normalized position sizing using 2 * ATR(14) stop distance.
  7. R6_DD_Throttle: Dynamic equity-curve drawdown throttle (halve sizing when
     portfolio equity < its 20-day EMA).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tabulate import tabulate

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.backtest import PortfolioBacktester, SimTrade

HORIZONS = [
    ("2026 YTD", "2026-01-01", "2026-12-04"),
    ("Last 12 Months", "2025-12-04", "2026-12-04"),
    ("Last 2 Years", "2024-12-04", "2026-12-04"),
    ("Last 5 Years", "2021-12-04", "2026-12-04"),
]


def add_rosputnia_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute ProGo, CMF(20), OBV, and ATR extension metrics on top of baseline indicators."""
    out = df.copy()
    prev_close = out["close"].shift(1)

    # 1. ProGo (Professional intraday flow vs Public/Amateur overnight gap)
    pro_flow = np.where(out["close"] > 0, (out["close"] - out["open"]) / out["close"], 0.0)
    pub_flow = np.where(prev_close > 0, (out["open"] - prev_close) / prev_close, 0.0)
    out["pro_ema14"] = pd.Series(pro_flow, index=out.index).ewm(span=14, adjust=False).mean()
    out["pub_ema14"] = pd.Series(pub_flow, index=out.index).ewm(span=14, adjust=False).mean()
    out["progo_spread"] = out["pro_ema14"] - out["pub_ema14"]

    # 2. POIV Equity Proxy: Chaikin Money Flow (20) & OBV > EMA20(OBV)
    hl_range = out["high"] - out["low"]
    mfm = np.where(hl_range > 0, ((out["close"] - out["low"]) - (out["high"] - out["close"])) / hl_range, 0.0)
    mfv = mfm * out["volume"]
    vol_sum_20 = out["volume"].rolling(window=20, min_periods=10).sum()
    mfv_sum_20 = pd.Series(mfv, index=out.index).rolling(window=20, min_periods=10).sum()
    out["cmf_20"] = np.where(vol_sum_20 > 0, mfv_sum_20 / vol_sum_20, 0.0)

    direction = np.where(out["close"] > prev_close, 1.0, np.where(out["close"] < prev_close, -1.0, 0.0))
    obv = (direction * out["volume"]).cumsum()
    out["obv"] = obv
    out["obv_ema20"] = pd.Series(obv, index=out.index).ewm(span=20, adjust=False).mean()

    # 3. ATR Extension: (Close - EMA20) / ATR14
    atr = out.get("atr_14", pd.Series(np.nan, index=out.index))
    ema20 = out.get("ema_20", out["close"])
    out["ext_atr"] = np.where(atr > 0, (out["close"] - ema20) / atr, 0.0)

    return out


class RosputniaBacktester(PortfolioBacktester):
    """Subclass of PortfolioBacktester supporting Inna Rosputnia variants."""

    def __init__(
        self,
        *args,
        use_progo_filter: bool = False,
        use_progo_rank: bool = False,
        use_poiv_proxy: bool = False,
        max_ext_atr: Optional[float] = None,
        use_atr_sizing: bool = False,
        use_dd_throttle: bool = False,
        dd_mode: str = "ema20_0.5",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.use_progo_filter = use_progo_filter
        self.use_progo_rank = use_progo_rank
        self.use_poiv_proxy = use_poiv_proxy
        self.max_ext_atr = max_ext_atr
        self.use_atr_sizing = use_atr_sizing
        self.use_dd_throttle = use_dd_throttle
        self.dd_mode = dd_mode

    def run(self, stock_dfs: Dict[str, pd.DataFrame]) -> Dict:
        """Run chronological portfolio simulation with optional Rosputnia enhancements."""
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

        index_regime_map = {}
        index_csv = "data/cache/NIFTY500_INDEX.csv"
        if os.path.exists(index_csv) and self.use_market_regime:
            df_idx = pd.read_csv(index_csv)
            df_idx["dt"] = pd.to_datetime(df_idx["date"]).dt.tz_localize(None)
            df_idx = df_idx.sort_values("dt").reset_index(drop=True)
            df_idx["ema_50"] = df_idx["close"].ewm(span=self.index_ema_len, adjust=False).mean()
            for _, r in df_idx.iterrows():
                index_regime_map[r["dt"]] = bool(r["close"] >= r["ema_50"])

        # Fast dict lookup per stock: sym -> {dt: dict_of_cols}
        cols_needed = [
            "open", "close", f"high_{self.entry_len}_prev", f"low_{self.exit_len}_prev",
            "dist_52w_high_pct", "rvol", "is_stage_2", "atr_14", "ema_20", "ema_50",
            "vol_sma_20", "progo_spread", "pro_ema14", "cmf_20", "obv", "obv_ema20", "ext_atr",
        ]
        stock_date_maps: Dict[str, Dict[pd.Timestamp, Dict]] = {}
        for sym, df in stock_dfs.items():
            avail = [c for c in cols_needed if c in df.columns]
            dts = df["dt"].tolist()
            recs = df[avail].to_dict("records")
            stock_date_maps[sym] = dict(zip(dts, recs))

        cash = self.initial_capital
        positions = {}
        closed_trades: List[SimTrade] = []
        equity_curve: List[Tuple[pd.Timestamp, float, float, int]] = []
        equity_ema_20 = self.initial_capital
        equity_ema_50 = self.initial_capital
        peak_equity = self.initial_capital
        alpha_eq20 = 2.0 / (20.0 + 1.0)
        alpha_eq50 = 2.0 / (50.0 + 1.0)

        pending_exits = {}
        pending_entries = []  # (sym, close, score, low_20_prev, atr_14)

        for current_idx, current_dt in enumerate(sorted_dates):
            date_str = current_dt.strftime("%Y-%m-%d")

            # Step A: Execute pending exits
            for sym, reason in list(pending_exits.items()):
                if sym in positions and sym in stock_date_maps:
                    stk_map = stock_date_maps[sym]
                    if current_dt in stk_map:
                        row = stk_map[current_dt]
                        open_px = float(row["open"])
                        pos = positions.pop(sym)
                        rem_exit_val = open_px * pos["qty"]
                        orig_invested = pos["orig_invested"]
                        pnl = rem_exit_val - orig_invested
                        pnl_pct = (pnl / orig_invested) * 100.0 if orig_invested > 0 else 0.0
                        holding_days = (current_dt - pos["entry_dt"]).days

                        cash += rem_exit_val
                        closed_trades.append(
                            SimTrade(
                                symbol=sym,
                                entry_date=pos["entry_date"],
                                exit_date=date_str,
                                entry_price=pos["entry_price"],
                                exit_price=open_px,
                                quantity=pos["orig_qty"],
                                invested=orig_invested,
                                exit_val=rem_exit_val,
                                pnl=pnl,
                                pnl_pct=pnl_pct,
                                holding_days=holding_days,
                                exit_reason=reason,
                            )
                        )
            pending_exits.clear()

            # Step B: Execute pending entries
            open_pos_val = sum(
                float(stock_date_maps[s][current_dt]["open"]) * p["qty"]
                for s, p in positions.items()
                if s in stock_date_maps and current_dt in stock_date_maps[s]
            )
            current_equity = cash + open_pos_val

            # Dynamic drawdown throttle check
            eff_risk_pct = self.risk_per_trade_pct
            eff_max_alloc_pct = self.max_position_size_pct
            if self.use_dd_throttle:
                dd_pct = ((current_equity - peak_equity) / peak_equity) * 100.0 if peak_equity > 0 else 0.0
                if self.dd_mode == "ema20_0.5" and current_idx >= 20 and current_equity < equity_ema_20:
                    eff_risk_pct *= 0.5
                    eff_max_alloc_pct *= 0.5
                elif self.dd_mode == "ema50_0.75" and current_idx >= 50 and current_equity < equity_ema_50:
                    eff_risk_pct *= 0.75
                    eff_max_alloc_pct *= 0.75
                elif self.dd_mode == "dd10_0.75" and dd_pct <= -10.0:
                    eff_risk_pct *= 0.75
                    eff_max_alloc_pct *= 0.75
                elif self.dd_mode == "dd10_0.5" and dd_pct <= -10.0:
                    eff_risk_pct *= 0.5
                    eff_max_alloc_pct *= 0.5
                elif self.dd_mode == "dd12_0.5" and dd_pct <= -12.0:
                    eff_risk_pct *= 0.5
                    eff_max_alloc_pct *= 0.5

            available_slots = self.max_positions - len(positions)
            for entry_item in pending_entries:
                if available_slots <= 0:
                    break
                sym, _, _, low_20_prev, atr_14 = entry_item

                if sym in positions or sym not in stock_date_maps:
                    continue

                sec = self.symbol_industry_map.get(sym, "Unknown")
                if self.max_per_sector > 0:
                    sec_count = sum(1 for p in positions.values() if p.get("industry") == sec)
                    if sec_count >= self.max_per_sector:
                        continue

                stk_map = stock_date_maps[sym]
                if current_dt in stk_map:
                    open_px = float(stk_map[current_dt]["open"])
                    if open_px <= 0:
                        continue

                    if self.use_atr_sizing and atr_14 > 0:
                        risk_per_share = max(2.0 * atr_14, open_px * 0.02)
                    else:
                        hard_stop_px = open_px * (1.0 - self.max_loss_pct / 100.0)
                        stop_px = max(low_20_prev, hard_stop_px)
                        risk_per_share = max(open_px - stop_px, open_px * 0.02)

                    risk_budget = current_equity * (eff_risk_pct / 100.0)
                    qty = int(risk_budget // risk_per_share)
                    max_alloc = current_equity * (eff_max_alloc_pct / 100.0)
                    qty = min(qty, int(max_alloc // open_px), int(cash // open_px))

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
                            "industry": sec,
                        }
                        available_slots -= 1
            pending_entries.clear()

            # Step C: Evaluate EOD signals
            is_market_bullish = True
            if self.use_market_regime and index_regime_map:
                is_market_bullish = index_regime_map.get(current_dt, True)

            todays_candidates = []
            for sym, df_map in stock_date_maps.items():
                if current_dt not in df_map:
                    continue

                row = df_map[current_dt]
                close = float(row["close"])
                high_prev = float(row.get(f"high_{self.entry_len}_prev", 0))
                low_prev = float(row.get(f"low_{self.exit_len}_prev", 0))
                dist_52w = float(row.get("dist_52w_high_pct", -999))
                rvol = float(row.get("rvol", 1.0))
                is_stage_2 = bool(row.get("is_stage_2", False))
                atr_14 = float(row.get("atr_14", 0.0)) if pd.notna(row.get("atr_14")) else 0.0

                if sym in positions:
                    entry_px = positions[sym]["entry_price"]
                    unrealized_pnl_pct = ((close - entry_px) / entry_px) * 100.0
                    ema_20 = float(row.get("ema_20", 0))
                    ema_50 = float(row.get("ema_50", 0))
                    trading_days_held = current_idx - positions[sym].get("entry_trading_idx", current_idx)

                    if self.max_loss_pct > 0 and close <= entry_px * (1.0 - self.max_loss_pct / 100.0):
                        pending_exits[sym] = "Hard Stop"
                    elif self.max_loss_holding_days > 0 and trading_days_held >= self.max_loss_holding_days and unrealized_pnl_pct < 0:
                        pending_exits[sym] = "Tenure Loss Cut"
                    elif self.profit_lock_threshold_pct > 0 and unrealized_pnl_pct >= self.profit_lock_threshold_pct and ema_20 > 0 and close < ema_20:
                        pending_exits[sym] = "Profit Lock"
                    elif self.exit_on_stage2_break and ema_50 > 0 and close < ema_50:
                        pending_exits[sym] = "Stage 2 Break"
                    elif close < low_prev:
                        pending_exits[sym] = "Channel Low"

                elif is_market_bullish:
                    is_breakout = close > high_prev
                    passes_52w = dist_52w >= -self.within_52w_pct
                    is_liquid = close >= self.min_stock_price and float(row.get("vol_sma_20", 0)) >= 50000
                    passes_stage2 = is_stage_2 if self.use_stage_2 else True

                    if not (is_breakout and passes_52w and is_liquid and passes_stage2 and high_prev > 0):
                        continue

                    # Rosputnia Filters
                    if self.use_progo_filter:
                        if not (float(row.get("progo_spread", -1.0)) > 0 and float(row.get("pro_ema14", -1.0)) > 0):
                            continue

                    if self.use_poiv_proxy:
                        if not (float(row.get("cmf_20", -1.0)) > 0 and float(row.get("obv", 0.0)) > float(row.get("obv_ema20", 0.0))):
                            continue

                    if self.max_ext_atr is not None:
                        if float(row.get("ext_atr", 0.0)) > self.max_ext_atr:
                            continue

                    breakout_pct = ((close - high_prev) / high_prev) * 100.0
                    score = breakout_pct * max(rvol, 0.1)
                    if self.use_progo_rank:
                        progo_boost = max(0.0, float(row.get("progo_spread", 0.0)) * 100.0)
                        score = score * (1.0 + progo_boost)

                    todays_candidates.append((sym, close, score, low_prev, atr_14))

            todays_candidates.sort(key=lambda x: x[2], reverse=True)
            pending_entries = todays_candidates

            # Step D: Mark-to-market equity
            open_pos_value = 0.0
            for sym, pos in positions.items():
                if sym in stock_date_maps and current_dt in stock_date_maps[sym]:
                    open_pos_value += float(stock_date_maps[sym][current_dt]["close"]) * pos["qty"]
                else:
                    open_pos_value += pos["invested"]

            total_equity = cash + open_pos_value
            peak_equity = max(peak_equity, total_equity)
            equity_ema_20 = alpha_eq20 * total_equity + (1.0 - alpha_eq20) * equity_ema_20
            equity_ema_50 = alpha_eq50 * total_equity + (1.0 - alpha_eq50) * equity_ema_50
            equity_curve.append((current_dt, total_equity, cash, len(positions)))

        df_eq = pd.DataFrame(equity_curve, columns=["date", "equity", "cash", "positions"]).set_index("date")
        df_eq["peak"] = df_eq["equity"].cummax()
        df_eq["drawdown"] = (df_eq["equity"] - df_eq["peak"]) / df_eq["peak"] * 100.0

        ending_equity = df_eq["equity"].iloc[-1]
        total_return_pct = ((ending_equity - self.initial_capital) / self.initial_capital) * 100.0
        max_drawdown_pct = df_eq["drawdown"].min()

        daily_returns = df_eq["equity"].pct_change().dropna()
        rf_daily = (1.0 + 0.065) ** (1.0 / 252.0) - 1.0
        excess_returns = daily_returns - rf_daily
        sharpe = float(excess_returns.mean() / excess_returns.std() * np.sqrt(252.0)) if excess_returns.std() > 0 else 0.0

        n_days = max(len(df_eq), 1)
        cagr = ((ending_equity / self.initial_capital) ** (252.0 / n_days) - 1.0) * 100.0
        calmar = abs(cagr / max_drawdown_pct) if max_drawdown_pct != 0 else 0.0

        total_trades = len(closed_trades)
        wins = [t for t in closed_trades if t.pnl > 0]
        losses = [t for t in closed_trades if t.pnl <= 0]
        win_rate = (len(wins) / total_trades * 100.0) if total_trades > 0 else 0.0
        gross_profit = sum(t.pnl for t in wins)
        gross_loss = abs(sum(t.pnl for t in losses))
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else 0.0

        return {
            "return_pct": total_return_pct,
            "cagr": cagr,
            "max_dd": max_drawdown_pct,
            "sharpe": sharpe,
            "calmar": calmar,
            "trades": total_trades,
            "win_rate": win_rate,
            "profit_factor": profit_factor,
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dd-only", action="store_true", help="Run only gentler drawdown throttle variants")
    args = parser.parse_args()

    print("Loading Nifty 500 cached data and computing Rosputnia indicators...")
    loader = PortfolioBacktester(
        initial_capital=100000.0,
        entry_len=50,
        exit_len=20,
        partial_tp_enabled=False,
    )
    raw_dfs = loader.load_universe_data()
    stock_dfs = {sym: add_rosputnia_indicators(df) for sym, df in raw_dfs.items()}
    print(f"Loaded {len(stock_dfs)} stocks.\n")

    if args.dd_only:
        variants = [
            ("0. Baseline (Current Prod)", dict()),
            ("1. DD <= -10% -> 0.75x Size", dict(use_dd_throttle=True, dd_mode="dd10_0.75")),
            ("2. DD <= -10% -> 0.50x Size", dict(use_dd_throttle=True, dd_mode="dd10_0.5")),
            ("3. DD <= -12% -> 0.50x Size", dict(use_dd_throttle=True, dd_mode="dd12_0.5")),
            ("4. Eq < 50 EMA -> 0.75x Size", dict(use_dd_throttle=True, dd_mode="ema50_0.75")),
        ]
    else:
        variants = [
            ("0. Baseline (Current Prod)", dict()),
            ("1. ProGo Filter (Inst > Retail)", dict(use_progo_filter=True)),
            ("2. ProGo-Weighted Ranking", dict(use_progo_rank=True)),
            ("3. POIV Proxy (CMF20>0 & OBV)", dict(use_poiv_proxy=True)),
            ("4. Extension Guard (<=3 ATR)", dict(max_ext_atr=3.0)),
            ("5. ATR Volatility Sizing (2*ATR)", dict(use_atr_sizing=True)),
            ("6. Equity-Curve DD Throttle", dict(use_dd_throttle=True)),
            ("7. Combo: ProGoRank + ATR Size", dict(use_progo_rank=True, use_atr_sizing=True)),
            ("8. Combo: ProGoRank + POIV", dict(use_progo_rank=True, use_poiv_proxy=True)),
        ]

    for h_name, start_dt, end_dt in HORIZONS:
        rows = []
        for v_name, kwargs in variants:
            bt = RosputniaBacktester(
                initial_capital=100000.0,
                entry_len=50,
                exit_len=20,
                within_52w_pct=10.0,
                use_stage_2=True,
                min_stock_price=100.0,
                max_positions=10,
                max_per_sector=3,
                risk_per_trade_pct=1.25,
                max_position_size_pct=15.0,
                max_loss_pct=8.0,
                profit_lock_threshold_pct=25.0,
                exit_on_stage2_break=True,
                max_loss_holding_days=20,
                partial_tp_enabled=False,
                start_date=start_dt,
                end_date=end_dt,
                **kwargs,
            )
            res = bt.run(stock_dfs)
            rows.append([
                v_name,
                f"{res['return_pct']:+.2f}%",
                f"{res['cagr']:+.2f}%",
                f"{res['max_dd']:.2f}%",
                f"{res['sharpe']:.2f}",
                f"{res['calmar']:.2f}",
                res["trades"],
                f"{res['win_rate']:.1f}%",
                f"{res['profit_factor']:.2f}",
            ])

        print(f"=== {h_name} ({start_dt} to {end_dt}) ===")
        print(tabulate(
            rows,
            headers=["Variant", "Return", "CAGR", "Max DD", "Sharpe", "Calmar", "Trades", "Win%", "PF"],
            tablefmt="github",
        ))
        print()


if __name__ == "__main__":
    main()
