# AGENTS.md — Nifty 500 Momentum & Donchian Trend-Following Engine

**Live strategy since 2026-12-22 (user's decision): monthly momentum; version X, checked on the 21st, since 2026-12-23** (top 20 by (3 + 6 + 9 + 12-month return) / 4-month volatility, sell below rank 100; version L ranked by average percentile and was checked on the last Monday). **It chooses from MidSmallcap 400 + Microcap 250 (650 stocks, at least ₹1 crore traded a day) since 2026-12-24**, instead of the Nifty 500, and buys no new stock for less than ₹5,000 since 2027-01-01; the backtests and reports below still run without that minimum, except the ten-year `live_650_report.py --from-2016` and `sip_report.py --from-2016` ([`doc/MONTHLY_MOMENTUM_RULES.md`](doc/MONTHLY_MOMENTUM_RULES.md), `momentum:` in `config/settings.yaml`). The breakout strategy described below is switched off live (`momentum.enabled: false` brings it back) and is still what "production" means in the backtests and the research log.

Automated post-market scanner, portfolio manager and backtester for NSE Nifty 500 equities (Zerodha Kite Connect), deployed on a Raspberry Pi 5 via systemd. Python 3, pandas, no web framework.

This file is the single source of truth for AI coding agents (Claude Code reads it via `CLAUDE.md`, Gemini via `GEMINI.md`). Keep it short: detailed results live in [`doc/research/RESEARCH_LOG.md`](doc/research/RESEARCH_LOG.md), the precise rule spec in [`doc/STRATEGY.md`](doc/STRATEGY.md).

---

## 🚨 Cardinal rules (mandatory)

1. **Never run `git commit`** (or `git push`, `git reset --hard`, `git rebase`). The user commits manually: *"never ever commit the changes. i will commit the changes manually"*. Leave all changes in the working tree. `.claude/settings.json` denies these commands for Claude Code.
2. **Never place real orders or flip safety flags.** Do not set `LIVE_ORDER_PLACEMENT=true`, do not call `kite.place_order`, and do not run `scripts/run_daily_scan.py` / `restart.sh --now` without `--no-discord` unless the user asks (it posts to the live Discord channel).
3. **Never read, print or edit `.env`** (Kite tokens, Discord webhook). Use `.env.example` for the schema.
4. **Never modify `data/portfolio_state.json`** except via `scripts/manage_portfolio.py` when the user asks — it is the live portfolio. Tests must use a temp `state_file` (see `tests/test_strategy.py`).
5. **Run tests before finishing:** `venv/bin/python -m pytest` must be 100% green. Add/update tests in `tests/test_strategy.py` when indicators, portfolio logic or config change.
6. **Keep docs in sync in the same turn** (see "Keeping docs current" below).
7. **Capital baseline is ₹2,00,000** (`capital.total_capital: 200000.0`).

---

## ⚡ Quick commands

Use the repo virtualenv (`venv/`); system Python lacks the deps.

| Task | Command | Needs network / Kite? |
| :--- | :--- | :--- |
| Unit tests (offline, ~1s) | `venv/bin/python -m pytest` | No |
| Single test | `venv/bin/python -m pytest tests/test_strategy.py -k <name>` | No |
| Backtest | `venv/bin/python scripts/backtest.py --start 2026-01-01 [--end YYYY-MM-DD] [--universe nifty50] [--no-charges] [--no-tax]` | Yes, unless `../backtest-data/stocks-nse/daily/` is populated |
| HTML report | `venv/bin/python scripts/generate_html_report.py --start 2020-01-01 --out reports/backtest_2020_present.html` (charges + tax + comparison runs; `--no-charges`, `--no-tax`, `--no-compare`) | Same as backtest |
| Monthly momentum reports | `venv/bin/python scripts/monthly_momentum_html.py [--version A\|B\|C\|L]` (run `scripts/test_monthly_momentum.py --version X` first; writes `reports/monthly_momentum_X.html`) | No |
| How many stocks to hold | `venv/bin/python scripts/test_portfolio_size.py`, `scripts/test_size_and_cutoff.py`, the same with `--follow-up`, then `scripts/portfolio_size_html.py` (writes `reports/portfolio_size.html`) | No |
| Live strategy on other stock lists | `venv/bin/python scripts/test_universe.py`, the same with `--follow-up`, then `scripts/universe_html.py` (writes `reports/universe.html`) | No |
| Live strategy on the index lists as they stood at the time | `venv/bin/python scripts/test_dated_lists.py` (needs `scripts/fetch_former_members.py` and `scripts/fetch_delisted.py` once) | No (the downloads: Kite, NSE) |
| 650 stocks (MidSmallcap 400 + Microcap 250), and 750 (with the 100 largest), on the lists as they stood, from July 2021 | `venv/bin/python scripts/test_dated_650.py` (~2 min; needs `scripts/build_microcap_lists.py FOLDER`, then `fetch_former_members.py --microcap` and `fetch_delisted.py --microcap` once) | No (the downloads: Kite, NSE) |
| Live 650 plus the 250 most traded companies below them (900 stocks), lists rebuilt monthly, from July 2021 | `venv/bin/python scripts/test_dated_900.py` (~3 min), the same with `--follow-up` (~35 s; needs `scripts/build_next250.py` once, ~15 min) | No (the download: Kite, NSE) |
| Nifty 500 or the live 650 over ten years, December 2016 to December 2026, lists as they stood | `venv/bin/python scripts/test_10yr.py` (~2 min; needs `scripts/build_10yr_data.py raw`, then `lists`, then `prices` once, ~35 min) | No (the downloads: Kite, NSE) |
| Buying when the weekly CCI (50) falls below -150, ten years | `venv/bin/python scripts/test_weekly_cci.py` (~50 s; writes `reports/weekly_cci.csv`; run `scripts/test_10yr.py` first) | No |
| Live 650 that risks 2% of the portfolio per purchase with a 2 ATR stop, instead of 1/20 per stock, ten years | `venv/bin/python scripts/test_risk_sizing.py` (~80 s; writes `reports/risk_sizing.csv`; run `scripts/test_10yr.py` first) | No |
| Live 650 that buys more of a stock after it went up, 60 settings, ten years | `venv/bin/python scripts/test_add_to_winners.py` (~4 min; writes `reports/add_to_winners.csv`, `--report` prints it again; run `scripts/test_10yr.py` first) | No |
| Live 650 that does not buy the stocks with the highest P/E, from May 2024 | `venv/bin/python scripts/test_pe_filter.py` (~40 s; writes `reports/pe_filter.csv`; needs `scripts/fetch_pe.py` once, ~2 min) | Only a small list of renamed stocks from GitHub (the download: NSE) |
| Live 650 with the breakout strategy's exits (-8% stop, 50 EMA, 20-day loss), ten years | `venv/bin/python scripts/test_breakout_exits.py` (~2.5 min; writes `reports/breakout_exits.csv`, `--report` prints it again; run `scripts/test_10yr.py` first) | No |
| Live 650 that sells a stock once it has doubled and buys the next one at the next check, ten years | `venv/bin/python scripts/test_double_exit.py` (~4.5 min; writes `reports/double_exit.csv`, `--report` prints it again; run `scripts/test_10yr.py` first) | No |
| Best profit target for the live 650 on the monthly check, 20 targets from +20% to +500%, ten years | `venv/bin/python scripts/test_profit_target.py` (~3 min; writes `reports/profit_target.csv`, `--report` prints it again; run `scripts/test_10yr.py` first) | No |
| Live 650 that sells a stock once it is 45% down and waits in cash for the next check, ten years | `venv/bin/python scripts/test_wide_stop.py` (~2 min; writes `reports/wide_stop.csv`, `--report` prints it again; run `scripts/test_10yr.py` first) | No |
| Best minimum purchase size for the live 650, ₹500 to ₹8,000 or 10% to 80% of a normal purchase, ten years | `venv/bin/python scripts/test_min_purchase.py` (~2 min; writes `reports/min_purchase.csv`, `--report` prints it again; run `scripts/test_10yr.py` first) | No |
| All 1,000 stocks of the Nifty 1000 against the live 650, five years | `venv/bin/python scripts/test_nifty1000.py` (~2 min), then `scripts/nifty1000_report.py` (~20 s; writes `reports/nifty1000_vs_live.html`; needs `scripts/build_next250.py` and `scripts/fetch_nifty1000.py` once, ~12 min each) | No (the downloads: Kite, NSE) |
| Live 650 without stocks that are hard to sell (BE series, or often locked at the price limit) | `venv/bin/python scripts/test_circuit_filter.py` (~1 min; run `scripts/test_dated_650.py` first; needs `scripts/build_next250.py` once) | Only a small list of renamed stocks from GitHub |
| Live 650 that leaves the market on a weekly Nifty 500 Supertrend (1, 2.5) sell signal, into cash or GOLDBEES | `venv/bin/python scripts/test_regime_filter.py` (~2 min; run `scripts/test_dated_650.py` first; needs `scripts/fetch_etf.py` once), then `scripts/regime_filter_report.py` (writes `reports/regime_filter.html`) | No (the download: Kite) |
| Live 650 with a fixed 20 to 50% in GOLDBEES against that filter, judged on the worst fall | `venv/bin/python scripts/test_gold_share.py` (~1 min; run `scripts/test_regime_filter.py` first), then `scripts/gold_share_report.py` (writes `reports/gold_share.html`) | No |
| That filter with half in gold and half in cash, over all data: from July 2021, January 2020 and June 2018 | `venv/bin/python scripts/half_gold_report.py` (~50 s; writes `reports/half_gold.csv` and `reports/half_gold.html`; run `scripts/test_regime_filter.py` and `scripts/test_gold_share.py` first; needs `scripts/extend_daily_history.py` once) | No |
| Report of the current live strategy (650 stocks, lists as they stood, from July 2021) | `venv/bin/python scripts/live_650_report.py` (~6 s; writes `reports/live_650_2021_present.html`; run `scripts/test_dated_650.py` first) | No |
| The same report over ten years, from December 2016 to the newest day | `venv/bin/python scripts/build_10yr_data.py update` (~8 min; adds the days since the last download), then `venv/bin/python scripts/live_650_report.py --from-2016` (~2 min; writes `reports/live_650_2016_present.html` and `.csv`; needs the data of `scripts/test_10yr.py`; includes the ₹5,000 minimum purchase) | The update only: Kite, NSE |
| Older report from January 2019, on today's Nifty 500 list | `venv/bin/python scripts/live_strategy_report.py` (writes `reports/live_strategy_2019_present.html`; needs `scripts/extend_daily_history.py` once for 2017–2018 prices) | No (the download: Kite) |
| Current live strategy (650 stocks) with money added every month, from July 2021 | `venv/bin/python scripts/sip_report.py --live-650 [--monthly 5000] [--start 2024-01-01]` (~25 s; writes `reports/live_650_sip.html`) | No |
| The same over ten years, from December 2016 to the newest day | `venv/bin/python scripts/sip_report.py --from-2016 [--monthly 5000]` (~50 s; writes `reports/live_650_sip_from_2016.html`; same data and ₹5,000 minimum purchase as `live_650_report.py --from-2016`) | No |
| The same on today's Nifty 500 list (older) | `venv/bin/python scripts/sip_report.py [--monthly 5000] [--start 2024-01-01]` (all the data: `--start 2018-06-01`) (~15 s; writes `reports/live_strategy_sip.html`, or `..._from_<start>.html`; realised and unrealised P&L, margin invested and cash by month; same data as above) | No |
| Daily scan (dry) | `venv/bin/python scripts/run_daily_scan.py --limit 10 --no-discord` | Yes (Kite) |
| Monthly momentum list now (dry) | `venv/bin/python scripts/run_daily_scan.py --rebalance --no-discord` (updates `data/portfolio_state.json` from Zerodha, like every scan) | Yes (Kite) |
| Portfolio CLI | `venv/bin/python scripts/manage_portfolio.py list \| sync \| history \| add-funds <amt>` | Yes (Kite) |
| Populate candle cache | `venv/bin/python scripts/fetch_5yr_data.py --start 2019-01-01` (~8 min, chunked <2000-day requests) | Yes (Kite) |
| Discord format preview | `venv/bin/python scripts/test_notification.py` | Posts to Discord — ask first |
| Pi ops | `./status.sh`, `./restart.sh [--now]`, `./stop.sh`, `./logs.sh [-f\|-e\|-j\|--clear]` | Pi only |

**Offline caveat:** backtests read daily candles from the shared `../backtest-data/stocks-nse/daily/` and the index from `../backtest-data/index-india/`, outside this repo, so they may be missing on another machine (populate it with the fetch command above; start ≥ 1 year before the backtest start so the 200 SMA / 52W high are warmed up). Backtests and `scripts/test_*.py` benchmarks then need a valid Kite token (`KITE_ENV_PATH` in `.env`) to download candles. If you cannot reach Kite, say so instead of fabricating benchmark numbers.

---

## 📂 Repository map

```
config/settings.yaml      # Live strategy/portfolio parameters (source of truth)
src/config.py             # Dataclass config loader: settings.yaml + .env (+ KITE_ENV_PATH)
src/charges.py            # Zerodha equity delivery (CNC) charges: delivery_charges(), ChargeBreakdown
src/formatting.py         # inr()/rs(): Indian lakh/crore number formatting for reports
src/tax.py                # Capital-gains tax: CapitalGainsTaxBook (STCG/LTCG, set-off, carry-forward, exemption)
src/kite_client.py        # get_kite_client(): Kite auth shared with nifty-strike-engine
src/universe.py           # Stock lists (momentum.universe_csvs, or files.universe_csv for the breakout strategy), refresh_lists() from NSE into data/cache/lists/, + instrument token mapping
src/market_data.py        # MarketDataFetcher: rate-limited (3 req/s) candles + CSV cache
src/indicators.py         # compute_indicators(), evaluate_breakout_and_exit() (vectorised), exit_reason() (exit rules shared by live scan + backtest)
src/momentum.py           # LIVE monthly momentum: ranking and sizing (shared with the backtest), candle checks, sell/buy list. Never places orders
src/strategy.py           # Breakout strategy (off while momentum.enabled): StrategyEngine.run_daily_scan(): exits → regime → entries → ranking
src/portfolio.py          # PortfolioManager: state JSON, risk sizing, sector caps, exchange sync
src/discord_notifier.py   # 27-char mobile "receipt" Discord messages
src/logger.py             # Rotating file logs (logs/), errors.log, sys.excepthook → Discord
scripts/run_daily_scan.py # PRODUCTION entrypoint (systemd timer, Mon–Fri 16:05 IST)
scripts/manage_portfolio.py # Manual portfolio CLI (list/buy/sell/sync/history/add-funds)
scripts/backtest.py       # PortfolioBacktester — the engine all benchmarks reuse
scripts/generate_html_report.py # Chart.js HTML report
scripts/monthly_momentum_html.py # Chart.js reports for the monthly momentum versions (research, not live)
scripts/test_portfolio_size.py, portfolio_size_html.py # Best number of stocks for the live strategy (research), and its report
scripts/test_size_and_cutoff.py # Number of stocks and sell cutoff together (research); shown in the same report
scripts/test_ema_exit.py  # Monthly momentum that also sells below the 200-day EMA (research, rejected)
scripts/test_supertrend_exit.py # Version L that also sells below its Supertrend (research, rejected); reuses test_ema_exit.py
scripts/test_volatility_rank.py # Version L against R and X (the live ranking); --date 21 = the live schedule; reuses test_ema_exit.py
scripts/test_exit_rank.py # Live strategy (version X, the 21st) selling below rank 50, 75 or 100 (research); reuses test_volatility_rank.py
scripts/test_universe.py, universe_html.py # Live strategy on MidSmallcap 400, Microcap 250, both or Smallcap 500 instead of the Nifty 500 (research), and its report; --follow-up limits it to stocks that traded enough
scripts/test_dated_lists.py # Live strategy on the Nifty 500, MidSmallcap 400 and Smallcap 250 members of each check day, against today's lists (research)
scripts/test_dated_650.py # The same for MidSmallcap 400 + Microcap 250 with a trading limit, from July 2021; reuses test_dated_lists.py
scripts/test_dated_900.py # The live 650 plus 250 smaller companies (stand-in for the rest of the Nifty 1000), research, rejected; reuses test_dated_650.py
scripts/test_nifty1000.py, nifty1000_report.py # Live strategy on NSE's official Nifty 1000 against the live 650 (research, rejected), and its report
scripts/test_10yr.py      # Nifty 500 or the live 650 over ten years (research); reuses test_dated_650.py
scripts/test_weekly_cci.py # Buys stocks whose weekly CCI (50) falls below -150 (research, rejected); reuses test_10yr.py
scripts/test_risk_sizing.py # Live 650 with 2% risk per purchase and a 2 ATR stop (research, rejected); reuses test_dated_650.py and test_10yr.py
scripts/test_add_to_winners.py # Live 650 that buys more of its winners (research, rejected); reuses test_risk_sizing.py
scripts/test_pe_filter.py # Live 650 that does not buy the fifth with the highest P/E (research, not added); reuses test_dated_650.py
scripts/test_breakout_exits.py # Live 650 that also uses the breakout strategy's exits (research, user decides); reuses test_dated_650.py and test_10yr.py
scripts/test_double_exit.py # Live 650 that also sells a stock at +100% (research, not added); reuses test_breakout_exits.py
scripts/test_profit_target.py # The same with 20 targets on the monthly check, chosen on 2017-2021 (research, not added); reuses test_breakout_exits.py
scripts/test_wide_stop.py # Live 650 that also sells a stock at -45%, checked daily (research, user decides); reuses test_breakout_exits.py
scripts/test_min_purchase.py # Live 650 that skips purchases below a minimum size, 17 sizes (research; ₹5,000 is live); reuses test_breakout_exits.py and test_profit_target.py
scripts/fetch_pe.py       # Its data: NSE's daily P/E files since 30 April 2024, into ../backtest-data/stocks-nse/daily-pe-nse/
scripts/build_10yr_data.py # Its data: prices from October 2015 and a stand-in for the Microcap 250 before it existed, into ../backtest-data/
scripts/test_circuit_filter.py # Live 650 that skips BE-series stocks or stocks often locked at the price limit (research, rejected); reuses test_dated_650.py
scripts/test_regime_filter.py, regime_filter_report.py # Live 650 that sells everything on a weekly Nifty 500 Supertrend sell signal and waits in cash or gold (research, rejected), and its report; reuses test_dated_650.py
scripts/test_gold_share.py, gold_share_report.py # Live 650 with a fixed share in gold, reset each January, against the filter above (research, not adopted), and its report; reuses test_regime_filter.py
scripts/fetch_nifty1000.py # NSE's list and fresh prices of all 1,000 stocks, into ../backtest-data/stocks-nse/daily-nifty1000/
scripts/build_next250.py  # Those 250 for each month and their prices, from NSE's daily files and Zerodha, into ../backtest-data/
scripts/build_microcap_lists.py # Rebuilds the Microcap 250 members since June 2021 from NSE's notices, into ../backtest-data/index-members-nse/
scripts/fetch_former_members.py, fetch_delisted.py # Prices of former Nifty 500 members from Zerodha, and of delisted ones from NSE's daily files, into ../backtest-data/stocks-nse/daily-former-nifty500/ (--microcap: daily-former-microcap250/)
scripts/fetch_microcap.py # Microcap 250 and Smallcap 500 prices that daily/ lacks, into ../backtest-data/stocks-nse/daily-beyond-nifty500/
scripts/half_gold_report.py # The filter with half gold and half cash over all data, three separate tests (research, rejected); reuses test_gold_share.py
scripts/live_650_report.py # Current live strategy (650 stocks) in detail against the Nifty 500 list it replaced, from July 2021 or (--from-2016) over ten years; reuses test_dated_650.py and test_10yr.py
scripts/live_strategy_report.py # Rules of 2026-12-23 on today's Nifty 500 list vs Nifty 50 from 2019: Sharpe, beta, risk rating, before/after corona
scripts/sip_report.py     # Live strategy with a monthly SIP against nothing added; unit_value() takes the additions out of returns and falls
scripts/extend_daily_history.py # Adds 2017-2018 prices in ../backtest-data/stocks-nse/daily-from-2017/
scripts/fetch_5yr_data.py, backfill_2yr_data.py # First fills ../backtest-data (backtests), second fills data/cache (live scan)
scripts/fetch_etf.py      # Daily candles of an ETF (default GOLDBEES) into ../backtest-data/etf-nse/daily/
scripts/test_*.py         # ⚠️ NOT pytest tests — standalone research benchmarks (see below)
tests/                    # Real pytest suite: test_live_strategy_report.py, test_live_650_report.py, test_sip_report.py, test_strategy.py, test_charges.py, test_tax.py, test_notifier.py, test_logger.py, test_earnings_reaction.py, test_earnings_rank.py, test_monthly_momentum.py, test_momentum.py (live list = backtest), test_portfolio_size.py, test_size_and_cutoff.py, test_universe.py, test_dated_lists.py, test_next250.py, test_nifty1000.py, test_10yr.py, test_weekly_cci.py, test_risk_sizing.py, test_add_to_winners.py, test_circuit_filter.py, test_pe_filter.py, test_breakout_exits.py, test_double_exit.py, test_profit_target.py, test_wide_stop.py, test_min_purchase.py, test_regime_filter.py, test_gold_share.py
reports/                  # Generated backtest reports (git-ignored)
data/nifty500.csv, nifty50.csv # Universes with industry/sector metadata
data/niftymidsmallcap400.csv, niftymicrocap250.csv # Starting copy of the LIVE stock lists; the scan refreshes them from NSE before each monthly list and then uses data/cache/lists/
data/niftysmallcap500.csv # List of 2026-12-24, research only (git-ignored)
data/portfolio_state.json # LIVE portfolio state — do not edit by hand
deploy/                   # systemd service + timer, setup_pi.sh
doc/STRATEGY.md           # Exact entry/exit/ranking/sizing spec
doc/DONCHIAN_TURTLE_RULES.md # Portable classic Turtle/Donchian spec for commodity futures (gold); rejected for equities here
doc/MONTHLY_MOMENTUM_RULES.md # Rules of the live monthly momentum strategy (version X)
doc/research/RESEARCH_LOG.md # Every benchmark study, full tables
doc/IMPROVEMENTS.md       # Backlog of research ideas
pine/stock-donchain.pine  # Original TradingView script (historical; strategy has since evolved)
```

Live flow (`momentum.enabled: true`): sync with Zerodha → on the two weekdays before `momentum.rebalance_day` (the 21st; the Monday after if a weekend) (or with `--rebalance`) refresh the two stock lists from NSE (a failed or odd download keeps the last good copy and warns in the message), fetch 450 days of candles, build the sell/buy list, post it → portfolio summary every day. The first list covers a holiday on the second day, when the shared Kite auto-login does not run. The momentum candles have their own cache, `data/cache/momentum_candles/`: the breakout scan's 365-day files are too short and are never extended backwards. Holdings bought before `momentum.start_date` are cleared by the first list.

Execution flow of a breakout scan (`StrategyEngine.run_daily_scan`, momentum off): (1) evaluate exits on open positions → (2) Nifty 500 ≥ 50 EMA regime gate → (3) scan universe for entries → (4) rank by `breakout% × RVOL`, enforce slots/sector caps, size sequentially against projected cash.

---

## 🧭 Conventions & gotchas

- **Imports:** run everything from the repo root. Scripts prepend the repo root to `sys.path` and import `from src... ` / `from scripts.backtest import PortfolioBacktester`. `pytest.ini` sets `pythonpath = .` and `testpaths = tests`.
- **`scripts/test_*.py` naming trap:** these are slow, network-dependent benchmarks, not unit tests. `pytest.ini` restricts collection to `tests/`. `tests/test_strategy.py::test_all_scripts_syntax` byte-compiles every script, so every new script must at least compile.
- **No lookahead:** signals are computed on the Day T close and executed at Day T+1 open. Indicators referencing channels use `[1]` (previous bar), e.g. entry is `Close > 50D High[1]`. Preserve this in any new indicator or backtest.
- **Config defaults ≠ live values:** dataclass defaults in `src/config.py` (e.g. `total_capital=100000`, `partial_tp_enabled=True`, `max_positions=10`) are fallbacks only; `config/settings.yaml` is what runs. Adding a parameter means: dataclass field + loader in `src/config.py` → `config/settings.yaml` with a comment → logic → unit test → `doc/STRATEGY.md` + the spec table below.
- **Delivery-only, charges included:** the product is CNC (buy & hold delivery, no intraday/F&O). `scripts/backtest.py` and `generate_html_report.py` apply Zerodha delivery charges from `charges:` in `config/settings.yaml` (STT 0.1% both sides, NSE txn, SEBI, 0.015% stamp on buy, 18% GST, ₹15.34 DP per sell; brokerage ₹0). `PortfolioBacktester(charges_cfg=None)` is frictionless — the default for the older `scripts/test_*.py` research benchmarks, so their published numbers exclude charges. Capital-gains tax is modelled via `tax:` in settings.yaml (`PortfolioBacktester(tax_cfg=...)`, default None = pre-tax): STCG/LTCG by sale date (15%/10% above ₹1L before 2024-07-23, 20%/12.5% above ₹1.25L after), 4% cess, Sec 70/74 set-off, 8-year loss carry-forward; STT not deductible, other charges are. Each FY's tax is paid from cash on the first trading day of the next April; the final FY is accrued. Avg hold ~47 days means virtually all gains are STCG.
- **Path sensitivity:** with cash ~100% deployed, a few rupees of difference changes which candidates fill and every later trade. Single-run ending equity varies ±15–20% under ₹1-level perturbations. Before claiming a variant beats the baseline, compare ensembles (perturb e.g. `dp_charge_per_sell` ±₹0.5), not single runs.
- **Strategy cash isolation:** sizing uses the strategy budget, never Zerodha account cash. `Cash = max(0, total_capital + realized P&L − invested)`. `kite.margins()` is diagnostic only.
- **Exchange sync:** `PortfolioManager.sync_with_exchange(kite)` reconciles local state with Demat holdings/positions (also when holdings are empty), fills missing `industry` from `data/nifty500.csv`, records partial trims.
- **Two candle stores:** the live scan keeps its own cache in `data/cache/` (`files.cache_dir`); backtests read `../backtest-data/`. Don't point the live cache at the shared folder: a live run would change backtest inputs.
- **Cache freshness:** `MarketDataFetcher.fetch_daily_candles` incrementally fetches missing bars rather than trusting a stale CSV; if the re-fetched overlap bars' closes differ > 1% from the cache (Kite back-adjusts history for splits/bonuses), it refetches the full history.
- **Discord layout:** monospace receipt boxes must stay ≤ 27 characters wide (mobile); box lines hold 23 chars and are truncated beyond that. Amount footers go through `_buy_total_footer()` / `_pnl_footer()`, which shorten the text instead of cutting a number. `tests/test_notifier.py` guards this.
- **Logging:** use `src/logger.py`; never write to `logs/` from systemd (service uses the journal). `setup_logger()` must keep falling back to console on `OSError`.
- **Shell scripts** (`*.sh`) must stay POSIX `sh`-compatible (Pi runs `dash`): no bash-only syntax.
- **Style:** type hints, `from __future__ import annotations`, module docstring header (`"""\nsrc/x.py\n===\n..."""`), dataclasses for records, `tabulate` for terminal tables, **Indian number format everywhere** (reports, Discord alerts, `manage_portfolio.py` CLI) (`₹23,98,494`, never US `₹2,398,494`): use `rs(value, decimals, sign)` / `inr(...)` from `src/formatting.py` instead of Python's `:,` format spec, and `locale: 'en-IN'` in Chart.js options.

---

## 🔬 Running a research benchmark

1. Copy the pattern of an existing benchmark (e.g. `scripts/test_min_price_1000.py`): reuse `PortfolioBacktester` from `scripts/backtest.py`, run the **4 standard horizons** (2026 YTD, last 12M, last 2Y, last 5Y) against the current-production baseline, print with `tabulate`.
2. Report return, CAGR, max DD, profit factor, win rate, trades, avg hold.
3. **Do not change `config/settings.yaml`** unless a variant beats the baseline across horizons *and* the user agrees.
4. Append the full write-up to `doc/research/RESEARCH_LOG.md`, add a one-line verdict to the table below, and list the script in the repo map if it is notable.

### Research verdicts (details in the research log)

Benchmark scripts for **Rejected** ideas were deleted on 2026-12-13 (recover with `git log --diff-filter=D -- scripts/`); scripts for Alternative/Adopted/unrecorded ideas remain in `scripts/test_*.py`.

| Idea tested | Verdict |
| :--- | :--- |
| 55-day entry vs 50-day | Rejected — identical short-term, −70% over 5Y |
| Rising 200 SMA (1-day / 20-day slope) | Rejected — redundant / lags leaders |
| VCP / ATR contraction / tight-base filters (both studies) | Rejected — removes high-momentum leaders |
| Nifty 50 universe | Rejected — no fat right tail; negative 1–2Y |
| Weekly timeframes (10w/4w, 50w/20w, native 22/20 & 5/5) | Rejected — weaker returns, deeper DD |
| Weekly momentum / EMA crossover / CCI + Supertrend | Rejected |
| Apex dual-timeframe swing | Alternative: higher win rate, lower DD, far lower compounding |
| Chartink Supertrend(7,3) + RSI>60 | Alternative: lower DD (−18.6%), lower 5Y return |
| Hyper-momentum (RSI/MFI/CCI extremes) | Rejected — buys exhaustion |
| Oliver Kell Base 'n Break | Rejected for compounding; good DD control |
| Darvas box (classic 3-day) | Alternative: similar 5Y, ~half the DD |
| RSI-on-EMA gap-up, 200 EMA + RSI(30) | Rejected |
| Min price ₹1,000 (`test_min_price_1000.py`) | Results not recorded — rerun before citing; production keeps ₹100 |
| Inna Rosputnia concepts, equity-curve throttles | Rejected — none beat baseline on all horizons |
| Classic Turtle S1 (20/10) & S2 (55/20), 1%/N units, 2N stop, 0.5N adds (`test_turtle_classic.py`) | Rejected — production wins 4/4 horizons; Turtle 5Y ₹6.84L (S1) / ₹4.76L (S2) vs ₹8.65L, DD −37% to −58% |
| Bonus/split blackout: skip fills ≤ 5/10/20 days before ex-date (`test_event_blackout.py`) | Rejected — 0 of 337 5Y trades fell ≤ 10d pre-event; 20d slightly worse |
| Quarterly-results blackout: skip fills ≤ 2–20 days before results (`test_event_blackout.py --events results`, 2Y data only) | Rejected (inconclusive) — ≤5d gains are path noise (3–8 trades affected); ≥6d clearly worse |
| Rank breakouts by 12-month momentum (skip latest month) instead of Breakout % × RVOL (`../Research/momentum_rank_check.py`) | Rejected — won 2020–2024 (median ₹9.74L vs ₹7.06L) but lost unseen 2025–2026 (₹2.70L vs ₹3.56L), below the random-ranking median |
| Do results-day jumps keep beating the Nifty 500? Event study, 2024+ (`test_earnings_reaction.py`) | Passed as an event study, nothing adopted — top fifth +1.79pp over 45 days after charges (t 5.26, 11 seasons); only +0.99pp among production signals. Needs a portfolio backtest |
| Break-even stop once +1R (close or intraday-high trigger; 2R sensitivity) (`test_breakeven_stop.py`) | Rejected — loses 4/4 horizons, 5Y ₹7.16L (close) / ₹6.01L (high) vs ₹8.65L; no DD gain; 2R never fires |
| Monthly momentum portfolio, version A: top 20 by 1/3/6/12-month returns, sell below rank 50 (`test_monthly_momentum.py`, one run 2020 to 2026-12-11) | Rejected: failed its pass mark — median ₹23.78L vs ₹10.87L and beat 100/100 random runs, but DD −40.6% vs −29.2% (limit: 5 points worse), t 3.26 (could be luck), behind production in 2025 and 2026. Survivorship bias inflates it |
| Monthly momentum version B: same as A but sell below rank 20 (`test_monthly_momentum.py --version B`) | Rejected: failed its pass mark — median ₹21.32L, below A's ₹23.78L in 7/7 runs because of extra trading costs; DD −39.5% vs −29.2%, t 3.11 (could be luck) |
| Monthly momentum version C: same as A but 50 stocks at 1/50 each (`test_monthly_momentum.py --version C`) | Rejected: failed its pass mark — median ₹19.51L, below A's ₹23.78L in 7/7 runs; DD −35.1% vs −29.2% (limit: 5 points worse), t 3.31. With ₹10L the DD is −38.0% |
| Monthly momentum version D: same as A but ranks on the 12-month return alone (`test_monthly_momentum.py --version D`; related to the Rejected 12-month breakout ranking above) | Rejected: failed its pass mark — median ₹28.10L, above A's ₹23.78L in 7/7 runs, but DD −41.9% vs −29.2% (limit: 5 points worse); t 3.52; one CUPID purchase moves the result by about ₹9L |
| Monthly momentum version E: same as C but 8% in each of ranks 1-10 and 0.5% in each of ranks 11-50, resized monthly (`test_monthly_momentum.py --version E`) | Rejected: failed its pass mark — median ₹14.71L, below C's ₹19.51L in 7/7 runs; DD −39.5% vs −29.2% (limit: 5 points worse), t 2.61 (could be luck). With ₹10L: ₹82.76L vs C's ₹98.24L, DD −41.6% |
| Monthly momentum, final comparison of versions A to E on 2020–2024 (`test_monthly_momentum.py --compare`) | **Rejected, all five, under the original pass mark** — on 2020–2024 each beat the Nifty 500, production and at least 95% of random picks, but every worst fall (−35.1% to −41.9%) broke the limit of 5 points worse than production (−28.2%). Profit does not hinge on one year or 5 stocks. The user then dropped the drawdown limit, so A was checked once on 2025–2026 (`--version A --start 2025-01-01`) and still failed: ₹3.04L vs production's ₹3.52L, below it in 7/7 runs. Over all data in one run (`--compare --all-data`) all five pass once drawdown is not judged: A ₹23.78L vs ₹10.87L, t 3.26 (could be luck), but production beat all five in 2025 and in 2026. Nothing adopted |
| Monthly momentum version F: version A plus a market filter, no buying when the Nifty 500 is below its 200-day average (`test_monthly_momentum.py --version F`) | Rejected — worst fall unchanged at −40.6% (first blocked check came after the March 2020 low); median ₹16.14L, below A's ₹23.78L in 7/7 runs; t 2.87 |
| Monthly momentum version G: version A with 25% of the portfolio kept in cash (`test_monthly_momentum.py --version G`) | Passes the original pass mark, drawdown limit included; nothing adopted — median ₹12.83L vs production's ₹10.87L and A's ₹23.78L, DD −30.3% vs −29.2% and −40.6%; t 2.97 (could be luck); production was better in 2023, 2025 and 2026 |
| Half in monthly momentum version A, half in production, never rebalanced (`test_monthly_momentum.py --split`) | Passes the original pass mark, drawdown limit included; nothing adopted — median ₹17.34L vs production's ₹10.87L and A's ₹23.78L, DD −28.6% vs −29.2% and −40.6%; t 3.24 (could be luck); production alone was better in 2025 and 2026 |
| Half in monthly momentum version A, half in production, a stock in one pot only (`test_monthly_momentum.py --split --unique`) | Passes the original pass mark; nothing adopted — median ₹16.31L vs ₹17.34L with shared stocks, DD −30.3%, t 3.11 (could be luck); production's pot pays for the rule (₹3.29L vs ₹5.80L from ₹1L). Not usable live yet: `sync_with_exchange()` would import version A's stocks into the live portfolio |
| Monthly momentum version H: version A with at most 5 stocks per sector (`test_monthly_momentum.py --version H`) | Rejected — worst fall unchanged at −40.6% (no sector was over 5 before the 2020 crash); median ₹23.07L vs A's ₹23.78L, below it in 7/7 runs with slippage but above in 4/7 without; t 3.24 (could be luck) |
| Monthly momentum version V: Zerodha Varsity recipe, top 12 by 12-month return, sell outside the top 12, first trading day (`test_monthly_momentum.py --version V`) | Aim met, nothing adopted — median ₹58.42L vs A's ₹23.78L, 7/7 runs, t 4.15, but DD −51.1% and CUPID is 50% of the final portfolio; without its 5 best stocks it beats A on only 9 of 18 trading days. The 12-month ranking (version D) holds up better: 17 of 18. Survivorship bias probably helps both |
| Monthly momentum version W: version A, but buys only within 10% of the 52-week high (`test_monthly_momentum.py --version W`) | Rejected — median ₹22.85L vs A's ₹23.78L, below it in 7/7 runs; beats A on 10 of 18 refresh days (14 needed); worst fall about 1 point smaller. Also selling on the rule is worse. The ranking already favours such stocks |
| Monthly momentum: how many stocks to hold, 5 to 50 (`test_portfolio_size.py`) | Keep 20 — highest median at 7 stocks (₹34.32L vs ₹25.20L over 18 refresh days), but behind 20 without the 5 best stocks. 10 stocks: ₹28.96L, ahead on 14 of 18 days, same Sharpe, unluckiest worst fall −50.1% vs −40.9%. Above about 24 is worse |
| Monthly momentum: number of stocks and sell cutoff together, 62 pairs (`test_size_and_cutoff.py`) | **Passes; 20 / 100 adopted by the user on 2026-12-22 as version L** — selling below rank 100 or later beats 20 / 50 at every size; 21 pairs pass all checks. Highest is 10 / 125 (₹45.01L vs ₹25.20L) but its unluckiest worst fall is −64.5%. 20 / 100: ₹36.72L, ahead on 15 of 18 days, worst fall about the same. Random picks also gain from selling later, so part of it is lower costs and survivorship bias |
| Monthly momentum version L, live on 2026-12-22 and 23: version A but sell below rank 100 (`test_monthly_momentum.py --version L`) | **Replaced by version X on 2026-12-23** — median ₹43.87L vs A's ₹23.78L on the last Monday, DD −40.0% vs −40.6%, t 4.14, beat 100/100 random runs. Chosen after seeing the data. CUPID made 37% of the profit: without it ₹26.88L vs ₹20.06L, and ahead on only 13 of 18 other refresh days |
| Monthly momentum version S: version L, but ranks on the 6-month return alone (`test_monthly_momentum.py --version S`) | Rejected, no clear winner — last Monday ₹37.23L vs L's ₹43.87L, below it in 7/7 runs, but over 18 other refresh days ₹41.50L vs ₹36.72L, ahead on 13 (14 needed) and behind in 2025–2026. A quarter fewer trades, same worst fall |
| Monthly momentum version M: version L, but checked on the first trading day of the month (`test_monthly_momentum.py --version M`) | Rejected — ₹37.62L vs L's ₹43.87L, above it in 1/7 runs; 48 of 90 draws with missing stocks, about a coin toss. The day of the month is mostly luck: trading days 1–18 end between ₹23.70L and ₹47.43L |
| Monthly momentum that also sells below the 200-day EMA, with a rank-50 cutoff; EMA checked daily or monthly (`test_ema_exit.py`) | Rejected — daily ₹23.80L, monthly ₹24.31L vs L's ₹43.87L (0/7 runs, ahead on 2 of 18 other refresh days) and level with A's ₹23.78L. The daily check cuts the worst fall by about 5 points (−35.8%), all from the 2020 crash. Added to L's rank-100 cutoff it also lowers profit: ₹38.61L daily, ₹42.48L monthly |
| Monthly momentum version L that also sells below its Supertrend (10, 3); checked daily or monthly (`test_supertrend_exit.py`) | Rejected — daily ₹18.12L, monthly ₹18.43L vs L's ₹43.87L; 0 of 18 other refresh days ahead. The daily check does cut the worst fall (−24.2% vs −40.0%; −27.9% vs −39.5% on other days), but keeping 35% in cash does about the same. Weekly candles cost least: ₹35.51L, −33.6% |
| Monthly momentum version R: version L, but ranks on (3 + 6 + 9-month return) / 3-month volatility (`test_volatility_rank.py`, `test_monthly_momentum.py --version R`) | Rejected — ₹32.76L vs L's ₹43.87L, 0/7 runs; ₹33.48L vs ₹36.72L over 18 other refresh days, ahead on 6. Median worst fall 2–4 points smaller (unluckiest day deeper), about 40% fewer trades, same Sharpe. The volatility division probably costs profit (73 of 90 draws, 11 of 18 days): without it ₹42.60L and ₹36.31L, level with L |
| Monthly momentum version X: version L, but ranks on (3 + 6 + 9 + 12-month return) / 4-month volatility (same scripts, `--version X`) | **Live since 2026-12-23, checked on the 21st (user's decision)**, though no clear winner in the test — last Monday ₹41.53L vs L's ₹43.87L, 0/7 runs; ₹38.55L vs ₹36.72L over 18 other refresh days, ahead on 9 (14 needed). Better risk: Sharpe 1.68 vs 1.57, worst fall −36.3% vs −40.0%, half the trades. Without the division: ₹41.10L and ₹45.09L, ahead on 11 days (information only) |
| Versions L and X checked on the 21st of the month (`test_volatility_rank.py --date 21`) | X not confirmed on profit; **adopted by the user on 2026-12-23** — on the 21st X ₹43.61L vs L ₹34.38L, 6/7 runs and 82 of 90 draws, but over all dates 1–28 it is ahead on 13 (₹37.62L vs ₹37.05L). X's risk is lower over 2020–2026 (but not from 2024, see below): smaller worst fall on 26 of 28 dates, higher Sharpe on 21. X on the 21st only equals L on the last Monday (₹43.87L) |
| Versions L and X with a fresh start on 2024-01-01 (`test_volatility_rank.py --date 0 --start 2024-01-01`, same with `--date 21`) | Mixed — last Monday L ₹5.20L vs X ₹4.77L (0/7 runs); on the 21st X ₹5.57L vs ₹4.58L, all five checks pass; X ahead on 26 of 28 dates (₹5.55L vs ₹4.64L). X's worst fall is about 3 points deeper here (26 of 28 dates), all from early 2025. Under 3 years: t about 2, could be luck |
| Version X on the 21st, selling below rank 50, 75 or 100 (`test_exit_rank.py`) | No clear winner, keep 100 — on the 21st 50 ₹47.05L, 75 ₹40.19L, 100 ₹43.61L, but over dates 1–28 ₹38.14L, ₹35.63L, ₹37.62L; against 100, 50 is ahead on 16 dates and in 37 of 90 draws, 75 on 12 and 39. 100 has about a third fewer trades than 50 and a worst fall about 2 points smaller. Best of dates 15–25 was 50 on the 22nd (₹51.22L), but with missing stocks (`--missing 22`) it beats the live rule in only 48 of 90 draws (70 needed) |
| Live strategy on MidSmallcap 400 + Microcap 250 (650 stocks) instead of the Nifty 500 (`test_universe.py`, then `--follow-up`) | Passed its pass mark, **not reliable enough to adopt** — on the 21st ₹61.64L vs ₹43.61L, 7/7 runs, ahead on 25 of 28 dates (median ₹57.14L vs ₹37.62L) and in 80 of 90 draws. But today's lists include companies that were tiny then and grew, and the lead shrinks when only stocks that already traded enough can be bought: above ₹1 crore a day still ahead on 25 dates but in 51 of 90 draws, above ₹5 crore behind (₹25.30L vs ₹28.52L, ahead on 6 dates). Dropping the 100 largest alone (MidSmallcap 400) does not help (12 of 28 dates); Microcap 250 alone is worse (6 of 28) |
| Live strategy on the Nifty Smallcap 500 (`test_universe.py`, report `universe_html.py`) | Passed the same pass mark, **not reliable enough to adopt**, same weakness — on the 21st ₹58.49L vs ₹43.61L, 7/7 runs, ahead on 25 of 28 dates (median ₹57.47L vs ₹37.62L) and in 87 of 90 draws; level with the 650 list. Above ₹1 crore a day 23 dates and 61 draws, above ₹5 crore behind (₹22.35L vs ₹28.52L, 4 dates, but only 66 stocks allowed in 2020). 2022 worse on 28 of 28 dates (−18.9% vs 0.2%), worst fall deeper on 23 |
| Live strategy with the index lists as they stood at the time (`test_dated_lists.py`) | **Today's lists made about two thirds of the tested profit** — Nifty 500 on the 21st ₹14.68L (33.8% a year) vs ₹43.69L (56.9%) with today's list, which ends higher on 28 of 28 dates. Still ahead of the index (about ₹4.90L) and 100 of 100 random portfolios, but t 2.81 (could be luck). MidSmallcap 400 (₹15.22L, ahead on 27 of 28 dates) fails one of six checks: behind in 2025–2026 on the 21st, though ahead then on 23 of 28 dates; Smallcap 250 fails all six. Every other monthly momentum figure in this table, except the next row, uses today's list |
| Live strategy on MidSmallcap 400 + Microcap 250 (650 stocks) with the lists as they stood, from July 2021, at least ₹1 crore traded a day (`test_dated_650.py`) | **Passes all six checks; live since 2026-12-24 (user's decision)** — on the 21st ₹8.41L vs ₹6.25L for the Nifty 500, ahead on 27 of 28 dates (median ₹7.66L vs ₹5.79L) and in 80 of 90 draws, worst fall −33.1% vs −34.4%. The lead could be luck (t about 1), and 2022 was worse (median −12.2% vs −0.1%). No data for the 2020 crash. MidSmallcap 400 and Smallcap 250 + Microcap 250 each fail two checks |
| Nifty 500 or the live 650 over ten years, December 2016 to December 2026, lists as they stood, with a rebuilt Microcap 250 before July 2021 (`test_10yr.py`) | **Undecided under its pass mark, so the live 650 stays** — 650 is clearly ahead on profit but fell deeper. New years only (to June 2021): ₹8.95L vs ₹7.03L, ahead on 27 of 28 dates, in 88 of 90 draws and 7/7 runs, but the median worst fall is −47.8% vs −43.8% (limit: 2 points deeper). Ten years: ₹35.30L vs ₹19.82L (33.9% vs 26.2% a year), ahead on 28 dates; behind in 2019, 2022 and 2025; t 1.70, about a 6% chance of no real lead. MidSmallcap 400 alone was no better in the new years, so that lead rests on the rebuilt list. The deeper fall comes from 2018 to March 2020. With 15% kept in cash 650 falls −42.0% and ends at ₹23.82L (added afterwards) |
| Buy when a stock's weekly CCI (50) crosses below -150, sell when it later crosses below -100; ten years, lists as they stood (`test_weekly_cci.py`) | Rejected, fails all five checks — 650 list ₹4.62L vs live's ₹33.58L and the index's ₹6.84L, worst fall −70.6% vs −47.8%; 0 of 90 draws ahead. Nifty 500 list ₹6.16L. Selling once CCI is back above -100 loses money (₹0.89L). Good signals come in bulk in crashes, when the 20 places are already taken |
| Live 650 that risks 2% of the portfolio per purchase (stop 2 ATR below the price, sold at the next open) instead of 1/20 per stock; ten years, lists as they stood (`test_risk_sizing.py`) | Rejected, fails five of six checks — dates 1–28 ₹25.61L vs live's ₹35.30L, ahead on 4 dates and in 17 of 90 draws, worst fall −58.0% vs −47.8%. A stop about 8% away means about 24% of the money per stock, so only 4 stocks fit: that deepens the fall, while the lower profit points to the sizes (4 equal stocks made ₹44.10L, but fell −57.9%). The 21st looks good (₹45.49L vs ₹33.58L) but is its third best date. The stop alone, with 1/20 per stock, also loses (₹27.97L, 1 date). 0.5% risk: ₹25.43L with the stop, ₹33.16L with its sizes only, both about 15 stocks |
| Live 650 that buys more of a stock after it went up 10 to 100%, by 1/4, 1/2 or a full purchase, once or up to 3 times; ten years, lists as they stood (`test_add_to_winners.py`) | Rejected — none of 60 settings is ahead of live's ₹35.30L on 22 of 28 dates (best: 20). The one chosen on 2017–2021 (1/4, once, after +100%) ends at ₹34.57L and passes 2 of 8 checks. Paid for before new stocks, every setting falls 1 to 11 points deeper; starting with half and keeping the rest in cash always ends lower. Highest median (1/2, once, after +20%): ₹37.40L, −51.1%, 15 dates, and the same whatever the price did (₹37.37L), so the profit condition adds nothing |
| Live 650 that does not buy the fifth of the stocks with the highest P/E, lists as they stood, May 2024 to December 2026 (`test_pe_filter.py`) | Not added; live stays as it is (user's decision, 2026-12-30) — meets 1 of 8 pass marks (worst fall −32.0% vs −33.6%). Dates 1–28 ₹2.43L vs live's ₹2.85L, ahead on 1 date and in 17 of 90 draws; above 25 of 100 random blocks. Ahead in 2025 on 26 dates, in 2026 on none. Without CUPID nearly level (₹2.45L vs ₹2.51L, 10 dates). Top-100 stocks with the highest P/E did not do worse than the others. Short period, t of the gap −1.12. NSE has no P/E files before 30 April 2024 |
| Live 650 that also sells on the breakout strategy's exits, checked daily: -8% stop, close below the 50 EMA, or a loss after 20 trading days; ten years, lists as they stood (`test_breakout_exits.py`) | No decision yet, the user decides; nothing changed live. Marks met of 9: stop 0, 50 EMA 1, 20-day loss 0, all three 1. Dates 1–28 ending value / worst fall: live ₹35.30L / −47.9%, stop ₹27.10L / −45.8%, 50 EMA ₹12.67L / −40.4%, 20-day loss ₹23.68L / −49.1%, all three ₹10.90L / −39.4%; ahead of live on 3, 0, 0 and 0 dates. Live with the same average cash falls about as little and ends higher (₹19.40L / −39.1% against the 50 EMA). Cash from an exit waits for the next check; replacing at once was not tested |
| Live 650 that also sells a stock once it closed 100% above its purchase price; the cash waits for the next check, which buys the next stock and not the same one; ten years, lists as they stood (`test_double_exit.py`) | Not added; live stays as it is (user's decision, 2026-12-31). 0 of 9 marks met. Dates 1–28 ₹27.68L vs live's ₹35.30L, ahead on 1 date, in 3 of 90 draws and 0/7 runs; worst fall −45.8% vs −47.9%, smaller on 21 dates (22 needed). Better in 2019 (25 dates) and 2025 (26), worse in 2026 (0). Information: looked at only on the monthly check and replaced the same day ₹33.50L, −45.8%, 12 dates; +50% ₹20.50L, −37.7%; +200% ₹32.60L, −43.8%, 10 dates. After doubling, live's stocks gained another 28.3% on average, about the same as the portfolio (26.8%), but the typical one less (6.3% vs 16.7%) |
| Which profit target is best, looked at only on the monthly check, 20 targets from +20% to +500% (`test_profit_target.py`) | Not added; live stays as it is (user's decision, 2026-12-31). Low targets cost profit: +20% to +200% end below live's ₹35.30L, except +140% (₹35.64L). +500% was chosen on 2017–2021 and meets 6 of 10 marks: ₹41.01L, worst fall −46.1% vs −47.9%, ahead on 24 of 28 dates, but on 19 in 2022–2026 (22 needed). +400% is highest over all ten years (hindsight), 8 of 10: ₹41.36L, −43.6%, 27 dates, 85 of 90 draws, 20 dates in 2022–2026. It sells only about 9 stocks in ten years and t of the gap is 1.21, so the lead could be luck; it stays ahead without any one of the 10 stocks sold most often |
| Live 650 that also sells a stock once it closed more than 45% below its purchase price, checked daily; the cash waits for the next check; ten years, lists as they stood (`test_wide_stop.py`) | No decision yet, the user decides; nothing changed live. 0 of 9 marks met. Dates 1–28 ₹33.12L vs live's ₹35.30L, ahead on 12 dates, in 40 of 90 draws and 2/7 runs; worst fall −48.2% vs −47.9%, smaller on 13 dates; t of the gap −0.36, so it could be luck. About 10 stop sales in ten years: average result −49.9% vs −46.1% by waiting, better only in SHILPI-like collapses. Information: −25% ₹31.09L, −35% ₹33.55L, −55% ₹33.72L |
| Which minimum purchase size is best for the live 650, ₹500 to ₹8,000 or 10% to 80% of a normal purchase (`test_min_purchase.py`) | **₹5,000 is live since 2027-01-01 (user's decision)**, to avoid tiny purchases, not for profit. Every size removes the losses beyond −100% (tiny purchases that cannot pay the ₹15 selling fee). No size is clearly best: dates 1–28 ₹32.48L to ₹35.13L vs live's ₹35.30L, t of the gap −0.28 to 0.46, and the order in 2017–2021 did not carry over to 2022–2026. ₹5,000: ₹34.22L, −47.4% vs −47.8%, 13 dates, 58 of 90 draws; 50%: ₹35.08L, −47.1%, 18 dates, 63 draws |
| Live 650 stocks plus the Nifty 500 (750 stocks: only adds the 100 largest companies), lists as they stood, from July 2021 (`test_dated_650.py`) | Rejected, fails all six checks — on the 21st ₹7.42L vs ₹8.41L for the live 650, 0/7 runs, ahead on 1 of 28 dates (median ₹6.66L vs ₹7.66L) and in 32 of 90 draws; worst fall about the same (−34.6% vs −34.0%). The large companies were 8% of the purchases and made about nothing |
| Live 650 stocks plus the 250 most traded companies below them (900 stocks, stand-in for the Nifty 1000 without its 100 largest), lists rebuilt monthly, from July 2021 (`test_dated_900.py`) | Rejected, fails one of six checks — on the 21st ₹10.89L vs ₹8.41L, 7/7 runs, ahead on 27 of 28 dates (median ₹10.61L vs ₹7.66L) and in 87 of 90 draws, but behind without its 5 best stocks (₹5.56L vs ₹5.62L). CUPID alone made most of the lead: without it ₹7.28L vs ₹6.80L, and behind in 2025–2026 on 28 of 28 dates. Worst fall about 4 points deeper. NSE has no Nifty 1000 list before November 2026; the stand-in shares 157 of 250 stocks with it |
| All 1,000 stocks of the Nifty 1000 against the live 650, December 2021 to December 2026, fresh prices (`test_nifty1000.py`) | Rejected both ways — today's official lists (hindsight): ₹9.28L vs ₹12.72L on the 21st, 0/7 runs, ahead on 3 of 28 dates, fails all six checks. Lists as they were: ₹6.34L vs ₹6.02L, ahead on 19 dates, but fails five of six, with a deeper worst fall on 26 dates and behind on 26 of 28 without each run's best stock (CUPID made 48% of its profit) |
| Live 650 that does not buy BE-series (trade-to-trade) stocks, or stocks with 5+ one-price days in the last 126 (`test_circuit_filter.py`) | Rejected, each fails all six checks — on the 21st ₹6.92L (no BE) and ₹7.71L (no locked) vs ₹8.41L; dates 1–28 ₹6.86L and ₹7.64L vs ₹7.66L, ahead on 4 and 13. BE stocks did as well as the others. Skipping locked ones only cuts the worst fall by about 1 point. Only 2 of roughly 5,000 sales met a day locked at the lower limit. A flat candle with volume is a day locked at the price limit, not a day without trading |
| Live 650 that sells everything while the Nifty 500 is below its weekly Supertrend (1, 2.5), and waits in cash or in GOLDBEES (`test_regime_filter.py`) | Rejected (see also the half gold row below). Not better on profit: cash fails all six checks, gold five of six. Dates 1–28: live ₹7.66L, cash ₹5.73L (ahead on 1), gold ₹7.74L (ahead on 16). Worst fall smaller on 28 of 28 dates (−34.0% live, −18.0% cash, −24.9% gold), Sharpe 0.89, 0.88, 1.00. Only 6 exits, one of which (October 2024 to April 2025) decides it; with gold, settings (1, 2), (1, 3) and (10, 3) end at ₹5.13L to ₹6.93L; gold more than doubled in the period |
| Live 650 with a fixed 20, 30, 40 or 50% in GOLDBEES, reset each January, judged on the worst fall (`test_gold_share.py`) | 20, 30 and 40% and the filter with gold each beat live on all six checks (smaller fall, at least 95% of the value kept); no share beats the filter on all six. Not adopted. Dates 1–28 worst fall / ending value: live −34.0% / ₹7.66L, filter with gold −24.9% / ₹7.74L, 30% −22.9% / ₹7.77L, 40% −19.4% / ₹7.64L. On the Nifty 500 list from 2020, 40% keeps 83% of live's after-tax value, the filter 109%. With gold growing 8% a year: 82% and 88%. The filter depends on its exact setting (−27% to −34% with others) |
| Live 650 with that filter, half in gold and half in cash, over all the data (`half_gold_report.py`) | **Rejected; dropped by the user on 2026-12-24 before it was committed** — smallest falls but less profit. Median of dates 1–28 for half gold / 100% gold / stocks only (live): from July 2021 ₹6.70L / ₹7.74L / ₹7.66L, worst fall −18.2% / −24.9% / −34.0%; Nifty 500 as it stood from January 2020 ₹11.77L / ₹13.88L / ₹12.93L, −15.8% / −24.4% / −38.4%. One exit (October 2024 to April 2025) carries it: without it ₹5.28L. Beats 79 of 100 random timings, tax ₹77,433 vs ₹13,216, other Supertrend settings ₹4.69L to ₹6.18L |
| Partial profit-taking | Disabled — +422% vs +337% over 5Y without it |
| 12 vs 10 max positions | **Adopted** — 12 wins 4/4 horizons |
| Dynamic compounding vs fixed sizing | **Adopted** (`sizing_mode: risk_pct`) |
| Monthly SIP / capital infusion, breakout strategy (`test_capital_infusion.py`) | Supported via `manage_portfolio.py add-funds`. The recorded "halves DD" is not reliable: the fall was measured on a curve that includes the deposits, which hide losses |
| Current live strategy (650 stocks, lists as they stood) with ₹5,000 added every month from July 2021 (`sip_report.py --live-650`) | Works; nothing to change in the rules — ₹5.30L put in became ₹15.68L vs ₹8.41L from ₹2L alone (₹11.71L with the additions kept as cash; the SIP is above that on 28 of 28 dates). Return per year with additions taken out is the same (27.8% vs 27.9% over dates 1–28), and so is the worst fall (−34.3% vs −34.0%) |
| The same over ten years, December 2016 to 24 December 2026 (`sip_report.py --from-2016`) | Works; nothing to change in the rules — ₹8.00L put in became ₹66.66L vs ₹33.37L from ₹2L alone (₹39.37L with the additions kept as cash; the SIP is above that on 28 of 28 dates). Return per year with additions taken out is the same (33.1% for both over dates 1–28); worst fall −46.2% vs −47.8%. With the ₹5,000 minimum purchase (2027-01-01): ₹69.82L vs ₹34.62L, 33.1% a year on the money put in |
| Live strategy with ₹5,000 added every month, all the data from June 2018 (`sip_report.py --start 2018-06-01`) | Works; nothing to change in the rules — ₹7.10L put in became ₹91.32L vs ₹44.70L from ₹2L alone (₹49.80L with the additions kept as cash). Return per year with additions taken out about the same (42.4% vs 42.1% over dates 1–28); worst fall about 3 points smaller, but hardly over the last 5 years (−33.6% vs −33.7%). Fresh start on 2024-01-01: ₹3.75L became ₹7.96L vs ₹5.29L, and the return per year was lower than live's on 26 of 28 dates (median 37.5% vs 42.1%) |

---

## 📝 Keeping docs current (same turn as the change)

| You changed… | Update |
| :--- | :--- |
| Strategy rule / parameter | `config/settings.yaml` comment, spec table below, `doc/STRATEGY.md`, tests |
| Module, script or workflow | Repo map / quick commands above |
| Ran a benchmark | `doc/research/RESEARCH_LOG.md` + verdict row above |
| Production baseline metrics | "Current baseline performance" below |

Do **not** paste full benchmark tables into this file.

---

## 📈 Breakout strategy specification (off live since 2026-12-22; used by the backtests)

The system runs an optimized **Turtle System 2** trend-following model with strict risk management:

| Component | Rule / Parameter | Reason & Impact |
| :--- | :--- | :--- |
| **Breakout Entry** | **50-Day Donchian High** (`entry_len: 50`) | Captures primary stage-2 trend breakouts before stock is overextended. |
| **52-Week High Proximity** | **Within 10% of 52W High** (`within_52w_high_pct: 10.0`) | Ensures the stock is in a secular multi-quarter bull run (no deep pullbacks). |
| **Stage 2 Trend Filter** | **$Price > 50\text{ EMA} > 200\text{ SMA}$** (`stage_2_trend_enabled: true`) | Eliminates counter-trend dead-cat bounces in declining secular bear stocks. |
| **Minimum Stock Price** | **$Price \ge ₹100$** (`min_stock_price: 100.0`) | Eliminates low-liquidity micro-caps and erratic sub-₹100 penny stocks. |
| **Maximum Stock Price** | **Disabled** (`max_stock_price: null`) | Optional upper price filter kept disabled; `15%` max allocation cap naturally skips stocks exceeding slot budget while retaining leaders like `TRENT` / `EICHERMOT` / `DIVISLAB`. |
| **Volume Liquidity** | **20-Day Avg Volume $\ge 50,000$** shares | Ensures institutional liquidity for zero-slippage market execution. |
| **Ranking Score** | **$\text{Breakout } \% \times \text{RVOL}$** | Breaks ties by prioritizing the strongest price momentum backed by volume. |
| **Market Regime Filter** | **Nifty 500 Index $\ge 50\text{ EMA}$** | Prevents opening new long positions when the broad market is in a downtrend. |
| **Profit-Lock Exit (Tier 1)**| **Unrealized Gain $\ge +25\%$ & Close $< 20\text{ EMA}$** (`profit_lock_threshold_pct: 25.0`) | Locks in profits on mature winners at trend exhaustion rather than round-tripping gains. |
| **Partial Profit-Taking**  | **Disabled** (`partial_tp_enabled: false`, `partial_tp_threshold_pct: 30.0`, `partial_tp_fraction: 0.5`) | Disabled for permanent multi-year compounding (+422.40% / 39.89% CAGR vs +336.90% / 34.91% CAGR over 5Y); lets full-sized Stage 2 winners run unclipped while Tier-1 (`>= +25%` & `< 20 EMA`) and Tier-2 (`< 50 EMA`) exits protect gains. |
| **Stage 2 Exit (Tier 2)**   | **Close $< 50\text{ EMA}$** (`exit_on_stage2_break: true`) | Systematic structural exit when intermediate Stage 2 uptrend is broken. |
| **Tenure Loss Cut**        | **Held $\ge 20$ Trading Days & $P\&L < 0$** (`max_loss_holding_days: 20`) | Prunes stagnant positions that fail to ignite after 1 month, recycling capital into fresh leaders. |
| **Channel Exit Fallback**  | **20-Day Donchian Low** (`exit_len: 20`) | Fallback trailing exit for channel preservation. |
| **Hard Loss Stop** | **-8.0% Stop Loss** (`max_loss_stop_pct: 8.0`) | Caps maximum loss per trade if a false breakout reverses immediately. |
| **Position Sizing** | **Dynamic Risk-Based (1.25% Risk / Trade)** | Position size adapts dynamically: $\text{Qty} = \frac{\text{Equity} \times 1.25\%}{\text{Open} - \text{Stop}}$. |
| **Position Allocation Cap**| **Max 15% Capital per Stock** (`max_position_size_pct: 15.0`) | Prevents over-concentration in any single stock. |
| **Portfolio Capacity** | **Max 12 Concurrent Positions** (`max_positions: 12`) | Optimal diversification & cash utilization (beats 10 slots on 4/4 horizons: +365.66% vs +335.53% over 5Y; deploys idle cash left by risk-based sizing without increasing per-trade risk). |
| **Sector Diversification** | **Max 3 Stocks per Sector** (`max_per_sector: 3`) | Optimal thematic capture: allows riding up to 3 leaders in monster secular themes without correlated contagion. |


---

## 📊 Current baseline performance

**Long run (production config, ₹2,00,000, 12 slots, 2020-01-01 → 2026-12-11, run 2026-12-12):**
- **After charges AND capital-gains tax (most realistic):** ending ₹11,66,146 (+483.07%), CAGR +29.36%, max DD −29.97%, Sharpe 0.98, 470 trades, tax ₹1,88,120 (all STCG — no trade held > 12 months) + ~₹30,499 more if open positions were sold. 7-run ensemble: median ₹11.66L, range ₹10.1L–₹17.0L (CAGR 26.6–36.7%).
- **With Zerodha delivery charges (realistic):** ending ₹18,19,197 (+809.60%), CAGR +38.04%, max DD −26.18%, Sharpe 1.28, PF 2.64, 476 trades (39.3% WR), charges ₹64,024 (3.8% of pre-charge profit). 7-run perturbation ensemble: median ₹16,98,499, range ₹14.6L–₹18.4L (CAGR 33.7–38.3%).
- **Frictionless:** ending ₹23,98,494 (+1099.25%), CAGR +43.72%, max DD −28.29%; ensemble range ₹17.2L–₹28.6L.
- Every calendar year positive in both. Survivorship caveat: the universe is *today's* Nifty 500 list.

Production config backtested over 4 horizons (₹1,00,000 start, 10 slots, data to 2026-11-09; full tables, MAE/MFE analysis and margin stats in the research log):

| Horizon | Return | CAGR | Max DD | Profit factor | Win rate |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026 YTD | +39.91% | +49.07% | −11.72% | 2.87 | 36.96% |
| Last 12M | +49.84% | +50.57% | −11.31% | 3.24 | 42.11% |
| Last 2Y | +79.42% | +34.66% | −12.81% | 2.99 | 47.06% |
| Last 5Y | +425.90% | +40.08% | −29.53% | 2.82 | 43.75% |

After the switch to 12 slots the 5Y figure was +365.66% vs +335.53% for 10 slots on a later data window — rerun `scripts/backtest.py` for current numbers.

---

## 🏛️ Live exchange & safety model

- `LIVE_ORDER_PLACEMENT=false` (default): no orders reach the exchange; the scan sends actionable Discord alerts for manual execution. All *data* (margins, holdings, positions, quotes) is still read live from Kite.
- Kite auth is shared with the sibling `nifty-strike-engine` repo through `KITE_ENV_PATH` (its morning auto-login refreshes `KITE_ACCESS_TOKEN`).
- `status.sh` and `run_daily_scan.py` both call `PortfolioManager.sync_with_exchange(kite)` first.
- Production runs as `deploy/nifty-portfolio.service` (oneshot, `User=pi`, journal output) triggered by `nifty-portfolio.timer` Mon–Fri 16:05 IST. Logs: `logs/daily_scan.log` (10 MB × 5) and `logs/errors.log` (5 MB × 5); uncaught exceptions are posted to Discord as `🚨 CRITICAL ERROR`.

## Shared backtest data (mandatory)

Market data for backtests is shared by all projects in `../backtest-data/`, next to this repo. Read `../backtest-data/README.md` before downloading or looking for price history. Save new downloads there with meaningful folder names and add a README row. Keep results, state and keys in this project, and never point a live bot at that folder.
