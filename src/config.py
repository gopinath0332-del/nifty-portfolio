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
from typing import Any, Dict, List

import yaml
from dotenv import dotenv_values, load_dotenv

# Base directory of the repository
BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class CapitalConfig:
    total_capital: float = 100000.0


@dataclass
class MomentumConfig:
    """The live strategy: monthly momentum."""
    slots: int = 20
    sell_below_rank: int = 50
    rebalance_day: int = 21  # day of the month
    start_date: str = ""  # holdings bought before this date are cleared by the first list
    universe_csvs: List[str] = field(default_factory=list)  # stock lists, used together; empty = files.universe_csv
    min_turnover_crore: float = 0.0  # buy and keep only stocks that trade at least this much a day (median of 126 days)
    min_purchase: float = 0.0  # rupees; no smaller purchase of a new stock
    index_token: int = 268041  # Zerodha token of the Nifty 500 index, whose newest candle gives the price date


@dataclass
class ExecutionConfig:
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
    momentum_data = raw_cfg.get("momentum", {}) or {}
    exec_data = raw_cfg.get("execution", {})
    files_data = raw_cfg.get("files", {})
    charges_data = raw_cfg.get("charges", {}) or {}
    _chg_defaults = ChargesConfig()
    tax_data = raw_cfg.get("tax", {}) or {}
    _tax_defaults = TaxConfig()

    return AppConfig(
        capital=CapitalConfig(total_capital=float(capital_data.get("total_capital", 100000.0))),
        momentum=MomentumConfig(
            slots=int(momentum_data.get("slots", 20)),
            sell_below_rank=int(momentum_data.get("sell_below_rank", 50)),
            rebalance_day=int(momentum_data.get("rebalance_day", 21)),
            start_date=str(momentum_data.get("start_date") or ""),
            universe_csvs=[str(f) for f in momentum_data.get("universe_csvs") or []],
            min_turnover_crore=float(momentum_data.get("min_turnover_crore", 0.0)),
            min_purchase=float(momentum_data.get("min_purchase", 0.0)),
            index_token=int(momentum_data.get("index_token", 268041)),
        ),
        execution=ExecutionConfig(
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

