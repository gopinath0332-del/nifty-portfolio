"""
scripts/test_supertrend_exit.py
===============================
Research benchmark: the live monthly momentum rule (version L) that also sells a stock closing below its Supertrend.

  venv/bin/python scripts/test_supertrend_exit.py    # writes reports/supertrend_exit.csv

Same rules, costs, kinds of run and five checks as scripts/test_ema_exit.py, with L as the only comparison.
  L              sell below rank 100 (no Supertrend rule), the live rule
  daily          L, and sell at the next open while the Supertrend (10, 3) on daily candles is in its sell state; the cash
                 waits for the next monthly check
  monthly        L, and look at that same Supertrend only at the monthly check
  daily (7, 3)   as daily, with the faster setting. Information only
  weekly candles   as daily, with Supertrend (10, 3) on weekly candles, known after the week's last close. Information only
A stock in the sell state is not bought either. The settings and checks were fixed before running; 10, 3 is TradingView's default.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm

SIGNALS = {"daily": ("daily", 10, 3.0, False), "monthly": ("monthly", 10, 3.0, False), "daily (7, 3)": ("daily", 7, 3.0, False),
           "weekly candles": ("daily", 10, 3.0, True)}  # name -> when it is checked, ATR length, multiplier, weekly candles


def compute_supertrend(df: pd.DataFrame, period: int = 7, multiplier: float = 3.0) -> pd.DataFrame:
    """Supertrend as on TradingView and Chartink."""
    hl2 = (df["high"] + df["low"]) / 2.0
    hl = df["high"] - df["low"]
    hcp = (df["high"] - df["close"].shift(1)).abs()
    lcp = (df["low"] - df["close"].shift(1)).abs()
    tr = pd.concat([hl, hcp, lcp], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    basic_upper = hl2 + multiplier * atr
    basic_lower = hl2 - multiplier * atr

    n = len(df)
    final_upper = np.zeros(n)
    final_lower = np.zeros(n)
    supertrend = np.zeros(n)
    direction = np.ones(n)

    close = df["close"].values
    bu = basic_upper.values
    bl = basic_lower.values

    start_idx = period
    final_upper[:start_idx] = bu[:start_idx]
    final_lower[:start_idx] = bl[:start_idx]
    supertrend[:start_idx] = bl[:start_idx]

    for i in range(start_idx, n):
        # Lower band
        if bl[i] > final_lower[i - 1] or close[i - 1] < final_lower[i - 1]:
            final_lower[i] = bl[i]
        else:
            final_lower[i] = final_lower[i - 1]

        # Upper band
        if bu[i] < final_upper[i - 1] or close[i - 1] > final_upper[i - 1]:
            final_upper[i] = bu[i]
        else:
            final_upper[i] = final_upper[i - 1]

        # Direction & Supertrend
        if direction[i - 1] == 1:
            if close[i] < final_lower[i]:
                direction[i] = -1
                supertrend[i] = final_upper[i]
            else:
                direction[i] = 1
                supertrend[i] = final_lower[i]
        else:
            if close[i] > final_upper[i]:
                direction[i] = 1
                supertrend[i] = final_lower[i]
            else:
                direction[i] = -1
                supertrend[i] = final_upper[i]

    df["supertrend"] = supertrend
    df["supertrend_dir"] = direction
    return df


def in_sell_state(dfs: Dict[str, pd.DataFrame], calendar: pd.DatetimeIndex, period: int, multiplier: float, weekly: bool) -> pd.DataFrame:
    """True where the stock's last finished candle before the day closed on the sell side of its Supertrend."""
    out = {}
    for s, d in dfs.items():
        d = d.set_index("dt")[["high", "low", "close"]]
        if weekly:
            d = d.resample("W-FRI").agg({"high": "max", "low": "min", "close": "last"}).dropna()  # labelled with the Friday
        sell = compute_supertrend(d.copy(), period, multiplier)["supertrend_dir"] < 0
        out[s] = sell.astype(float).reindex(calendar - pd.Timedelta(days=1), method="ffill").to_numpy() == 1
    return pd.DataFrame(out, index=calendar)


def init() -> None:
    mm.init()
    ex.RULES = {"L": (100, None), **{name: (100, when) for name, (when, *_) in SIGNALS.items()}}
    ex.WEAK.update({name: in_sell_state(mm.DFS, mm.CLOSES.index, *setting) for name, (_, *setting) in SIGNALS.items()})


if __name__ == "__main__":
    ex.report(init, Path("reports/supertrend_exit.csv"), ("daily", "monthly"), ("L",), "Supertrend")
