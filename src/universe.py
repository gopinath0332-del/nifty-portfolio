"""
src/universe.py
===============
Manages the live stock universe (momentum.universe_csvs, or files.universe_csv for the breakout strategy), loads symbols from CSV,
and maps NSE symbols to Zerodha Kite instrument tokens.
"""

from __future__ import annotations

import io
import json
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
import requests
from kiteconnect import KiteConnect

from src.config import BASE_DIR, AppConfig

logger = logging.getLogger(__name__)

LIST_SITES = ("https://nsearchives.nseindia.com/content/indices/", "https://www.niftyindices.com/IndexConstituent/")
LIST_FILES = {  # our file -> NSE's file, number of stocks
    "niftymidsmallcap400.csv": ("ind_niftymidsmallcap400list.csv", 400),
    "niftymicrocap250.csv": ("ind_niftymicrocap250_list.csv", 250),
}
LIST_COLUMNS = ["Company Name", "Industry", "Symbol", "Series", "ISIN Code"]


def list_path(config: AppConfig, csv: str) -> Path:
    """The copy last refreshed from NSE, or the file that came with the app."""
    fresh = BASE_DIR / config.files.cache_dir / "lists" / Path(csv).name
    return fresh if fresh.exists() else BASE_DIR / csv


def list_problem(new: pd.DataFrame, old: pd.DataFrame, size: int) -> str:
    """Why `new` cannot replace `old`, or an empty string. A wrong list would sell good holdings."""
    if list(new.columns) != LIST_COLUMNS:
        return f"unexpected columns {list(new.columns)[:5]}"
    if new["Symbol"].isna().any() or new["Symbol"].duplicated().any():
        return "missing or repeated symbols"
    if abs(len(new) - size) > 10:  # NSE adds a placeholder for each running demerger
        return f"{len(new)} stocks instead of about {size}"
    if old["Symbol"].isin(new["Symbol"]).mean() < 0.5:  # the largest half-yearly review so far replaced 28%
        return "more than half of the stocks changed"
    return ""


@dataclass
class StockInfo:
    symbol: str
    company_name: str
    industry: str
    instrument_token: Optional[int] = None


class UniverseManager:
    """Manages the stock universe and instrument token resolution."""

    def __init__(self, config: AppConfig, kite: Optional[KiteConnect] = None):
        self.config = config
        self.kite = kite
        momentum_lists = config.momentum.universe_csvs if config.momentum.enabled else []
        self.csvs = momentum_lists or [config.files.universe_csv]
        self.cache_dir = BASE_DIR / config.files.cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.instruments_cache_file = self.cache_dir / "nse_instruments.json"

    def refresh_lists(self) -> List[str]:
        """Download the current lists from NSE. A list that fails keeps its last good copy and gives a warning to show."""
        warnings = []
        for csv in self.csvs:
            name = Path(csv).name
            if name not in LIST_FILES:
                continue
            nse_name, size = LIST_FILES[name]
            used, problems = list_path(self.config, csv), []
            old = pd.read_csv(used)
            for site in LIST_SITES:
                try:
                    got = requests.get(site + nse_name, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
                    got.raise_for_status()
                    new = pd.read_csv(io.BytesIO(got.content))
                    problem = list_problem(new, old, size)
                except (requests.RequestException, ValueError) as e:  # pandas' and decoding errors are ValueErrors
                    problem = type(e).__name__
                if not problem:
                    fresh = self.cache_dir / "lists" / name
                    fresh.parent.mkdir(exist_ok=True)
                    part = fresh.with_suffix(".part")
                    part.write_bytes(got.content)
                    part.replace(fresh)
                    logger.info("%s refreshed from NSE. Added: %s. Removed: %s", name, ", ".join(sorted(set(new["Symbol"]) - set(old["Symbol"]))) or "none",
                                ", ".join(sorted(set(old["Symbol"]) - set(new["Symbol"]))) or "none")
                    break
                problems.append(problem)
            else:
                saved = date.fromtimestamp(used.stat().st_mtime)
                warnings.append(f"{name} could not be refreshed from NSE ({'; '.join(problems)}). Using the copy saved on {saved}.")
                logger.warning(warnings[-1])
        return warnings

    def load_symbols(self) -> List[StockInfo]:
        """Load stock symbols and metadata from the CSVs, without property trusts (series RR) and NSE's demerger placeholders."""
        paths = [list_path(self.config, f) for f in self.csvs]
        for path in paths:
            if not path.exists():
                raise FileNotFoundError(f"Stock list not found at: {path}")

        df = pd.concat([pd.read_csv(path) for path in paths]).drop_duplicates("Symbol")
        df = df[~df["Symbol"].astype(str).str.startswith("DUMMY") & (df["Series"] != "RR")]
        stocks: List[StockInfo] = []
        for _, row in df.iterrows():
            sym = str(row.get("Symbol", "")).strip()
            if not sym or sym.lower() == "nan":
                continue
            stocks.append(
                StockInfo(
                    symbol=sym,
                    company_name=str(row.get("Company Name", sym)).strip(),
                    industry=str(row.get("Industry", "")).strip(),
                )
            )
        logger.info("Loaded %d stocks from %s", len(stocks), ", ".join(p.name for p in paths))
        return stocks

    def get_instrument_tokens(self, refresh_cache: bool = False) -> Dict[str, int]:
        """
        Fetch or load cached mapping of NSE tradingsymbol -> instrument_token.
        """
        if not refresh_cache and self.instruments_cache_file.exists():
            try:
                with open(self.instruments_cache_file, "r", encoding="utf-8") as f:
                    token_map = json.load(f)
                    logger.info("Loaded %d instrument tokens from cache", len(token_map))
                    return {k: int(v) for k, v in token_map.items()}
            except Exception as e:
                logger.warning("Failed to load instrument cache: %s. Re-fetching.", e)

        if not self.kite:
            logger.warning("No KiteConnect client provided to fetch instrument tokens.")
            return {}

        logger.info("Fetching fresh NSE instruments list from Zerodha...")
        try:
            instruments = self.kite.instruments(self.config.execution.exchange)
            token_map: Dict[str, int] = {}
            for inst in instruments:
                sym = inst.get("tradingsymbol")
                token = inst.get("instrument_token")
                segment = inst.get("segment")
                # Filter equity cash market instruments (NSE / NSE_EQ)
                if sym and token and (segment in ("NSE", "NSE_EQ") or inst.get("instrument_type") == "EQ"):
                    token_map[sym] = int(token)

            with open(self.instruments_cache_file, "w", encoding="utf-8") as f:
                json.dump(token_map, f)

            logger.info("Cached %d NSE equity instrument tokens", len(token_map))
            return token_map
        except Exception as e:
            logger.error("Error fetching instruments from Zerodha: %s", e)
            return self.get_instrument_tokens() if refresh_cache and self.instruments_cache_file.exists() else {}

    def get_stocks_with_tokens(self, refresh_cache: bool = False) -> List[StockInfo]:
        """Return the stocks mapped with their instrument tokens."""
        stocks = self.load_symbols()
        token_map = self.get_instrument_tokens(refresh_cache=refresh_cache)

        mapped: List[StockInfo] = []
        unmapped: List[str] = []
        for stock in stocks:
            token = token_map.get(stock.symbol) or token_map.get(f"{stock.symbol}-BE")  # -BE: delivery-only trading
            if token:
                stock.instrument_token = token
                mapped.append(stock)
            else:
                unmapped.append(stock.symbol)

        if unmapped:
            logger.warning("%d stocks could not be mapped to NSE instrument tokens: %s", len(unmapped), ", ".join(unmapped))
        logger.info("Universe ready with %d mapped stocks", len(mapped))
        return mapped

