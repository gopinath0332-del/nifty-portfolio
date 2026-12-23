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

import pandas as pd

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts.test_chartink_supertrend import compute_supertrend

SIGNALS = {"daily": ("daily", 10, 3.0, False), "monthly": ("monthly", 10, 3.0, False), "daily (7, 3)": ("daily", 7, 3.0, False),
           "weekly candles": ("daily", 10, 3.0, True)}  # name -> when it is checked, ATR length, multiplier, weekly candles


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
