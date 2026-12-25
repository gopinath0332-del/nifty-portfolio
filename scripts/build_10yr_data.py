"""
scripts/build_10yr_data.py
==========================
Data for scripts/test_10yr.py: lists as they stood and prices from October 2015 to December 2026.

  venv/bin/python scripts/build_10yr_data.py raw       # NSE's daily files, splits and bonuses, market values, index (Zerodha)
  venv/bin/python scripts/build_10yr_data.py lists     # the stand-in for the Microcap 250
  venv/bin/python scripts/build_10yr_data.py prices    # one fresh download of every company in any list (Zerodha, about 30 minutes)
  venv/bin/python scripts/build_10yr_data.py update    # adds the days since then to those prices and the index (Zerodha and NSE, about 8 minutes)
Each step can be restarted. Nothing that exists in ../backtest-data/ is changed; `update` only adds newer days at the end of the files.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from scripts import build_next250 as nxt
from scripts import fetch_delisted as fd
from scripts.build_microcap_lists import MEMBERS, RENAMES, get, latest_name
from scripts.fetch_5yr_data import fetch_chunked, to_df
from scripts.fetch_microcap import END
from src.config import load_config
from src.kite_client import get_kite_client

INDEX_DIR = Path("../backtest-data/index-india")
INDEX = INDEX_DIR / "NIFTY500_INDEX_from_2015.csv"
START, RAW_ENDS = datetime(2015, 10, 1), "2020-05-31"  # nse-daily-all/ goes on from there
OLD_RAW, OUT = fd.STOCKS / "nse-daily-all-2015-2020", fd.STOCKS / "daily-10yr"
NEW_RAW = fd.STOCKS / "nse-daily-all-from-2026-12-12"  # apart from nse-daily-all/, which older scripts read whole
NIFTY50, NIFTY50_TOKEN = INDEX_DIR / "NIFTY50_INDEX_from_2015.csv", 256265
ACTIONS = fd.STOCKS / "events" / "corporate_actions_2015-2019.csv"
VALUES = fd.STOCKS / "market-value-nse"
VALUE_FILES = {"2019-01-31": "MarketCap_31012019_1", "2019-12-31": "MCAP31122019_0", "2020-03-31": "MCAP_31032020_2", "2020-12-31": "MCAP31122020_1",
               "2021-03-31": "MCAP31032021_2", "2021-12-31": "MCAP31122021_1", "2022-03-31": "MCAP31032022_1", "2022-12-31": "MCAP31122022_3",
               "2023-03-31": "MCAP31032023_0", "2023-12-31": "MCAP31122023_0", "2024-03-28": "MCAP28032024"}
STANDIN = MEMBERS / "MICROCAP_STANDIN.csv"
AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def kite_session():
    kite = get_kite_client(load_config())
    if kite is None:
        sys.exit("No Zerodha session. Refresh the access token first.")
    return kite


def save(d: pd.DataFrame, path: Path) -> None:
    part = path.with_suffix(".part")
    d.to_csv(part, index=False)
    part.replace(path)


def fetch_actions() -> None:
    """Corporate actions with ex-dates from October 2015 to December 2019, in the columns of corporate_actions.csv."""
    page = "https://www.nseindia.com/companies-listing/corporate-filings-actions"
    rows = []
    with tempfile.NamedTemporaryFile() as jar:
        curl = ["curl", "-sfL", "--compressed", "-m", "60", "--retry", "3", "-A", AGENT, "-b", jar.name, "-c", jar.name]
        subprocess.run([*curl, "-o", "/dev/null", page], check=True)
        for a in pd.date_range(START, "2019-12-31", freq="MS"):
            url = f"https://www.nseindia.com/api/corporates-corporateActions?index=equities&from_date={a:%d-%m-%Y}&to_date={a + pd.offsets.MonthEnd(0):%d-%m-%Y}"
            got = json.loads(subprocess.run([*curl, "-e", page, url], capture_output=True, check=True).stdout)
            assert got, f"no corporate actions in {a:%B %Y}"
            rows += got
    d = pd.DataFrame(rows).rename(columns={"symbol": "SYMBOL", "series": "SERIES", "exDate": "EX-DATE", "subject": "PURPOSE", "comp": "COMPANY NAME"})
    save(d[["SYMBOL", "COMPANY NAME", "SERIES", "PURPOSE", "EX-DATE"]].drop_duplicates(), ACTIONS)
    print(f"{len(d)} corporate actions", flush=True)


def sheet(xlsx: bytes) -> List[Dict[str, str]]:
    """Rows of the first sheet, column letter -> text."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    text = lambda node: "".join(t.text or "" for t in node.iter(ns + "t"))
    with zipfile.ZipFile(io.BytesIO(xlsx)) as z:
        shared = [text(x) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
        rows = []
        for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
            row = {}
            for c in r:
                v = c.findtext(ns + "v")
                row[re.sub(r"\d", "", c.get("r"))] = text(c) if v is None else shared[int(v)] if c.get("t") == "s" else v
            rows.append(row)
    return rows


def fetch_values() -> None:
    """Market value of every company in rupees, one file a day of VALUE_FILES."""
    VALUES.mkdir(parents=True, exist_ok=True)
    for day, name in VALUE_FILES.items():
        path = VALUES / f"{day}.csv"
        if not path.exists():
            rows = sheet(fd.get(f"{fd.SITE}/web/sites/default/files/inline-files/{name}.xlsx"))
            unit = 1e5 if "lakh" in rows[0]["D"].lower() else 1
            d = pd.DataFrame([(r.get("B", "").strip(), r.get("D")) for r in rows[1:]], columns=["symbol", "value"])
            d["value"] = pd.to_numeric(d["value"], errors="coerce") * unit
            d = d.dropna()
            assert len(d) > 1300 and 5e12 < d["value"].max() < 3e13, f"{name}: unexpected layout"
            save(d, path)


def raw() -> None:
    if not INDEX.exists():
        save(to_df(fetch_chunked(kite_session(), load_config().market_regime.index_token, START, END)), INDEX)
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(nxt.download, OLD_RAW, f"{START:%Y-%m-%d}", RAW_ENDS, str(INDEX)), pool.submit(fetch_values)]
        jobs += [] if ACTIONS.exists() else [pool.submit(fetch_actions)]
        for j in jobs:
            j.result()


def everything() -> Tuple[pd.DataFrame, pd.DataFrame, dict]:
    """NSE's daily rows from October 2015 under today's symbols, all splits and bonuses, and the renames."""
    renames: Dict[str, List[Tuple[str, str]]] = {}
    for old, new, day in pd.read_csv(io.BytesIO(get(RENAMES)))[["old_symbol", "new_symbol", "effective_date"]].itertuples(index=False):
        renames.setdefault(old, []).append((day, new))
    rows = nxt.load(renames, (OLD_RAW, nxt.RAW))
    fd.OLD_NAMES.update({old: latest_name(old, f"{START:%Y-%m-%d}", renames) for old in renames})  # splits are listed under the old name
    acts = pd.concat(pd.read_csv(f) for f in (ACTIONS, fd.STOCKS / "events" / "corporate_actions.csv"))
    return rows, acts[acts["PURPOSE"].str.contains("split|bonus", case=False, na=False)], renames


def members(name: str, day: str) -> set:
    d = pd.read_csv(MEMBERS / f"{name}.csv").fillna({"end": "9999"})
    return set(d.loc[(d["start"] <= day) & (day < d["end"]), "current_symbol"])


def market_values(closes: pd.DataFrame, turnover: pd.DataFrame, known: Dict[str, pd.Series], cutoff: str) -> Tuple[pd.Series, set]:
    """Average market value over the 6 months before `cutoff`, and the companies for which it is a guess.

    A company's value in NSE's latest file before the cutoff moves with its adjusted price. Before the first file (January 2019) that file is
    carried back, so shares issued in between are missed. Companies in no file (gone before 2019) get the median ratio of value to turnover.
    """
    window = closes.index[closes.index < cutoff][-nxt.DAYS:]
    average, value = closes.loc[window].mean(), pd.Series(dtype=float)
    before = sorted((d for d in known if d < cutoff), reverse=True)
    for day in [*before, *sorted(d for d in known if d >= cutoff)]:
        then = closes.loc[:day].tail(nxt.DAYS).ffill().iloc[-1]
        value = value.combine_first((known[day] / then * average).dropna())
    typical = turnover.loc[window].median()
    guess = typical[typical > 0].index.difference(value.index)
    ratio = (value / typical).replace(float("inf"), float("nan")).median()
    return pd.concat([value, typical[guess] * ratio]), set(guess)


RECIPES = ("value", "value, 1000 most traded", "value, 800 most traded", "turnover")


def pick(recipe: str, value: pd.Series, typical: pd.Series, allowed: set, taken: set) -> List[str]:
    """250 companies outside `taken`, among the `allowed` ones."""
    typical = typical[[s for s in typical.index if s in allowed]].sort_index().sort_values(ascending=False, kind="stable")
    if recipe != "turnover":
        ok = typical.index[:int(recipe.split()[1])] if "," in recipe else typical.index
        typical = value.reindex(ok).dropna().sort_values(ascending=False, kind="stable")
    return [s for s in typical.index if s not in taken][:nxt.SIZE]


def lists() -> None:
    """The stand-in, renewed every April and October from data up to the end of January and July, as NSE does.

    The recipe is the one that shares most companies with NSE's own list from October 2021 on. No return is looked at.
    """
    rows, acts, renames = everything()
    by = {k: rows.pivot(index="day", columns="symbol", values=k) for k in ("close", "turnover", "series")}
    for symbol in sorted(set(acts["SYMBOL"].str.strip().replace(fd.OLD_NAMES)) & set(by["close"].columns)):
        for ex_date, factor in fd.factors(symbol, acts).items():
            by["close"].loc[by["close"].index < ex_date, symbol] *= factor
    known = {}
    for day in VALUE_FILES:
        d = pd.read_csv(VALUES / f"{day}.csv", keep_default_na=False)
        d["symbol"] = [latest_name(s, day, renames) for s in d["symbol"]]
        known[day] = d.groupby("symbol")["value"].max().astype(float)
    result, score, guesses = {r: {} for r in RECIPES}, [], {}
    for start in pd.date_range("2016-10-01", "2026-10-01", freq="6MS"):
        effective, cutoff = f"{start:%Y-%m-%d}", f"{start - pd.DateOffset(months=2):%Y-%m-%d}"
        value, guessed = market_values(by["close"], by["turnover"], known, cutoff)
        window = by["turnover"].loc[by["turnover"].index < cutoff].tail(nxt.DAYS)
        allowed = set(window.columns[window.count() >= nxt.MIN_DAYS]) - nxt.bz(by["series"], cutoff)
        large = members("NIFTY500", effective)
        absent = sorted(large - set(window.columns[window.count() > 0]))
        for r in RECIPES:
            result[r][effective] = pick(r, value, window.median(), allowed, large)
        guesses[effective] = guessed
        line = {"list": effective, "allowed": len(allowed), "500 without trades": " ".join(absent)[:90]}
        if effective >= "2021-10-01":
            line |= {r: len(members("NIFTYMICROCAP250", effective) & set(result[r][effective])) for r in RECIPES}
        score.append(line)
    score = pd.DataFrame(score)
    print(score.to_string(index=False))
    best = score[list(RECIPES)].mean().idxmax()
    print(f"Shared with NSE's list, average of 250:\n{score[list(RECIPES)].mean().round(1).to_string()}\nUsed: {best}")
    print("Of them with a guessed market value:", {day: len(guesses[day] & set(names)) for day, names in result[best].items()})
    d = nxt.spells(result[best])
    save(d, STANDIN)
    print(f"{d['current_symbol'].nunique()} companies in {STANDIN}")


class Slow:
    """A Zerodha session that several threads can share: at most 2.8 requests a second."""

    def __init__(self, kite) -> None:
        self.kite, self.lock, self.next = kite, threading.Lock(), 0.0

    def historical_data(self, *args, **kwargs):
        with self.lock:
            wait = self.next - time.monotonic()
            time.sleep(max(0.0, wait))
            self.next = time.monotonic() + 0.36
        return self.kite.historical_data(*args, **kwargs)


def prices() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    names = set()
    for n in ("NIFTY500", "NIFTYMIDCAP150", "NIFTYSMALLCAP250", "NIFTYMICROCAP250", *([STANDIN.stem] if STANDIN.exists() else [])):
        d = pd.read_csv(MEMBERS / f"{n}.csv").fillna({"end": "9999"})
        names |= set(d.loc[d["end"] > "2016-12-01", "current_symbol"])
    todo = sorted(names - fd.TRUSTS - {f.stem.rsplit("_", 1)[0] for f in OUT.glob("*.csv")})
    kite = kite_session()
    tokens = {i["tradingsymbol"]: i["instrument_token"] for i in kite.instruments("NSE")}
    rows, acts, _ = everything()
    of = {s: d for s, d in rows[rows["symbol"].isin(todo)].groupby("symbol")}
    slow, notes = Slow(kite), []

    def one(symbol: str) -> None:
        if symbol not in of:
            return notes.append(f"{symbol}: no trades at all")
        nse = fd.candles(of[symbol], symbol, acts)
        nse = nse[nse["date"] <= f"{END:%Y-%m-%d}"]
        token = next((tokens[s] for s in (symbol, f"{symbol}-BE", f"{symbol}-BZ") if s in tokens), None)
        d, why = nse, "not on Zerodha"
        if token:
            try:
                records = fetch_chunked(slow, token, START, END)
            except Exception as e:
                return notes.append(f"FAILED {symbol}: {e}")
            d, why = (to_df(records), "") if records else (nse, "no candles on Zerodha")
            if records:
                share, differs = nxt.compare(d, nse)
                if share < nxt.COVERAGE:
                    d, why = nse, f"Zerodha has {share:.0%} of the days"
                elif differs > 3:
                    notes.append(f"{symbol}: daily change differs from NSE's on {differs} days")
        if why:
            gaps = (d["open"] / d["close"].shift(1) - 1).abs() > 0.2
            notes.append(f"{symbol}: NSE's prices, {why}, gaps above 20%: {' '.join(d.loc[gaps, 'date']) or 'none'}")
        d = d.assign(date=d["date"].astype(str).str[:10]).drop_duplicates("date", keep="last")
        save(d, OUT / f"{symbol}_{'NSE' if why else token}.csv")

    with ThreadPoolExecutor(6) as pool:
        for n, _ in enumerate(pool.map(one, todo), 1):
            if n % 100 == 0:
                print(f"{n}/{len(todo)}", flush=True)
    print("\n".join(sorted(notes)))
    print(f"{len(list(OUT.glob('*.csv')))} files, {len(list(OUT.glob('*_NSE.csv')))} of them from NSE")
    if any(n.startswith("FAILED") for n in notes):
        sys.exit("Some failed, run again")


def newer_days(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """The days of `new` after the end of `old`, on the price level of `old`. Both need common days with the same daily changes.

    Zerodha divides all earlier prices after a split or bonus. The old file is kept as it is, so the new days are multiplied instead.
    """
    a, b = old.set_index("date")["close"], new.set_index("date")["close"]
    ratio = (a / b).dropna()
    if len(ratio) < 3 or ratio.max() / ratio.min() > 1.01:
        raise ValueError(f"{len(ratio)} common days, price ratio {ratio.min():.3f} to {ratio.max():.3f}")
    factor = ratio.iloc[-1] if abs(ratio.iloc[-1] - 1) > 0.01 else 1.0
    add = new[new["date"] > old["date"].iloc[-1]].copy()
    if factor != 1:
        add[["open", "high", "low", "close"]] = (add[["open", "high", "low", "close"]] * factor).round(2)
        add["volume"] = (add["volume"] / factor).round()
    return add


def update() -> None:
    kite, today = kite_session(), f"{datetime.now():%Y-%m-%d}"
    slow, since = Slow(kite), datetime(2026, 12, 1)

    def candles(token: int, start: datetime) -> pd.DataFrame:
        """Finished days only."""
        d = to_df(fetch_chunked(slow, token, start, datetime.now()))
        d["date"] = d["date"].astype(str).str[:10]
        return d[d["date"] < today]

    if not NIFTY50.exists():
        save(candles(NIFTY50_TOKEN, START), NIFTY50)
    for path, token in ((INDEX, load_config().market_regime.index_token), (NIFTY50, NIFTY50_TOKEN)):
        old = pd.read_csv(path)
        add = newer_days(old.assign(date=old["date"].str[:10]), candles(token, since))
        if len(add):
            save(pd.concat([old, add.assign(date=add["date"] + old["date"].iloc[-1][10:])]), path)
    last = pd.read_csv(INDEX)["date"].iloc[-1][:10]
    nxt.download(NEW_RAW, f"{END + timedelta(days=1):%Y-%m-%d}", last, str(INDEX))
    renames: Dict[str, List[Tuple[str, str]]] = {}
    for old, new, day in pd.read_csv(io.BytesIO(get(RENAMES)))[["old_symbol", "new_symbol", "effective_date"]].itertuples(index=False):
        renames.setdefault(old, []).append((day, new))
    of = {s: d.rename(columns={"day": "date"}) for s, d in nxt.load(renames, (nxt.RAW, NEW_RAW)).query("day >= '2026-12-01'").groupby("symbol")}
    notes, count = [], [0]

    def one(path: Path) -> None:
        symbol, token = path.stem.rsplit("_", 1)
        old = pd.read_csv(path)
        if not "2026-12-01" <= old["date"].iloc[-1] < last:
            return
        nse = of[symbol][["date", "open", "high", "low", "close", "volume"]] if symbol in of else pd.DataFrame(columns=["date"])
        if not (nse["date"] > old["date"].iloc[-1]).any():
            return notes.append(f"{symbol}: no trades on NSE after {old['date'].iloc[-1]}")
        try:
            add = newer_days(old, nse if token == "NSE" else candles(int(token), since))
        except Exception as e:  # mostly a new Zerodha id after a change of series
            notes.append(f"{symbol}: {e}; NSE's prices used if they fit")
            try:
                add = newer_days(old, nse)
            except ValueError:
                return notes.append(f"{symbol}: LEFT AS IT IS")
        if token != "NSE":  # daily changes against NSE's own file
            joined = pd.concat([old, add]).set_index("date")["close"].pct_change(), nse.set_index("date")["close"].pct_change()
            off = (joined[0] - joined[1]).abs().loc[add["date"].min():]
            if (off > 0.01).any() or not set(nse["date"]) <= set(old["date"]) | set(add["date"]):
                notes.append(f"{symbol}: differs from NSE: {off[off > 0.01].round(3).to_dict()}, days missing: {sorted(set(nse['date']) - set(old['date']) - set(add['date']))}")
        save(pd.concat([old, add]), path)
        count[0] += 1

    files = sorted(OUT.glob("*.csv"))
    with ThreadPoolExecutor(6) as pool:
        for n, _ in enumerate(pool.map(one, files), 1):
            if n % 200 == 0:
                print(f"{n}/{len(files)}", flush=True)
    print("\n".join(sorted(notes)))
    print(f"{count[0]} files now go to {last}")


if __name__ == "__main__":
    {"raw": raw, "lists": lists, "prices": prices, "update": update}[sys.argv[1]]()
