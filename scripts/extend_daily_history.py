"""
scripts/extend_daily_history.py
===============================
Adds June 2017 to December 2018 in front of the shared daily candles, for backtests that start in 2019.

  venv/bin/python scripts/extend_daily_history.py

Reads ../backtest-data/stocks-nse/daily/ (from 2019-01-01) and never changes it, because past results depend on it.
Writes ../backtest-data/stocks-nse/daily-from-2017/ and ../backtest-data/index-india/NIFTY500_INDEX_from_2017.csv.
January 2019 is downloaded again as an overlap: if its closes differ by more than 0.5% (a split or bonus since the
first download), the whole history is downloaded again. Files already written are skipped, so it can be restarted.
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

DATA = Path("../backtest-data")
START, OVERLAP_END = datetime(2017, 6, 1), datetime(2019, 1, 31)
MAX_DIFF = 0.005


def join(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame | None:
    """`old` up to where `new` starts, then `new`. None if they share no day or their closes disagree."""
    a, b = (d.assign(day=d["date"].astype(str).str[:10]) for d in (old, new))
    both = a.merge(b, on="day")
    if both.empty or ((both["close_x"] / both["close_y"] - 1).abs() > MAX_DIFF).any():
        return None
    return pd.concat([a[a["day"] < b["day"].min()], b]).drop(columns="day").reset_index(drop=True)


def main() -> None:
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    out_dir = DATA / "stocks-nse" / "daily-from-2017"
    out_dir.mkdir(parents=True, exist_ok=True)
    index = DATA / "index-india"
    jobs = [(index / "NIFTY500_INDEX.csv", index / "NIFTY500_INDEX_from_2017.csv", load_config().market_regime.index_token)]
    jobs += [(f, out_dir / f.name, int(f.stem.rsplit("_", 1)[1])) for f in sorted((DATA / "stocks-nse" / "daily").glob("*.csv"))]

    count = {"joined": 0, "no older prices": 0, "downloaded again": 0, "already there": 0}
    failed = []
    for n, (source, target, token) in enumerate(jobs, 1):
        if target.exists():
            count["already there"] += 1
            continue
        try:
            new = pd.read_csv(source)
            records = fetch_chunked(kite, token, START, OVERLAP_END)
            if not records:
                result, how = new, "no older prices"
            else:
                result, how = join(to_df(records), new), "joined"
                if result is None:
                    last = datetime.fromisoformat(str(new["date"].iloc[-1])[:10])
                    result, how = to_df(fetch_chunked(kite, token, START, last)), "downloaded again"
                    print(f"{source.stem}: overlap differs, downloaded again", flush=True)
            part = target.with_suffix(".part")
            result.to_csv(part, index=False)
            part.replace(target)
            count[how] += 1
        except Exception as e:
            failed.append(source.stem)
            print(f"{source.stem}: {e}", flush=True)
        if n % 50 == 0:
            print(f"{n}/{len(jobs)} {count}", flush=True)
    print(f"Done: {count}. Failed: {', '.join(failed) or 'none'}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
