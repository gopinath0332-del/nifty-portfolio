"""
scripts/fetch_etf.py
====================
Daily candles of an NSE ETF, as far back as Zerodha has them, into ../backtest-data/etf-nse/daily/.

  venv/bin/python scripts/fetch_etf.py            # GOLDBEES
  venv/bin/python scripts/fetch_etf.py SYMBOL
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.fetch_5yr_data import fetch_chunked, to_df
from src.config import load_config
from src.kite_client import get_kite_client
from src.momentum import CLOSE_READY

OUT = Path("../backtest-data/etf-nse/daily")
START = datetime(2007, 1, 1)  # before the first Indian gold ETF


def main(symbol: str) -> None:
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    token = kite.ltp([f"NSE:{symbol}"])[f"NSE:{symbol}"]["instrument_token"]
    now = datetime.now()
    df = to_df(fetch_chunked(kite, token, START, now))
    if now.strftime("%H:%M") < CLOSE_READY:  # today's candle is unfinished
        df = df[df["date"].astype(str).str[:10] < f"{now:%Y-%m-%d}"]
    path = OUT / f"{symbol}_{token}.csv"
    if path.exists():
        old = pd.read_csv(path)
        if str(df["date"].iloc[0])[:10] > old["date"].iloc[0][:10] or len(df) < len(old):
            sys.exit(f"The new history is shorter than {path}. Nothing was written.")
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    print(f"{path}: {len(df)} days, {str(df['date'].iloc[0])[:10]} to {str(df['date'].iloc[-1])[:10]}")


if __name__ == "__main__":
    main(sys.argv[1].upper() if len(sys.argv) > 1 else "GOLDBEES")
