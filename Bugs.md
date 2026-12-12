Still auditing: I've read the daily scan, strategy, indicators and market data. Now reading the rest of the portfolio code, then the backtest and the money modules.

Still going: core paths are read. Checking unused config options, then the money modules and the tests.

**What this repo does:** After the market closes, it scans the Nifty 500 stocks for 50-day breakouts, checks exit rules on the stocks you hold, and posts buy and sell alerts to Discord. You place the orders yourself. It keeps its own record of your strategy positions in `data/portfolio_state.json` and matches that record against your Zerodha account. It also includes a backtester and about 20 research scripts.
**Load I assumed:** one person, one Raspberry Pi, one scan a day at 15:45, plus the CLI and `status.sh` run by hand at any time.

The 49 tests all pass.

## Must fix

1. **A power cut while saving can wipe the live portfolio** (`src/portfolio.py:351-364`, `:149-150`)
   - **What this is:** `save_state()` writes the live portfolio file, and `load_state()` reads it back.
   - **Problem:** The save writes over the file in place. If the Pi loses power mid-write, the file is left cut short. The next load fails, but the code only logs the error and carries on with no positions. Then the exchange sync adds your holdings back with today's date and saves, so the trade history and entry dates are gone.
   - **Fix:** Write to a `.tmp` file and then call `os.replace()` (an atomic rename: the file is either fully old or fully new). In `load_state`, raise the error instead of logging it, so the scan crashes loudly and the existing Discord crash alert fires.
   - **If we skip it:** One badly timed power cut on an SD card silently resets your realised P&L and every holding clock.

2. **The sync adopts any stock in your Demat account as a strategy position** (`src/portfolio.py:326-340`)
   - **What this is:** "Demat" is your Zerodha holdings account. Any holding that isn't in the strategy record gets added to the strategy as a new position.
   - **Problem:** The Kite login is shared with the options engine (`nifty-strike-engine`). If that account holds LIQUIDBEES for margin, an ETF, or a long-term personal stock, it becomes a strategy position. It uses up a slot and strategy cash. If it isn't a Nifty 500 stock, it has no token, so its exit check is skipped forever (`strategy.py:125-127`).
   - **Fix:** In that `else` branch, skip symbols that are not in `self._symbol_industry_map` (the Nifty 500 list), and log a warning. That's one condition. Personal holdings that *are* Nifty 500 stocks still need your decision, for example a short ignore list.
   - **If we skip it:** Slots and cash quietly drop away, and you may get exit alerts for stocks you never meant to trade.

3. **An empty holdings answer from Kite closes every position** (`src/portfolio.py:252-287`)
   - **What this is:** Any position that is missing on the exchange is recorded as sold, at the current price.
   - **Problem:** Say Kite answers with an empty list without raising an error: during its maintenance window, or because the shared `KITE_ENV_PATH` file now holds a token for a different account. Then all your positions are closed in the record with made-up trades and saved. The next good sync adds them back with today's date, so the 20-day loss-cut clock restarts and the cash math now includes fake P&L.
   - **Fix:** If `exchange_stocks` is empty while local positions exist, skip the closing step and log a warning. Selling everything can still be recorded with `manage_portfolio.py sell`. Note this reverses a deliberate choice ("also when holdings are empty"), and the test `test_sync_with_exchange_empty_holdings_...` must change with it.
   - **If we skip it:** One bad API answer corrupts the trade history in a way you can't easily undo.

4. **Prices from mid-session get cached and reused at 15:45** (`src/market_data.py:83-89`)
   - **What this is:** The candle cache is treated as fresh if it already has a row dated today.
   - **Problem:** Suppose you run the dry scan from AGENTS.md at 11:00, or the `Persistent=true` timer catches up after a reboot during market hours. Today's half-finished candle is saved. The 15:45 run then sees "today" in the cache and uses the 11:00 prices for exits, breakouts and the market check.
   - **Fix:** Only trust today's row if the cache file was written after the close: add `and datetime.fromtimestamp(cache_file.stat().st_mtime) >= expected_dt.replace(hour=15, minute=30)` to the check. The existing incremental fetch (`keep="last"`) then replaces the partial bar.
   - **If we skip it:** Real-money alerts are computed on wrong closing prices, with nothing to show it happened.

## Should fix

5. **The sector cap counts stocks you are selling today** (`src/strategy.py:381`, `:296`)
   - **What this is:** No more than 3 stocks per sector are allowed when picking buys.
   - **Problem:** `get_sector_counts()` still includes positions that get a full exit alert today. If you hold 3 bank stocks, one exits, and the top breakout is a bank, the live scan pushes it to runner-ups. The backtest sells first and then buys it. The live scan can also suggest buying the same stock it says to sell today, which the backtest never does.
   - **Fix:** Before ranking, subtract each full exit's sector from `sector_counts`, and skip symbols in `exits` during the scan.
   - **If we skip it:** Live trading and the backtest drift apart, so the backtest numbers overstate what live trading does.

6. **The exit rules exist twice and must change together** (`src/strategy.py:196-222` and `scripts/backtest.py:470-486`)
   - **What this is:** Each file has its own copy of the chain: hard stop, then loss cut, then profit lock, then 50 EMA, then channel low, then partial take-profit.
   - **Problem:** They already differ. The backtest hard-codes the volume filter at 50,000 (`backtest.py:493`) instead of reading `min_20d_avg_volume`. The live code doesn't check for a missing channel high (`high_20_prev > 0`). Every future rule change has to be made twice.
   - **Fix:** Move the chain into one `exit_reason(close, entry, ema20, ema50, low_prev, days_held, cfg)` function in `src/indicators.py`, call it from both files, and read the volume minimum from config.
   - **If we skip it:** One day the backtest proves a rule that live trading doesn't actually run.

7. **`LIVE_ORDER_PLACEMENT=true` says orders are sent, but none are** (`scripts/run_daily_scan.py:102-103`, `scripts/manage_portfolio.py:73`)
   - **What this is:** A flag in `.env`. When it's on, the code logs "Orders will be routed directly to exchange".
   - **Problem:** There is no code that places orders anywhere. If you turn the flag on, you get a confident log line and no trades.
   - **Fix:** Delete the flag and both messages, or change the "on" message to say order placement isn't built yet.
   - **If we skip it:** Someone trusts the log and misses real exits.

8. **Most live exit rules have no test** (`tests/test_strategy.py:206-216`)
   - **What this is:** `test_two_tier_exit_configuration` only checks that a dataclass keeps the values it was given.
   - **Problem:** In `StrategyEngine`, only the profit-lock and partial exits are tested. You could break the hard stop, the 20-day loss cut or the 50 EMA exit and every test would still pass.
   - **Fix:** Replace that test with one that runs `run_daily_scan` with the fake fetcher already in the file. Use three positions, each hitting one rule, and check the `exit_reason` of each. Finding 6 makes this a plain function test instead.
   - **If we skip it:** A regression in the money-losing exits ships silently.

9. **Old or missing data silently skips exits** (`src/market_data.py:152-162`, `src/strategy.py:125-136`)
   - **What this is:** If fetching candles fails, the fetcher quietly returns the old cache. Positions without a token, or with fewer than 25 candles, are skipped.
   - **Problem:** If Kite fails for one held stock, its exit is judged on yesterday's close or not at all, and Discord shows nothing.
   - **Fix:** Collect the symbols that were skipped or judged on old data in the scan result and add one line about them to the Discord message.
   - **If we skip it:** A missed stop-loss alert looks exactly like "no exit today".

10. **Config options that do nothing** (`src/config.py`, `src/portfolio.py:518-572`)
    - **What this is:** These are read but never used: `profit_lock_ema_len` (the code always uses the 20 EMA, so changing it does nothing), `dynamic_compounding`, `enable_atr_stop`, `atr_mult`, `schedule_time` and `product_type`. Also dead: `partial_close_position()` (nothing calls it) and `last_scan_date` (never set).
    - **Problem:** A reader, or you, will change one of these expecting an effect.
    - **Fix:** Delete them, or make `profit_lock_ema_len` actually pick the EMA.
    - **If we skip it:** Wasted research runs on settings that have no effect.

11. **`manage_portfolio.py sync` is a weaker copy of `sync_with_exchange`** (`scripts/manage_portfolio.py:150-176`)
    - **What this is:** A second sync written by hand.
    - **Problem:** It never closes sold positions, ignores today's CNC buys, and prints a hard-coded "/10" slots when the real limit is 12.
    - **Fix:** Make `cmd_sync` call `portfolio.sync_with_exchange(kite)` and print its result.
    - **If we skip it:** Two syncs that give different answers.

12. **About 6,500 lines of research scripts for ideas you rejected** (`scripts/test_*.py`)
    - **What this is:** 14 benchmark scripts for rejected ideas (VCP, weekly timeframes, Kell, hyper-momentum, and others). Their results are already in `RESEARCH_LOG.md`.
    - **Problem:** They are compiled on every test run, and one unit test (`tests/test_strategy.py:361`) tests a rejected strategy's indicators. Git history already keeps the code.
    - **Fix:** Delete them, along with that test and `scratch/test_kell_52w.py`. Keep the ones marked "Alternative" or "Adopted".
    - **If we skip it:** Every refactor of `PortfolioBacktester` has to keep 14 dead scripts compiling.

## Nice to have

13. **`pytz` is in `requirements.txt` but nothing imports it.** Remove it. `pytest` is listed as a runtime dependency on the Pi too; that's harmless but could move to a dev requirements list.
14. **The console output uses US number format** (`scripts/run_daily_scan.py:98-99, 161, 171-176` uses `:,`), so it shows `₹2,398,494`. Switch those lines to `rs()` from `src/formatting.py`. The Discord and CLI output are already correct.

Smaller items were left out: about 3 minor edge cases in `tax.regime_for` and `add-funds` writing the file in place.

**Verdict:** Fix 1–4 first. All four can corrupt the live portfolio or the alerts without any warning. Each fix is a few lines.
**Lean:** about −6,600 lines and −1 dependency possible.
**Not checked:** I only skimmed the 21 research scripts. I didn't read `generate_html_report.py`, `universe.py`, `kite_client.py`, `logger.py`, `discord_notifier.py` (beyond its tests and error handling), or any shell script except `status.sh`. Nothing was run against Kite and no backtest was run. Findings 3 and 4 come from reading the code, not from reproducing them.

This audit changed no files, so there is nothing to commit. Risk: fixing 3 reverses a choice written down in AGENTS.md, so decide that one yourself.

Which findings should I fix?