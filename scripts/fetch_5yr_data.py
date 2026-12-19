"""
scripts/fetch_5yr_data.py
=========================
Fetches and caches daily candles for all Nifty 500 constituents and the
Nifty 500 Index from Zerodha Kite Connect into ../backtest-data/.

Kite limits daily history to 2000 days per request, so long ranges are
fetched in <=1800-day chunks and stitched (deduplicated by date).

Usage:
    python scripts/fetch_5yr_data.py                     # 2021-06-01 -> today
    python scripts/fetch_5yr_data.py --start 2019-01-01  # longer history (e.g. 2020+ backtests)
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.kite_client import get_kite_client
from src.universe import UniverseManager

CHUNK_DAYS = 1800


def fetch_chunked(kc, token: int, start_dt: datetime, end_dt: datetime) -> List[dict]:
    """Fetch daily candles in <2000-day chunks with simple retry/backoff."""
    records: List[dict] = []
    cur_start = start_dt
    while cur_start <= end_dt:
        cur_end = min(cur_start + timedelta(days=CHUNK_DAYS), end_dt)
        for attempt in range(1, 4):
            try:
                time.sleep(0.35)  # stay under Kite's 3 req/sec historical limit
                recs = kc.historical_data(token, from_date=cur_start, to_date=cur_end, interval="day")
                if recs:
                    records.extend(recs)
                break
            except Exception as e:
                if attempt == 3:
                    raise
                msg = str(e)
                time.sleep((1.5 if ("Too many requests" in msg or "429" in msg) else 0.8) * attempt)
        cur_start = cur_end + timedelta(days=1)
    return records


def to_df(records: List[dict]) -> pd.DataFrame:
    """Convert Kite records to a date-sorted, deduplicated OHLCV DataFrame."""
    df = pd.DataFrame(records)
    key = pd.to_datetime(df["date"]).dt.tz_localize(None)
    df = df.assign(_k=key).drop_duplicates("_k", keep="last").sort_values("_k").drop(columns="_k")
    return df.reset_index(drop=True)


def fetch_universe(start: str) -> None:
    cfg = load_config()
    kc = get_kite_client(cfg)
    if kc is None:
        print("Error: Kite client unavailable (check KITE_ENV_PATH / access token).")
        sys.exit(1)

    um = UniverseManager(cfg, kc)
    universe = um.get_stocks_with_tokens()
    print(f"Loaded {len(universe)} stocks with mapped instrument tokens.")

    start_date = datetime.strptime(start, "%Y-%m-%d")
    end_date = datetime.now()

    cache_dir = Path("../backtest-data/stocks-nse/daily")
    cache_dir.mkdir(parents=True, exist_ok=True)
    Path("../backtest-data/index-india").mkdir(parents=True, exist_ok=True)

    # 1. Nifty 500 Index (market regime filter)
    idx_token = cfg.market_regime.index_token
    idx_file = Path("../backtest-data/index-india/NIFTY500_INDEX.csv")
    print(f"Fetching Nifty 500 Index (token {idx_token}) from {start}...")
    try:
        recs = fetch_chunked(kc, idx_token, start_date, end_date)
        if recs:
            df_idx = to_df(recs)
            df_idx.to_csv(idx_file, index=False)
            print(f"✅ Saved Nifty 500 Index: {len(df_idx)} bars to {idx_file}")
    except Exception as e:
        print(f"Failed to fetch index: {e}")

    # 2. All stocks
    total = len(universe)
    success = errors = 0
    print(f"\nDownloading {total} stocks from {start} (rate limited ~2.8 req/s)...")
    t0 = time.time()

    for i, stock in enumerate(universe, 1):
        sym, token = stock.symbol, stock.instrument_token
        if not token:
            continue
        out_path = cache_dir / f"{sym}_{token}.csv"
        try:
            recs = fetch_chunked(kc, token, start_date, end_date)
            if recs:
                df = to_df(recs)
                df.to_csv(out_path, index=False)
                success += 1
            if i % 25 == 0 or i == total:
                elapsed = time.time() - t0
                print(f"[{i}/{total}] {sym:<12} ({len(recs)} bars) | elapsed {elapsed:.0f}s")
        except Exception as e:
            errors += 1
            print(f"[{i}/{total}] Error fetching {sym}: {e}")

    total_time = time.time() - t0
    print(f"\n🎉 Done: {success}/{total} stocks in {total_time / 60:.1f} min. Errors: {errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cache Nifty 500 daily candles from Kite")
    parser.add_argument("--start", default="2021-06-01", help="First date to fetch (YYYY-MM-DD)")
    fetch_universe(parser.parse_args().start)
