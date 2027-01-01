"""
scripts/test_notification.py
============================
Quick test script to verify Discord webhook connectivity and embed formatting.
Supports:
  - Default: Sends a realistic mock of the monthly sell and buy lists, and the portfolio summary.
  - Quick connectivity ping.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config
from src.discord_notifier import DiscordNotifier
from src.momentum import Rebalance, RebalanceTrade


def main() -> None:
    parser = argparse.ArgumentParser(description="Test Discord notification formatting")
    parser.add_argument("--ping-only", action="store_true", help="Send only a minimal test ping")
    args = parser.parse_args()

    config = load_config()
    webhook_url = config.discord_webhook_url
    if not webhook_url:
        print("❌ Error: DISCORD_WEBHOOK_URL is not set in .env")
        sys.exit(1)

    print(f"Connecting to Discord webhook: {webhook_url[:45]}...")
    notifier = DiscordNotifier(webhook_url)

    if args.ping_only:
        success = notifier.send_embed(
            title="🔔 TEST PING: Nifty Portfolio Engine",
            description="Discord webhook connectivity test passed.",
            color=0x10B981,
        )
        if success:
            print("✅ Discord test ping delivered!")
        else:
            print("❌ Failed to deliver ping.")
        return

    trades = lambda *rows: [RebalanceTrade(s, q, p, r) for s, q, p, r in rows]
    plan = Rebalance(
        trade_date="2026-11-23", price_date="2026-11-20", ranked=640,
        sells=trades(("IPCALAB", 5, 1905.00, 140)),
        buys=trades(("GABRIEL", 6, 1620.00, 3), ("CUPID", 25, 385.90, 8), ("PAYTM", 5, 1922.00, 11)),
        kept={"PNB": 85, "PETRONET": 35}, no_price=[],
    )

    mock_summary = {
        "total_portfolio_value": 189073.07,
        "total_invested": 71913.05,
        "cash_balance": 111679.27,
        "unrealized_pnl": 5480.75,
        "realized_pnl": 0.0,
        "day_pnl": 1425.50,
        "day_pnl_pct": 0.76,
        "active_count": 7,
        "max_positions": 10,
        "open_slots": 3,
        "positions": [
            {"symbol": "PNB", "quantity": 85, "cmp": 141.79, "pnl": 1556.0, "pnl_pct": 14.82, "invested": 10496.15},
            {"symbol": "PETRONET", "quantity": 35, "cmp": 335.00, "pnl": 1088.0, "pnl_pct": 10.23, "invested": 10637.0},
            {"symbol": "UNIONBANK", "quantity": 55, "cmp": 204.40, "pnl": 969.0, "pnl_pct": 9.43, "invested": 10273.0},
            {"symbol": "MOTHERSON", "quantity": 65, "cmp": 165.83, "pnl": 827.0, "pnl_pct": 8.31, "invested": 9951.95},
            {"symbol": "NUVAMA", "quantity": 6, "cmp": 1886.20, "pnl": 798.0, "pnl_pct": 7.59, "invested": 10519.2},
            {"symbol": "BHEL", "quantity": 25, "cmp": 431.20, "pnl": 559.0, "pnl_pct": 5.47, "invested": 10221.0},
            {"symbol": "IPCALAB", "quantity": 5, "cmp": 1899.70, "pnl": -316.0, "pnl_pct": -3.22, "invested": 9814.5},
        ],
    }

    print("Sending sample Discord messages...")
    notifier.notify_rebalance(plan)
    notifier.notify_portfolio_summary(mock_summary)
    print("✅ Sample messages sent! Check your Discord channel.")


if __name__ == "__main__":
    main()
