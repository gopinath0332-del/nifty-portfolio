# Nifty 500 Donchian Breakout Portfolio Engine

> **Live strategy since 2026-12-22: monthly momentum** (the 20 strongest of about 650 mid, small and micro caps, checked on the 21st of each month). See [doc/MONTHLY_MOMENTUM_RULES.md](doc/MONTHLY_MOMENTUM_RULES.md). The breakout strategy below is switched off live and used by the backtests.

An automated post-market portfolio engine for **Nifty 500 stocks** running a **Turtle System 2 / Stage 2 momentum** strategy (50-day Donchian breakout near 52-week highs, two-tier trend exits, 1.25% risk-based sizing), built on Zerodha Kite Connect and deployed on a **Raspberry Pi 5**.

---

## 📈 Strategy at a glance

- **Entry:** `Close > 50-Day High[1]`, within 10% of 52-week high, `Close > 50 EMA > 200 SMA`, price ≥ ₹100, 20D avg volume ≥ 50,000, and Nifty 500 ≥ its 50 EMA.
- **Ranking:** `breakout % × RVOL`.
- **Exits (first match):** −8% hard stop → held ≥ 20 days at a loss → gain ≥ +25% and `Close < 20 EMA` → `Close < 50 EMA` → `Close < 20-Day Low[1]`.
- **Sizing:** risk 1.25% of equity per trade, max 15% per stock, max 12 positions, max 3 per sector, ₹2,00,000 strategy budget.
- **Execution:** scan at **16:05 IST** Mon–Fri; with `LIVE_ORDER_PLACEMENT=false` (default) it sends Discord alerts for manual orders.

Full specification: [doc/STRATEGY.md](doc/STRATEGY.md). Live parameters: [config/settings.yaml](config/settings.yaml). Benchmark studies: [doc/research/RESEARCH_LOG.md](doc/research/RESEARCH_LOG.md).

**AI coding agents:** read [AGENTS.md](AGENTS.md) first (rules, repo map, conventions).

---

## 📁 Project Structure

```
config/settings.yaml   # Strategy, filters, capital and file paths
src/                   # config, kite_client, universe, market_data, indicators,
                       # strategy, portfolio, discord_notifier, logger
scripts/               # run_daily_scan.py (production), manage_portfolio.py, backtest.py,
                       # generate_html_report.py, data fetchers, test_*.py research benchmarks
tests/                 # pytest unit tests (offline)
data/                  # nifty500.csv, nifty50.csv, portfolio_state.json, cache/ (git-ignored)
deploy/                # systemd service + timer, setup_pi.sh
doc/                   # STRATEGY.md, research/RESEARCH_LOG.md, IMPROVEMENTS.md
```

---

## 🔑 Authentication with Zerodha Kite

Authentication is shared with `nifty-strike-engine` via `KITE_ENV_PATH`:
In `.env`:
```bash
# macOS / Windows (path to the sibling repo's .env):
KITE_ENV_PATH=/path/to/nifty-strike-engine/.env

# Raspberry Pi 5:
# KITE_ENV_PATH=/home/pi/nifty-strike-engine/.env
```
Whenever `nifty-strike-engine` runs its morning `auto_login.py` script to generate a fresh `KITE_ACCESS_TOKEN`, `nifty-portfolio` automatically uses the same session with zero manual intervention.

---

## 🚀 Quick Start & Usage

### 1. Run the Daily Scan Manually
```bash
# Full scan of Nifty 500 universe with Discord alerts
python scripts/run_daily_scan.py

# Fast test scan limited to first 10 stocks without Discord alerts
python scripts/run_daily_scan.py --limit 10 --no-discord
```

### 2. Manage Portfolio Holdings via CLI
```bash
# View current portfolio holdings, live CMPs, cash, and P&L
python scripts/manage_portfolio.py list

# Record a manual buy execution (quantity is risk-sized automatically if omitted)
python scripts/manage_portfolio.py buy --symbol TATASTEEL --price 145.20

# Record a manual exit/sell
python scripts/manage_portfolio.py sell --symbol TATASTEEL --price 158.00

# Automatically sync active portfolio with Zerodha Demat holdings
python scripts/manage_portfolio.py sync

# View closed trade history and realized P&L
python scripts/manage_portfolio.py history
```

### 3. Service Control (Raspberry Pi 5)
```bash
# Restart the daily timer (Mon-Fri 16:05 IST)
./restart.sh

# Restart and trigger an immediate test scan
./restart.sh --now

# Stop the engine (pause scheduled scans)
./stop.sh

# Check timer schedule, recent logs, and portfolio holdings
./status.sh
```

### 4. Backtest & Generate Interactive HTML Report
```bash
# Run terminal backtest
python scripts/backtest.py --start 2026-01-01

# Generate standalone visual HTML report dashboard
python scripts/generate_html_report.py
```

### 5. Test Discord Notifications
```bash
python scripts/test_notification.py
```

### 6. Run Unit Tests
```bash
python -m pytest
```

---

## 🍓 Raspberry Pi 5 Production Deployment

1. Clone or copy `nifty-portfolio` to `/home/pi/nifty-portfolio`.
2. Run the automated setup script:
   ```bash
   cd ~/nifty-portfolio
   chmod +x deploy/setup_pi.sh
   ./deploy/setup_pi.sh
   ```
3. The setup script will:
   - Create Python virtual environment and install dependencies.
   - Set system timezone to `Asia/Kolkata`.
   - Install and start the `nifty-portfolio.timer` systemd service.
   - Run the scan automatically every Monday to Friday at **16:05 IST**.
4. Check timer status anytime:
   ```bash
   systemctl list-timers nifty-portfolio.timer
   journalctl -u nifty-portfolio.service -f
   ```

