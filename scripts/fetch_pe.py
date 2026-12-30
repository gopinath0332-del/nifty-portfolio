"""
scripts/fetch_pe.py
===================
NSE's daily P/E file (every share: P/E and adjusted P/E as published that evening) into ../backtest-data/stocks-nse/daily-pe-nse/, for
scripts/test_pe_filter.py. NSE has no such file before 30 April 2024.

  venv/bin/python scripts/fetch_pe.py    # about 2 minutes; skips the days it already has
"""

from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from scripts.build_microcap_lists import get

FIRST, OUT = "2024-04-30", Path("../backtest-data/stocks-nse/daily-pe-nse")
URL = "https://nsearchives.nseindia.com/content/equities/peDetail/PE_{:%d%m%y}.csv"
INDEX = "../backtest-data/index-india/NIFTY500_INDEX_from_2015.csv"  # for the trading days


def fetch(day: pd.Timestamp) -> str:
    """Empty, or the day if NSE has no usable file for it."""
    path = OUT / f"{day:%Y-%m-%d}.csv"
    if path.exists():
        return ""
    try:
        data = get(URL.format(day))
    except subprocess.CalledProcessError:
        return path.stem
    if not data.startswith(b"SYMBOL,") or data.count(b"\n") < 1000:
        return path.stem
    part = path.with_suffix(".part")
    part.write_bytes(data)
    part.replace(path)
    return ""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    days = pd.read_csv(INDEX)
    days = pd.to_datetime(days[days.columns[0]].astype(str).str[:10])
    with ThreadPoolExecutor(3) as pool:
        failed = [d for d in pool.map(fetch, days[days >= FIRST]) if d]
    print(f"{len(list(OUT.glob('*.csv')))} days saved; no file for {', '.join(failed) or 'none'}")


if __name__ == "__main__":
    main()
