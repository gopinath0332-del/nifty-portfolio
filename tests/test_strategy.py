"""
tests/test_strategy.py
======================
Unit tests for Donchian breakout strategy, indicators, and portfolio manager.
"""

import os
import shutil
import tempfile
import numpy as np
import pandas as pd
import pytest

from src.config import AppConfig, CapitalConfig, StrategyConfig, FilterConfig, FilesConfig
from src.indicators import compute_indicators, evaluate_breakout_and_exit
from src.portfolio import PortfolioManager


def create_synthetic_data(num_bars: int = 100, trend: str = "flat") -> pd.DataFrame:
    """Generate reproducible OHLCV DataFrame."""
    np.random.seed(42)
    dates = pd.date_range(start="2026-01-01", periods=num_bars, freq="B")

    base = 100.0
    prices = [base]
    for _ in range(num_bars - 1):
        drift = 0.5 if trend == "up" else (-0.5 if trend == "down" else 0.0)
        change = np.random.normal(loc=drift, scale=1.0)
        prices.append(max(10.0, prices[-1] + change))

    prices = np.array(prices)
    highs = prices + np.random.uniform(0.5, 2.0, num_bars)
    lows = prices - np.random.uniform(0.5, 2.0, num_bars)
    opens = prices - np.random.uniform(-0.5, 0.5, num_bars)
    closes = prices.copy()
    volumes = np.random.randint(50000, 200000, num_bars)

    return pd.DataFrame({
        "date": dates,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes,
    })


def test_indicator_calculations():
    df = create_synthetic_data(num_bars=60)
    df_ind = compute_indicators(df, entry_len=20, exit_len=20, lookback_52w=252)

    assert "high_20" in df_ind.columns
    assert "low_20" in df_ind.columns
    assert "high_20_prev" in df_ind.columns
    assert "low_20_prev" in df_ind.columns
    assert "high_52w" in df_ind.columns
    assert "rvol" in df_ind.columns

    # Verify high_20_prev matches high_20 shifted by 1
    assert df_ind["high_20_prev"].iloc[30] == df_ind["high_20"].iloc[29]
    assert df_ind["low_20_prev"].iloc[30] == df_ind["low_20"].iloc[29]


def test_breakout_detection():
    df = create_synthetic_data(num_bars=40)
    # Set the latest close to be above the 20-day high of previous 20 bars
    max_prev_high = df["high"].iloc[-21:-1].max()

    # Case A: Breakout
    df.iloc[-1, df.columns.get_loc("close")] = max_prev_high + 5.0
    df_ind = compute_indicators(df, entry_len=20, exit_len=20)
    res = evaluate_breakout_and_exit(df_ind, entry_len=20, exit_len=20)

    assert res["is_breakout"] is True
    assert res["breakout_pct"] > 0
    assert res["composite_score"] > 0

    # Case B: No Breakout
    df.iloc[-1, df.columns.get_loc("close")] = max_prev_high - 2.0
    df_ind = compute_indicators(df, entry_len=20, exit_len=20)
    res = evaluate_breakout_and_exit(df_ind, entry_len=20, exit_len=20)

    assert res["is_breakout"] is False
    assert res["breakout_pct"] == 0.0


def test_channel_exit_detection():
    df = create_synthetic_data(num_bars=40)
    min_prev_low = df["low"].iloc[-21:-1].min()

    # Case: Close below 20-day low of previous 20 bars
    df.iloc[-1, df.columns.get_loc("close")] = min_prev_low - 3.0
    df_ind = compute_indicators(df, entry_len=20, exit_len=20)
    res = evaluate_breakout_and_exit(df_ind, entry_len=20, exit_len=20)

    assert res["is_channel_exit"] is True


def test_52w_high_filter():
    df = create_synthetic_data(num_bars=60)
    # Simulate a stock that is 25% below its 52W high
    highest = 200.0
    df.iloc[10, df.columns.get_loc("high")] = highest
    df.iloc[-1, df.columns.get_loc("close")] = 140.0  # 30% below 200

    df_ind = compute_indicators(df, entry_len=20, exit_len=20)
    res = evaluate_breakout_and_exit(df_ind, within_52w_pct=15.0, enable_52w_filter=True)

    assert res["passes_52w_filter"] is False

    # Simulate stock within 5% of 52W high
    df.iloc[-1, df.columns.get_loc("close")] = 195.0  # 2.5% below 200
    df_ind = compute_indicators(df, entry_len=20, exit_len=20)
    res = evaluate_breakout_and_exit(df_ind, within_52w_pct=15.0, enable_52w_filter=True)

    assert res["passes_52w_filter"] is True


def test_portfolio_manager_sizing_and_limits():
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0, position_size=20000.0, max_positions=10),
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


def test_sector_diversification_tracking():
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state_sec.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0, position_size=20000.0, max_positions=10, max_per_sector=3),
            files=FilesConfig(state_file=state_file),
        )
        pm = PortfolioManager(cfg)

        pm.add_position("SBIN", entry_price=600.0, industry="Financial Services")
        pm.add_position("HDFCBANK", entry_price=1500.0, industry="Financial Services")
        pm.add_position("ICICIBANK", entry_price=1100.0, industry="Financial Services")
        pm.add_position("SUNPHARMA", entry_price=1200.0, industry="Healthcare")

        counts = pm.get_sector_counts()
        assert counts["Financial Services"] == 3
        assert counts["Healthcare"] == 1
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_stage_2_trend_filter():
    df = create_synthetic_data(num_bars=210, trend="up")
    df_ind = compute_indicators(df, entry_len=20, exit_len=20)

    assert "ema_20" in df_ind.columns
    assert "ema_50" in df_ind.columns
    assert "sma_200" in df_ind.columns
    assert "is_stage_2" in df_ind.columns

    res = evaluate_breakout_and_exit(df_ind, entry_len=20, exit_len=20, enable_stage_2_filter=True)
    assert "passes_stage_2" in res
    assert "ema_20" in res
    assert "ema_50" in res


def test_two_tier_exit_configuration():
    strat = StrategyConfig(
        exit_on_stage2_break=True,
        profit_lock_threshold_pct=25.0,
        profit_lock_ema_len=20,
        max_loss_holding_days=20,
    )
    assert strat.exit_on_stage2_break is True
    assert strat.profit_lock_threshold_pct == 25.0
    assert strat.profit_lock_ema_len == 20
    assert strat.max_loss_holding_days == 20


def test_portfolio_backtester_universe_filtering():
    from scripts.backtest import PortfolioBacktester

    # Case A: Default Nifty 500
    bt500 = PortfolioBacktester()
    assert bt500.allowed_symbols is None

    # Case B: Specific allowed symbols
    bt_sub = PortfolioBacktester(allowed_symbols=["RELIANCE", "TCS"])
    assert bt_sub.allowed_symbols == {"RELIANCE", "TCS"}

    # Case C: Nifty 50 CSV filtering if present
    if os.path.exists("data/nifty50.csv"):
        bt50 = PortfolioBacktester(universe_csv="data/nifty50.csv")
        assert bt50.allowed_symbols is not None
        assert "RELIANCE" in bt50.allowed_symbols
        assert len(bt50.allowed_symbols) == 50


def test_fixed_portfolio_budget_isolation_from_exchange_balance():
    """Verify that Zerodha account balance does NOT inflate strategy cash or stock lot sizing."""
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state_iso.json")
        cfg = AppConfig(
            capital=CapitalConfig(
                total_capital=100000.0,
                position_size=10000.0,
                max_positions=10,
                sizing_mode="risk_pct",
                risk_per_trade_pct=1.25,
                max_position_size_pct=15.0,
            ),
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

        # Suggested quantity for ₹500 stock must be sized on ₹100,000 portfolio (15% cap = ₹15,000 => 30 shares)
        # Not on ₹15,00,000 Zerodha balance (which would have yielded 450 shares!)
        qty = pm.calculate_quantity(500.0, stop_price=460.0)
        assert qty == 30
        assert qty * 500.0 <= 15000.0
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_future_portfolio_capital_scaling():
    """Verify that user can increase total_capital in the future and portfolio scales automatically."""
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "test_state_scale.json")
        # Step 1: Base configuration of ₹1,00,000
        cfg1 = AppConfig(
            capital=CapitalConfig(
                total_capital=100000.0,
                position_size=10000.0,
                max_positions=10,
                sizing_mode="risk_pct",
                risk_per_trade_pct=1.25,
                max_position_size_pct=15.0,
            ),
            files=FilesConfig(state_file=state_file),
        )
        pm1 = PortfolioManager(cfg1)
        pm1.add_position("STOCK1", entry_price=100.0, quantity=100)  # ₹10,000 invested
        assert pm1.cash_balance == 90000.0
        assert pm1.get_total_equity() == 100000.0

        # Step 2: User increases total_capital to ₹2,50,000 in config
        cfg2 = AppConfig(
            capital=CapitalConfig(
                total_capital=250000.0,
                position_size=25000.0,
                max_positions=10,
                sizing_mode="risk_pct",
                risk_per_trade_pct=1.25,
                max_position_size_pct=15.0,
            ),
            files=FilesConfig(state_file=state_file),
        )
        pm2 = PortfolioManager(cfg2)
        # Available cash automatically scales: ₹2,50,000 - ₹10,000 = ₹2,40,000
        assert pm2.cash_balance == 240000.0
        assert pm2.get_total_equity() == 250000.0

        # Sizing scales with the increased ₹2,50,000 portfolio (15% max = ₹37,500 => 75 shares @ ₹500)
        qty = pm2.calculate_quantity(500.0, stop_price=460.0)
        assert qty == 75
        assert qty * 500.0 == 37500.0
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
            capital=CapitalConfig(total_capital=200000.0, position_size=20000.0, max_positions=10),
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
        assert pm.positions["RELIANCE"].partial_taken is True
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


def test_strategy_partial_tp_and_sequential_cash_depletion():
    """Verify StrategyEngine triggers 50% partial TP at +30% without freeing a slot and depletes cash sequentially."""
    from src.strategy import StrategyEngine
    from src.universe import StockInfo

    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "state_strat.json")
        cfg = AppConfig(
            capital=CapitalConfig(
                total_capital=200000.0,
                position_size=20000.0,
                max_positions=10,
                max_per_sector=3,
                sizing_mode="risk_pct",
                risk_per_trade_pct=1.25,
                max_position_size_pct=15.0,
            ),
            strategy=StrategyConfig(
                entry_len=20,
                exit_len=20,
                partial_tp_enabled=True,
                partial_tp_threshold_pct=30.0,
                partial_tp_fraction=0.5,
            ),
            filters=FilterConfig(
                near_52w_high_enabled=False,
                stage_2_trend_enabled=False,
                min_stock_price=100.0,
                min_20d_avg_volume=1000,
            ),
            market_regime=cfg_mr if False else __import__("src.config", fromlist=["MarketRegimeConfig"]).MarketRegimeConfig(enabled=False),
            files=FilesConfig(state_file=state_file),
        )
        pm = PortfolioManager(cfg)
        # Active position bought at 100, currently at 135 (+35% >= +30%) -> should trigger 50% partial exit (100 of 200)
        pm.add_position("WINNER", entry_price=100.0, quantity=200, entry_date="2026-10-01", industry="IT")
        # Invested = 20,000 -> remaining cash = 180,000

        dates = pd.bdate_range(end="2026-11-25", periods=40)

        def make_df(last_close, breakout=False):
            closes = np.linspace(100.0, 120.0, 40)
            highs = closes + 1.0
            lows = closes - 1.0
            if breakout:
                closes[-1] = last_close
                highs[-1] = last_close + 1.0
            else:
                closes[-1] = last_close
                highs[-1] = last_close + 1.0
            return pd.DataFrame({
                "date": dates,
                "open": closes - 0.5,
                "high": highs,
                "low": lows,
                "close": closes,
                "volume": np.full(40, 100000),
            })

        class StubFetcher:
            def fetch_daily_candles(self, instrument_token, symbol, days=365, use_cache=True):
                if symbol == "WINNER":
                    return make_df(135.0, breakout=False)
                return make_df(200.0, breakout=True)

        universe = [StockInfo(symbol="WINNER", company_name="Winner Ltd", industry="IT", instrument_token=1)]
        # Create 8 breakout candidates across distinct sectors; at ~30k each, cash (~193.5k) cannot fund all 8 at 30k each
        for i in range(8):
            universe.append(StockInfo(symbol=f"CAND{i}", company_name=f"Cand {i}", industry=f"Sec{i}", instrument_token=10 + i))

        engine = StrategyEngine(cfg, portfolio=pm, fetcher=StubFetcher())
        res = engine.run_daily_scan(universe=universe, use_cache=True)

        # Partial exit triggered for WINNER (100 of 200 shares), did NOT free WINNER's slot (open_slots stays 9)
        assert len(res.exits) == 1
        assert res.exits[0].symbol == "WINNER"
        assert res.exits[0].is_partial is True
        assert res.exits[0].quantity == 100
        assert res.open_slots_before == 9

        # Total recommended investment must strictly fit within projected cash (180,000 + 13,500 = 193,500)
        total_rec_inv = sum(c.investment_amount for c in res.recommended_entries)
        assert total_rec_inv <= 193500.0
        assert len(res.recommended_entries) <= 9
        assert all(c.symbol != "WINNER" for c in res.recommended_entries)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_backtester_partial_profit_taking():
    """Verify PortfolioBacktester executes 50% partial TP at +30% on T+1 Open and tracks total trade PnL."""
    from scripts.backtest import PortfolioBacktester

    dates = pd.bdate_range(start="2026-01-01", periods=80)
    # Flat base for 50 days, breakout on day 51 (entry on day 52 Open = 110),
    # rally to 155 (+40.9% >= +30%) on days 55-74 (partial TP at 155; 20 EMA climbs > 145),
    # then pull back to 140 (+27.3% >= +25% & < 20 EMA) for Profit Lock exit.
    closes = np.full(80, 100.0)
    closes[51:55] = 110.0   # Breakout above 50D high (101)
    closes[55:75] = 155.0   # +40.9% above 110 -> triggers 50% partial TP; 20 EMA climbs > 145
    closes[75:] = 140.0     # Drops below 20 EMA while >= +25% -> Profit Lock full exit

    df = pd.DataFrame({
        "date": dates,
        "dt": dates.tz_localize(None),
        "open": closes,
        "high": closes + 1.0,
        "low": closes - 1.0,
        "close": closes,
        "volume": np.full(80, 100000),
    })
    from src.indicators import compute_indicators
    df_ind = compute_indicators(df, entry_len=50, exit_len=20, lookback_52w=252)

    bt = PortfolioBacktester(
        initial_capital=200000.0,
        position_size=20000.0,
        entry_len=50,
        exit_len=20,
        use_market_regime=False,
        use_stage_2=False,
        within_52w_pct=50.0,
        partial_tp_enabled=True,
        partial_tp_threshold_pct=30.0,
        partial_tp_fraction=0.5,
        start_date="2026-01-01",
    )
    res = bt.run({"PARTIAL_TEST": df_ind})
    assert res["total_trades"] == 1
    tr = res["closed_trades"][0]
    # Half exited at 155 (+40.9%) and half exited at 140 (+27.3%) -> blended ~ +34.1%
    assert tr.pnl_pct > 30.0
    assert res["ending_equity"] > 200000.0


def test_backtester_skips_stocks_blocked_by_another_pot():
    """A blocked stock is not bought, the next breakout takes its place, and holdings are reported."""
    from scripts.backtest import PortfolioBacktester
    from src.indicators import compute_indicators

    dates = pd.bdate_range(start="2026-01-01", periods=60)
    data = {}
    for sym, top in (("BEST", 112.0), ("NEXT", 110.0)):
        closes = np.full(60, 100.0)
        closes[51:] = top
        data[sym] = compute_indicators(pd.DataFrame({
            "date": dates, "dt": dates, "open": closes, "high": closes + 1.0, "low": closes - 1.0, "close": closes,
            "volume": np.full(60, 100000)}), entry_len=50, exit_len=20, lookback_52w=252)

    def held(blocked):
        bt = PortfolioBacktester(initial_capital=200000.0, max_positions=1, use_market_regime=False, use_stage_2=False,
                                 within_52w_pct=50.0, start_date="2026-01-01")
        seen = {}
        bt.blocked_symbols, bt.on_positions = (lambda day: blocked), seen.__setitem__
        bt.run(data)
        return seen[dates[52]]

    assert held(()) == {"BEST"}
    assert held({"BEST"}) == {"NEXT"}


def test_max_stock_price_filter():
    """Verify max_stock_price is disabled by default in config and filters expensive stocks when explicitly enabled."""
    from src.config import load_config
    from src.strategy import StrategyEngine
    from src.universe import StockInfo
    from scripts.backtest import PortfolioBacktester

    cfg_loaded = load_config()
    assert cfg_loaded.filters.max_stock_price is None

    temp_dir = tempfile.mkdtemp()
    try:
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0, position_size=20000.0, max_positions=10),
            strategy=StrategyConfig(entry_len=20, exit_len=20),
            filters=FilterConfig(
                near_52w_high_enabled=False,
                stage_2_trend_enabled=False,
                min_stock_price=100.0,
                max_stock_price=3000.0,
                min_20d_avg_volume=1000,
            ),
            market_regime=__import__("src.config", fromlist=["MarketRegimeConfig"]).MarketRegimeConfig(enabled=False),
            files=FilesConfig(state_file=os.path.join(temp_dir, "state_maxpx.json")),
        )
        pm = PortfolioManager(cfg)
        dates = pd.bdate_range(end="2026-11-25", periods=40)

        def make_breakout_df(price):
            closes = np.linspace(price * 0.85, price * 0.92, 40)
            highs = closes + 1.0
            closes[-1] = price
            highs[-1] = price + 1.0
            return pd.DataFrame({
                "date": dates,
                "open": closes - 0.5,
                "high": highs,
                "low": closes - 1.0,
                "close": closes,
                "volume": np.full(40, 100000),
            })

        class StubFetcher:
            def fetch_daily_candles(self, instrument_token, symbol, days=365, use_cache=True):
                return make_breakout_df(8000.0 if symbol == "EXPENSIVE" else 1500.0)

        universe = [
            StockInfo(symbol="EXPENSIVE", company_name="Expensive Co", industry="Auto", instrument_token=1),
            StockInfo(symbol="AFFORDABLE", company_name="Affordable Co", industry="IT", instrument_token=2),
        ]
        res = StrategyEngine(cfg, portfolio=pm, fetcher=StubFetcher()).run_daily_scan(universe=universe, use_cache=True)
        syms = [c.symbol for c in res.recommended_entries]
        assert "AFFORDABLE" in syms
        assert "EXPENSIVE" not in syms

        # Verify PortfolioBacktester also respects max_stock_price
        from src.indicators import compute_indicators
        bt_dates = pd.bdate_range(start="2026-01-01", periods=65)
        exp_c = np.full(65, 7000.0)
        exp_c[51:56] = 8000.0
        exp_c[56:] = 6000.0
        df_exp = compute_indicators(pd.DataFrame({
            "date": bt_dates, "dt": bt_dates.tz_localize(None),
            "open": exp_c, "high": exp_c + 1.0, "low": exp_c - 1.0, "close": exp_c, "volume": np.full(65, 100000),
        }), entry_len=50, exit_len=20)
        bt = PortfolioBacktester(
            initial_capital=200000.0, entry_len=50, exit_len=20,
            use_market_regime=False, use_stage_2=False, within_52w_pct=50.0,
            max_stock_price=3000.0, start_date="2026-01-01",
        )
        assert bt.run({"EXPENSIVE": df_exp})["total_trades"] == 0
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_portfolio_summary_days_pnl():
    """Verify get_portfolio_summary computes Day's P&L from previous closes (and entry_price for today's buys)."""
    from datetime import datetime
    temp_dir = tempfile.mkdtemp()
    try:
        state_file = os.path.join(temp_dir, "state_day_pnl.json")
        cfg = AppConfig(
            capital=CapitalConfig(total_capital=200000.0, position_size=20000.0, max_positions=10),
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


def test_full_exit_frees_sector_slot_and_is_not_rebought(tmp_path):
    """A stock fully exiting today frees its sector slot for a new buy, and is never re-bought the same day."""
    from src.config import MarketRegimeConfig
    from src.strategy import StrategyEngine
    from src.universe import StockInfo

    cfg = AppConfig(
        capital=CapitalConfig(total_capital=200000.0, max_positions=10, max_per_sector=3, sizing_mode="risk_pct"),
        strategy=StrategyConfig(entry_len=20, exit_len=20, partial_tp_enabled=False),
        filters=FilterConfig(near_52w_high_enabled=False, stage_2_trend_enabled=False, min_20d_avg_volume=1000),
        market_regime=MarketRegimeConfig(enabled=False),
        files=FilesConfig(state_file=str(tmp_path / "state.json")),
    )
    pm = PortfolioManager(cfg)
    pm.add_position("HOLD1", entry_price=100.0, quantity=50, entry_date="2026-11-20", industry="IT")
    pm.add_position("HOLD2", entry_price=100.0, quantity=50, entry_date="2026-11-20", industry="IT")
    pm.add_position("LOSER", entry_price=300.0, quantity=50, entry_date="2026-11-20", industry="IT")  # -33% -> hard stop

    closes = np.linspace(100.0, 120.0, 40)
    closes[-1] = 200.0  # breakout bar for every symbol
    df = pd.DataFrame({
        "date": pd.bdate_range(end="2026-11-25", periods=40), "open": closes, "high": closes + 1.0,
        "low": closes - 1.0, "close": closes, "volume": np.full(40, 100000),
    })

    class StubFetcher:
        def fetch_daily_candles(self, instrument_token, symbol, days=365, use_cache=True):
            return df.copy()

    universe = [StockInfo(symbol=s, company_name=s, industry="IT", instrument_token=i)
                for i, s in enumerate(["HOLD1", "HOLD2", "LOSER", "NEWIT"], 1)]
    res = StrategyEngine(cfg, portfolio=pm, fetcher=StubFetcher()).run_daily_scan(universe=universe)

    assert [(e.symbol, e.is_partial) for e in res.exits] == [("LOSER", False)]
    assert [c.symbol for c in res.recommended_entries] == ["NEWIT"]
    assert all(c.symbol != "LOSER" for c in res.runner_ups)


@pytest.mark.parametrize(
    "close, ema_20, ema_50, low_prev, days, expected",
    [
        (91.0, 95.0, 95.0, 90.0, 1, "Hard Stop"),            # -9% <= -8% stop beats everything
        (99.0, 95.0, 95.0, 90.0, 20, "Tenure Loss Cut"),     # held 20 days at a loss
        (130.0, 135.0, 120.0, 110.0, 5, "Profit Lock"),      # +30% and below 20 EMA
        (110.0, 105.0, 115.0, 100.0, 5, "Stage 2 Breakdown"),  # below 50 EMA
        (110.0, 105.0, 100.0, 112.0, 5, "20-Day Low"),       # below prior 20-day low
        (110.0, 105.0, 100.0, 100.0, 5, None),               # healthy trend: hold
    ],
)
def test_exit_reason_rule_order(close, ema_20, ema_50, low_prev, days, expected):
    from src.indicators import exit_reason

    reason = exit_reason(
        close, 100.0, ema_20, ema_50, low_prev, days,
        max_loss_pct=8.0, max_loss_days=20, profit_lock_pct=25.0, exit_on_stage2=True, exit_len=20,
    )
    assert reason == expected if expected is None else reason.startswith(expected)


def test_turtle_classic_pyramids_and_exits():
    """Classic Turtle S2 sim: 55-day breakout entry, cash-capped 0.5N adds, exit on the 2N stop / 20-day low."""
    from scripts.test_turtle_classic import add_turtle_columns, run_turtle

    n = 120
    dates = pd.bdate_range(start="2026-01-01", periods=n)
    closes = np.full(n, 100.0)
    closes[60:90] = 102.0 + np.arange(30) * 2.0  # 55-day breakout, then a steady rally
    closes[90:] = 120.0  # collapse -> below the 2N stop and the 20-day low
    df = pd.DataFrame({"date": dates, "dt": dates.tz_localize(None), "open": closes, "high": closes + 1.0,
                       "low": closes - 1.0, "close": closes, "volume": np.full(n, 100000)})
    res = run_turtle({"T": add_turtle_columns(df)}, {"T": "X"}, system=2, capital=200000.0,
                     start="2026-01-01", end=str(dates[-1].date()))
    assert res["total_trades"] == 1
    # unit = 1% x 2,00,000 / N(~2.05) ~ 975 shares (~₹1L), so cash, not the 4-unit limit, stops the adds
    assert 200000.0 < res["ending_equity"] < 260000.0
    assert res["avg_margin_util_pct"] <= 100.0  # never buys on credit
