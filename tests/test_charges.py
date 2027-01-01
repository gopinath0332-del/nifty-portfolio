"""
tests/test_charges.py
=====================
Unit tests for Zerodha equity delivery (CNC) charges.
"""

import pytest

from src.charges import buy_cost_multiplier, delivery_charges
from src.config import ChargesConfig, load_config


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
