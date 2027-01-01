"""
src/config.py
=============
Configuration management for Nifty 500 Portfolio Engine.
Loads settings from config/settings.yaml and secrets from .env
(with support for KITE_ENV_PATH pointing to external .env files like nifty-strike-engine).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from dotenv import dotenv_values, load_dotenv

# Base directory of the repository
BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class CapitalConfig:
    total_capital: float = 100000.0
    position_size: float = 10000.0
    max_positions: int = 10
    max_per_sector: int = 3
    dynamic_compounding: bool = False
    sizing_mode: str = "fixed"
    risk_per_trade_pct: float = 1.25
    max_position_size_pct: float = 15.0


@dataclass
class StrategyConfig:
    entry_len: int = 50
    exit_len: int = 20
    enable_atr_stop: bool = False
    max_loss_stop_pct: float = 8.0
    exit_on_stage2_break: bool = True
    profit_lock_threshold_pct: float = 25.0
    profit_lock_ema_len: int = 20
    partial_tp_enabled: bool = True
    partial_tp_threshold_pct: float = 30.0
    partial_tp_fraction: float = 0.5
    max_loss_holding_days: int = 20
    atr_len: int = 14
    atr_mult: float = 2.0


@dataclass
class FilterConfig:
    near_52w_high_enabled: bool = True
    within_52w_high_pct: float = 10.0
    stage_2_trend_enabled: bool = True
    min_stock_price: float = 100.0
    max_stock_price: Optional[float] = None
    min_20d_avg_volume: int = 50000


@dataclass
class MarketRegimeConfig:
    enabled: bool = True
    index_token: int = 268041
    index_symbol: str = "NIFTY 500"
    ema_len: int = 50


@dataclass
class MomentumConfig:
    """Monthly momentum. When enabled it replaces the breakout signals in the daily scan."""
    enabled: bool = False
    slots: int = 20
    sell_below_rank: int = 50
    rebalance_day: int = 21  # day of the month
    start_date: str = ""  # holdings bought before this date belong to the breakout strategy
    universe_csvs: List[str] = field(default_factory=list)  # stock lists, used together; empty = files.universe_csv
    min_turnover_crore: float = 0.0  # buy and keep only stocks that trade at least this much a day (median of 126 days)
    min_purchase: float = 0.0  # rupees; no smaller purchase of a new stock


@dataclass
class ExecutionConfig:
    schedule_time: str = "16:05"
    timezone: str = "Asia/Kolkata"
    product_type: str = "CNC"
    exchange: str = "NSE"


@dataclass
class ChargesConfig:
    """Zerodha equity delivery (CNC) statutory charges. Rates in percent of turnover."""
    enabled: bool = True
    brokerage_pct: float = 0.0          # Zerodha delivery brokerage is ₹0
    stt_pct: float = 0.1                # Securities Transaction Tax, buy & sell
    exchange_txn_pct: float = 0.00307   # NSE transaction charge, buy & sell
    sebi_fee_pct: float = 0.0001        # ₹10 / crore, buy & sell
    stamp_duty_buy_pct: float = 0.015   # Buy side only
    gst_pct: float = 18.0               # On (brokerage + exchange txn + SEBI)
    dp_charge_per_sell: float = 15.34   # Per scrip per sell (incl. GST)


def _default_tax_regimes() -> List[Dict[str, Any]]:
    return [
        {"effective_from": "2018-04-01", "stcg_pct": 15.0, "ltcg_pct": 10.0, "ltcg_exemption": 100000.0},
        {"effective_from": "2024-07-23", "stcg_pct": 20.0, "ltcg_pct": 12.5, "ltcg_exemption": 125000.0},
    ]


@dataclass
class TaxConfig:
    """Indian capital-gains tax on listed equity (STT paid), applied in backtests."""
    enabled: bool = True
    ltcg_holding_months: int = 12        # Held MORE than 12 months => long-term
    cess_pct: float = 4.0                # Health & education cess on the tax
    surcharge_pct: float = 0.0           # Income-dependent; 0 for most individuals
    loss_carry_forward_years: int = 8
    # Rates by SALE date; the last regime whose effective_from <= sale date applies.
    # ltcg_exemption is per financial year; the FY uses the regime in force at FY end.
    regimes: List[Dict[str, Any]] = field(default_factory=_default_tax_regimes)


@dataclass
class FilesConfig:
    universe_csv: str = "data/nifty500.csv"
    state_file: str = "data/portfolio_state.json"
    cache_dir: str = "data/cache"


@dataclass
class AppConfig:
    capital: CapitalConfig = field(default_factory=CapitalConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    filters: FilterConfig = field(default_factory=FilterConfig)
    market_regime: MarketRegimeConfig = field(default_factory=MarketRegimeConfig)
    momentum: MomentumConfig = field(default_factory=MomentumConfig)
    execution: ExecutionConfig = field(default_factory=ExecutionConfig)
    charges: ChargesConfig = field(default_factory=ChargesConfig)
    tax: TaxConfig = field(default_factory=TaxConfig)
    files: FilesConfig = field(default_factory=FilesConfig)

    # Secrets & runtime flags
    kite_api_key: str = ""
    kite_access_token: str = ""
    discord_webhook_url: str = ""
    live_order_placement: bool = False
    kite_env_path: str = ""


def load_config(config_path: str | Path | None = None, env_path: str | Path | None = None) -> AppConfig:
    """
    Load settings from YAML and secrets from .env.
    If KITE_ENV_PATH is specified in .env, values from that external .env
    (e.g., nifty-strike-engine/.env) will be merged for Zerodha authentication.
    """
    # 1. Load local .env
    local_env_file = Path(env_path) if env_path else BASE_DIR / ".env"
    if local_env_file.exists():
        load_dotenv(local_env_file, override=False)

    kite_env_path = os.getenv("KITE_ENV_PATH", "").strip()
    shared_env: Dict[str, str | None] = {}
    if kite_env_path:
        shared_file = Path(kite_env_path)
        if shared_file.exists():
            shared_env = dotenv_values(shared_file)
        else:
            # Also try relative to base dir if applicable
            alt_path = BASE_DIR / kite_env_path
            if alt_path.exists():
                shared_env = dotenv_values(alt_path)

    # 2. Extract API credentials:
    # If KITE_ENV_PATH is provided, prioritize credentials from that shared file
    # so morning auto_login token updates automatically reflect here.
    kite_api_key = (
        shared_env.get("KITE_API_KEY")
        or os.getenv("KITE_API_KEY")
        or ""
    ).strip()

    kite_access_token = (
        shared_env.get("KITE_ACCESS_TOKEN")
        or os.getenv("KITE_ACCESS_TOKEN")
        or ""
    ).strip()

    discord_webhook_url = (
        os.getenv("DISCORD_WEBHOOK_URL")
        or shared_env.get("DISCORD_WEBHOOK_URL")
        or ""
    ).strip()

    live_order_placement = os.getenv("LIVE_ORDER_PLACEMENT", "false").strip().lower() in ("true", "1", "yes")

    # 3. Load settings.yaml
    cfg_file = Path(config_path) if config_path else BASE_DIR / "config" / "settings.yaml"
    raw_cfg: Dict[str, Any] = {}
    if cfg_file.exists():
        with open(cfg_file, "r", encoding="utf-8") as f:
            raw_cfg = yaml.safe_load(f) or {}

    capital_data = raw_cfg.get("capital", {})
    strategy_data = raw_cfg.get("strategy", {})
    filter_data = raw_cfg.get("filters", {})
    regime_data = raw_cfg.get("market_regime", {})
    momentum_data = raw_cfg.get("momentum", {}) or {}
    exec_data = raw_cfg.get("execution", {})
    files_data = raw_cfg.get("files", {})
    charges_data = raw_cfg.get("charges", {}) or {}
    _chg_defaults = ChargesConfig()
    tax_data = raw_cfg.get("tax", {}) or {}
    _tax_defaults = TaxConfig()

    total_cap = float(capital_data.get("total_capital", 100000.0))
    max_pos = int(capital_data.get("max_positions", 10))
    pos_sz = float(capital_data.get("position_size", total_cap / max(1, max_pos)))

    return AppConfig(
        capital=CapitalConfig(
            total_capital=total_cap,
            position_size=pos_sz,
            max_positions=max_pos,
            max_per_sector=int(capital_data.get("max_per_sector", 2)),
            dynamic_compounding=bool(capital_data.get("dynamic_compounding", False)),
            sizing_mode=str(capital_data.get("sizing_mode", "risk_pct")),
            risk_per_trade_pct=float(capital_data.get("risk_per_trade_pct", 1.25)),
            max_position_size_pct=float(capital_data.get("max_position_size_pct", 15.0)),
        ),
        strategy=StrategyConfig(
            entry_len=int(strategy_data.get("entry_len", 50)),
            exit_len=int(strategy_data.get("exit_len", 20)),
            enable_atr_stop=bool(strategy_data.get("enable_atr_stop", False)),
            max_loss_stop_pct=float(strategy_data.get("max_loss_stop_pct", 8.0)),
            exit_on_stage2_break=bool(strategy_data.get("exit_on_stage2_break", True)),
            profit_lock_threshold_pct=float(strategy_data.get("profit_lock_threshold_pct", 25.0)),
            profit_lock_ema_len=int(strategy_data.get("profit_lock_ema_len", 20)),
            partial_tp_enabled=bool(strategy_data.get("partial_tp_enabled", True)),
            partial_tp_threshold_pct=float(strategy_data.get("partial_tp_threshold_pct", 30.0)),
            partial_tp_fraction=float(strategy_data.get("partial_tp_fraction", 0.5)),
            max_loss_holding_days=int(strategy_data.get("max_loss_holding_days", 20)),
            atr_len=int(strategy_data.get("atr_len", 14)),
            atr_mult=float(strategy_data.get("atr_mult", 2.0)),
        ),
        filters=FilterConfig(
            near_52w_high_enabled=bool(filter_data.get("near_52w_high_enabled", True)),
            within_52w_high_pct=float(filter_data.get("within_52w_high_pct", 10.0)),
            stage_2_trend_enabled=bool(filter_data.get("stage_2_trend_enabled", True)),
            min_stock_price=float(filter_data.get("min_stock_price", 20.0)),
            max_stock_price=(
                float(filter_data["max_stock_price"])
                if filter_data.get("max_stock_price") not in (None, "", 0, 0.0)
                else None
            ),
            min_20d_avg_volume=int(filter_data.get("min_20d_avg_volume", 50000)),
        ),
        market_regime=MarketRegimeConfig(
            enabled=bool(regime_data.get("enabled", True)),
            index_token=int(regime_data.get("index_token", 268041)),
            index_symbol=str(regime_data.get("index_symbol", "NIFTY 500")),
            ema_len=int(regime_data.get("ema_len", 50)),
        ),
        momentum=MomentumConfig(
            enabled=bool(momentum_data.get("enabled", False)),
            slots=int(momentum_data.get("slots", 20)),
            sell_below_rank=int(momentum_data.get("sell_below_rank", 50)),
            rebalance_day=int(momentum_data.get("rebalance_day", 21)),
            start_date=str(momentum_data.get("start_date") or ""),
            universe_csvs=[str(f) for f in momentum_data.get("universe_csvs") or []],
            min_turnover_crore=float(momentum_data.get("min_turnover_crore", 0.0)),
            min_purchase=float(momentum_data.get("min_purchase", 0.0)),
        ),
        execution=ExecutionConfig(
            schedule_time=str(exec_data.get("schedule_time", "16:05")),
            timezone=str(exec_data.get("timezone", "Asia/Kolkata")),
            product_type=str(exec_data.get("product_type", "CNC")),
            exchange=str(exec_data.get("exchange", "NSE")),
        ),
        charges=ChargesConfig(
            **{
                k: type(getattr(_chg_defaults, k))(charges_data.get(k, getattr(_chg_defaults, k)))
                for k in ChargesConfig.__dataclass_fields__
            }
        ),
        tax=TaxConfig(
            enabled=bool(tax_data.get("enabled", _tax_defaults.enabled)),
            ltcg_holding_months=int(tax_data.get("ltcg_holding_months", _tax_defaults.ltcg_holding_months)),
            cess_pct=float(tax_data.get("cess_pct", _tax_defaults.cess_pct)),
            surcharge_pct=float(tax_data.get("surcharge_pct", _tax_defaults.surcharge_pct)),
            loss_carry_forward_years=int(tax_data.get("loss_carry_forward_years", _tax_defaults.loss_carry_forward_years)),
            regimes=[
                {
                    "effective_from": str(r["effective_from"]),
                    "stcg_pct": float(r["stcg_pct"]),
                    "ltcg_pct": float(r["ltcg_pct"]),
                    "ltcg_exemption": float(r["ltcg_exemption"]),
                }
                for r in tax_data.get("regimes", _tax_defaults.regimes)
            ],
        ),
        files=FilesConfig(
            universe_csv=str(files_data.get("universe_csv", "data/nifty500.csv")),
            state_file=str(files_data.get("state_file", "data/portfolio_state.json")),
            cache_dir=str(files_data.get("cache_dir", "data/cache")),
        ),
        kite_api_key=kite_api_key,
        kite_access_token=kite_access_token,
        discord_webhook_url=discord_webhook_url,
        live_order_placement=live_order_placement,
        kite_env_path=kite_env_path,
    )

