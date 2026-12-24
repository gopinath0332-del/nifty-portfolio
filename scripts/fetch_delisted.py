"""
scripts/fetch_delisted.py
=========================
Daily candles of former Nifty 500 members that Zerodha no longer lists, built from NSE's daily price files.

  venv/bin/python scripts/fetch_delisted.py          # downloads (about 5 minutes), then writes the candles
  venv/bin/python scripts/fetch_delisted.py --check  # rebuilds living companies the same way and compares them with Zerodha
  Add --microcap for the former members of the Microcap 250 (own raw file and folder).

Raw rows are kept in ../backtest-data/stocks-nse/nse-daily-files.csv, so a second run only fetches missing days. Prices are adjusted
for splits and bonuses with ../backtest-data/stocks-nse/events/corporate_actions.csv, which starts in January 2020. Dividends, rights
issues and demergers are not adjusted. Output: ../backtest-data/stocks-nse/daily-former-nifty500/SYMBOL_NSE.csv.
"""

from __future__ import annotations

import argparse
import io
import re
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.fetch_former_members import MICRO_OUT, OUT, STOCKS, missing

RAW = STOCKS / "nse-daily-files.csv"
MICROCAP = False
SITE = "https://nsearchives.nseindia.com"
OLD_FORMAT_ENDS = pd.Timestamp("2024-07-05")
SERIES = ("EQ", "BE", "BZ")  # shares only: HDFC also has warrants under the same symbol
OLD_NAMES = {"IBVENTURES": "DHANI", "TATASPONGE": "TATASTLLP", "GATI": "ACLGATI", "SHIL": "HINDWAREAP", "MONNETISPA": "JSWISPL",
             "AIONJSW": "JSWISPL"}  # traded names since 2019 -> name used in the index lists
TRUSTS = {"BAGMANE", "BIRET", "EMBASSY"}  # property trusts, left out everywhere
CONTROLS = ["LAURUSLABS", "IRCTC", "BAJFINANCE", "TATASTEEL", "APLAPOLLO", "KPITTECH"]
COLUMNS = ["day", "symbol", "series", "open", "high", "low", "close", "volume"]


def get(url: str) -> bytes:
    r = subprocess.run(["curl", "-sf", "--retry", "3", "-m", "40", "--compressed", "-A", "Mozilla/5.0", url], capture_output=True)
    if r.returncode:
        raise OSError(f"curl error {r.returncode}: {url}")
    return r.stdout


def day_rows(day: pd.Timestamp) -> pd.DataFrame:
    """The day's rows for the wanted symbols."""
    if day <= OLD_FORMAT_ENDS:
        name = f"cm{day:%d%b%Y}bhav.csv".upper().replace("CM", "cm", 1).replace("BHAV.CSV", "bhav.csv")
        with zipfile.ZipFile(io.BytesIO(get(f"{SITE}/content/historical/EQUITIES/{day:%Y}/{f'{day:%b}'.upper()}/{name}.zip"))) as z:
            d = pd.read_csv(z.open(z.namelist()[0]))
        d = d.rename(columns={"TOTTRDQTY": "volume"})
    else:
        d = pd.read_csv(io.BytesIO(get(f"{SITE}/products/content/sec_bhavdata_full_{day:%d%m%Y}.csv")), skipinitialspace=True)
        d = d.rename(columns={"TTL_TRD_QNTY": "volume", **{f"{c}_PRICE": c for c in ("OPEN", "HIGH", "LOW", "CLOSE")}})
    d = d.rename(columns=str.lower).assign(day=f"{day:%Y-%m-%d}")
    d[["symbol", "series"]] = d[["symbol", "series"]].apply(lambda c: c.astype(str).str.strip())
    d["symbol"] = d["symbol"].replace(OLD_NAMES)
    return d[d["symbol"].isin(wanted()) & d["series"].isin(SERIES)][COLUMNS]


def wanted() -> set:
    on_zerodha = {f.stem.rsplit("_", 1)[0] for f in OUT.glob("*.csv") if not f.stem.endswith("_NSE")}
    return set(missing(MICROCAP)) - on_zerodha - TRUSTS | set(CONTROLS)


def download() -> None:
    """Every trading day of the index that is not in RAW yet."""
    index = pd.read_csv("../backtest-data/index-india/NIFTY500_INDEX.csv")
    days = pd.to_datetime(index["date"].astype(str).str[:10])
    done = set(pd.read_csv(RAW)["day"]) if RAW.exists() else set()
    todo = [d for d in days[days <= "2026-12-11"] if f"{d:%Y-%m-%d}" not in done]
    failed = []

    def one(day: pd.Timestamp):
        try:
            return day_rows(day)
        except Exception as e:
            failed.append(f"{day:%Y-%m-%d} {e}")

    for i in range(0, len(todo), 100):
        with ThreadPoolExecutor(5) as pool:
            rows = [r for r in pool.map(one, todo[i:i + 100]) if r is not None]
        if rows:
            pd.concat(rows).to_csv(RAW, mode="a", header=not RAW.exists(), index=False)
        print(f"{min(i + 100, len(todo))}/{len(todo)}, {len(failed)} failed", flush=True)
    print("Missing days:", failed or "none")


def factors(symbol: str, acts: pd.DataFrame | None = None) -> dict:
    """Ex-date -> what earlier prices are multiplied by, from the wording of splits and bonuses."""
    acts = pd.read_csv(STOCKS / "events" / "corporate_actions.csv") if acts is None else acts
    acts = acts[acts["SYMBOL"].str.strip().replace(OLD_NAMES).eq(symbol) & acts["SERIES"].str.strip().isin(SERIES)]
    out = {}
    for day, text in acts[["EX-DATE", "PURPOSE"]].drop_duplicates().itertuples(index=False):
        factor = 1.0
        bonus = re.search(r"bonus\D*(\d+)\s*:\s*(\d+)", text, re.I)
        split = re.search(r"split.*?R[se]\.?\s*([\d.]+).*?to.*?R[se]\.?\s*([\d.]+)", text, re.I)
        if bonus:
            factor *= int(bonus[2]) / (int(bonus[1]) + int(bonus[2]))
        if split:
            factor *= float(split[2].rstrip(".")) / float(split[1].rstrip("."))
        if factor != 1:
            ex_date = pd.to_datetime(day, format="mixed").strftime("%Y-%m-%d")
            out[ex_date] = out.get(ex_date, 1.0) * factor  # a split and a bonus can be two rows with one date
    return out


def candles(raw: pd.DataFrame, symbol: str, acts: pd.DataFrame | None = None) -> pd.DataFrame:
    d = raw[raw["symbol"] == symbol].sort_values(["day", "volume"]).drop_duplicates("day", keep="last").reset_index(drop=True)
    d[["open", "high", "low", "close", "volume"]] = d[["open", "high", "low", "close", "volume"]].astype(float)
    for ex_date, factor in factors(symbol, acts).items():
        before = d["day"] < ex_date
        d.loc[before, ["open", "high", "low", "close"]] *= factor
        d.loc[before, "volume"] /= factor
    return d.rename(columns={"day": "date"})[["date", "open", "high", "low", "close", "volume"]]


def check() -> None:
    raw = pd.read_csv(RAW)
    for symbol in CONTROLS:
        kite = pd.read_csv(next((STOCKS / "daily").glob(f"{symbol}_*.csv")))
        both = candles(raw, symbol).merge(kite.assign(date=kite["date"].str[:10]), on="date")
        gap = (both["close_x"] / both["close_y"] - 1).abs()
        print(f"{symbol}: {len(both)} of {len(kite)} days, {factors(symbol)}, close differs by more than 0.5% on {(gap > 0.005).sum()} days, most {gap.max():.2%}")


def main() -> None:
    download()
    raw = pd.read_csv(RAW)
    for symbol in sorted(wanted() - set(CONTROLS)):
        d = candles(raw, symbol)
        gap = (d["open"] / d["close"].shift(1) - 1)
        big = [f"{d['date'][i]} {gap[i]:+.0%}" for i in gap.index[gap.abs() > 0.2]]
        d.to_csv(OUT / f"{symbol}_NSE.csv", index=False)
        print(f"{symbol}: {len(d)} days, {d['date'].min()} to {d['date'].max()}, adjusted {factors(symbol) or 'never'}, gaps above 20%: {big or 'none'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--microcap", action="store_true", help="former members of the Microcap 250")
    ap.add_argument("--check", action="store_true", help="compare living companies with Zerodha")
    args = ap.parse_args()
    if args.microcap:
        MICROCAP, OUT, RAW = True, MICRO_OUT, STOCKS / "nse-daily-files-microcap.csv"
    check() if args.check else main()
