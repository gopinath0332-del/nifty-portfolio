"""
tests/test_charges.py
=====================
Unit tests for Zerodha equity delivery (CNC) charges and their use in the backtester.
"""

import numpy as np
import pandas as pd
import pytest

from scripts.backtest import PortfolioBacktester
from src.charges import buy_cost_multiplier, delivery_charges
from src.config import ChargesConfig, load_config
from src.indicators import compute_indicators


def test_buy_charges_on_one_lakh():
    c = delivery_charges(100000.0, "buy", ChargesConfig())
    assert c.brokerage == 0.0
    assert c.stt == pytest.approx(100.0)          # 0.1%
    assert c.exchange_txn == pytest.approx(3.07)  # 0.00307%
    assert c.sebi == pytest.approx(0.10)          # ₹10 / crore
    assert c.stamp_duty == pytest.approx(15.0)    # 0.015% buy side
    assert c.gst == pytest.approx(0.18 * 3.17)    # 18% on txn + SEBI
    assert c.dp == 0.0
    assert c.total == pytest.approx(100 + 3.07 + 0.10 + 15.0 + 0.5706)


def test_sell_charges_on_one_lakh():
    c = delivery_charges(100000.0, "sell", ChargesConfig())
    assert c.stamp_duty == 0.0
    assert c.dp == pytest.approx(15.34)
    assert c.total == pytest.approx(100 + 3.07 + 0.10 + 0.5706 + 15.34)


def test_charges_disabled_or_empty():
    assert delivery_charges(100000.0, "buy", None).total == 0.0
    assert delivery_charges(100000.0, "sell", ChargesConfig(enabled=False)).total == 0.0
    assert delivery_charges(0.0, "sell", ChargesConfig()).total == 0.0
    with pytest.raises(ValueError):
        delivery_charges(100.0, "short", ChargesConfig())


def test_buy_cost_multiplier():
    assert buy_cost_multiplier(None) == 1.0
    assert buy_cost_multiplier(ChargesConfig()) == pytest.approx(1.0 + 118.7406 / 100000.0)


def test_settings_yaml_loads_charges():
    cfg = load_config()
    assert cfg.charges.enabled is True
    assert cfg.charges.stt_pct == pytest.approx(0.1)
    assert cfg.charges.brokerage_pct == 0.0
    assert cfg.charges.dp_charge_per_sell > 0


def _trending_stock(seed: int, n: int = 420) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", periods=n, freq="B")
    # Up-trend with periodic pullbacks so both breakouts and exits occur
    drift = np.where((np.arange(n) // 60) % 2 == 0, 0.9, -0.6)
    close = 200 + np.cumsum(drift + rng.normal(0, 1.5, n))
    close = np.maximum(close, 120)
    df = pd.DataFrame({
        "date": dates,
        "open": close + rng.normal(0, 0.5, n),
        "high": close + rng.uniform(0.5, 2.5, n),
        "low": close - rng.uniform(0.5, 2.5, n),
        "close": close,
        "volume": rng.integers(80000, 300000, n),
    })
    df["dt"] = df["date"]
    return compute_indicators(df, entry_len=50, exit_len=20, lookback_52w=252)


def _run(charges_cfg):
    bt = PortfolioBacktester(
        initial_capital=200000.0,
        max_positions=5,
        use_market_regime=False,
        start_date="2024-06-01",
        partial_tp_enabled=False,
        charges_cfg=charges_cfg,
    )
    stock_dfs = {f"SYN{i}": _trending_stock(i) for i in range(4)}
    return bt.run(stock_dfs)


def test_backtest_applies_delivery_charges():
    net = _run(ChargesConfig())
    gross = _run(None)

    assert net["total_trades"] > 0
    assert net["charges_enabled"] and not gross["charges_enabled"]
    assert gross["total_charges"] == 0.0
    assert net["total_charges"] > 0.0
    assert net["ending_equity"] < gross["ending_equity"]

    for t in net["closed_trades"]:
        assert t.charges > 0
        assert t.pnl == pytest.approx(t.gross_pnl - t.charges, abs=0.02)

    # Ledger covers closed trades plus buy charges of any still-open positions
    assert net["total_charges"] >= sum(t.charges for t in net["closed_trades"]) - 0.05
    assert sum(net["charges_breakdown"].values()) == pytest.approx(net["total_charges"])
    assert net["charges_breakdown"]["brokerage"] == 0.0
    assert net["yearly_df"]["charges"].sum() == pytest.approx(net["total_charges"])
