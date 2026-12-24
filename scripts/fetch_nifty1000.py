"""
scripts/fetch_nifty1000.py
==========================
NSE's official Nifty 1000 list and fresh daily candles of every stock in it, for scripts/test_nifty1000.py.

  venv/bin/python scripts/fetch_nifty1000.py    # about 12 minutes; needs Zerodha. Can be restarted

Nothing is taken from the other price folders. A stock Zerodha no longer lists (HINDWAREAP, not traded since 10 December 2026) is built
from NSE's daily files in nse-daily-all/, see scripts/build_next250.py. Five years of testing need six years of prices, because the ranking looks back 12 months.
Writes ../backtest-data/stocks-nse/daily-nifty1000/SYMBOL_TOKEN.csv, index-members-nse/ind_nifty1000_list_2026-12-24.csv and
index-india/NIFTY500_INDEX_to_2026-12-24.csv.
"""

from __future__ import annotations

import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from scripts import fetch_delisted as fd
from scripts.build_microcap_lists import MEMBERS, SITE, get
from scripts.fetch_5yr_data import fetch_chunked, to_df
from src.config import load_config
from src.kite_client import get_kite_client

START, END = datetime(2020, 12, 1), datetime(2026, 12, 24)
LIST = MEMBERS / "ind_nifty1000_list_2026-12-24.csv"
OUT = Path("../backtest-data/stocks-nse/daily-nifty1000")
INDEX = Path("../backtest-data/index-india/NIFTY500_INDEX_to_2026-12-24.csv")
SUFFIXES = ("", "-BE", "-BZ", "-RR")  # RR: property trusts


class Paced:
    """Kite client for several threads that together stay under 3 history requests a second."""

    def __init__(self, kite) -> None:
        self.kite, self.lock, self.next = kite, threading.Lock(), 0.0

    def historical_data(self, *args, **kwargs):
        with self.lock:
            wait = self.next - time.monotonic()
            self.next = max(self.next, time.monotonic()) + 0.36
        time.sleep(max(wait, 0))
        return self.kite.historical_data(*args, **kwargs)


def from_nse(symbol: str, isin: str) -> pd.DataFrame:
    """Candles from NSE's daily files, found by ISIN because the symbol may have changed."""
    raw = pd.concat(pd.read_csv(f) for f in sorted((fd.STOCKS / "nse-daily-all").glob("*.csv.gz")))
    return fd.candles(raw[raw["isin"] == isin].assign(symbol=symbol), symbol)


def main() -> None:
    if not LIST.exists():
        LIST.write_bytes(get(f"{SITE}/IndexConstituent/ind_nifty1000_list.csv"))
    isins = pd.read_csv(LIST).set_index("Symbol")["ISIN Code"]
    symbols = list(isins.index)
    assert len(set(symbols)) == 1000, f"{len(set(symbols))} symbols in {LIST}"
    cfg = load_config()
    kite = get_kite_client(cfg)
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    tokens = {i["tradingsymbol"]: i["instrument_token"] for i in kite.instruments("NSE")}
    OUT.mkdir(parents=True, exist_ok=True)
    paced = Paced(kite)

    def one(job: tuple) -> str | None:
        name, token, path = job
        if path.exists():
            return None
        try:
            part = path.with_suffix(".part")
            d = from_nse(name, isins[name]) if token == "NSE" else to_df(fetch_chunked(paced, token, START, END))
            d.to_csv(part, index=False)
            part.replace(path)
        except Exception as e:
            return f"{name}: {e}"

    jobs = [("Nifty 500 index", cfg.market_regime.index_token, INDEX)]
    for s in symbols:
        token = next((tokens[s + x] for x in SUFFIXES if s + x in tokens), "NSE")
        jobs.append((s, token, OUT / f"{s}_{token}.csv"))
    with ThreadPoolExecutor(3) as pool:
        problems = [p for p in pool.map(one, jobs) if p]
    print(f"{len(list(OUT.glob('*.csv')))} of {len(symbols)} stocks in {OUT}. Problems: {problems or 'none'}")


if __name__ == "__main__":
    main()
