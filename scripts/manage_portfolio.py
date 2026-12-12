"""
scripts/manage_portfolio.py
===========================
CLI management utility to inspect, record manual trades, and sync portfolio state.

Commands:
  python scripts/manage_portfolio.py list
      Display current holdings, cash, P&L and available slots in a formatted table.

  python scripts/manage_portfolio.py buy --symbol SYMBOL --price PRICE [--qty QTY] [--stop STOP]
      Record a manual buy order into portfolio_state.json. If qty omitted, sizes via PortfolioManager.calculate_quantity (risk-based).

  python scripts/manage_portfolio.py sell --symbol SYMBOL --price PRICE [--reason REASON]
      Record a manual sell/exit into trade history and free up a portfolio slot.

  python scripts/manage_portfolio.py sync
      Automatically sync active portfolio state with actual Zerodha Demat holdings (kite.holdings()).

  python scripts/manage_portfolio.py history
      Show historical closed trades and cumulative P&L.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from tabulate import tabulate

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.kite_client import get_kite_client
from src.portfolio import PortfolioManager
from src.formatting import inr, rs


def cmd_list(portfolio: PortfolioManager, kite=None) -> None:
    # 1. Always attempt live sync with exchange first
    sync_res = {"authenticated": False}
    if kite:
        sync_res = portfolio.sync_with_exchange(kite)

    # 2. Fetch live CMP quotes and previous closes from exchange for all tracked positions
    current_prices = {}
    previous_prices = {}
    if kite and sync_res.get("authenticated") and portfolio.positions:
        try:
            symbols = [f"NSE:{s}" for s in portfolio.positions.keys()]
            quotes = kite.quote(symbols)
            for s in portfolio.positions.keys():
                q_key = f"NSE:{s}"
                if q_key in quotes:
                    q_data = quotes[q_key]
                    current_prices[s] = float(q_data.get("last_price", 0.0))
                    ohlc = q_data.get("ohlc") or {}
                    if ohlc.get("close"):
                        previous_prices[s] = float(ohlc["close"])
        except Exception:
            pass

    summary = portfolio.get_portfolio_summary(
        current_prices,
        previous_prices=previous_prices if previous_prices else None,
    )

    print("\n" + "=" * 75)
    print("🏛️ ZERODHA KITE & NIFTY 500 PORTFOLIO STATUS")
    print("=" * 75)

    if sync_res.get("authenticated"):
        order_mode = "🟢 ENABLED (Direct Exchange Routing)" if portfolio.config.live_order_placement else "⚪ DISABLED (Actionable Discord Alerts Only)"
        print(f"Connection:      🟢 LIVE EXCHANGE CONNECTED")
        print(f"Kite Account:    {sync_res.get('user_id')} ({sync_res.get('user_name')})")
        if sync_res.get("live_cash") is not None:
            print(f"Zerodha Margin:  {rs(sync_res.get('live_cash'), 2)} (Total cash in Kite account)")
        if sync_res.get("equity_margin") is not None:
            print(f"Net Demat Margin:{rs(sync_res.get('equity_margin'), 2)}")
        print(f"Order Placement: {order_mode}")
        print(f"Total Demat:     {sync_res.get('holdings_count', 0)} holdings found on Zerodha")
    else:
        print(f"Connection:      ⚠️ EXCHANGE DISCONNECTED (Token Expired or Offline)")
        print(f"Order Placement: ⚪ DISABLED (Safety Mode)")
        print(f"Notice:          Run morning auto_login in nifty-strike-engine to refresh token.")

    print("-" * 75)
    print(f"Strategy Budget: {rs(summary['total_capital'], 2)} (Max {summary['max_positions']} slots @ {rs(portfolio.position_size)}/stock)")
    print(f"Portfolio Value: {rs(summary['total_portfolio_value'], 2)}")
    print(f"Total Invested:  {rs(summary['total_invested'], 2)}")
    print(f"Strategy Cash:   {rs(summary['cash_balance'], 2)} (Available for new entries)")
    print(f"Strategy Slots:  {summary['active_count']}/{summary['max_positions']} stocks active ({summary['open_slots']} open slots)")
    if summary.get("day_pnl") is not None:
        print(f"Day's P&L:       {rs(summary['day_pnl'], 2, sign=True)} ({summary['day_pnl_pct']:+.2f}%)")
    print(f"Unrealized P&L:  {rs(summary['unrealized_pnl'], 2, sign=True)}")
    print(f"Realized P&L:    {rs(summary['realized_pnl'], 2, sign=True)}")
    print("=" * 75)

    if not summary["positions"]:
        print(f"\nNo active strategy positions tracked. All {summary['max_positions']} slots are open for fresh breakouts.\n")
        return

    table_data = []
    for p in summary["positions"]:
        table_data.append([
            p["symbol"],
            p["entry_date"],
            f"{rs(p['entry_price'], 2)}",
            p["quantity"],
            f"{rs(p['invested'], 2)}",
            f"{rs(p['cmp'], 2)}",
            f"{rs(p['current_value'], 2)}",
            f"{rs(p['pnl'], 2, sign=True)} ({p['pnl_pct']:+.2f}%)",
            f"{rs(p['stop_exit_level'], 2)}" if p["stop_exit_level"] else "N/A",
        ])

    headers = ["Symbol", "Entry Date", "Entry Price", "Qty", "Invested", "CMP", "Current Val", "P&L", "Exit Level"]
    print("\n" + tabulate(table_data, headers=headers, tablefmt="grid") + "\n")


def cmd_buy(portfolio: PortfolioManager, symbol: str, price: float, qty: int | None, stop: float) -> None:
    symbol = symbol.upper().strip()
    pos = portfolio.add_position(
        symbol=symbol,
        entry_price=price,
        quantity=qty,
        stop_exit_level=stop,
    )
    if pos:
        print(f"✅ Successfully recorded BUY for {pos.symbol}:")
        print(f"   Quantity: {pos.quantity} shares @ {rs(pos.entry_price, 2)} = {rs(pos.invested_amount, 2)}")
        print(f"   Remaining Cash: {rs(portfolio.cash_balance, 2)} | Open Slots: {portfolio.open_slots}/{portfolio.max_positions}\n")
    else:
        print(f"❌ Failed to add position {symbol}. Check if stock is already held or portfolio is full.\n")


def cmd_sell(portfolio: PortfolioManager, symbol: str, price: float, reason: str) -> None:
    symbol = symbol.upper().strip()
    trade = portfolio.close_position(
        symbol=symbol,
        exit_price=price,
        exit_reason=reason,
    )
    if trade:
        pnl_str = f"{rs(trade.pnl, 2, sign=True)} ({trade.pnl_pct:+.2f}%)"
        print(f"✅ Successfully recorded EXIT for {trade.symbol}:")
        print(f"   Sold: {trade.quantity} shares @ {rs(trade.exit_price, 2)}")
        print(f"   P&L:  {pnl_str} | Reason: {trade.exit_reason}")
        print(f"   New Cash Balance: {rs(portfolio.cash_balance, 2)} | Open Slots: {portfolio.open_slots}/{portfolio.max_positions}\n")
    else:
        print(f"❌ Stock {symbol} not found in active portfolio.\n")


def cmd_sync(portfolio: PortfolioManager, kite) -> None:
    if not kite:
        print("❌ Cannot sync with Demat holdings: KiteConnect authentication unavailable.")
        return

    try:
        holdings = kite.holdings()
        print(f"Found {len(holdings)} holdings in Zerodha Demat account.")

        synced_count = 0
        for h in holdings:
            sym = h.get("tradingsymbol", "")
            qty = int(h.get("quantity", 0)) + int(h.get("t1_quantity", 0))
            avg_price = float(h.get("average_price", 0.0))

            if qty > 0 and sym not in portfolio.positions and len(portfolio.positions) < portfolio.max_positions:
                portfolio.add_position(
                    symbol=sym,
                    entry_price=avg_price,
                    quantity=qty,
                    notes="Auto-synced from Kite Demat holdings",
                )
                synced_count += 1
                print(f"  + Added Demat holding: {sym} x{qty} @ ₹{avg_price:.2f}")

        print(f"✅ Sync complete. Added {synced_count} positions. Active portfolio has {len(portfolio.positions)}/10 stocks.\n")
    except Exception as e:
        print(f"❌ Error syncing with Kite Demat holdings: {e}")


def cmd_history(portfolio: PortfolioManager) -> None:
    if not portfolio.trade_history:
        print("\nNo closed trades in history yet.\n")
        return

    table_data = []
    total_pnl = 0.0
    for t in portfolio.trade_history:
        total_pnl += t.pnl
        table_data.append([
            t.symbol,
            t.entry_date,
            t.exit_date,
            f"{rs(t.entry_price, 2)}",
            f"{rs(t.exit_price, 2)}",
            t.quantity,
            f"{rs(t.invested_amount, 2)}",
            f"{rs(t.pnl, 2, sign=True)}",
            f"{t.pnl_pct:+.2f}%",
            t.exit_reason,
        ])

    headers = ["Symbol", "Entry", "Exit", "Buy Price", "Sell Price", "Qty", "Invested", "P&L (₹)", "P&L (%)", "Reason"]
    print("\n" + "=" * 90)
    print("CLOSED TRADES HISTORY")
    print("=" * 90)
    print(tabulate(table_data, headers=headers, tablefmt="grid"))
    print(f"\nCumulative Realized P&L: {rs(total_pnl, 2, sign=True)}\n")


def cmd_add_funds(amount: float) -> None:
    """Add extra capital to strategy portfolio budget (e.g. monthly SIP)."""
    if amount <= 0:
        print("❌ Error: Infusion amount must be greater than 0.")
        return
    import re
    from src.config import BASE_DIR
    settings_path = BASE_DIR / "config" / "settings.yaml"
    if not settings_path.exists():
        print(f"❌ Error: {settings_path} not found.")
        return

    with open(settings_path, "r", encoding="utf-8") as f:
        content = f.read()

    m = re.search(r"total_capital:\s*([\d\.]+)", content)
    if not m:
        print("❌ Error: Could not find total_capital in config/settings.yaml")
        return

    old_cap = float(m.group(1))
    new_cap = old_cap + amount
    new_content = re.sub(r"total_capital:\s*[\d\.]+", f"total_capital: {new_cap:.1f}", content, count=1)
    with open(settings_path, "w", encoding="utf-8") as f:
        f.write(new_content)

    cfg = load_config()
    pm = PortfolioManager(cfg)
    pm.save_state()

    print("\n" + "=" * 65)
    print("💰 CAPITAL INFUSION / ADD FUNDS SUCCESS")
    print("=" * 65)
    print(f"Added Amount:           +{rs(amount, 2)}")
    print(f"Previous Strategy Cap:   {rs(old_cap, 2)}")
    print(f"New Strategy Capital:    {rs(new_cap, 2)}")
    print(f"New Available Cash:      {rs(pm.cash_balance, 2)}")
    print(f"New Total Equity:        {rs(pm.get_total_equity(), 2)}")
    print("=" * 65)
    print("✅ Future breakout orders will now automatically size with the higher equity baseline.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Nifty Portfolio CLI Manager")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # list
    subparsers.add_parser("list", help="List current portfolio holdings and summary")

    # buy
    buy_parser = subparsers.add_parser("buy", help="Record a manual buy order")
    buy_parser.add_argument("--symbol", required=True, help="Stock symbol (e.g. RELIANCE)")
    buy_parser.add_argument("--price", type=float, required=True, help="Execution buy price")
    buy_parser.add_argument("--qty", type=int, default=None, help="Quantity (default: auto-calculated by portfolio manager)")
    buy_parser.add_argument("--stop", type=float, default=0.0, help="Initial stop exit level")

    # sell
    sell_parser = subparsers.add_parser("sell", help="Record a manual exit order")
    sell_parser.add_argument("--symbol", required=True, help="Stock symbol (e.g. RELIANCE)")
    sell_parser.add_argument("--price", type=float, required=True, help="Execution sell price")
    sell_parser.add_argument("--reason", default="20-Day Low Channel Breakdown", help="Exit reason")

    # sync
    subparsers.add_parser("sync", help="Sync portfolio with Zerodha Demat holdings")

    # history
    subparsers.add_parser("history", help="Show closed trades history")

    # add-funds
    add_parser = subparsers.add_parser("add-funds", help="Add capital to strategy budget (e.g. monthly SIP)")
    add_parser.add_argument("amount", type=float, help="Amount in INR to add (e.g. 10000)")

    args = parser.parse_args()

    config = load_config()
    portfolio = PortfolioManager(config)

    kite = None
    if args.command in ("list", "sync"):
        kite = get_kite_client(config, validate=False)

    if args.command == "list" or not args.command:
        cmd_list(portfolio, kite)
    elif args.command == "add-funds":
        cmd_add_funds(args.amount)
    elif args.command == "buy":
        cmd_buy(portfolio, args.symbol, args.price, args.qty, args.stop)
    elif args.command == "sell":
        cmd_sell(portfolio, args.symbol, args.price, args.reason)
    elif args.command == "sync":
        cmd_sync(portfolio, kite)
    elif args.command == "history":
        cmd_history(portfolio)


if __name__ == "__main__":
    main()

