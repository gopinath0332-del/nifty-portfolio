"""
scripts/run_daily_scan.py
=========================
Main entry point for daily strategy execution.
Scheduled to run at 16:05 IST (Monday to Friday).

Workflow:
  1. Loads configuration (.env and settings.yaml).
  2. Resolves Kite Connect credentials (via KITE_ENV_PATH if provided).
  3. Loads the stock lists and maps instrument tokens.
  4. momentum.enabled = true (live): builds the monthly sell/buy list on the two weekdays before
     momentum.rebalance_day (the 21st), and nothing on other days. See src/momentum.py.
     momentum.enabled = false: Donchian breakout scan, exits on active positions, Top N by Breakout% * RVOL.
  5. Dispatches the lists and the portfolio summary to Discord. Orders are placed by hand.

CLI Flags:
  --limit N     : Limit scan to first N stocks (for fast testing).
  --use-cache   : Use cached daily candles if available (default True).
  --no-cache    : Force re-fetching of all historical candles from Zerodha.
  --rebalance   : Make the monthly momentum list now, whatever the date.
  --no-discord  : Disable sending Discord notifications (console output only).
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.discord_notifier import DiscordNotifier
from src.formatting import rs
from src.kite_client import get_kite_client
from src.logger import register_error_notifier, setup_logger
from src.market_data import MarketDataFetcher
from src.momentum import build_rebalance, list_is_due, load_candles
from src.portfolio import PortfolioManager
from src.strategy import StrategyEngine
from src.universe import UniverseManager

logger = setup_logger("daily_scan")


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily portfolio scan (monthly momentum, or the breakout strategy)")
    parser.add_argument("--limit", type=int, default=None, help="Limit scan to first N stocks")
    parser.add_argument("--no-cache", action="store_true", help="Force fresh data from Kite API")
    parser.add_argument("--no-discord", action="store_true", help="Suppress Discord alerts")
    parser.add_argument("--rebalance", action="store_true", help="Make the monthly momentum list now")
    args = parser.parse_args()

    logger.info("==================================================")
    logger.info("Starting Nifty 500 Daily Portfolio Engine Scan")
    logger.info("==================================================")

    # 1. Load configuration
    config = load_config()

    # Register Discord error dispatcher for any uncaught exception
    if not args.no_discord and config.discord_webhook_url:
        notifier = DiscordNotifier(config.discord_webhook_url)
        register_error_notifier(
            lambda msg, ctx, tb: notifier.notify_error(
                message=msg, context=ctx, is_critical=True, traceback_str=tb
            )
        )

    try:
        # 2. Authenticate Kite
        kite = get_kite_client(config, validate=True)
        if not kite:
            msg = "Zerodha Kite authentication failed. Please verify credentials or run auto_login in nifty-strike-engine."
            logger.error(msg)
            if not args.no_discord and config.discord_webhook_url:
                notifier = DiscordNotifier(config.discord_webhook_url)
                notifier.notify_error(msg, context="Kite Connect Authentication", is_critical=True)
            sys.exit(1)

        # 3. Initialize Universe & Market Data
        universe_mgr = UniverseManager(config, kite=kite)
        now = datetime.now()
        list_due = config.momentum.enabled and (args.rebalance or list_is_due(now.date(), config.momentum.rebalance_day))
        list_warnings = universe_mgr.refresh_lists() if list_due else []
        stocks = universe_mgr.get_stocks_with_tokens(refresh_cache=list_due)  # new listings and changed series
        if not stocks:
            logger.error("No stocks mapped with tokens. Exiting.")
            sys.exit(1)

        fetcher = MarketDataFetcher(config, kite=kite)
        portfolio = PortfolioManager(config)

        # Always sync live holdings and margins from Zerodha exchange before scanning
        logger.info("Synchronizing portfolio with live Zerodha Kite holdings and margins...")
        sync_res = portfolio.sync_with_exchange(kite)
        if sync_res.get("authenticated"):
            logger.info(
                "Live exchange sync successful: User %s | %d Demat holdings | Zerodha Margin: %s | Strategy Cash: %s",
                sync_res.get("user_id"),
                sync_res.get("holdings_count", 0),
                rs(sync_res["live_cash"], 2) if sync_res.get("live_cash") is not None else "N/A",
                rs(portfolio.cash_balance, 2),
            )

        if config.live_order_placement:
            logger.info("⚡ LIVE_ORDER_PLACEMENT is ENABLED: Orders will be routed directly to exchange.")
        else:
            logger.info("🛡️ LIVE_ORDER_PLACEMENT is DISABLED: Order execution is in Safety Mode. Generating actionable Discord alerts for manual execution.")

        # 4. Run Strategy Scan
        result = plan = None
        if not config.momentum.enabled:
            result = StrategyEngine(config, portfolio=portfolio, fetcher=fetcher).run_daily_scan(
                universe=stocks,
                use_cache=not args.no_cache,
                max_stocks_to_scan=args.limit,
            )
        elif list_due:
            if not sync_res.get("holdings_ok") or sync_res.get("error"):
                raise RuntimeError("Zerodha holdings could not be read. No momentum list was made.")
            chosen = [s for s in stocks if s.instrument_token][: args.limit]
            candles, price_date = load_candles(config, kite, chosen, now)
            plan = build_rebalance(
                config, candles, price_date, len(chosen),
                held={s: p.quantity for s, p in portfolio.positions.items()},
                entry_dates=[p.entry_date for p in portfolio.positions.values()],
                cash=portfolio.cash_balance,
                exchange_prices={s: px["last_price"] for s, px in sync_res["exchange_prices"].items()},
                today=now.date(),
            )
            plan.warnings = list_warnings
        else:
            logger.info("Momentum: no list is due today.")

        # 5. CMPs and previous closes for the summary: Zerodha holdings first (so the numbers match
        #    the Kite holdings page), then quote / candle close for any symbol it did not report.
        current_prices = {}
        previous_prices = {}
        for s, px in (sync_res.get("exchange_prices") or {}).items():
            if s in portfolio.positions and px.get("last_price", 0.0) > 0:
                current_prices[s] = px["last_price"]
                if px.get("close_price", 0.0) > 0:
                    previous_prices[s] = px["close_price"]
        missing = [s for s in portfolio.positions.keys() if s not in current_prices]
        if missing:
            try:
                q_syms = [f"NSE:{s}" for s in missing]
                quotes = kite.quote(q_syms)
                for s in missing:
                    q_key = f"NSE:{s}"
                    if q_key in quotes:
                        q_data = quotes[q_key]
                        current_prices[s] = float(q_data.get("last_price", 0.0))
                        ohlc = q_data.get("ohlc") or {}
                        if ohlc.get("close"):
                            previous_prices[s] = float(ohlc["close"])
            except Exception as e:
                logger.warning("Could not fetch batch quotes from Kite: %s. Falling back to candle close.", e)
                for sym in missing:
                    token = next((s.instrument_token for s in stocks if s.symbol == sym), None)
                    if token:
                        df = fetcher.fetch_daily_candles(token, sym, days=10, use_cache=True)
                        if df is not None and not df.empty:
                            current_prices[sym] = float(df["close"].iloc[-1])
                            if len(df) >= 2:
                                previous_prices[sym] = float(df["close"].iloc[-2])

        logger.info(
            "Summary prices (CMP / prev close): %s",
            ", ".join(f"{s} {current_prices.get(s, 0.0):.2f}/{previous_prices.get(s, 0.0):.2f}" for s in portfolio.positions),
        )
        summary = portfolio.get_portfolio_summary(
            current_prices=current_prices,
            previous_prices=previous_prices,
        )

        # 6. Console Output
        print("\n" + "=" * 60)
        if result:
            print(f"SCAN RESULTS — {result.scan_date}")
            print(f"Total Scanned: {result.total_scanned} | Breakouts Found: {result.total_breakouts_found}")
            print(f"Exits: {len(result.exits)} | Recommended Buys: {len(result.recommended_entries)}")
        else:
            print(f"MONTHLY MOMENTUM — {now.date()}" + ("" if plan else " | no list is due today"))
        print("=" * 60)

        if plan:
            print(f"Trade on {plan.trade_date} after the open | Prices: {plan.price_date} | Stocks ranked: {plan.ranked}")
            for w in plan.warnings:
                print(f"⚠️ {w}")
            if plan.start_over:
                print("First list: it also clears the breakout stocks.")
            for title, trades in (("🔴 SELL FIRST", plan.sells), ("🟢 THEN BUY", plan.buys)):
                print(f"\n{title} ({len(trades)}) {rs(sum(t.quantity * t.price for t in trades))}:")
                for t in trades:
                    print(f"  • {t.symbol:<12} Qty: {t.quantity:<5} Close: {rs(t.price, 2):>12} Value: {rs(t.quantity * t.price):>10} Rank: {t.rank or '-'}"
                          + (f" | keep {plan.kept[t.symbol]}" if trades is plan.sells and t.symbol in plan.kept else ""))
            print(f"\nKeep ({len(plan.kept)}): {', '.join(f'{s} x{q}' for s, q in plan.kept.items()) or '-'}")
            if plan.no_price:
                print(f"No recent price, left alone: {', '.join(plan.no_price)}")
            if plan.skipped:
                print(f"Skipped, one share costs more than the money for it (about {rs(plan.amount)} per stock): "
                      + ", ".join(f"#{t.rank} {t.symbol} {rs(t.price)}" for t in plan.skipped))
            if plan.thin:
                print(f"Left out, less than ₹{config.momentum.min_turnover_crore:g} crore traded a day: {', '.join(plan.thin)}")
            if plan.gapped:
                print(f"Left out, opening gap above 20% in 12 months: {', '.join(plan.gapped)}")

        if result and result.exits:
            print("\n🔴 EXITS TO CLOSE (Sell on Kite):")
            for ex in result.exits:
                tag = "[PARTIAL] " if ex.is_partial else ""
                print(f"  • {tag}{ex.symbol:<10} | Qty: {ex.quantity:<4} | Close: ₹{ex.close_price:.2f} | PnL: {rs(ex.pnl, 2, sign=True)} ({ex.pnl_pct:+.2f}%) | {ex.exit_reason}")

        if result and result.recommended_entries:
            print(f"\n🟢 RECOMMENDED BUYS (Strategy Budget: {rs(portfolio.total_capital)} | Base Slot: {rs(portfolio.position_size)}):")
            for cand in result.recommended_entries:
                print(f"  #{cand.rank:<2} {cand.symbol:<10} | Close: ₹{cand.close_price:>8.2f} | Qty: {cand.suggested_qty:<3} (₹{cand.investment_amount:>8.2f}) | 20D High: ₹{cand.high_20_level:.2f} (+{cand.breakout_pct:.1f}%) | 52W Dist: {cand.dist_52w_pct:+.1f}% | RVOL: {cand.rvol:.1f}x | Score: {cand.composite_score:.1f}")

        if result and result.runner_ups:
            print(f"\n📋 RUNNER-UP BREAKOUTS ({len(result.runner_ups)}):")
            for cand in result.runner_ups[:10]:
                print(f"  #{cand.rank:<2} {cand.symbol:<10} | Close: ₹{cand.close_price:>8.2f} | Score: {cand.composite_score:.1f} | RVOL: {cand.rvol:.1f}x")

        print("\n📊 PORTFOLIO SUMMARY:")
        print(f"  • Portfolio Value: {rs(summary['total_portfolio_value'], 2)}")
        print(f"  • Cash Balance:    {rs(summary['cash_balance'], 2)}")
        print(f"  • Holdings:        {summary['active_count']}/{summary['max_positions']} stocks ({summary['open_slots']} open slots)")
        if summary.get("day_pnl") is not None:
            print(f"  • Day's P&L:       {rs(summary['day_pnl'], 2, sign=True)} ({summary['day_pnl_pct']:+.2f}%)")
        print(f"  • Unrealized P&L:  {rs(summary['unrealized_pnl'], 2, sign=True)}")
        print("=" * 60 + "\n")

        # 7. Send Discord Notification
        if not args.no_discord and config.discord_webhook_url:
            notifier = DiscordNotifier(config.discord_webhook_url)
            if result:
                notifier.notify_scan_results(result, summary)
            else:
                if plan:
                    notifier.notify_rebalance(plan)
                notifier.notify_portfolio_summary(summary)
            logger.info("Dispatched scan notifications to Discord.")

    except Exception as e:
        logger.critical("Fatal exception during daily scan execution: %s", e, exc_info=True)
        if not args.no_discord and config.discord_webhook_url:
            import traceback
            tb_str = traceback.format_exc()
            notifier = DiscordNotifier(config.discord_webhook_url)
            notifier.notify_error(
                message=str(e),
                context="Daily Scan Fatal Crash",
                is_critical=True,
                traceback_str=tb_str,
            )
        sys.exit(1)


if __name__ == "__main__":
    main()

