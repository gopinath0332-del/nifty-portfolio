"""
src/tax.py
==========
Indian capital-gains tax on listed equity shares (STT paid), for backtests.

Rules modelled (rates configurable in config/settings.yaml -> `tax`):
  * Short-term (held <= 12 months, Sec 111A) vs long-term (held > 12 months, Sec 112A).
  * Rate chosen by SALE date: 15% / 10% (LTCG above ₹1L) before 2024-07-23,
    20% / 12.5% (LTCG above ₹1.25L) from 2024-07-23.
  * Financial year = April..March. Set-off within the FY:
      - current LT losses   -> LT gains only
      - current ST losses   -> ST gains, then LT gains
      - brought-forward ST  -> ST gains, then LT gains;  brought-forward LT -> LT gains
    Losses are applied to the highest-rate gains first (taxpayer-optimal).
  * LTCG exemption (per FY, regime in force at FY end) applied after set-off.
  * Unabsorbed losses carried forward for `loss_carry_forward_years` FYs.
  * Tax = taxable gains x rate x (1 + surcharge) x (1 + cess).
Not modelled: basic-exemption / 87A rebate, slab income, intra-year advance-tax interest.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.config import TaxConfig


def fy_of(dt: pd.Timestamp) -> int:
    """Financial-year start year (FY 2024-25 -> 2024)."""
    return dt.year if dt.month >= 4 else dt.year - 1


def fy_label(fy: int) -> str:
    return f"FY {fy}-{str(fy + 1)[-2:]}"


def is_long_term(entry_dt: pd.Timestamp, exit_dt: pd.Timestamp, months: int = 12) -> bool:
    """Long-term if held MORE than `months` months."""
    return pd.Timestamp(exit_dt) > pd.Timestamp(entry_dt) + pd.DateOffset(months=months)


def regime_for(dt: pd.Timestamp, cfg: TaxConfig) -> Tuple[int, Dict]:
    """(index, regime dict) in force on date `dt`."""
    chosen = (0, cfg.regimes[0])
    for i, r in enumerate(sorted(cfg.regimes, key=lambda r: r["effective_from"])):
        if pd.Timestamp(r["effective_from"]) <= pd.Timestamp(dt):
            chosen = (i, r)
    return chosen


def gold_etf_tax(bought: pd.Timestamp, sold: pd.Timestamp, slab_pct: float) -> Tuple[str, float]:
    """(kind, rate %) of a gain on a gold ETF, by the rules in force on the sale date.

    Before 2024-07-23 long term meant over 36 months, at 20% (its indexation is left out, so the tax is a little too high).
    Units bought from April 2023 and sold before April 2025 always paid the slab rate. Otherwise 12.5% after 12 months.
    """
    if sold < pd.Timestamp("2025-04-01") and bought >= pd.Timestamp("2023-04-01"):
        return "ST", slab_pct
    old = sold < pd.Timestamp("2024-07-23")
    return ("LT", 20.0 if old else 12.5) if is_long_term(bought, sold, 36 if old else 12) else ("ST", slab_pct)


@dataclass
class FyTaxResult:
    fy: int
    st_gains: float = 0.0          # Gross positive ST gains
    st_losses: float = 0.0         # Gross ST losses (positive number)
    lt_gains: float = 0.0
    lt_losses: float = 0.0
    bf_losses_used: float = 0.0    # Brought-forward losses absorbed this FY
    exemption_used: float = 0.0
    taxable_st: float = 0.0
    taxable_lt: float = 0.0
    tax: float = 0.0               # Including surcharge and cess
    carry_forward: float = 0.0     # Total unabsorbed losses after this FY

    @property
    def label(self) -> str:
        return fy_label(self.fy)


@dataclass
class _Loss:
    origin_fy: int
    kind: str      # "ST" or "LT"
    amount: float


@dataclass
class CapitalGainsTaxBook:
    cfg: TaxConfig
    events: List[tuple] = field(default_factory=list)  # (sale day, kind, gain) or (sale day, kind, gain, own rate %)
    carried: List[_Loss] = field(default_factory=list)
    results: List[FyTaxResult] = field(default_factory=list)

    def record(self, sale_dt: pd.Timestamp, kind: str, gain: float, rate: Optional[float] = None) -> None:
        """rate: tax rate in % when it is not the one of shares, as on a gold ETF. Such a long-term gain has no yearly exemption."""
        if kind not in ("ST", "LT"):
            raise ValueError(f"kind must be 'ST' or 'LT', got {kind!r}")
        self.events.append((pd.Timestamp(sale_dt), kind, float(gain), rate))

    def _buckets(self, fy: int):
        """Positive gains per (kind, rate) and gross losses per kind for one FY."""
        gains: Dict[Tuple[str, float], float] = {}
        losses = {"ST": 0.0, "LT": 0.0}
        for dt, kind, g, *own in self.events:
            if fy_of(dt) != fy:
                continue
            if g >= 0:
                _, reg = regime_for(dt, self.cfg)
                rate = own[0] if own and own[0] is not None else reg["stcg_pct"] if kind == "ST" else reg["ltcg_pct"]
                if own and own[0] is not None and kind == "LT":
                    kind = "LT, no exemption"
                gains[(kind, rate)] = gains.get((kind, rate), 0.0) + g
            else:
                losses[kind] += -g
        return gains, losses

    @staticmethod
    def _absorb(gains: Dict[Tuple[str, float], float], kinds: Tuple[str, ...], amount: float) -> float:
        """Offset `amount` of loss against gains of `kinds`, highest rate first. Returns unabsorbed loss."""
        for key in sorted((k for k in gains if k[0] in kinds), key=lambda k: (-k[1], k[0] == "LT")):  # exempt gains last
            if amount <= 0:
                break
            used = min(gains[key], amount)
            gains[key] -= used
            amount -= used
        return amount

    def settle_fy(self, fy: int) -> FyTaxResult:
        """Compute tax for financial year `fy`, update loss carry-forward, and return the result."""
        gains, losses = self._buckets(fy)
        res = FyTaxResult(
            fy=fy,
            st_gains=sum(v for (k, _), v in gains.items() if k == "ST"),
            lt_gains=sum(v for (k, _), v in gains.items() if k != "ST"),
            st_losses=losses["ST"],
            lt_losses=losses["LT"],
        )

        # 1. Current-year set-off
        every_lt = ("LT", "LT, no exemption")
        lt_left = self._absorb(gains, every_lt, losses["LT"])
        st_left = self._absorb(gains, ("ST", *every_lt), losses["ST"])

        # 2. Brought-forward losses (oldest first), dropping expired ones
        valid = [l for l in self.carried if fy - l.origin_fy <= self.cfg.loss_carry_forward_years]
        for loss in sorted(valid, key=lambda l: l.origin_fy):
            before = loss.amount
            loss.amount = self._absorb(gains, ("ST", *every_lt) if loss.kind == "ST" else every_lt, loss.amount)
            res.bf_losses_used += before - loss.amount
        self.carried = [l for l in valid if l.amount > 0.005]

        # 3. LTCG exemption (regime in force at FY end)
        _, reg_end = regime_for(pd.Timestamp(f"{fy + 1}-03-31"), self.cfg)
        exemption = reg_end["ltcg_exemption"]
        before_lt = sum(v for (k, _), v in gains.items() if k == "LT")
        self._absorb(gains, ("LT",), exemption)
        res.exemption_used = before_lt - sum(v for (k, _), v in gains.items() if k == "LT")

        # 4. Tax
        res.taxable_st = sum(v for (k, _), v in gains.items() if k == "ST")
        res.taxable_lt = sum(v for (k, _), v in gains.items() if k != "ST")
        base_tax = sum(v * rate / 100.0 for (_, rate), v in gains.items())
        res.tax = base_tax * (1 + self.cfg.surcharge_pct / 100.0) * (1 + self.cfg.cess_pct / 100.0)

        # 5. Carry forward this FY's unabsorbed losses
        if lt_left > 0.005:
            self.carried.append(_Loss(fy, "LT", lt_left))
        if st_left > 0.005:
            self.carried.append(_Loss(fy, "ST", st_left))
        res.carry_forward = sum(l.amount for l in self.carried)

        self.results.append(res)
        return res

    def preview_fy(self, fy: int, extra: Optional[List[Tuple[pd.Timestamp, str, float]]] = None) -> FyTaxResult:
        """Tax for `fy` including hypothetical `extra` events, without changing the book."""
        clone = CapitalGainsTaxBook(
            self.cfg,
            events=list(self.events) + list(extra or []),
            carried=[_Loss(l.origin_fy, l.kind, l.amount) for l in self.carried],
        )
        return clone.settle_fy(fy)
