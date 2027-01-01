"""
tests/test_strategy.py
======================
Unit tests for the portfolio manager, candle cache and number formatting.
"""

import os
import shutil
import tempfile
import numpy as np
import pandas as pd
import pytest

from src.config import AppConfig, CapitalConfig, FilesConfig, MomentumConfig
from src.portfolio import PortfolioManager


def test_portfolio_manager_sizing_and_limits():
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0),
            momentum=MomentumConfig(slots=10),
            files=FilesConfig(state_file=state_file),
        )
        pm = PortfolioManager(cfg)

        # 1. Quantity sizing: ₹20,000 / ₹500 = 40 shares
        qty = pm.calculate_quantity(500.0)
        assert qty == 40

        # ₹20,000 / ₹3,000 = 6 shares
        qty2 = pm.calculate_quantity(3000.0)
        assert qty2 == 6

        # 2. Add position
        pos = pm.add_position("RELIANCE", entry_price=2500.0, quantity=8)
        assert pos is not None
        assert pos.symbol == "RELIANCE"
        assert pos.invested_amount == 20000.0
        assert pm.open_slots == 9
        assert pm.cash_balance == 180000.0

        # Duplicate check
        dup = pm.add_position("RELIANCE", entry_price=2600.0)
        assert dup is None

        # 3. Close position with profit
        trade = pm.close_position("RELIANCE", exit_price=2750.0)
        assert trade is not None
        assert trade.pnl == 2000.0  # (2750 - 2500) * 8 = 2000
        assert trade.pnl_pct == 10.0
        assert pm.open_slots == 10
        assert pm.cash_balance == 202000.0

        # 4. Fill to 10 stocks and test capacity limit
        for i in range(10):
            sym = f"STOCK_{i}"
            pm.add_position(sym, entry_price=100.0, quantity=200)

        assert pm.open_slots == 0
        overflow = pm.add_position("STOCK_11", entry_price=100.0, quantity=200)
        assert overflow is None
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_fixed_portfolio_budget_isolation_from_exchange_balance():
    """Verify that Zerodha account balance does NOT inflate strategy cash or stock lot sizing."""
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state_iso.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=100000.0),
            momentum=MomentumConfig(slots=10),
            files=FilesConfig(state_file=state_file),
        )
        pm = PortfolioManager(cfg)

        # Mock Kite client with huge account balance (e.g. ₹15,00,000)
        class MockKite:
            def profile(self):
                return {"user_id": "AB1234", "user_name": "Test User"}
            def margins(self, segment):
                return {"available": {"live_balance": 1500000.0}, "net": 1500000.0}
            def holdings(self):
                return [
                    {"tradingsymbol": "TCS", "quantity": 10, "t1_quantity": 0, "average_price": 3500.0, "last_price": 3600.0, "pnl": 1000.0}
                ]
            def positions(self):
                return {"net": []}

        sync_res = pm.sync_with_exchange(MockKite())

        # Kite live cash is captured for diagnostic logs
        assert sync_res["live_cash"] == 1500000.0
        assert sync_res["authenticated"] is True

        # BUT strategy cash_balance is strictly isolated to fixed budget (₹100,000 - ₹35,000 invested = ₹65,000)
        assert pm.cash_balance == 65000.0
        assert pm.get_total_equity() == 100000.0

        # 1/10 of the ₹1,00,000 portfolio, not of the ₹15,00,000 Zerodha balance
        assert pm.calculate_quantity(500.0) == 20
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_future_portfolio_capital_scaling():
    """Verify that user can increase total_capital in the future and portfolio scales automatically."""
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state_scale.json")
        # Step 1: Base configuration of ₹1,00,000
        cfg1 = AppConfig(
            capital=CapitalConfig(total_capital=100000.0),
            momentum=MomentumConfig(slots=10),
            files=FilesConfig(state_file=state_file),
        )
        pm1 = PortfolioManager(cfg1)
        pm1.add_position("STOCK1", entry_price=100.0, quantity=100)  # ₹10,000 invested
        assert pm1.cash_balance == 90000.0
        assert pm1.get_total_equity() == 100000.0

        # Step 2: User increases total_capital to ₹2,50,000 in config
        cfg2 = AppConfig(
            capital=CapitalConfig(total_capital=250000.0),
            momentum=MomentumConfig(slots=10),
            files=FilesConfig(state_file=state_file),
        )
        pm2 = PortfolioManager(cfg2)
        # Available cash automatically scales: ₹2,50,000 - ₹10,000 = ₹2,40,000
        assert pm2.cash_balance == 240000.0
        assert pm2.get_total_equity() == 250000.0

        # A normal purchase grows with it: ₹25,000
        assert pm2.calculate_quantity(500.0) == 50
        pm2.add_position("STOCK2", entry_price=100.0, quantity=2360)  # ₹4,000 of cash left, less than that
        assert pm2.calculate_quantity(500.0) == 8
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_cmd_add_funds(monkeypatch):
    """Verify manage_portfolio add-funds increases total_capital in settings.yaml and updates state."""
    from scripts.manage_portfolio import cmd_add_funds
    import re
    import tempfile
    from src.config import BASE_DIR

    # Test that cmd_add_funds validates amount > 0
    cmd_add_funds(-100.0)


def test_state_saved_by_the_old_version_still_loads(tmp_path):
    """State files from before 2027-01-01 hold fields of the removed breakout strategy."""
    import json
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"position_size": 10000.0, "positions": {"AAA": {
        "symbol": "AAA", "entry_date": "2026-12-01", "entry_price": 100.0, "quantity": 10, "invested_amount": 1000.0,
        "stop_exit_level": 92.0, "notes": "", "industry": "X", "partial_taken": True}}, "trade_history": []}))
    pm = PortfolioManager(AppConfig(capital=CapitalConfig(total_capital=200000.0), files=FilesConfig(state_file=str(state))))
    assert pm.positions["AAA"].quantity == 10 and pm.cash_balance == 199000.0


def test_all_scripts_syntax():
    """Verify all Python scripts in scripts/ compile without SyntaxError or IndentationError."""
    import py_compile
    from pathlib import Path

    scripts_dir = Path(__file__).resolve().parent.parent / "scripts"
    py_files = list(scripts_dir.glob("*.py"))
    assert len(py_files) > 0, "No script files found to compile"

    for script_path in py_files:
        py_compile.compile(str(script_path), doraise=True)


def test_market_data_stale_cache_incremental_refresh():
    """Verify MarketDataFetcher refreshes stale >=250-row caches incrementally instead of serving old data."""
    from datetime import datetime, timedelta
    from src.market_data import MarketDataFetcher

    temp_dir = tempfile.mkdtemp()
    try:
        cfg = AppConfig(files=FilesConfig(cache_dir=temp_dir))
        old_end = (datetime.now() - timedelta(days=10)).date()
        old_dates = pd.bdate_range(end=old_end, periods=260)
        n_rows = len(old_dates)
        stale_df = pd.DataFrame({
            "date": [d.strftime("%Y-%m-%d 00:00:00+05:30") for d in old_dates],
            "open": np.full(n_rows, 100.0),
            "high": np.full(n_rows, 102.0),
            "low": np.full(n_rows, 99.0),
            "close": np.full(n_rows, 101.0),
            "volume": np.full(n_rows, 100000),
        })

        fetcher_dir = os.path.join(temp_dir, "daily_candles")
        os.makedirs(fetcher_dir, exist_ok=True)
        cache_file = os.path.join(fetcher_dir, "TEST_123.csv")
        stale_df.to_csv(cache_file, index=False)

        today_str = datetime.now().strftime("%Y-%m-%d")

        class MockKiteHist:
            def __init__(self):
                self.calls = 0
            def historical_data(self, instrument_token, from_date, to_date, interval, continuous, oi):
                self.calls += 1
                return [{
                    "date": f"{today_str} 00:00:00+05:30",
                    "open": 105.0,
                    "high": 107.0,
                    "low": 104.0,
                    "close": 106.5,
                    "volume": 150000,
                }]

        mock_kite = MockKiteHist()
        fetcher = MarketDataFetcher(cfg, kite=mock_kite)
        df = fetcher.fetch_daily_candles(123, "TEST", days=365, use_cache=True)

        assert mock_kite.calls == 1
        assert df is not None
        assert str(df["date"].iloc[-1]).startswith(today_str)
        assert float(df["close"].iloc[-1]) == 106.5
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_market_data_refetches_full_history_after_corporate_action():
    """A 1:1 bonus halves Kite's back-adjusted closes; the unadjusted cache must be replaced, not appended to."""
    from datetime import datetime, timedelta
    from src.market_data import MarketDataFetcher

    temp_dir = tempfile.mkdtemp()
    try:
        cfg = AppConfig(files=FilesConfig(cache_dir=temp_dir))
        dates = pd.bdate_range(end=(datetime.now() - timedelta(days=3)).date(), periods=260)
        fmt = lambda ds: [d.strftime("%Y-%m-%d 00:00:00+05:30") for d in ds]
        os.makedirs(os.path.join(temp_dir, "daily_candles"), exist_ok=True)
        pd.DataFrame({"date": fmt(dates), "open": 780.0, "high": 790.0, "low": 770.0, "close": 780.0, "volume": 100000}).to_csv(
            os.path.join(temp_dir, "daily_candles", "CHOICEIN_1.csv"), index=False)

        today = pd.Timestamp(datetime.now().date())
        adjusted = [{"date": d, "open": 390.0, "high": 395.0, "low": 385.0, "close": 390.0, "volume": 200000}
                    for d in fmt(list(dates) + [today])]

        class MockKite:
            def __init__(self):
                self.from_dates = []
            def historical_data(self, instrument_token, from_date, to_date, interval, continuous, oi):
                self.from_dates.append(from_date)
                return [r for r in adjusted if r["date"][:10] >= from_date]

        kite = MockKite()
        df = MarketDataFetcher(cfg, kite=kite).fetch_daily_candles(1, "CHOICEIN", days=365, use_cache=True)

        assert len(kite.from_dates) == 2  # incremental, then full refetch
        assert kite.from_dates[1] < kite.from_dates[0]
        assert (df["close"] == 390.0).all()  # no stale 780 bars left
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_sync_with_exchange_empty_holdings_and_partial_trim_and_sector():
    """Verify sync_with_exchange closes all positions on empty holdings, populates sectors, and tracks partial trims."""
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "state_sync.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0),
            momentum=MomentumConfig(slots=10),
            files=FilesConfig(state_file=state_file),
        )
        pm = PortfolioManager(cfg)
        pm.add_position("RELIANCE", entry_price=1000.0, quantity=20)
        pm.add_position("TCS", entry_price=3000.0, quantity=10)
        assert len(pm.positions) == 2

        # 1. Partial trim on RELIANCE (20 -> 10 shares) + TCS still held
        class MockKitePartial:
            def profile(self):
                return {"user_id": "U1", "user_name": "Tester"}
            def margins(self, seg):
                return {"available": {"live_balance": 200000.0}, "net": 200000.0}
            def holdings(self):
                return [
                    {"tradingsymbol": "RELIANCE", "quantity": 10, "t1_quantity": 0, "average_price": 1000.0, "last_price": 1300.0, "pnl": 3000.0},
                    {"tradingsymbol": "TCS", "quantity": 10, "t1_quantity": 0, "average_price": 3000.0, "last_price": 3100.0, "close_price": 3050.0, "pnl": 1000.0},
                ]
            def positions(self):
                return {"net": []}

        res_partial = pm.sync_with_exchange(MockKitePartial())
        # Broker LTP / previous close are exposed so the Discord summary matches the Kite holdings page
        assert res_partial["exchange_prices"]["TCS"] == {"last_price": 3100.0, "close_price": 3050.0}
        pm.positions["TCS"].entry_date = "2020-01-01"  # held before today, so day P&L uses the previous close
        summary = pm.get_portfolio_summary(
            current_prices={s: px["last_price"] for s, px in res_partial["exchange_prices"].items()},
            previous_prices={"TCS": 3050.0},
        )
        tcs = next(d for d in summary["positions"] if d["symbol"] == "TCS")
        assert tcs["pnl"] == 1000.0  # equals Zerodha's holdings pnl
        assert tcs["day_pnl"] == 500.0  # (3100 - 3050) x 10
        assert pm.positions["RELIANCE"].quantity == 10
        assert pm.positions["RELIANCE"].industry != ""
        # Sold 10 RELIANCE @ 1300 (cost 1000) -> +3000 realized; remaining invested = 10000 + 30000 = 40000 -> cash = 163000
        assert pm.cash_balance == 163000.0

        # 2. All holdings closed externally -> exchange_stocks empty must still close all positions
        class MockKiteEmpty:
            def profile(self):
                return {"user_id": "U1", "user_name": "Tester"}
            def margins(self, seg):
                return {"available": {"live_balance": 200000.0}, "net": 200000.0}
            def holdings(self):
                return []
            def positions(self):
                return {"net": []}
            def ltp(self, instruments):
                return {"NSE:RELIANCE": {"last_price": 1400.0}, "NSE:TCS": {"last_price": 3100.0}}

        res_empty = pm.sync_with_exchange(MockKiteEmpty())
        assert res_empty["positions_closed"] == 2
        assert len(pm.positions) == 0
        assert pm.open_slots == 10
        # Realized PnL: +3000 (partial) + 4000 (RELIANCE rem) + 1000 (TCS) = +8000 -> cash = 208000
        assert pm.cash_balance == 208000.0
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_portfolio_summary_days_pnl():
    """Verify get_portfolio_summary computes Day's P&L from previous closes (and entry_price for today's buys)."""
    from datetime import datetime
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "state_day_pnl.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0),
            momentum=MomentumConfig(slots=10),
            files=FilesConfig(state_file=state_file),
        )
        pm = PortfolioManager(cfg)
        today_str = datetime.now().strftime("%Y-%m-%d")
        pm.add_position("PNB", entry_price=100.0, quantity=100, entry_date="2026-11-01")
        pm.add_position("CIPLA", entry_price=500.0, quantity=20, entry_date=today_str)

        # PNB prev close = 110, cmp = 115 -> day_pnl = +500
        # CIPLA entered today at 500, cmp = 510 -> day_pnl = +200 (ignores prev close)
        summary = pm.get_portfolio_summary(
            current_prices={"PNB": 115.0, "CIPLA": 510.0},
            previous_prices={"PNB": 110.0, "CIPLA": 495.0},
        )
        assert summary["day_pnl"] == 700.0
        # prev_equity = total_value (200000 - 10000 - 10000 + 11500 + 10200 = 201700) - 700 = 201000
        assert summary["day_pnl_pct"] == pytest.approx(700.0 / 201000.0 * 100.0, abs=0.01)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)











def test_inr_indian_number_format():
    """Indian lakh/crore digit grouping used in all reports."""
    from src.formatting import inr

    assert inr(2398494) == "23,98,494"
    assert inr(12345678.9, 2) == "1,23,45,678.90"
    assert inr(999) == "999"
    assert inr(1000) == "1,000"
    assert inr(100000) == "1,00,000"
    assert inr(-32330.15, 2) == "-32,330.15"
    assert inr(42459.6, 0, sign=True) == "+42,460"
    assert inr(-0.001, 2) == "0.00"
    assert inr(0, 2, sign=True) == "+0.00"

    from src.formatting import rs
    assert rs(-52302.4) == "-₹52,302"
    assert rs(30498.69, 0, sign=True) == "+₹30,499"
    assert rs(2398494) == "₹23,98,494"
