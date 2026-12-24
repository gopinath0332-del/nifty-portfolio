"""
scripts/fetch_microcap.py
=========================
Daily candles of the Nifty Microcap 250 stocks (data/niftymicrocap250.csv) for scripts/test_universe.py.

  venv/bin/python scripts/fetch_microcap.py

Writes ../backtest-data/stocks-nse/daily-microcap250/, over the same dates as daily/. Files already written are skipped, so it
can be restarted.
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

OUT = Path("../backtest-data/stocks-nse/daily-microcap250")
START, END = datetime(2019, 1, 1), datetime(2026, 12, 11)


def main() -> None:
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    tokens = {i["tradingsymbol"]: i["instrument_token"] for i in kite.instruments("NSE")}
    OUT.mkdir(parents=True, exist_ok=True)
    failed = []
    for symbol in pd.read_csv("data/niftymicrocap250.csv")["Symbol"]:
        token = tokens.get(symbol) or tokens.get(f"{symbol}-BE")  # BE: delivery-only series
        path = OUT / f"{symbol}_{token}.csv"
        if path.exists():
            continue
        try:
            part = path.with_suffix(".part")
            to_df(fetch_chunked(kite, token, START, END)).to_csv(part, index=False)
            part.replace(path)
        except Exception as e:
            failed.append(symbol)
            print(f"{symbol}: {e}", flush=True)
    print(f"{len(list(OUT.glob('*.csv')))} files in {OUT}. Failed: {', '.join(failed) or 'none'}")


if __name__ == "__main__":
    main()
