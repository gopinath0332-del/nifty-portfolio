"""
scripts/generate_html_report.py
===============================
Generates a polished, standalone, interactive HTML report of the
Nifty 500 Donchian Breakout Portfolio Backtest with Chart.js equity curve.

Zerodha equity delivery (CNC) charges and Indian capital-gains tax (STCG/LTCG)
from `config/settings.yaml` are included. Comparison runs without tax and without
any costs are shown alongside (skip with --no-compare).

Usage:
    python scripts/generate_html_report.py --start 2020-01-01 --out reports/backtest_2020_present.html
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.backtest import PortfolioBacktester
from src.config import load_config
from src.formatting import inr, rs


def generate_html_report(
    output_path: str = "backtest_report_2026.html",
    start_date: str = "2026-01-01",
    end_date: Optional[str] = None,
    title_suffix: str = "Portfolio Backtest Report (Turtle System 2 + Stage 2 Filter + Price > ₹100)",
    include_charges: bool = True,
    compare_frictionless: bool = True,
    include_tax: bool = True,
) -> str:
    cfg = load_config()
    bt_kwargs = dict(
        initial_capital=cfg.capital.total_capital,
        position_size=cfg.capital.position_size,
        max_positions=cfg.capital.max_positions,
        max_per_sector=cfg.capital.max_per_sector,
        within_52w_pct=cfg.filters.within_52w_high_pct,
        entry_len=cfg.strategy.entry_len,
        exit_len=cfg.strategy.exit_len,
        use_market_regime=cfg.market_regime.enabled,
        index_ema_len=cfg.market_regime.ema_len,
        max_loss_pct=cfg.strategy.max_loss_stop_pct,
        sizing_mode=cfg.capital.sizing_mode,
        risk_per_trade_pct=cfg.capital.risk_per_trade_pct,
        max_position_size_pct=cfg.capital.max_position_size_pct,
        use_stage_2=getattr(cfg.filters, "stage_2_trend_enabled", True),
        min_stock_price=getattr(cfg.filters, "min_stock_price", 100.0),
        max_stock_price=getattr(cfg.filters, "max_stock_price", None),
        min_avg_volume=cfg.filters.min_20d_avg_volume,
        exit_on_stage2_break=getattr(cfg.strategy, "exit_on_stage2_break", True),
        profit_lock_threshold_pct=getattr(cfg.strategy, "profit_lock_threshold_pct", 25.0),
        profit_lock_ema_len=getattr(cfg.strategy, "profit_lock_ema_len", 20),
        partial_tp_enabled=getattr(cfg.strategy, "partial_tp_enabled", True),
        partial_tp_threshold_pct=getattr(cfg.strategy, "partial_tp_threshold_pct", 30.0),
        partial_tp_fraction=getattr(cfg.strategy, "partial_tp_fraction", 0.5),
        max_loss_holding_days=getattr(cfg.strategy, "max_loss_holding_days", 20),
        start_date=start_date,
        end_date=end_date,
    )
    chg_cfg = cfg.charges if include_charges else None
    tax_cfg = cfg.tax if include_tax else None
    backtester = PortfolioBacktester(**bt_kwargs, charges_cfg=chg_cfg, tax_cfg=tax_cfg)

    print("Loading cached stock data...")
    stock_dfs = backtester.load_universe_data()
    print(f"Running backtest on {len(stock_dfs)} stocks (charges={'on' if backtester.charges_cfg else 'off'}, tax={'on' if backtester.tax_cfg else 'off'})...")
    res = backtester.run(stock_dfs)

    # Comparison runs: list of (label, result), ordered from no costs to all costs
    comparisons = []
    gross_res = None
    if compare_frictionless and (backtester.charges_cfg is not None or backtester.tax_cfg is not None):
        print("Running frictionless comparison backtest...")
        gross_res = PortfolioBacktester(**bt_kwargs).run(stock_dfs)
        comparisons.append(("No charges, no tax", gross_res))
        if backtester.charges_cfg is not None and backtester.tax_cfg is not None:
            print("Running charges-only (pre-tax) comparison backtest...")
            comparisons.append(("After charges (pre-tax)", PortfolioBacktester(**bt_kwargs, charges_cfg=chg_cfg).run(stock_dfs)))
    final_label = "After charges & tax" if backtester.tax_cfg else "After charges"
    comparisons.append((final_label, res))

    n_slots = cfg.capital.max_positions
    n_years = max((len(res["equity_df"]) / 252.0), 1e-9)
    charges_html = _charges_section(res, comparisons if len(comparisons) > 1 else None, cfg.charges, n_years)
    tax_html = _tax_section(res, cfg.tax)
    yearly_html = _yearly_section(res, gross_res)

    # Prepare Chart Data
    eq_df = res["equity_df"].reset_index()
    dates = [d.strftime("%Y-%m-%d") for d in eq_df["date"]]
    equity_vals = [round(v, 2) for v in eq_df["equity"]]
    drawdown_vals = [round(v, 2) for v in eq_df["drawdown"]]

    # Prepare Monthly Data
    monthly_labels = []
    monthly_returns = []
    for dt, row in res["monthly_df"].iterrows():
        monthly_labels.append(dt.strftime("%b %Y"))
        monthly_returns.append(round(row["return_pct"], 2))

    # Prepare Trade Rows
    trade_rows_html = []
    for t in sorted(res["closed_trades"], key=lambda x: x.pnl, reverse=True):
        badge = "badge-success" if t.pnl >= 0 else "badge-danger"
        pnl_sign = "+" if t.pnl >= 0 else ""
        row = f"""
        <tr>
            <td><strong>{t.symbol}</strong></td>
            <td>{t.entry_date}</td>
            <td>{t.exit_date}</td>
            <td>{rs(t.entry_price, 2)}</td>
            <td>{rs(t.exit_price, 2)}</td>
            <td>{t.quantity}</td>
            <td>{rs(t.invested, 2)}</td>
            <td>{rs(t.remaining_margin, 2)}</td>
            <td>{rs(t.charges, 2)}</td>
            <td class="{badge}">{pnl_sign}{rs(t.pnl, 2)}</td>
            <td class="{badge}">{pnl_sign}{t.pnl_pct:.2f}%</td>
            <td>{t.holding_days} days</td>
            <td><small>{t.exit_reason}</small></td>
        </tr>
        """
        trade_rows_html.append(row)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nifty 500 Donchian Breakout — Backtest {res['start_date']} to {res['end_date']}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --bg-card: #1e293b;
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --accent-green: #10b981;
            --accent-red: #ef4444;
            --accent-blue: #3b82f6;
            --border-color: #334155;
        }}
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
        }}
        body {{
            background-color: var(--bg-primary);
            color: var(--text-primary);
            padding: 24px;
            line-height: 1.5;
        }}
        .container {{
            max-width: 1300px;
            margin: 0 auto;
        }}
        .header {{
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 16px;
        }}
        .header h1 {{
            font-size: 26px;
            font-weight: 700;
            color: #fff;
        }}
        .header p {{
            color: var(--text-secondary);
            font-size: 14px;
            margin-top: 4px;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .kpi-card {{
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 20px;
        }}
        .kpi-label {{
            font-size: 13px;
            text-transform: uppercase;
            color: var(--text-secondary);
            font-weight: 600;
            letter-spacing: 0.5px;
        }}
        .kpi-value {{
            font-size: 24px;
            font-weight: 700;
            margin-top: 8px;
        }}
        .kpi-subtext {{
            font-size: 12px;
            color: var(--text-secondary);
            margin-top: 4px;
        }}
        .text-green {{ color: var(--accent-green); }}
        .text-red {{ color: var(--accent-red); }}
        .text-blue {{ color: var(--accent-blue); }}
        .chart-section {{
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 24px;
        }}
        .chart-header {{
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 16px;
            color: #fff;
        }}
        .table-section {{
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 24px;
            overflow-x: auto;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
            text-align: left;
        }}
        th {{
            background-color: #0f172a;
            color: var(--text-secondary);
            font-weight: 600;
            padding: 12px 14px;
            border-bottom: 1px solid var(--border-color);
            text-transform: uppercase;
            font-size: 11px;
            letter-spacing: 0.5px;
        }}
        td {{
            padding: 12px 14px;
            border-bottom: 1px solid #283548;
        }}
        tr:hover {{
            background-color: rgba(255, 255, 255, 0.02);
        }}
        .badge-success {{
            color: var(--accent-green);
            font-weight: 600;
        }}
        .badge-danger {{
            color: var(--accent-red);
            font-weight: 600;
        }}
        .rules-badge {{
            display: inline-block;
            background: #334155;
            color: #e2e8f0;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 500;
            margin-right: 6px;
            margin-top: 6px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <div>
                <h1>Nifty 500 — {title_suffix}</h1>
                <p>Simulated Period: {res['start_date']} to {res['end_date']} | Universe: Nifty 500 Stocks | Product: CNC (Delivery) | Sizing: {cfg.capital.risk_per_trade_pct}% Risk / Trade (Max {cfg.capital.max_position_size_pct:.0f}% Cap, {n_slots} Slots) | Charges: {'Zerodha delivery charges INCLUDED' if res.get('charges_enabled') else 'NOT included'} | Tax: {'STCG/LTCG INCLUDED (paid each April)' if res.get('tax_enabled') else 'NOT included'}</p>
                <div style="margin-top: 10px;">
                    <span class="rules-badge">Strategy: {cfg.strategy.entry_len}D High Breakout</span>
                    <span class="rules-badge">Filter: ≤{cfg.filters.within_52w_high_pct:.0f}% of 52W High</span>
                    <span class="rules-badge">Stage 2: Price > 50 EMA > 200 SMA</span>
                    <span class="rules-badge">Min Price: ≥ ₹{cfg.filters.min_stock_price:.0f}</span>
                    <span class="rules-badge">Exits: -{cfg.strategy.max_loss_stop_pct:.0f}% Stop · {cfg.strategy.max_loss_holding_days}D Tenure Cut · +{cfg.strategy.profit_lock_threshold_pct:.0f}% &amp; &lt;{cfg.strategy.profit_lock_ema_len} EMA · &lt;50 EMA · {cfg.strategy.exit_len}D Low</span>
                    <span class="rules-badge">Regime: Nifty 500 ≥ {cfg.market_regime.ema_len} EMA</span>
                    <span class="rules-badge">Diversification: Max {cfg.capital.max_per_sector}/Sector</span>
                </div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 13px; color: var(--text-secondary);">FINAL PORTFOLIO VALUE</div>
                <div style="font-size: 28px; font-weight: 800; color: var(--accent-green);">{rs(res['ending_equity'], 2)}</div>
                <div style="font-size: 13px; color: var(--accent-green);">+{res['total_return_pct']:.2f}% Net Return</div>
            </div>
        </div>

        <!-- KPI Grid -->
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Initial Capital</div>
                <div class="kpi-value">{rs(res['initial_capital'], 2)}</div>
                <div class="kpi-subtext">Starting cash ({n_slots} slots)</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Net Profit</div>
                <div class="kpi-value text-green">+{rs(res['net_profit'], 2)}</div>
                <div class="kpi-subtext">After {'charges &amp; tax' if res.get('tax_enabled') else 'charges'} · CAGR {res.get('cagr_pct', 0.0):+.2f}%</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Sharpe Ratio</div>
                <div class="kpi-value text-blue">{res.get('sharpe_ratio', 0.0):.2f}</div>
                <div class="kpi-subtext">Annualized excess return (Rf=6.5%)</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Sortino / Calmar</div>
                <div class="kpi-value">{res.get('sortino_ratio', 0.0):.2f} / {res.get('calmar_ratio', 0.0):.2f}</div>
                <div class="kpi-subtext">Downside & DD risk-adjusted ratios</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Max Drawdown</div>
                <div class="kpi-value text-red">{res['max_drawdown_pct']:.2f}%</div>
                <div class="kpi-subtext">-{rs(res['max_drawdown_amount'], 2)} peak-to-trough</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Profit Factor</div>
                <div class="kpi-value text-blue">{res['profit_factor']:.2f}</div>
                <div class="kpi-subtext">Gross Win / Gross Loss</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Win Rate</div>
                <div class="kpi-value">{res['win_rate']:.1f}%</div>
                <div class="kpi-subtext">{res['winning_trades']} Wins / {res['losing_trades']} Losses</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Avg Winner / Loser</div>
                <div class="kpi-value"><span class="text-green">+{res['avg_win_pct']:.1f}%</span> / <span class="text-red">{res['avg_loss_pct']:.1f}%</span></div>
                <div class="kpi-subtext">Win/Loss Payout: <strong>{(abs(res['avg_win_pct']/res['avg_loss_pct'])):.2f}x</strong></div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Avg Holding Time</div>
                <div class="kpi-value">{res['avg_holding_days']:.1f} Days</div>
                <div class="kpi-subtext">Swing trend duration</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Best Trade</div>
                <div class="kpi-value text-green">+{res['best_trade'].pnl_pct:.1f}%</div>
                <div class="kpi-subtext">{res['best_trade'].symbol} (+{rs(res['best_trade'].pnl)})</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Avg Margin Deployed</div>
                <div class="kpi-value text-blue">{rs(res.get('avg_invested_margin', 0.0))}</div>
                <div class="kpi-subtext">Peak: {rs(res.get('peak_invested_margin', 0.0))} ({res.get('peak_margin_util_pct', 0.0):.1f}%)</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Avg Remaining Margin</div>
                <div class="kpi-value">{rs(res.get('avg_remaining_margin', 0.0))}</div>
                <div class="kpi-subtext">Lowest Cash Cushion: {rs(res.get('min_remaining_margin', 0.0))}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Total Charges Paid</div>
                <div class="kpi-value text-red">{rs(res.get('total_charges', 0.0))}</div>
                <div class="kpi-subtext">{res.get('charges_pct_of_gross_profit', 0.0):.2f}% of profit before charges</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Capital-Gains Tax Paid</div>
                <div class="kpi-value text-red">{rs(res.get('total_tax', 0.0))}</div>
                <div class="kpi-subtext">+{rs(res.get('liquidation_tax_estimate', 0.0))} more if open positions sold today</div>
            </div>
        </div>

        {charges_html}

        {tax_html}

        {yearly_html}

        <!-- Equity Curve Chart -->
        <div class="chart-section">
            <div class="chart-header">📈 Portfolio Equity Curve ({res['start_date']} to {res['end_date']})</div>
            <div style="position: relative; height: 350px;">
                <canvas id="equityChart"></canvas>
            </div>
        </div>

        <!-- Monthly Performance & Drawdown -->
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 24px;">
            <div class="chart-section">
                <div class="chart-header">📅 Monthly Returns (%)</div>
                <div style="position: relative; height: 260px;">
                    <canvas id="monthlyChart"></canvas>
                </div>
            </div>
            <div class="chart-section">
                <div class="chart-header">🌊 Portfolio Drawdown (%)</div>
                <div style="position: relative; height: 260px;">
                    <canvas id="drawdownChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Trade History Table -->
        <div class="table-section">
            <div class="chart-header">📋 All Closed Trades ({len(res['closed_trades'])} Trades)</div>
            <table>
                <thead>
                    <tr>
                        <th>Symbol</th>
                        <th>Entry Date</th>
                        <th>Exit Date</th>
                        <th>Entry Px</th>
                        <th>Exit Px</th>
                        <th>Qty</th>
                        <th>Invested Margin</th>
                        <th>Remaining Margin</th>
                        <th>Charges</th>
                        <th>Net P&L</th>
                        <th>Return (%)</th>
                        <th>Holding</th>
                        <th>Exit Trigger</th>
                    </tr>
                </thead>
                <tbody>
                    {"".join(trade_rows_html)}
                </tbody>
            </table>
        </div>
    </div>

    <script>
        const dates = {json.dumps(dates)};
        const equity = {json.dumps(equity_vals)};
        const drawdowns = {json.dumps(drawdown_vals)};
        const monthlyLabels = {json.dumps(monthly_labels)};
        const monthlyReturns = {json.dumps(monthly_returns)};

        // 1. Equity Curve
        new Chart(document.getElementById('equityChart'), {{
            type: 'line',
            data: {{
                labels: dates,
                datasets: [{{
                    label: 'Portfolio Equity (₹)',
                    data: equity,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.1,
                    pointRadius: 0,
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                locale: 'en-IN',
                scales: {{
                    x: {{ grid: {{ color: '#1e293b' }}, ticks: {{ color: '#94a3b8', maxTicksLimit: 12 }} }},
                    y: {{ grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8', callback: v => '₹' + Number(v).toLocaleString('en-IN') }} }}
                }},
                plugins: {{ legend: {{ labels: {{ color: '#fff' }} }} }}
            }}
        }});

        // 2. Monthly Returns Bar Chart
        new Chart(document.getElementById('monthlyChart'), {{
            type: 'bar',
            data: {{
                labels: monthlyLabels,
                datasets: [{{
                    label: 'Monthly Return (%)',
                    data: monthlyReturns,
                    backgroundColor: monthlyReturns.map(v => v >= 0 ? '#10b981' : '#ef4444'),
                    borderRadius: 4,
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                locale: 'en-IN',
                scales: {{
                    x: {{ grid: {{ display: false }}, ticks: {{ color: '#94a3b8' }} }},
                    y: {{ grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8' }} }}
                }},
                plugins: {{ legend: {{ display: false }} }}
            }}
        }});

        // 3. Drawdown Chart
        new Chart(document.getElementById('drawdownChart'), {{
            type: 'line',
            data: {{
                labels: dates,
                datasets: [{{
                    label: 'Drawdown (%)',
                    data: drawdowns,
                    borderColor: '#ef4444',
                    backgroundColor: 'rgba(239, 68, 68, 0.2)',
                    fill: true,
                    borderWidth: 1.5,
                    pointRadius: 0,
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                locale: 'en-IN',
                scales: {{
                    x: {{ grid: {{ color: '#1e293b' }}, ticks: {{ color: '#94a3b8', maxTicksLimit: 8 }} }},
                    y: {{ grid: {{ color: '#334155' }}, ticks: {{ color: '#94a3b8' }} }}
                }},
                plugins: {{ legend: {{ display: false }} }}
            }}
        }});
    </script>
</body>
</html>
"""

    out_file = Path(output_path)
    out_file.write_text(html_content, encoding="utf-8")
    print(f"✅ Interactive HTML report generated at: {out_file.resolve()}")
    return str(out_file.resolve())


_CHARGE_LABELS = {
    "brokerage": "Brokerage",
    "stt": "STT (Securities Transaction Tax)",
    "exchange_txn": "NSE Transaction Charges",
    "sebi": "SEBI Turnover Fee",
    "stamp_duty": "Stamp Duty (buy side)",
    "gst": "GST",
    "dp": "DP Charges (per scrip per sell)",
}


def _charges_section(res: dict, comparisons: Optional[list], chg_cfg, n_years: float) -> str:
    """HTML block: charge rates, breakdown, and with/without-charges comparison."""
    if not res.get("charges_enabled"):
        return ""
    bd = res["charges_breakdown"]
    total = res["total_charges"] or 1e-9
    rates = {
        "brokerage": f"{chg_cfg.brokerage_pct}% (₹0 on delivery)",
        "stt": f"{chg_cfg.stt_pct}% on buy &amp; sell",
        "exchange_txn": f"{chg_cfg.exchange_txn_pct}% on buy &amp; sell",
        "sebi": f"{chg_cfg.sebi_fee_pct}% (₹10 / crore) on buy &amp; sell",
        "stamp_duty": f"{chg_cfg.stamp_duty_buy_pct}% on buy only",
        "gst": f"{chg_cfg.gst_pct:.0f}% on (brokerage + txn + SEBI)",
        "dp": f"₹{chg_cfg.dp_charge_per_sell:.2f} per sell",
    }
    rows = "".join(
        f"<tr><td>{_CHARGE_LABELS[k]}</td><td>{rates[k]}</td><td>{rs(v, 2)}</td><td>{v / total * 100:.1f}%</td></tr>"
        for k, v in bd.items()
    )
    rows += (
        f"<tr><td><strong>Total</strong></td><td></td><td><strong>{rs(res['total_charges'], 2)}</strong></td><td>100%</td></tr>"
    )

    turnover = res["buy_turnover"] + res["sell_turnover"]
    summary = f"""
            <tr><td>Total turnover (buy + sell)</td><td>{rs(turnover)}</td></tr>
            <tr><td>Charges as % of turnover</td><td>{res['total_charges'] / turnover * 100 if turnover else 0:.3f}%</td></tr>
            <tr><td>Charges as % of profit before charges</td><td>{res['charges_pct_of_gross_profit']:.2f}%</td></tr>
            <tr><td>Average charges per closed trade</td><td>{rs(res['total_charges'] / max(res['total_trades'], 1), 2)}</td></tr>
            <tr><td>Average charges per year</td><td>{rs(res['total_charges'] / n_years)}</td></tr>"""

    compare = ""
    if comparisons:
        rupee = lambda v: f"{rs(v)}"
        pct = lambda v: f"{v:+.2f}%"
        num = lambda v: f"{v:.2f}"
        metrics = [
            ("Ending equity", "ending_equity", rupee),
            ("Total return", "total_return_pct", pct),
            ("CAGR", "cagr_pct", pct),
            ("Max drawdown", "max_drawdown_pct", pct),
            ("Sharpe", "sharpe_ratio", num),
            ("Profit factor (pre-tax, per trade)", "profit_factor", num),
            ("Win rate", "win_rate", lambda v: f"{v:.2f}%"),
            ("Charges paid", "total_charges", rupee),
            ("Tax paid", "total_tax", rupee),
            ("Trades", "total_trades", lambda v: f"{int(v)}"),
        ]
        head = "".join(f"<th>{lbl}</th>" for lbl, _ in comparisons)
        body = "".join(
            f"<tr><td>{name}</td>" + "".join(f"<td>{fmt(r.get(key, 0.0))}</td>" for _, r in comparisons) + "</tr>"
            for name, key, fmt in metrics
        )
        compare = f"""
        <div class="table-section">
            <div class="chart-header">⚖️ Impact of Charges &amp; Tax (same strategy, same data)</div>
            <table>
                <thead><tr><th>Metric</th>{head}</tr></thead>
                <tbody>{body}</tbody>
            </table>
            <p style="color: var(--text-secondary); font-size: 13px; margin-top: 10px;">
                The drag on ending equity is larger than the rupees paid in charges and tax because that money also stops compounding for the rest of the period.<br>
                <strong>Read this comparison as indicative, not exact:</strong> when cash is nearly fully deployed, a few rupees of difference changes
                which candidates get filled, so every later trade follows a different path. Re-running with tiny perturbations shows ending equity
                varying by roughly ±15–20% for the <em>same</em> model, so the gaps between columns mix the true cost with path luck.
            </p>
        </div>"""

    return f"""
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(480px, 1fr)); gap: 24px;">
            <div class="table-section">
                <div class="chart-header">🧾 Transaction Charges — Zerodha Equity Delivery (CNC)</div>
                <table>
                    <thead><tr><th>Component</th><th>Rate</th><th>Amount Paid</th><th>Share</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>
            <div class="table-section">
                <div class="chart-header">📌 Charges Summary</div>
                <table><tbody>{summary}</tbody></table>
                <p style="color: var(--text-secondary); font-size: 13px; margin-top: 10px;">
                    Rates from zerodha.com/charges, configurable under <code>charges:</code> in config/settings.yaml.
                    Capital-gains tax (STCG/LTCG) and the demat AMC are not included.
                </p>
            </div>
        </div>
        {compare}"""


def _tax_section(res: dict, tax_cfg) -> str:
    """HTML block: capital-gains tax by financial year."""
    if not res.get("tax_enabled"):
        return ""
    rows = "".join(
        f"<tr><td><strong>{r.label}</strong></td><td>{rs(r.st_gains)}</td><td>{rs(r.st_losses)}</td>"
        f"<td>{rs(r.lt_gains)}</td><td>{rs(r.lt_losses)}</td><td>{rs(r.bf_losses_used)}</td>"
        f"<td>{rs(r.exemption_used)}</td><td>{rs(r.taxable_st)}</td><td>{rs(r.taxable_lt)}</td>"
        f"<td class='badge-danger'>{rs(r.tax)}</td><td>{rs(r.carry_forward)}</td></tr>"
        for r in res["tax_by_fy"]
    )
    regimes = " · ".join(
        f"sales from {r['effective_from']}: STCG {r['stcg_pct']:g}%, LTCG {r['ltcg_pct']:g}% above {rs(r['ltcg_exemption'])}/FY"
        for r in tax_cfg.regimes
    )
    last = res["tax_by_fy"][-1].label if res["tax_by_fy"] else ""
    return f"""
        <div class="table-section">
            <div class="chart-header">🏛️ Capital-Gains Tax by Financial Year</div>
            <table>
                <thead><tr><th>FY</th><th>ST Gains</th><th>ST Losses</th><th>LT Gains</th><th>LT Losses</th><th>B/F Losses Used</th>
                <th>LTCG Exemption</th><th>Taxable ST</th><th>Taxable LT</th><th>Tax (incl. cess)</th><th>Loss C/F</th></tr></thead>
                <tbody>{rows}</tbody>
            </table>
            <p style="color: var(--text-secondary); font-size: 13px; margin-top: 10px;">
                Total tax: <strong>{rs(res['total_tax'])}</strong>. Each FY's tax is paid from portfolio cash on the first trading day of the next April;
                {last} (still open) is accrued at the end of the run. If the {len(res['open_positions'])} open positions were sold at the last close,
                about <strong>{rs(res['liquidation_tax_estimate'])}</strong> more tax would be due (unrealised gain {rs(res['open_unrealised_gain'])}).<br>
                Rules: {regimes}; {tax_cfg.cess_pct:g}% cess; surcharge {tax_cfg.surcharge_pct:g}%; held &gt; {tax_cfg.ltcg_holding_months} months = long-term;
                ST losses offset ST then LT gains, LT losses only LT gains; losses carried forward {tax_cfg.loss_carry_forward_years} years.
                STT is not deductible; other charges are. Slab income, basic-exemption limit, 87A rebate and advance-tax interest are not modelled.
                Configurable under <code>tax:</code> in config/settings.yaml.
            </p>
        </div>"""


def _yearly_section(res: dict, gross_res: Optional[dict]) -> str:
    """HTML block: calendar-year equity, return, charges and trades."""
    ydf = res.get("yearly_df")
    if ydf is None or ydf.empty:
        return ""
    gross_ret = {}
    if gross_res is not None and not gross_res["yearly_df"].empty:
        gross_ret = {int(r.year): r.return_pct for r in gross_res["yearly_df"].itertuples()}
    rows = []
    for r in ydf.itertuples():
        cls = "badge-success" if r.return_pct >= 0 else "badge-danger"
        g = gross_ret.get(int(r.year))
        g_cell = f"<td>{g:+.2f}%</td>" if gross_res is not None else ""
        t_cell = f"<td>{rs(getattr(r, 'tax', 0.0))}</td>" if res.get("tax_enabled") else ""
        rows.append(
            f"<tr><td><strong>{int(r.year)}</strong></td><td>{rs(r.equity)}</td>"
            f"<td class='{cls}'>{r.return_pct:+.2f}%</td>{g_cell}<td>{rs(r.charges)}</td>{t_cell}<td>{int(r.trades)}</td></tr>"
        )
    g_head = "<th>Return w/o costs</th>" if gross_res is not None else ""
    t_head = "<th>Tax Paid</th>" if res.get("tax_enabled") else ""
    return f"""
        <div class="table-section">
            <div class="chart-header">📆 Yearly Performance</div>
            <table>
                <thead><tr><th>Year</th><th>Year-End Equity</th><th>Return (net)</th>{g_head}<th>Charges Paid</th>{t_head}<th>Trades Closed</th></tr></thead>
                <tbody>{"".join(rows)}</tbody>
            </table>
        </div>"""


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate Backtest HTML Dashboard")
    parser.add_argument("--start", default="2026-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", default=None, help="End date (YYYY-MM-DD)")
    parser.add_argument("--out", default="backtest_report_2026.html", help="Output HTML file path")
    parser.add_argument("--title", default=None, help="Report title")
    parser.add_argument("--no-charges", action="store_true", help="Exclude Zerodha delivery charges")
    parser.add_argument("--no-tax", action="store_true", help="Exclude capital-gains tax")
    parser.add_argument("--no-compare", action="store_true", help="Skip the comparison runs")
    args = parser.parse_args()

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    title = args.title or f"Portfolio Backtest Report ({args.start} to {args.end or 'Present'})"
    generate_html_report(
        output_path=args.out,
        start_date=args.start,
        end_date=args.end,
        title_suffix=title,
        include_charges=not args.no_charges,
        compare_frictionless=not args.no_compare,
        include_tax=not args.no_tax,
    )
