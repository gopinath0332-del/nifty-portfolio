"""
scripts/fetch_former_members.py
===============================
Daily candles of the companies that were in the Nifty 500 at some time since 2020 but are in none of our other folders.

  venv/bin/python scripts/fetch_former_members.py [--microcap]    # --microcap: the same for the Microcap 250 since June 2021

Reads the member lists in ../backtest-data/index-members-nse/ and writes ../backtest-data/stocks-nse/daily-former-nifty500/ (or
daily-former-microcap250/), over the same dates as daily/. Files already written are skipped. Companies Zerodha no longer lists come
from scripts/fetch_delisted.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.fetch_5yr_data import fetch_chunked, to_df
from scripts.fetch_microcap import END, START
from src.config import load_config
from src.kite_client import get_kite_client

STOCKS = Path("../backtest-data/stocks-nse")
OUT, MICRO_OUT = STOCKS / "daily-former-nifty500", STOCKS / "daily-former-microcap250"
MEMBERS = Path("../backtest-data/index-members-nse")


def missing(microcap: bool = False) -> list:
    """Today's symbols of members since 2020 without prices in the folders of the other scripts."""
    spells = pd.read_csv(MEMBERS / f"NIFTY{'MICROCAP250' if microcap else '500'}.csv")
    spells = spells[spells["end"].isna() | (spells["end"] > "2020-01-01")]
    have = {f.stem.rsplit("_", 1)[0] for d in ("daily", "daily-beyond-nifty500", *([OUT.name] if microcap else [])) for f in (STOCKS / d).glob("*.csv")}
    return sorted(set(spells["current_symbol"]) - have)


def main(microcap: bool) -> None:
    out = MICRO_OUT if microcap else OUT
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    tokens = {i["tradingsymbol"]: i["instrument_token"] for i in kite.instruments("NSE")}
    out.mkdir(parents=True, exist_ok=True)
    absent, failed = [], []
    for symbol in missing(microcap):
        token = next((tokens[s] for s in (symbol, f"{symbol}-BE", f"{symbol}-BZ") if s in tokens), None)
        path = out / f"{symbol}_{token}.csv"
        if token is None:
            absent.append(symbol)
        elif not path.exists():
            try:
                part = path.with_suffix(".part")
                to_df(fetch_chunked(kite, token, START, END)).to_csv(part, index=False)
                part.replace(path)
            except Exception as e:
                failed.append(symbol)
                print(f"{symbol}: {e}", flush=True)
    print(f"{len(list(out.glob('*.csv')))} files in {out}. Not on Zerodha: {', '.join(absent)}. Failed: {', '.join(failed) or 'none'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--microcap", action="store_true", help="former members of the Microcap 250")
    main(ap.parse_args().microcap)
