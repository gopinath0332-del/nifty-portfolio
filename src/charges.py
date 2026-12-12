"""
src/charges.py
==============
Zerodha equity delivery (CNC) transaction charges.

All rates come from `config/settings.yaml` -> `charges` (see ChargesConfig).
Buy side:  STT + exchange txn + SEBI + stamp duty + GST
Sell side: STT + exchange txn + SEBI + GST + DP charge (flat, per scrip per sell)
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Optional

from src.config import ChargesConfig

COMPONENTS = ("brokerage", "stt", "exchange_txn", "sebi", "stamp_duty", "gst", "dp")


@dataclass
class ChargeBreakdown:
    brokerage: float = 0.0
    stt: float = 0.0
    exchange_txn: float = 0.0
    sebi: float = 0.0
    stamp_duty: float = 0.0
    gst: float = 0.0
    dp: float = 0.0

    @property
    def total(self) -> float:
        return sum(getattr(self, f.name) for f in fields(self))

    def add(self, other: "ChargeBreakdown") -> None:
        for f in fields(self):
            setattr(self, f.name, getattr(self, f.name) + getattr(other, f.name))


def delivery_charges(turnover: float, side: str, cfg: Optional[ChargesConfig]) -> ChargeBreakdown:
    """
    Charges for one delivery order of value `turnover` (₹) on `side` ("buy" or "sell").
    Returns a zero breakdown when cfg is None, disabled, or turnover <= 0.
    """
    if cfg is None or not cfg.enabled or turnover <= 0:
        return ChargeBreakdown()
    if side not in ("buy", "sell"):
        raise ValueError(f"side must be 'buy' or 'sell', got {side!r}")

    brokerage = turnover * cfg.brokerage_pct / 100.0
    stt = turnover * cfg.stt_pct / 100.0
    txn = turnover * cfg.exchange_txn_pct / 100.0
    sebi = turnover * cfg.sebi_fee_pct / 100.0
    stamp = turnover * cfg.stamp_duty_buy_pct / 100.0 if side == "buy" else 0.0
    gst = (brokerage + txn + sebi) * cfg.gst_pct / 100.0
    dp = cfg.dp_charge_per_sell if side == "sell" else 0.0
    return ChargeBreakdown(brokerage, stt, txn, sebi, stamp, gst, dp)


def buy_cost_multiplier(cfg: Optional[ChargesConfig]) -> float:
    """Proportional buy-side cost factor, used to size so qty * price + charges fits in cash."""
    return 1.0 + delivery_charges(100.0, "buy", cfg).total / 100.0
