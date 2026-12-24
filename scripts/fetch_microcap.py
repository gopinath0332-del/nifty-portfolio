"""
scripts/fetch_microcap.py
=========================
Daily candles of the Nifty Microcap 250 and Nifty Smallcap 500 stocks that daily/ does not have, for scripts/test_universe.py.

  venv/bin/python scripts/fetch_microcap.py

Writes ../backtest-data/stocks-nse/daily-beyond-nifty500/, over the same dates as daily/. Files already written are skipped, so it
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

OUT = Path("../backtest-data/stocks-nse/daily-beyond-nifty500")
LISTS = ("niftymicrocap250", "niftysmallcap500")
START, END = datetime(2019, 1, 1), datetime(2026, 12, 11)


def main() -> None:
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    tokens = {i["tradingsymbol"]: i["instrument_token"] for i in kite.instruments("NSE")}
    OUT.mkdir(parents=True, exist_ok=True)
    known = {f.stem.rsplit("_", 1)[0] for f in OUT.with_name("daily").glob("*.csv")} | set(pd.read_csv("data/nifty500.csv")["Symbol"])
    failed = []
    for symbol in sorted({s for name in LISTS for s in pd.read_csv(f"data/{name}.csv")["Symbol"]} - known):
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
