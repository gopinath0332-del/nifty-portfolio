"""
scripts/build_next250.py
========================
The 250 companies just below the Nifty 500 and Microcap 250, month by month since July 2021, with their prices.

  venv/bin/python scripts/build_next250.py    # about 10 minutes the first time; needs Zerodha. Can be restarted

The Nifty 1000 is those 750 companies and 250 more, but NSE launched it on 12 November 2026 and no older list exists. NSE picks the 250
by market value, which needs old share counts. Here they are the most traded instead: on the 1st of each month, the 250 companies
outside the 750 with the highest median daily turnover over the 126 trading days before. No later information is used. Two of NSE's own
conditions are kept: traded on 90% of those days, and not in the BZ series (companies that break listing rules).

Writes in ../backtest-data/: stocks-nse/nse-daily-all/ (every share on every day, one file a day, unadjusted),
index-members-nse/NEXT250_BY_TURNOVER.csv (same columns as the other lists) and stocks-nse/daily-next250/ (candles no other folder has:
SYMBOL_TOKEN.csv from Zerodha, SYMBOL_NSE.csv built from the daily files for companies Zerodha no longer lists).
"""

from __future__ import annotations

import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from scripts import fetch_delisted as fd
from scripts.build_microcap_lists import MEMBERS, RENAMES, get, latest_name
from scripts.fetch_5yr_data import fetch_chunked, to_df
from scripts.fetch_microcap import END, START
from src.config import load_config
from src.kite_client import get_kite_client

RAW, OUT, LIST = fd.STOCKS / "nse-daily-all", fd.STOCKS / "daily-next250", MEMBERS / "NEXT250_BY_TURNOVER.csv"
FIRST_RAW, FIRST_LIST = "2020-06-01", "2021-07-01"  # 12 months of prices before the first check
SIZE, DAYS, MIN_DAYS = 250, 126, 113
COVERAGE = 0.95  # a Zerodha file with fewer of the days NSE has is replaced by NSE's own prices
NEW_NAMES = {"TradDt": "day", "TckrSymb": "symbol", "SctySrs": "series", "OpnPric": "open", "HghPric": "high", "LwPric": "low",
             "ClsPric": "close", "TtlTradgVol": "volume", "TtlTrfVal": "turnover"}
COLUMNS = ["day", "symbol", "isin", "series", "open", "high", "low", "close", "volume", "turnover"]


def download(folder: Path = RAW, first: str = FIRST_RAW, last: str = f"{END:%Y-%m-%d}", index_csv: str = "../backtest-data/index-india/NIFTY500_INDEX.csv") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    index = pd.to_datetime(pd.read_csv(index_csv)["date"].astype(str).str[:10])
    days = [d for d in index if first <= f"{d:%Y-%m-%d}" <= last]

    def one(day: pd.Timestamp) -> str | None:
        path = folder / f"{day:%Y-%m-%d}.csv.gz"
        if path.exists():
            return None
        old = day <= fd.OLD_FORMAT_ENDS
        month = f"{day:%b}".upper()
        url = (f"content/historical/EQUITIES/{day:%Y}/{month}/cm{day:%d}{month}{day:%Y}bhav.csv.zip" if old
               else f"content/cm/BhavCopy_NSE_CM_0_0_0_{day:%Y%m%d}_F_0000.csv.zip")
        try:
            with zipfile.ZipFile(io.BytesIO(fd.get(f"{fd.SITE}/{url}"))) as z:
                d = pd.read_csv(z.open(z.namelist()[0]))
            d = d.rename(columns={"TOTTRDQTY": "volume", "TOTTRDVAL": "turnover"} if old else NEW_NAMES).rename(columns=str.lower)
            d = d.assign(day=f"{day:%Y-%m-%d}")[COLUMNS]
            part = path.with_suffix(".part")
            # INE: Indian companies, so no exchange-traded funds. The series leaves out small-company listings, bonds and trusts
            d[d["series"].isin(fd.SERIES) & d["isin"].str.startswith("INE")].to_csv(part, index=False, compression="gzip")
            part.replace(path)
        except Exception as e:
            return f"{day:%Y-%m-%d}: {e}"

    with ThreadPoolExecutor(6) as pool:
        failed = [f for f in pool.map(one, days) if f]
    if failed:
        sys.exit("Missing days, run again:\n" + "\n".join(failed))
    print(f"{len(days)} daily files in {folder}", flush=True)


def load(renames: Dict[str, List[Tuple[str, str]]], folders: Tuple[Path, ...] = (RAW,)) -> pd.DataFrame:
    """All rows under each company's latest symbol, one row per company and day."""
    raw = pd.concat(pd.read_csv(f, keep_default_na=False, na_values=[""]) for folder in folders for f in sorted(folder.glob("*.csv.gz")))
    renamed = raw["symbol"].isin(renames)
    pairs = raw.loc[renamed, ["symbol", "day"]]
    raw.loc[renamed, "symbol"] = [latest_name(s, d, renames) for s, d in pairs.itertuples(index=False)]
    raw["symbol"] = raw["symbol"].replace(fd.OLD_NAMES)
    return raw.sort_values(["day", "volume"]).drop_duplicates(["day", "symbol"], keep="last")


def next_most_traded(turnover: pd.DataFrame, month: str, taken: set, size: int = SIZE) -> List[str]:
    """The `size` companies with the highest median turnover over the DAYS trading days before `month`, without those in `taken`."""
    before = turnover.loc[turnover.index < month].tail(DAYS)
    typical = before.median()[before.count() >= MIN_DAYS]
    return list(typical.drop(list(taken & set(typical.index))).sort_index().sort_values(ascending=False, kind="stable").index[:size])


def spells(lists: Dict[str, List[str]]) -> pd.DataFrame:
    """Monthly lists as unbroken memberships: `end` is the first month without the company, empty if still in."""
    since, out = {}, []
    for month, names in sorted(lists.items()):
        out += [(s, s, since.pop(s), month) for s in sorted(set(since) - set(names))]
        since.update({s: month for s in names if s not in since})
    return pd.DataFrame(out + [(s, s, m, None) for s, m in sorted(since.items())], columns=["current_symbol", "symbol_at_entry", "start", "end"])


def large(month: str) -> set:
    """Members of the Nifty 500 and Microcap 250 on that day."""
    d = pd.concat(pd.read_csv(MEMBERS / f"{n}.csv") for n in ("NIFTY500", "NIFTYMICROCAP250")).fillna({"end": "9999"})
    return set(d.loc[(d["start"] <= month) & (month < d["end"]), "current_symbol"])


def bz(series: pd.DataFrame, month: str) -> set:
    """Companies whose last trade before `month` was in the BZ series."""
    last = series.loc[series.index < month].tail(DAYS).ffill().iloc[-1]
    return set(last.index[last == "BZ"])


def compare(kite: pd.DataFrame, nse: pd.DataFrame) -> Tuple[float, int]:
    """Share of NSE's days that the Zerodha candles have, and the days on which the daily change differs by more than 2 points."""
    k = kite.assign(date=kite["date"].astype(str).str[:10]).set_index("date")["close"]
    both = pd.DataFrame({"kite": k[~k.index.duplicated()], "nse": nse.set_index("date")["close"]}).dropna()
    change = both.pct_change().dropna()
    return len(both) / len(nse), int(((change["kite"] - change["nse"]).abs() > 0.02).sum())


def prices(raw: pd.DataFrame, symbols: set) -> None:
    others = {f.stem.rsplit("_", 1)[0] for d in fd.STOCKS.glob("daily*") if d.is_dir() and d.name not in (OUT.name, "daily-from-2017") for f in d.glob("*.csv")}
    OUT.mkdir(parents=True, exist_ok=True)
    todo = sorted(symbols - others)
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    tokens = {i["tradingsymbol"]: i["instrument_token"] for i in kite.instruments("NSE")}
    print(f"{len(todo)} companies have no prices in the other folders", flush=True)
    failed = []
    for n, symbol in enumerate(todo, 1):
        token = next((tokens[s] for s in (symbol, f"{symbol}-BE", f"{symbol}-BZ") if s in tokens), "NSE")
        path = OUT / f"{symbol}_{token}.csv"
        if not list(OUT.glob(f"{symbol}_*.csv")):
            try:
                nse = d = fd.candles(raw, symbol)
                if token != "NSE":
                    d = to_df(fetch_chunked(kite, token, START, END))
                    share, differs = compare(d, nse)
                    if share < COVERAGE:
                        print(f"{symbol}: Zerodha has {share:.0%} of the days, NSE's prices used", flush=True)
                        d, path = nse, OUT / f"{symbol}_NSE.csv"
                    elif differs > 3:
                        print(f"{symbol}: daily change differs from NSE's on {differs} days", flush=True)
                part = path.with_suffix(".part")
                d.to_csv(part, index=False)
                part.replace(path)
            except Exception as e:
                failed.append(symbol)
                print(f"{symbol}: {e}", flush=True)
        if n % 50 == 0:
            print(f"{n}/{len(todo)}", flush=True)
    print(f"{len(list(OUT.glob('*_NSE.csv')))} of {len(list(OUT.glob('*.csv')))} files are not from Zerodha. Failed: {', '.join(failed) or 'none'}")


def main() -> None:
    download()
    renames: Dict[str, List[Tuple[str, str]]] = {}
    for old, new, day in pd.read_csv(io.BytesIO(get(RENAMES)))[["old_symbol", "new_symbol", "effective_date"]].itertuples(index=False):
        renames.setdefault(old, []).append((day, new))
    raw = load(renames)
    turnover = raw.pivot(index="day", columns="symbol", values="turnover")
    months = [f"{m:%Y-%m-%d}" for m in pd.date_range(FIRST_LIST, END, freq="MS")]
    series = raw.pivot(index="day", columns="symbol", values="series")
    taken = {m: large(m) for m in months}
    several = raw.groupby("isin")["symbol"].unique()
    print("One company under two names:", [list(x) for x in several[several.str.len() > 1]] or "none")
    for m in months[::6]:
        print(f"{m}: members of the 750 not traded under that name in the 6 months before: "
              f"{sorted(taken[m] - set(turnover.loc[turnover.index < m].tail(DAYS).dropna(axis=1, how='all').columns))}")
    d = spells({m: next_most_traded(turnover, m, taken[m] | bz(series, m)) for m in months})
    d.to_csv(LIST, index=False)
    print(f"{d['current_symbol'].nunique()} companies in {LIST}", flush=True)
    fd.OLD_NAMES.update({old: latest_name(old, FIRST_RAW, renames) for old in renames})  # splits are listed under the old name
    prices(raw, set(d["current_symbol"]))


if __name__ == "__main__":
    main()
