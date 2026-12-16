"""
tests/test_notifier.py
======================
Unit tests for DiscordNotifier retro receipt formatting.
"""

from unittest.mock import MagicMock, patch
import pytest

from src.discord_notifier import DiscordNotifier, RECEIPT_WIDTH, _build_receipt_box
from src.strategy import EntryCandidate, ExitSignal, ScanResult


@pytest.fixture
def mock_notifier():
    return DiscordNotifier(webhook_url="https://discord.com/api/webhooks/dummy/dummy")


def test_build_receipt_box_width():
    rows = [
        f"{'MCX':<9} {7:>4} {3724.7:>8.1f}",
        f"{'ANGELONE':<9} {81:>4} {349.6:>8.1f}",
    ]
    box = _build_receipt_box(
        title="BUY ORDERS (2 SLOTS)",
        col_header=f"{'TICKER':<9} {'QTY':>4} {'CLOSE':>8}",
        rows=rows,
        footer="TOT: Rs 54,395 (CNC)",
    )
    lines = box.split("\n")
    for l in lines:
        assert len(l) == RECEIPT_WIDTH, f"Line '{l}' length is {len(l)}, expected {RECEIPT_WIDTH}"


def test_build_exit_receipt(mock_notifier):
    exits = [
        ExitSignal(
            symbol="IPCALAB",
            company_name="Ipca Laboratories",
            close_price=1905.00,
            entry_price=1962.90,
            quantity=5,
            low_20_level=1797.00,
            exit_reason="20-Day Low Breakdown",
            pnl=-289.50,
            pnl_pct=-2.95,
        )
    ]
    desc = mock_notifier._build_exit_receipt(exits)
    assert "IPCALAB" in desc
    assert "SELL ORDERS (1)" in desc
    assert "ACTION: SELL CNC (KITE)" in desc


def test_build_buy_receipt(mock_notifier):
    recommended = [
        EntryCandidate(
            symbol="GABRIEL",
            company_name="Gabriel India Ltd",
            industry="Auto Components",
            close_price=1620.00,
            suggested_qty=16,
            investment_amount=25920.00,
            high_20_level=1557.80,
            breakout_pct=3.99,
            rvol=11.78,
            high_52w=1690.00,
            dist_52w_pct=-4.14,
            composite_score=47.04,
            rank=1,
        )
    ]
    runners = [
        EntryCandidate(
            symbol="NAVINFLUOR",
            company_name="Navin Fluorine",
            industry="Chemicals",
            close_price=3400.00,
            suggested_qty=5,
            investment_amount=17000.00,
            high_20_level=3300.00,
            breakout_pct=3.03,
            rvol=2.5,
            high_52w=3500.00,
            dist_52w_pct=-2.8,
            composite_score=6.8,
            rank=2,
        )
    ]
    desc = mock_notifier._build_buy_receipt(recommended, runners)
    assert "GABRIEL" in desc
    assert "BUY ORDERS (1 SLOTS)" in desc
    assert "Watchlist: **NAVINFLUOR**" in desc


def test_notify_scan_results_dispatches_embeds(mock_notifier):
    with patch.object(mock_notifier, "send_embed", return_value=True) as mock_send:
        scan_res = ScanResult(
            scan_date="2026-11-13",
            open_slots_before=4,
            open_slots_after=3,
            exits=[
                ExitSignal(
                    symbol="IPCALAB",
                    company_name="Ipca Laboratories",
                    close_price=1905.00,
                    entry_price=1962.90,
                    quantity=5,
                    low_20_level=1797.00,
                    exit_reason="20-Day Low Breakdown",
                    pnl=-289.50,
                    pnl_pct=-2.95,
                )
            ],
            recommended_entries=[
                EntryCandidate(
                    symbol="GABRIEL",
                    company_name="Gabriel India Ltd",
                    industry="Auto Components",
                    close_price=1620.00,
                    suggested_qty=16,
                    investment_amount=25920.00,
                    high_20_level=1557.80,
                    breakout_pct=3.99,
                    rvol=11.78,
                    high_52w=1690.00,
                    dist_52w_pct=-4.14,
                    composite_score=47.04,
                    rank=1,
                )
            ],
            total_scanned=500,
            total_breakouts_found=21,
        )
        summary = {
            "total_portfolio_value": 189073.07,
            "total_invested": 71913.05,
            "cash_balance": 111679.27,
            "unrealized_pnl": 5480.75,
            "realized_pnl": 0.0,
            "active_count": 1,
            "max_positions": 10,
            "open_slots": 9,
            "positions": [
                {"symbol": "GABRIEL", "quantity": 16, "cmp": 1620.00, "pnl": 1000.0, "pnl_pct": 3.86, "invested": 25920.0}
            ],
        }

        mock_notifier.notify_scan_results(scan_res, summary)
        assert mock_send.call_count == 3


def test_notify_portfolio_summary_includes_days_pnl(mock_notifier):
    summary = {
        "total_portfolio_value": 212226.0,
        "total_invested": 201860.0,
        "cash_balance": 31.0,
        "unrealized_pnl": 10335.0,
        "realized_pnl": 0.0,
        "day_pnl": 2450.0,
        "day_pnl_pct": 1.17,
        "active_count": 1,
        "max_positions": 10,
        "open_slots": 9,
        "positions": [
            {"symbol": "PNB", "quantity": 85, "cmp": 150.0, "pnl": 1500.0, "pnl_pct": 21.1, "invested": 11250.0}
        ],
    }

    with patch.object(mock_notifier, "send_embed", return_value=True) as mock_send:
        mock_notifier.notify_portfolio_summary(summary, scan_date="2026-11-30")
        assert mock_send.call_count == 1
        desc = mock_send.call_args.kwargs["description"]
        assert "Day's P&L:" in desc
        assert "🟢 +₹2,450 (+1.2%)" in desc

    summary["day_pnl"] = -1250.0
    summary["day_pnl_pct"] = -0.59
    with patch.object(mock_notifier, "send_embed", return_value=True) as mock_send:
        mock_notifier.notify_portfolio_summary(summary, scan_date="2026-11-30")
        desc = mock_send.call_args.kwargs["description"]
        assert "🔴 -₹1,250 (-0.6%)" in desc


def test_footers_use_indian_format_and_never_truncate():
    """Receipt footers stay inside the 27-char box at lakh and crore sizes without cutting a number."""
    from src.discord_notifier import INNER_WIDTH, _buy_total_footer, _pnl_footer

    assert _buy_total_footer(54395) == "TOT: Rs 54,395 (CNC)"
    assert _buy_total_footer(234567.8) == "TOT: Rs 2,34,568 (CNC)"
    assert _buy_total_footer(12345678) == "TOT: Rs 1,23,45,678"  # (CNC) dropped to fit

    assert _pnl_footer(5.2, 5480.75) == "P&L: +5.2% (Rs +5,480)"
    assert _pnl_footer(12.3, 123456) == "P&L +12.3% Rs+1,23,456"
    assert _pnl_footer(-8.4, -1234567) == "P&L -8.4% Rs-12,34,567"
    assert _pnl_footer(41.0, 123456789) == "P&L: +41.0%"

    for footer in (_buy_total_footer(98765432), _pnl_footer(-99.9, -98765432)):
        assert len(footer) <= INNER_WIDTH - 2
        line = _build_receipt_box("T", "H", [], footer).split("\n")
        assert all(len(l) == RECEIPT_WIDTH for l in line)


def test_portfolio_summary_lakh_amounts_in_indian_format(mock_notifier):
    summary = {
        "total_portfolio_value": 1166145.65,
        "total_invested": 1073459.0,
        "cash_balance": 92686.65,
        "unrealized_pnl": 146628.33,
        "realized_pnl": 0.0,
        "day_pnl": -123456.0,
        "day_pnl_pct": -1.05,
        "active_count": 1,
        "max_positions": 12,
        "open_slots": 11,
        "positions": [
            {"symbol": "PNB", "quantity": 85, "cmp": 150.0, "pnl": 1500.0, "pnl_pct": 21.1, "invested": 11250.0}
        ],
    }
    with patch.object(mock_notifier, "send_embed", return_value=True) as mock_send:
        mock_notifier.notify_portfolio_summary(summary, scan_date="2026-12-11")
        desc = mock_send.call_args.kwargs["description"]
        assert "₹11,66,146" in desc
        assert "₹1,46,628" in desc
        assert "-₹1,23,456" in desc
        assert "1,166,146" not in desc
        for line in desc.split("\n"):
            if line.startswith(("┌", "│", "├", "└")):
                assert len(line) == RECEIPT_WIDTH
