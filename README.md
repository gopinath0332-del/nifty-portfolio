# Nifty Monthly Momentum Portfolio

An automated post-market portfolio tool for NSE stocks, built on Zerodha Kite Connect and deployed on a **Raspberry Pi 5**. It works out the trades and sends them to Discord; you place the orders.

---

## 📈 Strategy at a glance

- **Stocks:** about 650 mid, small and micro caps (Nifty MidSmallcap 400 + Microcap 250) that trade at least ₹1 crore a day.
- **Ranking:** (3 + 6 + 9 + 12-month return) / 4-month volatility.
- **Once a month, on the 21st:** sell holdings ranked 101 or worse, then buy the best ranked until 20 stocks are held. Each new stock gets 1/20 of the portfolio, and at least ₹5,000.
- **Execution:** the scan runs at **16:05 IST** Mon–Fri. It sends the sell and buy list on the two weekdays before the 21st and a portfolio summary every day.

Full rules: [doc/MONTHLY_MOMENTUM_RULES.md](doc/MONTHLY_MOMENTUM_RULES.md). Live parameters: [config/settings.yaml](config/settings.yaml). Benchmark studies: [doc/research/RESEARCH_LOG.md](doc/research/RESEARCH_LOG.md).

**AI coding agents:** read [AGENTS.md](AGENTS.md) first (rules, repo map, conventions).

---

## 📁 Project Structure

```
config/settings.yaml   # Strategy, capital and file paths
src/                   # config, kite_client, universe, market_data, momentum,
                       # portfolio, discord_notifier, logger
scripts/               # run_daily_scan.py (production), manage_portfolio.py, test_*.py research benchmarks
tests/                 # pytest unit tests (offline)
data/                  # stock lists, portfolio_state.json, cache/ (git-ignored)
deploy/                # systemd service + timer, setup_pi.sh
doc/                   # MONTHLY_MOMENTUM_RULES.md, research/RESEARCH_LOG.md, IMPROVEMENTS.md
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
# Daily scan with Discord messages
python scripts/run_daily_scan.py

# Monthly list now, without Discord messages
python scripts/run_daily_scan.py --rebalance --no-discord
```

### 2. Manage Portfolio Holdings via CLI
```bash
# View current portfolio holdings, live CMPs, cash, and P&L
python scripts/manage_portfolio.py list

# Record a manual buy execution (1/20 of the portfolio if the quantity is omitted)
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

### 4. Backtest Report
```bash
# Ten years of the live strategy, as an HTML page in reports/ (needs the data described in AGENTS.md)
python scripts/live_650_report.py --from-2016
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

