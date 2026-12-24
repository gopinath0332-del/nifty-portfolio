"""
src/universe.py
===============
Manages the live stock universe (momentum.universe_csvs, or files.universe_csv for the breakout strategy), loads symbols from CSV,
and maps NSE symbols to Zerodha Kite instrument tokens.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from kiteconnect import KiteConnect

from src.config import BASE_DIR, AppConfig

logger = logging.getLogger(__name__)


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
        self.csv_paths = [BASE_DIR / f for f in momentum_lists or [config.files.universe_csv]]
        self.cache_dir = BASE_DIR / config.files.cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.instruments_cache_file = self.cache_dir / "nse_instruments.json"

    def load_symbols(self) -> List[StockInfo]:
        """Load stock symbols and metadata from the CSVs, without property trusts (series RR) and NSE's demerger placeholders."""
        for path in self.csv_paths:
            if not path.exists():
                raise FileNotFoundError(f"Stock list not found at: {path}")

        df = pd.concat([pd.read_csv(path) for path in self.csv_paths]).drop_duplicates("Symbol")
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
        logger.info("Loaded %d stocks from %s", len(stocks), ", ".join(p.name for p in self.csv_paths))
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

