# Research & Benchmark Log

Full multi-horizon benchmark results for every strategy variant tested against the production baseline.
Moved verbatim from `AGENTS.md` to keep agent context lean. **Append new studies here** (newest at the bottom) and add a one-line verdict to the "Research Verdicts" table in `AGENTS.md`.

> Note: absolute figures differ between studies because the data cache end date, capital and slot count changed over time (e.g. older studies use ₹1,00,000 / 10 slots). Compare variants only within the same table.

---

### 📊 LATEST BENCHMARK METRICS (4-HORIZON COMPARATIVE MATRIX)

| Performance & Margin Metric | 2026 YTD (Current Year) | Last 12 Months (Nov 25 – Nov 26) | Last 2 Years (Nov 24 – Nov 26) | Last 5 Years (Nov 21 – Nov 26) |
| :--- | :--- | :--- | :--- | :--- |
| **Date Window** | 2026-01-01 to 2026-11-09 | 2025-11-10 to 2026-11-09 | 2024-11-11 to 2026-11-09 | 2021-11-10 to 2026-11-09 |
| **Starting Capital** | ₹1,00,000.00 | ₹1,00,000.00 | ₹1,00,000.00 | ₹1,00,000.00 |
| **Ending Equity** | **₹1,39,914.82** | **₹1,49,842.37** | **₹1,79,420.33** | **₹5,25,896.64** |
| **Net Profit** | +₹39,914.82 | +₹49,842.37 | +₹79,420.33 | +₹4,25,896.64 |
| **Total Net Return** | **+39.91%** | **+49.84%** | **+79.42%** | **+425.90%** |
| **Annualized Return (CAGR)**| **+49.07%** | **+50.57%** | **+34.66%** | **+40.08%** |
| **Max Drawdown (%)** | **-11.72%** (₹13.5k) | **-11.31%** (₹13.7k) | **-12.81%** (₹18.2k) | **-29.53%** (₹51.5k) |
| **Profit Factor** | **2.87** | **3.24** | **2.99** | **2.82** |
| **Sharpe Ratio ($R_f=6.5\%$)** | **1.79** | **1.79** | **1.29** | **1.37** |
| **Sortino Ratio** | **2.88** | **2.59** | **1.74** | **1.75** |
| **Calmar Ratio** | **4.19** | **4.47** | **2.71** | **1.36** |
| **Trades (Wins / Losses)** | 46 (17W / 29L) | 57 (24W / 33L) | 102 (48W / 54L) | 288 (126W / 162L) |
| **Win Rate** | 36.96% | 42.11% | 47.06% | 43.75% |
| **Avg Winner / Avg Loser** | +25.24% / -7.53% | +22.53% / -6.29% | +17.62% / -5.67% | +21.07% / -6.38% |
| **Win/Loss Payout Ratio** | **3.35x** | **3.58x** | **3.11x** | **3.30x** |
| **Avg Holding Period** | 44.2 days | 45.7 days | 48.9 days | 47.0 days |
| **Avg Active Invested Margin** | ₹83,307 (72.1%) | ₹90,112 (76.1%) | ₹91,118 (73.2%) | ₹1,91,089 (79.9%) |
| **Peak Margin Deployed** | ₹1,39,722 (99.99%) | ₹1,50,069 (99.99%) | ₹1,79,598 (99.99%) | ₹5,25,880 (99.99%) |
| **Avg Remaining Cash Cushion** | ₹33,076 | ₹29,938 | ₹32,736 | ₹48,417 |
| **Min Remaining Margin (Buffer)** | ₹8.17 | ₹2.58 | ₹7.75 | ₹1.73 |
| **Avg Invested Margin / Trade** | ₹10,057 | ₹10,226 | ₹11,499 | ₹22,744 |
| **Avg Rem Margin at Entry** | ₹16,190 | ₹15,861 | ₹13,806 | ₹20,419 |

---

#### MAE / MFE (Maximum Adverse & Favorable Excursion) Insights
- **Average Peak Profit (MFE) on Winners:** **+38.43%** (Realized: **+21.05%**)
- **Exit Capture Efficiency:** **44.6%** (Two-tier exit dynamically locks in peak profits when momentum breaks 20 EMA, while allowing Stage 2 trends to compound).
- **Average Adverse Drawdown (MAE) on Winners:** **-3.93%**
- **Deepest Drawdown (Max MAE) in a Winner:** **-12.67%**
- **Adverse Drawdown Distribution on Winners:**
  - `0% to -2%`: 27.8% (Immediate launch)
  - `-2% to -4%`: 29.6% (Mild noise)
  - `-4% to -6%`: 22.6% (Standard consolidation)
  - `-6% to -8%`: 20.0% (Deep retest near stop)
- **Conclusion:** Young positions need room to consolidate (42.6% of eventual winners dip below -4% MAE). Once in mature profit ($\ge +25\%$), the 20 EMA trailing exit protects accumulated gains, while the 20-day tenure cut recycles stagnant capital into fresh breakouts. Margin sizing keeps available cash buffer safe without over-leveraging.

---

### 🔬 WEEKLY TIMEFRAME RESEARCH & BENCHMARK COMPARISON

A comprehensive backtest was conducted comparing the **Daily Baseline** against two weekly operational modes across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots):
1. **Weekly Literal (50w/20w)**: Direct translation of parameters to weekly bars (50-week Donchian High Breakout, 20-week Low Exit, 50-week EMA Stage 2, 20-week Tenure Cut).
2. **Weekly Equivalent (10w/4w)**: Horizon-normalized weekly model (10-week Breakout $\approx$ 50 trading days, 4-week Exit $\approx$ 20 trading days, 10-week EMA / 40-week SMA Stage 2 $\approx$ Weinstein/Minervini 50d/200d equivalent, 4-week Tenure Cut $\approx$ 20 days).

| Metric | 2026 YTD | Last 12 Months | Last 2 Years | Last 5 Years |
| :--- | :--- | :--- | :--- | :--- |
| **Daily Baseline Return** | **+39.91%** (CAGR 49.1%) | **+49.84%** (CAGR 50.6%) | **+79.42%** (CAGR 34.7%) | **+425.90%** (CAGR 40.1%) |
| **Weekly Equivalent (10w/4w) Return** | **+36.72%** (CAGR 42.4%) | **+54.18%** (CAGR 52.9%) | **+35.97%** (CAGR 16.4%) | **+361.13%** (CAGR 35.0%) |
| **Weekly Literal (50w/20w) Return** | **+10.51%** (CAGR 12.0%) | **+46.85%** (CAGR 45.8%) | **-0.89%** (CAGR -0.4%) | **+33.16%** (CAGR 5.8%) |
| **Daily Baseline Max DD** | -11.72% | -11.31% | **-12.81%** | -29.53% |
| **Weekly Equivalent Max DD** | **-9.49%** | **-10.36%** | -23.56% | **-29.15%** |
| **Weekly Literal Max DD** | -10.59% | -9.96% | -26.66% | -34.14% |
| **Daily Baseline Win Rate** | 36.96% | 42.11% | **47.06%** | 43.75% |
| **Weekly Equivalent Win Rate** | **61.36%** | **54.90%** | 45.83% | **44.40%** |
| **Weekly Literal Win Rate** | 41.38% | 43.33% | 28.30% | 31.45% |
| **Daily Baseline Profit Factor** | 2.87 | 3.24 | **2.99** | **2.82** |
| **Weekly Equivalent Profit Factor** | **3.75** | **5.37** | 1.96 | 2.52 |
| **Weekly Literal Profit Factor** | 1.71 | 4.09 | 0.98 | 1.36 |
| **Trades (Daily vs W-Eq vs W-Lit)** | 46 vs 44 vs 29 | 57 vs 51 vs 30 | 102 vs 96 vs 53 | 288 vs 232 vs 124 |

#### Key Research Takeaways:
1. **Weekly Equivalent (10w/4w) is highly viable & robust:**
   - Outperformed Daily in the **Last 12 Months (+54.18% vs +49.84%)** with higher win rate (**54.9% vs 42.1%**) and lower drawdown (**-10.36% vs -11.31%**).
   - Achieved an outstanding **61.36% win rate** in 2026 YTD with a lower drawdown (-9.49%).
   - Across 5 Years, compounded capital from ₹1.00L to **₹4.61 Lakhs (+361.13%, 35.0% CAGR)**, operating with ~20% fewer trades and zero intraday noise.
2. **Weekly Literal (50w/20w) suffers from excessive lag:**
   - 50 weeks (~1 full year) is too slow for swing momentum in Indian equities; entry occurs when the primary trend is already overextended, resulting in severe whipsaws in 2-year choppy regimes (-0.89% return).
3. **Daily remains superior for multi-year compounding:**
   - Daily (+425.90% over 5 years, +79.42% over 2 years) captures quick intraday/daily breakout acceleration and cuts failing trades within days rather than waiting for Friday closes, protecting capital during prolonged corrective regimes like late 2024.



---

### 🔬 RISING 200 SMA ENTRY FILTER RESEARCH & BENCHMARK COMPARISON

A rigorous multi-horizon backtest was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) comparing the **Baseline Stage 2 Filter** against explicit **Rising 200 SMA** entry conditions:
1. **Baseline**: Price > 50 EMA > 200 SMA
2. **200 SMA Rising (1-day slope)**: SMA_200[t] > SMA_200[t-1]
3. **200 SMA Rising (20-day / 1-month slope - Minervini Template)**: SMA_200[t] > SMA_200[t-20]

| Metric & Horizon | Baseline (Price > 50 EMA > 200 SMA) | 200 SMA Rising (1-Day Slope) | 200 SMA Rising (20-Day / 1-Mo Slope) |
| :--- | :--- | :--- | :--- |
| **2026 YTD Return** | **+39.91%** (CAGR 49.1%) | **+39.91%** (CAGR 49.1%) | **+36.95%** (CAGR 45.3%) |
| **Last 12M Return** | **+49.84%** (CAGR 50.6%) | **+49.84%** (CAGR 50.6%) | **+41.98%** (CAGR 42.6%) |
| **Last 2Y Return** | **+79.42%** (CAGR 34.7%) | **+79.42%** (CAGR 34.7%) | **+76.70%** (CAGR 33.6%) |
| **Last 5Y Return** | **+425.90%** (CAGR 40.1%) | **+425.90%** (CAGR 40.1%) | **+305.42%** (CAGR 32.9%) |
| **5-Year Ending Equity** | **₹5,25,896.64** | **₹5,25,896.64** | **₹4,05,420.00** (-₹1.20L profit drag) |
| **2026 YTD Max DD** | -11.72% | -11.72% | **-10.61%** |
| **5-Year Max DD** | **-29.53%** | **-29.53%** | -30.39% |
| **5-Year Profit Factor** | **2.82** | **2.82** | **2.49** |
| **5-Year Total Trades** | 288 (126W / 162L) | 288 (126W / 162L) | 300 (121W / 179L) |
| **5-Year Win Rate** | **43.75%** | **43.75%** | **40.33%** |

#### Key Takeaways:
1. **1-Day Slope is Mathematically Redundant**:
   - Because our baseline already demands a 50-day Donchian High breakout within 10% of 52W high and Price > 50 EMA > 200 SMA, the price entering the 200 SMA calculation window is virtually always substantially higher than the price exiting it (Close_t > Close_t-200). The 200 SMA is already sloping upward at the exact moment of entry.
2. **20-Day Slope Introduces Significant Lag and Opportunity Drag**:
   - Demanding that 200 SMA has already been rising for 20 trading days (~1 month) penalizes the highest-velocity turnaround leaders emerging from deep stage 1 bases.
   - It delays entry into early monster leaders, reduces 5-year compounding by **120.48% (₹1.20 Lakhs)**, lowers the 5-year win rate from 43.8% to 40.3%, and degrades Profit Factor from 2.82 to 2.49.
3. **Recommendation**:
   - Retain the baseline filter: Price > 50 EMA > 200 SMA. It inherently guarantees an upward momentum trajectory without introducing harmful trend lag.

---

### 🔬 DONCHIAN ENTRY LOOKBACK RESEARCH (50-DAY VS 55-DAY BENCHMARK)

A multi-horizon backtest was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) comparing the **Baseline 50-Day Donchian Entry** (`entry_len = 50`) against a **55-Day Donchian Entry** (`entry_len = 55`):

| Metric & Horizon | Baseline (50-Day Donchian High) | Experimental (55-Day Donchian High) | Variance / Impact |
| :--- | :--- | :--- | :--- |
| **2026 YTD Return** | **+39.91%** (CAGR 49.07%) | **+39.91%** (CAGR 49.07%) | Identical performance |
| **2026 YTD Max DD** | **-11.72%** | **-11.72%** | Identical |
| **2026 YTD Trades (WR %)** | 46 trades (37.0% WR) | 46 trades (37.0% WR) | Identical |
| **Last 12M Return** | **+49.84%** (CAGR 50.57%) | **+49.84%** (CAGR 50.57%) | Identical performance |
| **Last 12M Max DD** | **-11.31%** | **-11.31%** | Identical |
| **Last 12M Trades (WR %)** | 57 trades (42.1% WR) | 57 trades (42.1% WR) | Identical |
| **Last 2Y Return** | **+79.42%** (CAGR 34.66%) | **+79.39%** (CAGR 34.65%) | -0.03% (Marginal difference) |
| **Last 2Y Max DD** | -12.81% | **-12.23%** | +0.58% DD improvement |
| **Last 2Y Trades (WR %)** | 102 trades (47.1% WR) | 100 trades (48.0% WR) | 2 fewer trades |
| **Last 5Y Return** | **+425.90%** (CAGR 40.08%) | **+355.63%** (CAGR 36.06%) | **-70.27% drag (-₹70,267)** |
| **5-Year Ending Equity** | **₹5,25,896.64** | **₹4,55,629.50** | **-₹70,267 profit reduction** |
| **5-Year Max DD** | -29.53% | **-29.40%** | Comparable (-0.13% variance) |
| **5-Year Profit Factor** | **2.82** | 2.49 | -0.33 degradation |
| **5-Year Win Rate** | **43.75%** (126W / 162L) | 41.14% (123W / 176L) | -2.61% lower win rate |
| **5-Year Trades** | 288 trades | 299 trades | +11 trades |

#### Key Analytical Findings:
1. **Short-to-Medium Horizons (1–2 Years):**
   - In 2026 YTD and the Last 12 Months, `entry_len = 50` and `entry_len = 55` yield identical performance (+39.91% and +49.84% respectively) across identical trades. When stocks break out near 52-week highs in strong market regimes, the 50-day and 55-day channel highs are practically coincident.
   - In the 2-Year window, the return is nearly identical (+79.42% vs +79.39%), with drawdown slightly lower (-12.23% vs -12.81%).
2. **Long-Term Compounding Drag (5 Years):**
   - Over a 5-year multi-cycle period, `entry_len = 55` introduces an unnecessary 1-week execution lag (11 trading weeks vs 10 trading weeks / 2.5 calendar months).
   - Waiting for 55 days enters breakouts later at a higher, more extended price. This reduces the upside margin on runaway winners and causes earlier stops on minor consolidations, lowering the 5-year win rate from 43.8% to 41.1% and the Profit Factor from 2.82 down to 2.49.
   - As a result, 5-year capital compounding drops from **₹5,25,897 (+425.9%)** down to **₹4,55,630 (+355.6%)**, representing a **₹70,267 profit penalty**.
3. **Recommendation:**
   - **Keep `entry_len = 50` as the standard baseline**. It strikes the optimal balance between filtering out noise and entering stage-2 momentum trends before price becomes overextended.

---

### 🔬 VOLATILITY CONTRACTION / BASE TIGHTNESS (VCP) RESEARCH & BENCHMARK

A comprehensive multi-horizon study was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) testing the hypothesis that **breakouts emerging from tight, low-volatility consolidations (VCP / Base Tightness) improve win rates or reduce drawdowns**.

Six quantitative formulations of pre-breakout contraction were benchmarked against the **Baseline** across all 4 standard horizons:
1. **Baseline**: 50D Breakout, within 10% of 52W High, Price > 50 EMA > 200 SMA (No VCP filter)
2. **ATR Compression 90%**: Short ATR (10d) / Long ATR (50d) $\le 0.90$ leading into breakout
3. **ATR Compression 85%**: Short ATR (10d) / Long ATR (50d) $\le 0.85$ leading into breakout
4. **Tight 10D Base ($\le 10\%$)**: 10-day price spread leading into breakout $\le 10.0\%$ of price
5. **Tight 10D Base ($\le 12\%$)**: 10-day price spread leading into breakout $\le 12.0\%$ of price
6. **Range Compression Ratio**: 10-day range / 50-day channel range $\le 0.50$
7. **Low Volatility (Normalized ATR)**: 14-day ATR $\le 3.5\%$ of price

| Model / Filter Variant | 2026 YTD Return (Max DD) | 1-Year Return (Max DD) | 2-Year Return (Max DD) | 5-Year Return (Max DD) | 5-Year Profit Factor | 5-Year Win Rate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline (No VCP Filter)** | **+39.91%** (-11.7%) | **+49.84%** (-11.3%) | **+79.42%** (-12.8%) | **+425.90%** (-29.5%) | **2.82** | **43.75%** (126W/162L) |
| **ATR Compression ($\le 0.90$)** | -1.95% (-8.9%) | -1.16% (-8.8%) | +17.65% (-8.1%) | +171.37% (-14.7%) | 2.60 | 42.02% (79W/109L) |
| **ATR Compression ($\le 0.85$)** | -2.06% (-5.6%) | -4.59% (-8.0%) | +1.14% (-8.1%) | +96.44% (-8.8%) | 2.32 | 38.71% (48W/76L) |
| **Tight 10D Base ($\le 10\%$)** | +1.88% (-11.8%) | +12.19% (-12.0%) | +16.84% (-11.7%) | +91.57% (-27.0%) | 1.66 | 37.13% (101W/171L) |
| **Tight 10D Base ($\le 12\%$)** | +15.87% (-10.0%) | +20.55% (-14.3%) | +33.87% (-13.2%) | +130.34% (-28.3%) | 2.01 | 35.89% (103W/184L) |
| **Range Ratio ($\le 0.50$)** | +8.99% (-14.6%) | +22.70% (-9.7%) | +6.99% (-22.3%) | +74.40% (-31.6%) | 1.38 | 37.38% (114W/191L) |
| **Low ATR% ($\le 3.5\%$)** | +12.45% (-10.1%) | +21.54% (-12.7%) | +45.76% (-14.4%) | +109.05% (-30.8%) | 1.77 | 39.72% (112W/170L) |

#### Key Analytical Findings:
1. **Severe Performance Destruction Across All Horizons:**
   - Every single volatility contraction / base tightness variant drastically underperforms the baseline across all 4 timeframes.
   - In 2026 YTD and the Last 12 Months, strict ATR compression actually turned profitable regimes into **net losing performances** (-1.95% and -1.16% vs +39.91% and +49.84% in the baseline).
   - Over 5 years, requiring tight bases or ATR compression slashed total return from **+425.90% down to between +74% and +171%**, representing an opportunity loss of over **₹2.5 Lakhs to ₹3.5 Lakhs**.
2. **Structural Market Mechanics (Why VCP Fails on Stage 2 Trend Following):**
   - **True Momentum Leaders are Dynamic, Not Dormant**: In high-growth Indian equities, institutional accumulation actively expands volatility and daily ranges as the stock approaches 52-week highs. Forcing an arbitrary tight consolidation filter filters out the strongest secular multibaggers (the 50%+ and 100%+ runners that generate the vast majority of portfolio gains).
   - **Adverse Selection Bias**: Restricting entries to low-volatility / tight ranges selects sluggish, low-beta, defensive stocks or range-bound names that lack aggressive institutional accumulation. When they finally "break out", they lack momentum velocity and frequently fail, depressing the win rate from 43.8% down to 35-38%.
3. **Recommendation:**
   - **DO NOT implement Volatility Contraction or Base Tightness entry filters.**
   - Retain the baseline filter: Price > 50 EMA > 200 SMA within 10% of 52W High. It allows high-momentum leaders to be captured naturally without artificial volatility penalties.

---

### 🔬 NIFTY 50 VS. NIFTY 500 UNIVERSE RESEARCH & BENCHMARK COMPARISON

A rigorous multi-horizon comparative backtest was conducted comparing the identical **Turtle System 2** trend-following strategy across the **Nifty 500 master universe** (500 stocks) and the **Nifty 50 large-cap universe** (50 stocks) under identical portfolio sizing rules (Starting Capital: ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots, 3 per sector):

| Metric & Horizon | 2026 YTD (Current Year) | Last 12 Months | Last 2 Years | Last 5 Years |
| :--- | :--- | :--- | :--- | :--- |
| **Date Window** | 2026-01-01 to 2026-11-09 | 2025-11-10 to 2026-11-09 | 2024-11-11 to 2026-11-09 | 2021-11-10 to 2026-11-09 |
| **Nifty 500 Total Return** | **+39.91%** | **+49.84%** | **+79.42%** | **+425.90%** |
| **Nifty 50 Total Return** | **-10.60%** | **-4.10%** | **-4.55%** | **+53.08%** |
| **Performance Variance (Delta)** | **-50.51% drag** | **-53.94% drag** | **-83.97% drag** | **-372.82% drag (-₹3.73 Lakhs)** |
| **Nifty 500 Ending Equity** | **₹1,39,914.82** | **₹1,49,842.37** | **₹1,79,420.33** | **₹5,25,896.64** |
| **Nifty 50 Ending Equity** | **₹89,399.37** | **₹95,895.60** | **₹95,451.73** | **₹1,53,081.31** |
| **Nifty 500 CAGR** | **+49.07%** | **+50.57%** | **+34.66%** | **+40.08%** |
| **Nifty 50 CAGR** | -12.47% | -4.15% | -2.34% | +9.03% |
| **Nifty 500 Max Drawdown** | **-11.72%** | **-11.31%** | **-12.81%** | -29.53% |
| **Nifty 50 Max Drawdown** | -12.84% | -11.76% | -13.07% | **-14.73%** |
| **Nifty 500 Profit Factor** | **2.87** | **3.24** | **2.99** | **2.82** |
| **Nifty 50 Profit Factor** | 0.25 | 0.60 | 0.79 | 1.49 |
| **Nifty 500 Sharpe ($R_f=6.5\%$)** | **1.79** | **1.79** | **1.29** | **1.37** |
| **Nifty 50 Sharpe** | -1.78 | -0.95 | -0.81 | 0.25 |
| **Nifty 500 Win Rate** | **37.0%** (17W / 29L) | **42.1%** (24W / 33L) | **47.1%** (48W / 54L) | **43.8%** (126W / 162L) |
| **Nifty 50 Win Rate** | 22.0% (9W / 32L) | 24.4% (11W / 34L) | 27.9% (24W / 62L) | 33.9% (81W / 158L) |
| **Nifty 500 Avg Win / Avg Loss** | **+25.24% / -7.53%** | **+22.53% / -6.29%** | **+17.62% / -5.67%** | **+21.07% / -6.38%** |
| **Nifty 50 Avg Win / Avg Loss** | +4.92% / -4.54% | +5.94% / -4.21% | +8.18% / -4.33% | +15.70% / -4.41% |
| **Nifty 500 Win/Loss Ratio** | **3.35x** | **3.58x** | **3.11x** | **3.30x** |
| **Nifty 50 Win/Loss Ratio** | 1.08x | 1.41x | 1.89x | **3.56x** |
| **Nifty 500 Avg Active Margin** | ₹83,307 (72.1%) | ₹90,112 (76.1%) | ₹91,118 (73.2%) | ₹1,91,089 (79.9%) |
| **Nifty 50 Avg Active Margin** | ₹51,443 (55.0%) | ₹60,030 (60.2%) | ₹59,457 (59.4%) | ₹90,786 (67.5%) |
| **Nifty 500 Peak Margin Deployed** | ₹1,39,722 (100%) | ₹1,50,069 (100%) | ₹179,598 (100%) | ₹5,25,880 (100%) |
| **Nifty 50 Peak Margin Deployed** | ₹100,244 (100%) | ₹104,230 (100%) | ₹105,931 (100%) | ₹1,71,473 (100%) |

---

#### 🔍 Critical Analytical Drivers of Nifty 50 Underperformance

1. **The "Fat Right Tail" (Multibagger Asymmetry) is Absent in Mega Caps:**
   - Donchian trend following and momentum investing are fundamentally **convex, fat-tailed strategies**. They tolerate a sub-50% win rate because a small cluster of massive runaway winners (+50%, +100%, +200%) covers all smaller losses and powers overall portfolio compounding.
   - In Nifty 500, broad secular leaders (e.g. defense, capital goods, power, electronics manufacturing) deliver sustained explosive momentum. In 2026 YTD and the Last 12M, Nifty 500 average winning trades yielded **+25.24%** and **+22.53%**.
   - In Nifty 50, mega caps (e.g. Reliance, TCS, HDFC Bank, Infosys, ITC) rarely stage multi-month explosive rallies. The average winner in Nifty 50 was only **+4.92% (2026 YTD)** and **+5.94% (Last 12M)**. Without explosive right-tail expansion, standard trading frictions and whipsaw stops erode equity.
2. **Heavy Mean Reversion & Institutional Algo Dominance in Nifty 50:**
   - Nifty 50 stocks are the most liquid, institutional, and derivatives-heavy securities on the NSE. They are dominated by institutional arbitrage, options market makers, and mean-reversion algorithms.
   - Breakouts beyond 50-day Donchian highs in Nifty 50 frequently trigger immediate institutional profit-taking and mean-reversion, leading to high false-break rates. Consequently, Nifty 50 win rates collapse to **22.0% in 2026 YTD** and **24.4% in 12M** (vs. 37.0% and 42.1% in Nifty 500).
3. **Severe Breadth & Cash Drag Constraint:**
   - In a 50-stock universe with strict Stage 2 uptrend filters (Price > 50 EMA > 200 SMA and within 10% of 52W High), there are frequently only 2 to 5 stocks meeting the setup at any given time.
   - With 10 portfolio slots available, Nifty 50 operated at an average margin utilization of only **55% to 60%** (cash cushion hovered at ~₹40,000 idle out of ₹1,00,000).
   - In contrast, Nifty 500 consistently deployed **72% to 80%** of capital into high-velocity trend leaders, maximizing capital compounding velocity.
4. **Strategic Conclusion:**
   - **The Donchian / Stage-2 momentum engine must remain deployed on the Nifty 500 universe.**
   - Restricting the strategy to Nifty 50 converts a top-quartile market-beating system (+425.9% 5Y CAGR 40.1%) into a stagnant, underperforming model (+53.1% 5Y CAGR 9.0%, and net negative over 1-year and 2-year horizons).

---

### 🔬 DUAL-TIMEFRAME SWING TRADING RESEARCH & BENCHMARK ("APEX SWING")

A comprehensive multi-horizon study was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) designing and backtesting an institutional **Dual-Timeframe Swing Trading Strategy ("Apex Swing")** leveraging both **Weekly** (Macro Trend & Stage 2 Filter) and **Daily** (Tactical Timing & Squeeze Breakout) candle datasets.

#### Strategy Specification
1. **Weekly Macro Filter (The Compass)**:
   - Weinstein Stage 2: $10\text{ WEMA} > 30\text{ WEMA}$ and Weekly Close $> 10\text{ WEMA}$.
   - Momentum Power Zone: $\text{Weekly RSI}(14) \ge 50.0$.
   - Zero lookahead bias: Shifted strictly by 1 completed week (`shift(1)`).
2. **Daily Tactical Setups**:
   - **Setup A (20 EMA Pullback Bounce - "The Trampoline")**:
     - Daily Stage 2 ($\text{Close} > 50\text{ EMA} > 200\text{ SMA}$).
     - Low touched within $1.5\%$ of $20\text{ EMA}$ in last 3 days.
     - Day $T$ triggers green reversal candle closing in upper $40\%$ of range with $\text{RVOL} \ge 1.20$.
   - **Setup B (TTM Volatility Squeeze & Pocket Pivot - "The Spring")**:
     - Bollinger Bands ($20, 2.0$) inside Keltner Channels ($20, 1.5\text{ ATR}$) within last 5 days.
     - Price breaks above 20-day high with Pocket Pivot ($\text{Volume} > \text{max down-volume in 10 days}$) and $\text{RVOL} \ge 1.25$.
     - Proximity to 52-week high within $15\%$.
3. **4-Tier Asymmetric Exits**:
   - **Initial Stop**: $\max(\text{Swing Low}, \text{Entry} - 1.5 \times \text{ATR}_{14})$ (hard capped at max $-5.5\%$).
   - **Target 1 Derisk**: At $+2R$ profit, sell $50\%$ position and move Stop Loss on remaining $50\%$ to Breakeven ($\text{Entry Price}$).
   - **Runner Trailing**: Exit remaining $50\%$ when Daily Close $< 10\text{ EMA}$.
   - **Climax Exit**: Daily $\text{RSI} \ge 78.0$ and Price $\ge 1.08 \times 20\text{ EMA}$ (blow-off top).
   - **Stagnation Time Stop**: Held $\ge 12$ trading days and position P&L is $< +1R$ (prunes dead money).

---

#### 📊 4-Horizon Comparative Performance Matrix: Apex Swing vs. Baseline Donchian

| Performance Metric | 2026 YTD | Last 12 Months | Last 2 Years | Last 5 Years |
| :--- | :--- | :--- | :--- | :--- |
| **Baseline Donchian Ending Equity** | **₹1,39,914.82** | **₹1,49,842.37** | **₹1,79,420.33** | **₹5,25,896.64** |
| **Apex Swing Ending Equity** | ₹1,06,695.14 | ₹1,23,521.38 | ₹1,23,931.36 | ₹2,68,869.72 |
| **Baseline Donchian Return %** | **+39.91%** | **+49.84%** | **+79.42%** | **+425.90%** |
| **Apex Swing Return %** | +6.70% | +23.52% | +23.93% | +168.87% |
| **Baseline Donchian CAGR %** | **49.07%** | **50.57%** | **34.66%** | **40.08%** |
| **Apex Swing CAGR %** | 8.01% | 23.84% | 11.54% | 22.24% |
| **Baseline Donchian Max DD %** | -11.72% | -11.31% | **-12.81%** | -29.53% |
| **Apex Swing Max DD %** | **-9.46%** | **-8.03%** | -14.06% | **-21.04%** |
| **Baseline Donchian Win Rate %** | 37.0% (17W / 29L) | 42.1% (24W / 33L) | 47.1% (48W / 54L) | 43.8% (126W / 162L) |
| **Apex Swing Win Rate %** | **55.2%** (80W / 65L) | **56.5%** (108W / 83L)| **50.5%** (184W / 180L)| **57.1%** (623W / 469L) |
| **Baseline Profit Factor** | **2.87** | **3.24** | **2.99** | **2.82** |
| **Apex Swing Profit Factor** | 1.07 | 1.42 | 1.21 | 1.38 |
| **Baseline Total Trades** | 46 trades | 57 trades | 102 trades | 288 trades |
| **Apex Swing Total Trades** | **145 trades** | **191 trades** | **364 trades** | **1,092 trades** |
| **Baseline Avg Holding Period** | 44.2 days | 45.7 days | 48.9 days | 47.0 days |
| **Apex Swing Avg Holding Period**| **14.3 days** | **13.4 days** | **13.3 days** | **13.4 days** |

---

#### 🔬 Setup Component Attribution (Last 12 Months)

| Swing Mode | Total Return % | Win Rate % | Profit Factor | Total Trades | Max Drawdown % | Avg Holding Days |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Setup A: 20 EMA Pullback Bounce** | +20.34% | 55.9% | 1.46 | 188 | **-5.97%** | 13.7 days |
| **Setup B: Volatility Squeeze Breakout**| +19.71% | **59.2%** | **1.49** | 147 | **-5.68%** | 14.2 days |
| **Apex Swing (Combined A + B)** | **+23.52%** | 56.5% | 1.42 | 191 | -8.03% | **13.4 days** |

---

#### 💡 Key Strategic Takeaways:
1. **Dramatic Win Rate Surge (Psychological Edge)**:
   - Apex Swing lifts the strategy win rate from the baseline's **37%–44% up to 55%–59%** across all market cycles.
   - The Volatility Squeeze setup achieved an impressive **59.2% win rate** with only **-5.68% max drawdown** over 12 months.
2. **Swift Holding Period (True Swing Velocity)**:
   - Average holding time dropped from **47 days to ~13.4 days** (a ~70% reduction in capital lockup).
   - High trade frequency (1,092 trades over 5 years vs. 288) ensures dynamic capital turnover and continuous redeployment into fresh setups.
3. **Smooth Equity Curve & Low Drawdown**:
   - The 5-year maximum drawdown dropped by **8.49 percentage points** (from **-29.53% down to -21.04%**).
   - The 12-month drawdown was capped at **-8.03%** (and sub-6% on individual setups).
4. **The Structural Trade-Off (Compounding vs. Velocity)**:
   - Because swing trading locks in profits at $+2R$ and aggressively cuts positions at 12–14 days, it deliberately truncates the "far-right tail" (the rare $+80\%$ to $+120\%$ multi-month runaway compounders like Cupid, Ather, or Inox India).
   - As a consequence, 5-year total return is **+168.87% (22.24% CAGR)** for Apex Swing vs. **+425.90% (40.08% CAGR)** for the Donchian trend follower.
5. **Practical Recommendation**:
   - **For High-Frequency, Low-Drawdown Swing Traders**: Apex Swing (especially Setup B Squeeze Breakout) is ideal for traders who prioritize a **near-60% win rate, sub-6% to -9% drawdowns, and 2-week fast capital recycling**.
   - **For Long-Term Wealth Compounding**: The Baseline Donchian Stage 2 model remains optimal for maximizing total multi-year net worth by capturing monster secular trends.

---

### 🔬 CHARTINK SUPERTREND(7, 3) + RSI>60 + 20/200 SMA BENCHMARK

A comprehensive backtest was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) implementing and testing the user's **Chartink Scanner Strategy** across 4 standard horizons:
- **Entry Rules**:
  1. `Daily SMA(Close, 20) > Daily SMA(Close, 200)` (Golden Cross / Bullish Regime)
  2. `Daily Close > Daily SMA(Close, 20)` (Price above 20-day mean)
  3. `Daily Close > Daily Supertrend(7, 3)` (Bullish Supertrend Regime)
  4. `Daily RSI(14) > 60` (Bullish Momentum Power Zone)
  5. `Daily Volume > 100,000` (Liquidity Filter)
- **Exit Variations Tested**:
  - **Exit A**: Pure Supertrend(7, 3) Flip (Close < Supertrend)
  - **Exit B**: 20 SMA Breakdown (Close < 20 SMA)
  - **Exit C**: Tiered Profit-Lock (+25% gain & Close < 20 EMA, or Supertrend Flip)

| Strategy & Exit Model | 2026 YTD | Last 12 Months | Last 2 Years | Last 5 Years |
| :--- | :--- | :--- | :--- | :--- |
| **Baseline Donchian (2-Tier Exit)** | **+39.91%** (CAGR 49.1%) | **+49.84%** (CAGR 50.6%) | **+79.42%** (CAGR 34.7%) | **+425.90%** (CAGR 40.1%) |
| **Chartink (Supertrend Flip Exit)** | **+26.52%** (CAGR 32.3%) | **+38.98%** (CAGR 39.5%) | **+28.62%** (CAGR 13.7%) | **+354.62%** (CAGR 36.0%) |
| **Chartink (20 SMA Breakdown Exit)**| +9.58% (CAGR 11.5%) | +11.02% (CAGR 11.2%) | +26.38% (CAGR 12.7%) | +233.54% (CAGR 27.7%) |
| **Chartink (Tiered +25% Lock Exit)**| +22.62% (CAGR 27.4%) | +33.34% (CAGR 33.8%) | +31.35% (CAGR 14.9%) | +327.56% (CAGR 27.2%) |
| **Baseline Donchian Max DD %** | -11.72% | -11.31% | **-12.81%** | -29.53% |
| **Chartink (Supertrend Flip) Max DD**| **-7.79%** | **-11.14%** | -18.67% | **-18.64%** |
| **Chartink (20 SMA Breakdown) Max DD**| -11.04% | -11.12% | -14.90% | -23.51% |
| **Chartink (Supertrend Flip) Win Rate**| **50.0%** (16W / 16L) | **51.3%** (20W / 19L) | **43.4%** (33W / 43L) | **46.7%** (93W / 106L) |
| **Baseline Donchian Win Rate** | 37.0% (17W / 29L) | 42.1% (24W / 33L) | 47.1% (48W / 54L) | 43.8% (126W / 162L) |
| **Chartink (Supertrend Flip) Profit Factor**| **3.38** | **3.00** | 1.73 | **2.93** |
| **Baseline Donchian Profit Factor** | 2.87 | 3.24 | **2.99** | 2.82 |
| **Chartink (Supertrend Flip) Trades**| 32 trades | 39 trades | 76 trades | 199 trades |
| **Baseline Donchian Trades** | 46 trades | 57 trades | 102 trades | 288 trades |
| **Chartink (Supertrend Flip) Avg Hold**| 66.3 days | 70.7 days | 66.4 days | 72.0 days |
| **Baseline Donchian Avg Hold** | 44.2 days | 45.7 days | 48.9 days | 47.0 days |

#### Key Analytical Findings:
1. **The Chartink Scanner with Supertrend Flip is Highly Robust**:
   - Compounded initial ₹1.00L capital to **₹4,54,615.57 (+354.62% / 36.0% CAGR)** over 5 years.
   - Outperformed in risk-adjusted metrics by slashing 5-year Max Drawdown from **-29.53% down to -18.64%** (nearly 11 percentage points lower drawdown).
   - In 2026 YTD, achieved a **50.0% win rate**, **3.38 Profit Factor**, and only **-7.79% Max Drawdown**.
2. **Supertrend Flip is Far Superior to 20 SMA Breakdown**:
   - Exiting on `Close < 20 SMA` prematurely cuts winning positions during normal consolidation pullbacks (average hold 23–25 days), dropping 5-year return from +354.6% down to +233.5%.
   - Trailing with `Supertrend(7, 3)` allows stocks to breathe through minor consolidations while providing a strict trailing stop when volatility reverses.
3. **Comparison with Baseline Donchian**:
   - The Baseline Donchian generates higher ultimate compounding (+425.9% vs +354.6%) because the 50-day Donchian High enters earlier at the base breakout rather than waiting for RSI > 60 and SMA 20 > 200 crossover.
   - However, the Chartink Supertrend strategy provides a significantly **smoother equity curve with a sub-19% multi-year drawdown**, making it an exceptional alternative for risk-sensitive trend and momentum traders.
4. **52-Week High Proximity Filter Study on Chartink Supertrend**:
   - In medium horizons (Last 12 Months and Last 2 Years), adding a 52-Week High proximity filter improves performance:
     - **Last 12 Months**: 52W High ($\le 15\%$) increased return from **+38.98% to +42.51%** and boosted Profit Factor from **3.00 to 3.47**.
     - **Last 2 Years**: 52W High ($\le 10\%$) increased return from **+28.62% to +34.08%** and compressed Max Drawdown from **-18.67% down to -14.90%**.
   - However, across a **5-Year multi-cycle horizon**, Pure Chartink without 52W filter generated **+354.62%** vs **+272.15%** with 52W High ($\le 10\%$). This occurs because $SMA(20) > SMA(200)$ captures early stage-2 turnaround leaders emerging from deep bear market bottoms when they are still 20–35% below their all-time 52-week highs. Requiring 52W high proximity delays entry into these early turnaround multi-baggers.

---

### 🔬 HYPER-MOMENTUM SCANNER (RSI>70, MFI>70, CCI>110, VOL 2X) BENCHMARK

A multi-horizon backtest was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) implementing the **Hyper-Momentum Scanner** with **Supertrend(7, 3) Flip Exit**:
- **Entry Rules**:
  1. `RSI(14) >= 70.0` (Extreme Price Velocity)
  2. `Money Flow Index (MFI 14) >= 70.0` (Volume-Weighted Institutional Inflow)
  3. `Commodity Channel Index (CCI 14) >= 110.0` (Cyclical Expansion)
  4. `Volume > 2.0 * SMA_10(Volume)` (2x Volume Ignition)
  5. `Price > EMA(10)`
  6. `Price % Change >= 1.0%`
  7. `Price >= 10.0` (and $\ge 100$ liquidity filter)
- **Exit Rule**:
  - `Supertrend(7, 3) Flip` (Close < Supertrend or Bearish flip)

| Metric & Horizon | Baseline Donchian (50D Breakout) | Chartink Supertrend (RSI>60, 20SMA) | Hyper-Momentum (RSI>70, MFI>70, CCI>110) |
| :--- | :--- | :--- | :--- |
| **2026 YTD Return** | **+39.91%** (CAGR 49.1%) | +26.52% (CAGR 32.3%) | +17.09% (CAGR 20.6%) |
| **Last 12M Return** | **+49.84%** (CAGR 50.6%) | +38.98% (CAGR 39.5%) | +24.23% (CAGR 24.6%) |
| **Last 2Y Return** | **+79.42%** (CAGR 34.7%) | +28.62% (CAGR 13.7%) | +21.42% (CAGR 10.4%) |
| **Last 5Y Return** | **+425.90%** (CAGR 40.1%) | +354.62% (CAGR 36.0%) | +226.63% (CAGR 27.2%) |
| **5-Year Ending Equity** | **₹5,25,896.64** | ₹4,54,615.57 | ₹3,26,632.67 |
| **5-Year Max DD %** | -29.53% | **-18.64%** | -22.19% |
| **5-Year Win Rate %** | 43.8% (126W / 162L) | 46.7% (93W / 106L) | **50.8%** (91W / 88L) |
| **5-Year Profit Factor** | 2.82 | **2.93** | 2.41 |
| **5-Year Total Trades** | 288 trades | 199 trades | 179 trades |
| **Average Holding Days**| 47.0 days | 72.0 days | 75.3 days |

#### Key Analytical Takeaways:
1. **The Overbought Exhaustion Trap**:
   - Requiring $RSI \ge 70$, $MFI \ge 70$, and $CCI \ge 110$ simultaneously with $2x$ volume creates an **extreme climax/blow-off filter**.
   - Entering when all three momentum oscillators are at peak overbought levels forces the strategy to buy right into short-term exhaustion tops.
   - Often, within 2–5 days after entry, institutional profit-taking triggers a sharp mean-reversion pullback before the trend can resume.
2. **Lag Compared to Earlier Momentum Filters**:
   - The earlier Chartink strategy (`RSI > 60`, `SMA 20 > 200`) delivered **+354.62%** over 5 years.
   - By pushing the threshold higher to $RSI \ge 70$, $MFI \ge 70$, and $CCI \ge 110$, return dropped to **+226.63%** (a **₹1.28 Lakhs performance penalty**).
3. **Conclusion**:
   - Extreme oscillator filters ($> 70$ or $> 110$) suffer from buying late in the impulse wave.
   - For momentum breakouts, entering early at the base breakout (Donchian High) or moderate momentum ($RSI > 60$) produces significantly superior multi-year compounding.

---

### 🔬 OLIVER KELL SWING TRADING ("BASE 'N BREAK") BENCHMARK & RESEARCH

A comprehensive multi-horizon backtest was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 slots) implementing **Oliver Kell's 2020 US Investing Championship (+941.1%) Swing Trading Strategy**:
- **Core EMAs**: 10 EMA (fast momentum) and 20 EMA (trend backbone).
- **Trend Alignment**: Price > 10 EMA > 20 EMA + Nifty 500 Market Regime Filter (Index > 50 EMA).
- **"Base 'n Break" Setup**:
  1. Compact 3-to-7-day base (tightness $\le 8.0\%$).
  2. Base formed near 10/20 EMA support.
  3. Breakout over Base High with volume expansion ($RVOL \ge 1.2$).
  4. Initial stop loss placed at the low of the consolidation base.
- **Exits Evaluated**:
  - **Variant A (Kell 20 EMA Exit)**: Close below 20 EMA (or Exhaustion Extension profit-taking $\ge +15\%$ above 10 EMA).
  - **Variant B (Kell 10 EMA Exit)**: Faster momentum exit on Close below 10 EMA.

| Metric & Horizon | Baseline Donchian (50D High, 2-Tier Exit) | Oliver Kell (Base 'n Break, 20 EMA Exit) | Oliver Kell Fast (Base 'n Break, 10 EMA Exit) |
| :--- | :--- | :--- | :--- |
| **2026 YTD Return** | **+39.91%** (CAGR 49.1%) | +18.47% (CAGR 22.0%) | +11.53% (CAGR 13.5%) |
| **2026 YTD Max Drawdown**| -11.72% | **-6.47%** (Sub-7% DD) | -7.38% |
| **2026 YTD Win Rate** | 37.0% (46 trades) | **47.6%** (63 trades) | 44.4% (81 trades) |
| **Last 12M Return** | **+49.84%** (CAGR 50.6%) | +25.67% (CAGR 25.8%) | +16.47% (CAGR 16.5%) |
| **Last 12M Max Drawdown**| -11.31% | **-6.73%** | -8.20% |
| **Last 12M Win Rate** | 42.1% (57 trades) | **47.6%** (82 trades) | 42.7% (103 trades) |
| **Last 2Y Return** | **+79.42%** (CAGR 34.7%) | +27.21% (CAGR 12.8%) | +5.43% (CAGR 2.6%) |
| **Last 2Y Max Drawdown** | -12.81% | **-11.07%** | -18.27% |
| **Last 2Y Profit Factor** | **2.99** | 1.50 | 1.08 |
| **Last 5Y Return** | **+425.90%** (CAGR 40.1%) | +96.69% (CAGR 14.5%) | +42.52% (CAGR 7.3%) |
| **5-Year Ending Equity** | **₹5,25,896.64** | ₹1,96,691.80 | ₹1,42,520.10 |
| **5-Year Max Drawdown** | -29.53% | **-21.10%** | **-18.97%** |
| **5-Year Profit Factor** | **2.82** | 1.48 | 1.19 |
| **5-Year Total Trades** | 288 trades | 418 trades | 522 trades |
| **5-Year Win Rate** | **43.8%** | 34.4% | 32.2% |

#### Key Analytical Takeaways:
1. **Outstanding Drawdown Compression (Capital Preservation Edge)**:
   - The primary strength of Oliver Kell's 20 EMA exit is **unparalleled drawdown control**:
     - 2026 YTD Max Drawdown was slashed from **-11.72% down to -6.47%**.
     - 12-Month Max Drawdown was contained to **-6.73%**.
     - Multi-year 5-year Max Drawdown was compressed from **-29.53% down to -21.10%**.
   - For swing traders who cannot tolerate double-digit portfolio drawdowns, Oliver Kell's tight EMA stops offer a very gentle equity curve.
2. **The "Short-Leash" Premature Exit Drag on Multi-Baggers**:
   - Why did the Baseline beat Kell by **+425.9% vs +96.7%** over 5 years?
   - In the Indian stock market (Nifty 500), leading stage-2 momentum stocks frequently experience 3-to-5-day routine base consolidations or brief intraday touches below the 20 EMA before continuing their 100% to 300% multi-month secular runs.
   - Oliver Kell's rule exits immediately when daily close violates the 20 EMA (average hold time is just 14–22 days). As a result, winning trades are terminated too early, missing the monster second and third stage legs.
   - Baseline Donchian allows runners to breathe using the broader 50-day Donchian structure and 50 EMA stage-2 filter, capturing the massive right tail of returns.
3. **The 10 EMA Exit is Too Hyperactive for Daily Swings**:
   - Exiting on `Close < 10 EMA` generates 522 trades over 5 years and experiences severe whipsaws during choppy sideways regimes, dropping 5-year CAGR to just +7.3%.
4. **52-Week High Proximity Significantly Upgrades Oliver Kell**:
   - When Oliver Kell is coupled with the **Within 10% of 52-Week High filter**, 5-year return jumps from **+96.69% to +160.71% (+64% profit increase)**, 5-year Max Drawdown drops from **-21.10% down to -15.69%**, and win rate rises from **34.4% to 41.2%**.

---

### 🔬 WEEKLY MOMENTUM BREAKOUT (CHARTINK) & DUAL EXIT BENCHMARK

A comprehensive multi-horizon study was conducted across the Nifty 500 universe (capital ₹1,00,000, 10 slots, max 15% allocation cap, max 3 per sector) testing the **Weekly Momentum Breakout Scanner**:
- **Timeframe**: Weekly bars (`W-FRI` resampled from daily candles).
- **Scanner Entry Conditions**:
  1. `Weekly Close > 1 week ago High` ($Close_W > High_{W-1}$)
  2. `Weekly % Change > 5%` ($\Delta\%_W > 5.0\%$)
  3. `1 week ago Close > 2 weeks ago High` ($Close_{W-1} > High_{W-2}$)
  4. Institutional price filter: $Close \ge ₹100$
- **Exit Variations Evaluated**:
  1. **Exit 1 (Supertrend Flip)**: Close below Weekly Supertrend(10, 3) line.
  2. **Exit 1 Alt (Supertrend 7, 3 Flip)**: Close below Weekly Supertrend(7, 3) line.
  3. **Exit 2A (Prev Week Low)**: Weekly Close < Previous Week Low ($Close_W < Low_{W-1}$).
  4. **Exit 2B (Prev Week Close)**: Weekly Close < Previous Week Close ($Close_W < Close_{W-1}$).
  5. **Exit 1 + Protective Stop**: Supertrend(10, 3) Flip with -8% emergency hard stop.
  6. **Enhanced Weekly Model**: Supertrend(10, 3) + -8% Stop + Within 10% of 52-Week High.

| Metric & Horizon | Baseline (Daily 50D, 2-Tier Exit) | Exit 1: ST(10,3) Flip | Exit 1 Alt: ST(7,3) Flip | Exit 2A: Close < Prev Low | Exit 2B: Close < Prev Close | Exit 1 + -8% Stop |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **2026 YTD Return** | **+39.91%** (CAGR 49.1%) | -2.24% (CAGR -2.6%) | -4.26% (CAGR -4.9%) | -15.68% (CAGR -17.9%)| -8.27% (CAGR -9.5%) | +4.13% (CAGR 4.8%) |
| **2026 YTD Max DD** | **-11.72%** | -14.05% | -13.92% | -25.88% | -17.53% | -14.02% |
| **2026 YTD Win Rate** | 37.0% (46 trades) | 15.4% (13 trades) | 8.3% (12 trades) | 29.9% (77 trades) | **37.3%** (166 trades)| 12.5% (32 trades) |
| **Last 12M Return** | **+49.84%** (CAGR 50.6%) | +20.66% (CAGR 20.7%)| +18.95% (CAGR 19.0%)| -11.98% (CAGR -12.0%)| -8.36% (CAGR -8.4%) | +11.87% (CAGR 11.9%)|
| **Last 12M Max DD** | -11.31% | -14.80% | -13.69% | -25.30% | -17.54% | **-10.07%** |
| **Last 12M Win Rate** | **42.1%** (57 trades) | 28.6% (14 trades) | 25.0% (12 trades) | 29.1% (86 trades) | 35.1% (191 trades)| 13.6% (22 trades) |
| **Last 2Y Return** | **+79.42%** (CAGR 34.7%) | +10.56% (CAGR 5.2%) | -12.67% (CAGR -6.5%)| -21.03% (CAGR -11.1%)| -14.08% (CAGR -7.3%)| +8.97% (CAGR 4.4%) |
| **Last 2Y Max DD** | **-12.81%** | -25.45% | -27.13% | -27.05% | -19.97% | -19.63% |
| **Last 2Y Profit Factor** | **2.99** | 0.88 | 0.39 | 0.71 | 0.85 | 0.63 |
| **Last 5Y Return** | **+425.90%** (CAGR 40.1%) | +127.62% (CAGR 17.8%)| +40.62% (CAGR 7.0%)| +94.32% (CAGR 14.1%)| +3.60% (CAGR 0.7%) | **+233.23%** (CAGR 27.1%)|
| **5-Year Ending Equity** | **₹5,25,896.64** | ₹2,27,615.46 | ₹1,40,620.15 | ₹1,94,315.11 | ₹1,03,603.72 | **₹3,33,228.76** |
| **5-Year Max DD** | **-29.53%** | -42.25% | -39.78% | -39.81% | -34.12% | -33.62% |
| **5-Year Profit Factor** | **2.82** | 2.03 | 1.24 | 1.21 | 1.01 | **2.15** |
| **5-Year Win Rate** | **43.8%** (288 trades) | 39.3% (84 trades) | 30.9% (81 trades) | 36.6% (432 trades) | 35.2% (1,039 trades)| 29.7% (111 trades) |
| **Avg Holding Duration** | 47.0 days | 29.5 weeks (~7 mos) | 29.8 weeks (~7 mos) | 5.5 weeks (~1.3 mos) | 2.0 weeks (~14 days)| 21.4 weeks (~5 mos) |

---

#### 🔍 Critical Analytical Insights & Mechanics:

1. **The "Whipsaw Meat-Grinder" of Exit 2B (Close < Prev Week Close)**:
   - Exiting immediately when the current weekly candle closes below the prior week's close produces severe whipsaw losses (+3.60% across 5 years, -14.08% over 2 years, -8.27% in 2026 YTD).
   - **Reason**: Natural, healthy momentum advances rarely advance in a straight line for 15 consecutive weeks without a single red week. After 2 consecutive expansion weeks (>5%), stocks frequently print an inside or slight pause week before resuming. Exit 2B sells right at the pullback dip, incurring high churn (1,039 trades) and transaction drag.
2. **Exit 2A (Close < Prev Week Low) Exits Too Early on Standard Base Retests**:
   - Exit 2A improves slightly over 2B (+94.32% over 5 years), but suffered net losses in 2026 YTD (-15.68%) and the last 2 years (-21.03%).
   - Normal base breakouts retest the pivot zone, causing weekly closes to dip just under the prior breakout week's low before launching into major secular uptrends.
3. **Exit 1 (Supertrend Flip) Captures Monster Multi-Baggers but Lacks Early Downside Armor**:
   - Supertrend(10, 3) lets runners compound over an average of **29.5 weeks (~7 months)**, turning ₹1.00L into **₹2.28 Lakhs (+127.62%)** over 5 years.
   - However, in bear markets or sudden corrections, weekly Supertrend lags significantly, resulting in a steep **-42.25% Max Drawdown**.
4. **The Power of the Hybrid Protective Stop (Supertrend + -8% Hard Stop)**:
   - When weekly Supertrend(10, 3) is paired with an **-8% protective stop loss**, 5-year compounding leaps from **+127.6% to +233.23% (₹3,33,229)**, and Max Drawdown is compressed from **-42.25% down to -33.62%**.
   - It cuts false breakouts early while allowing genuine multi-month trends to compound safely.
5. **Enhanced Weekly Model (Adding 52-Week High Proximity $\le 10\%$)**:
   - When the weekly scanner is restricted to stocks within 10% of their 52-week high with the -8% protective stop:
     - 5-Year Return reaches **+250.79% (₹3,50,790 ending equity)**.
     - 5-Year Max Drawdown drops to **-30.78%**.
     - Profit Factor rises to **2.28**.
6. **Comparison with Repository Baseline**:
   - While the weekly Supertrend model with protective stops is a viable low-maintenance weekly system (+233.2% 5Y return, ~20 trades/year), the **Daily 50D Baseline (+425.90%, -29.5% DD)** remains superior because daily execution captures intraday pivot acceleration and executes the two-tier profit lock (+25% gain & 20 EMA break) with zero weekly lag.

---

### 🔬 WEEKLY 10 EMA / 20 EMA CROSSOVER STRATEGY BENCHMARK & RESEARCH

A comprehensive multi-horizon study was conducted across the Nifty 500 universe (capital ₹1,00,000, 10% equal allocation per slot, max 10 concurrent slots, max 3 stocks per sector, minimum stock price ₹100) backtesting the user's **Weekly EMA Crossover Strategy**:
- **Timeframe**: Weekly (resampled Friday close bars from daily candles).
- **Entry Condition**: Weekly 10 EMA crosses above Weekly 20 EMA ($EMA_{10}[W] > EMA_{20}[W]$ and $EMA_{10}[W-1] \le EMA_{20}[W-1]$).
- **Exit Condition**: Weekly 10 EMA crosses below Weekly 20 EMA ($EMA_{10}[W] < EMA_{20}[W]$ and $EMA_{10}[W-1] \ge EMA_{20}[W-1]$).
- **Execution Timing**: Signals generated at Friday close $W$, executed at Monday open $W+1$.

#### Multi-Horizon Benchmark Matrix (All 4 Standard Horizons):

| Metric & Horizon | Baseline (Daily 50D Donchian) | Pure Weekly 10/20 EMA Cross | Weekly 10/20 Cross + -8% Stop | Weekly 10/20 Cross + Fast Exit (Close < 20 EMA) | Weekly 10/20 Cross + Market Regime | Weekly 10/20 Cross + 52W High Filter + -8% Stop |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **2026 YTD Return** | **+39.91%** (CAGR 49.1%) | -6.59% (CAGR -7.6%) | -11.93% (CAGR -13.7%) | -11.30% (CAGR -12.9%) | -14.21% (CAGR -16.2%) | -5.65% (CAGR -6.5%) |
| **2026 YTD Max DD** | **-11.72%** | -16.82% | -19.92% | -14.38% | -17.56% | -14.28% |
| **2026 YTD Win Rate** | **37.0%** (46 trades) | 10.7% (28 trades) | 7.7% (39 trades) | 28.6% (49 trades) | 3.7% (27 trades) | 15.6% (32 trades) |
| **2026 YTD Profit Factor** | **2.87** | 0.10 | 0.10 | 0.53 | 0.01 | 0.11 |
| **Last 12M Return** | **+49.84%** (CAGR 50.6%) | +13.44% (CAGR 13.4%) | -2.54% (CAGR -2.5%) | -1.83% (CAGR -1.8%) | +9.87% (CAGR 9.9%) | -4.39% (CAGR -4.4%) |
| **Last 12M Max DD** | -11.31% | -13.79% | **-10.83%** | -14.60% | -12.72% | -17.98% |
| **Last 12M Win Rate** | **42.1%** (57 trades) | 19.0% (21 trades) | 13.8% (29 trades) | 27.1% (48 trades) | 15.0% (20 trades) | 16.7% (30 trades) |
| **Last 12M Profit Factor** | **3.24** | 0.24 | 0.19 | 0.91 | 0.15 | 0.23 |
| **Last 2Y Return** | **+79.42%** (CAGR 34.7%) | -19.51% (CAGR -10.3%) | -4.07% (CAGR -2.1%) | -20.58% (CAGR -10.9%) | -7.45% (CAGR -3.8%) | +7.28% (CAGR 3.6%) |
| **Last 2Y Max DD** | **-12.81%** | -24.55% | -16.45% | -25.65% | -23.89% | -16.67% |
| **Last 2Y Win Rate** | **47.1%** (102 trades) | 27.1% (48 trades) | 21.7% (60 trades) | 25.7% (105 trades) | 12.5% (40 trades) | 26.0% (50 trades) |
| **Last 2Y Profit Factor** | **2.99** | 0.39 | 0.57 | 0.60 | 0.19 | 0.77 |
| **Last 5Y Return** | **+425.90%** (CAGR 40.1%) | +142.10% (CAGR 19.3%)| +140.88% (CAGR 19.1%)| +38.54% (CAGR 6.7%) | +125.52% (CAGR 17.6%)| +94.10% (CAGR 14.1%) |
| **5-Year Ending Equity** | **₹5,25,896.64** | ₹2,42,099.18 | ₹2,40,875.56 | ₹1,38,539.79 | ₹2,25,524.02 | ₹1,94,104.32 |
| **5-Year Max DD** | -29.53% | -26.19% | **-26.18%** | -33.61% | -32.49% | -25.23% |
| **5-Year Win Rate** | **43.8%** (288 trades) | 33.0% (94 trades) | 26.4% (110 trades) | 31.6% (215 trades) | 27.2% (81 trades) | 28.2% (110 trades) |
| **5-Year Profit Factor** | **2.82** | 2.12 | 1.53 | 1.25 | 1.58 | 1.60 |
| **5-Year Payout Ratio** | 3.30x | **6.63x** | 5.83x | 3.27x | 7.94x | 5.40x |
| **Average Holding Period** | 47.0 days | 25.5 weeks (~6 mos) | 21.3 weeks (~5 mos) | 11.4 weeks (~2.8 mos)| 26.3 weeks (~6.5 mos)| 21.0 weeks (~5 mos) |

---

#### 🔍 Quantitative Mechanics & Failure Modes of Weekly EMA Crossover:

1. **The Double-Lag Problem (Late Entry + Late Exit)**:
   - **Entry Lag**: A weekly 10 EMA requires roughly 10 weeks of data (~50 trading days), and 20 EMA requires 20 weeks (~100 trading days). When 10 EMA crosses above 20 EMA, the underlying stock has already been advancing for 6 to 12 weeks and is frequently **+30% to +60% above its breakout base**. You are buying near the peak of the primary wave.
   - **Exit Lag**: When the stock reverses into a distribution phase or correction, the price must plunge substantially and remain depressed for multiple weeks before the weekly 10 EMA crosses below the 20 EMA. Winners regularly surrender 20% to 35% of their accumulated profits before the death cross confirms.
2. **Brutal Whipsaws in Range-Bound / Rotational Regimes (2024–2026)**:
   - In consolidating or choppy market environments (such as 2024 to 2026), moving average crossovers produce catastrophic false breakouts:
     - 2026 YTD Win Rate plunged to **10.7%** (only 3 winners out of 28 trades) with a net return of **-6.59%**.
     - Last 2 Years produced a **-19.51% net loss** with a win rate of **27.1%** and a dismal Profit Factor of **0.39**.
3. **Monster Trend Exploitation in Strong Secular Bull Regimes (5-Year Horizon)**:
   - Despite low win rates (33.0%), the strategy achieved **+142.10%** over 5 years (CAGR +19.26%) turning ₹1.00L into ₹2.42 Lakhs.
   - This was driven entirely by an extraordinary **6.63x Payout Ratio** (Average Winner: +58.4% vs Average Loser: -8.8%). When a stock entered a monster secular multi-year bull run (e.g. HAL, Trent, BEL in 2021-2023), holding the position for 6 to 12 months generated massive compound gains.
4. **Why "Faster Exit" (Close < 20 EMA) Fails**:
   - Exiting on weekly Close < 20 EMA cut 5-year return from **+142.1% down to +38.54%** and increased trades from 94 to 215.
   - Normal, healthy trend pullbacks routinely test or dip slightly beneath the 20 EMA on weekly closes before resuming higher. Selling on every dip causes chronic churn and premature shakeouts of top winners.
5. **Why Baseline Daily 50D Donchian Crushes Weekly EMA Crossover**:
   - The Baseline generates **+425.90% vs +142.10%** across 5 years, **+79.42% vs -19.51%** over 2 years, and **+39.91% vs -6.59%** in 2026 YTD.
   - **Key Reason**: The Baseline enters at the exact initiation of the breakout (50-day Donchian High), protects downside immediately with an -8% stop loss and 20-day tenure cut, and locks in profits on mature winners via the two-tier profit lock (+25% gain & 20 EMA break) rather than waiting for a sluggish moving average death cross.

---

### 🔬 WEEKLY CCI + 200 EMA + SUPERTREND STRATEGY BENCHMARK & RESEARCH

A comprehensive multi-horizon research study was conducted across the Nifty 500 universe (capital ₹1,00,000, 10% allocation per slot, max 10 concurrent slots, max 3 stocks per sector, minimum stock price ₹100) investigating the user's **Weekly CCI + 200 EMA + Supertrend Strategy**:
- **Timeframe**: Weekly (resampled Friday close bars from daily candles).
- **Entry Condition**:
  1. Commodity Channel Index (CCI) crosses above -100 ($CCI[W] > -100$ and $CCI[W-1] \le -100$).
  2. Price above 200 EMA ($Close > EMA_{200}$ / 40-week equivalent).
- **Exit Dilemma & Research Investigation**:
  The user asked: *"exit when supertrend indicator show sell signal (sometimes supertrend is sell in when cci shows entry) or suggesst me a exit idea ."*
- **Execution Timing**: Signals generated at Friday close $W$, executed at Monday open $W+1$.

---

#### 🚨 The Quantitative Conflict: CCI > -100 vs. Supertrend Direction
- **Empirical Discovery**: When Weekly CCI crosses above -100, **71.5% of the time, the Weekly Supertrend is ALREADY in a SELL (-1) state**!
- **Root Cause**: CCI crossing above -100 is an *anticipatory oversold bounce* setup (the stock suffered a sharp prior drawdown that pushed CCI below -100 and flipped Supertrend to red/sell). As the price starts to tick up, CCI crosses above -100 while the price remains well beneath the upper Supertrend resistance band.
- **Consequence for Exit Rules**:
  1. If exiting naively when "Supertrend is SELL", the strategy immediately exits on the next candle (churning positions with 0% win rate).
  2. If using a **Latched Supertrend Flip** (waiting for Supertrend to first flip to BUY, then exiting on SELL), weak bounces that fail to reach the upper band remain open indefinitely, exposing capital to severe drawdowns unless protected by a hard stop loss.

---

#### 📊 4-Horizon Comparative Performance Matrix:

| Strategy Variant | 2026 YTD Return (DD) | Last 12M Return (DD) | Last 2Y Return (DD) | Last 5Y Return (DD) | 5Y Ending Equity | 5Y Profit Factor | 5Y Win Rate | 5Y Payout |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline: Daily 50D Donchian** | **+39.91%** (-11.7%) | **+49.84%** (-11.3%) | **+79.42%** (-12.8%) | **+425.90%** (-29.5%) | **₹5,25,896.64** | **2.82** | **43.8%** | **3.30x** |
| **Var 1: Raw Supertrend Flip (No Stop)** | +13.93% (-12.2%) | -5.75% (-12.1%) | -4.42% (-25.2%) | +176.52% (-29.3%) | ₹2,76,517.60 | 3.91 | 50.0% | 6.01x |
| **Var 2: Supertrend Flip + -8% Stop** | -5.81% (-10.8%) | -8.42% (-15.9%) | -18.64% (-19.2%) | +127.58% (-31.3%) | ₹2,27,576.15 | 2.03 | 26.8% | 9.53x |
| **Var 3: Supertrend Confluence (Buy Filter)**| -9.14% (-10.5%) | -9.93% (-12.6%) | -23.14% (-25.2%) | +84.79% (-34.8%) | ₹1,84,785.52 | 1.91 | 20.3% | 10.00x |
| **Var 4: CCI Mean Reversion Exit (+8% Stop)**| -5.20% (-8.7%) | -6.65% (-12.0%) | -9.67% (-15.6%) | +49.90% (-17.9%) | ₹1,49,897.78 | 1.32 | **52.3%** | 1.27x |
| **Var 5: Weekly Close < 20 EMA (+8% Stop)** | -10.66% (-12.6%) | -13.28% (-16.8%) | -17.44% (-21.5%) | +64.62% (-27.9%) | ₹1,64,621.72 | 1.51 | 29.3% | 4.99x |
| **Var 6: 2-Tier Profit Lock (+25% & 10 EMA)**| -11.43% (-12.6%) | -14.06% (-16.8%) | -16.48% (-19.7%) | +62.27% (-22.8%) | ₹162,271.60 | 1.51 | 30.7% | 3.93x |

---

#### 💡 Suggested Exit Ideas & Performance Insights:

1. **Why Pure Supertrend Exit Without Stop Loss Is Fragile**:
   - While Var 1 achieved +176.5% over 5 years (riding monster multi-year trends where Supertrend eventually flipped to BUY), it suffered net losses in 2024-2026 (-5.75% in 12M, -4.42% in 2Y). When a stock does not flip to BUY, it sits in the portfolio absorbing severe losses.
2. **Suggested Exit Idea A — CCI Mean Reversion Exhaustion (Var 4)**:
   - *Logic*: Since entry captures an oversold bounce ($CCI > -100$), exit when momentum becomes exhausted: Weekly CCI crosses above $+100$ and then drops below $+100$, or reaches $+150$.
   - *Outcome*: Produces the highest win rate (**52.3% over 5 years**) and lowest maximum drawdown (**-17.90%**), with average winner $+11.8\%$ and average loser $-9.3\%$.
3. **Suggested Exit Idea B — Supertrend Confluence (Var 3)**:
   - *Logic*: Eliminate the conflict by only entering when CCI crosses above -100 **AND Supertrend is already in BUY (+1)**.
   - *Outcome*: Generates massive asymmetric winners ($+98.5\%$ average gain), but win rate is low ($20.3\%$) because many breakouts already occurred before Supertrend confirmed.
4. **Conclusion vs. Baseline**:
   - The **Daily 50D Donchian Baseline (+425.90%, -29.5% DD, 2.82 Profit Factor)** significantly outperforms all Weekly CCI variations.
   - The Baseline enters at the exact structural pivot (50-day Donchian High), uses dynamic risk sizing ($1.25\%$ risk per trade), cuts stagnant dead money after 20 days, and locks in profits on mature winners at $+25\%$ gain via the 20 EMA rule.

---

### 🔬 DARVAS BOX & SCREENER.IN MOMENTUM STRATEGY RESEARCH & BENCHMARK

A comprehensive multi-horizon study was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 concurrent slots, max 3 stocks per sector) investigating the **Darvas Box Momentum Strategy** and the modern **Screener.in Momentum Query**:
- **Screener.in Conditions Tested**:
  1. *Within 10% of 52-Week High*: `(High_52W - Close) / High_52W * 100 < 10`
  2. *At Least 2x from 52-Week Low*: `Close >= 2.0 * Low_52W` (100% gain from 52W low)
  3. *Liquidity Filter*: Daily Volume $\ge 1,00,000$ shares & 20D Volume SMA $\ge 1,00,000$
  4. *Volume Expansion*: Breakout bar $\text{RVOL} \ge 1.5$
  5. *Box Formations*:
     - **Classic Nicolas Darvas State Machine (3-Day Pivot)**: Requires high to hold for 3 consecutive days without violation to lock Box Top, followed by pullback low holding 3 days to lock Box Bottom. Dynamic step-ladder trailing stop tracks each newly established higher box bottom.
     - **20-Day Donchian Box**: 20-day high breakout + 20-day low box bottom stop.
     - **Tight 20-Day Box**: Same + Box Tightness $\le 15\%$ (volatility contraction).

---

#### 📊 4-Horizon Comparative Performance Matrix:

| Strategy Variant | 2026 YTD Return (DD) | Last 12M Return (DD) | Last 2Y Return (DD) | Last 5Y Return (DD) | 5Y Ending Equity | 5Y Profit Factor | 5Y Win Rate | 5Y Sharpe |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline (50D Donchian, 2-Tier Exit)** | +34.67% (-12.4%) | +50.78% (-12.6%) | +74.88% (-12.8%) | **+424.27%** (-29.7%) | **₹5,24,265.49** | **2.88** | **46.8%** | **1.33** |
| **Baseline + 2x 52W Low Filter** | +27.73% (-10.7%) | +35.36% (-15.6%) | **+91.80%** (-13.8%) | +326.09% (-22.3%) | ₹4,26,085.80 | 2.61 | 39.6% | 1.18 |
| **Classic Darvas State Machine (3-Day Pivot)** | **+36.21%** (**-6.3%**) | +34.49% (-14.0%) | +69.80% (-13.8%) | +405.13% (**-17.2%**) | ₹5,05,134.67 | 2.29 | 44.1% | **1.33** |
| **Golden Hybrid + Adaptive 1.5x Low** | +32.72% (-9.2%) | **+57.21%** (**-9.7%**) | +60.97% (-14.4%) | +274.89% (-28.0%) | ₹3,74,892.35 | 2.17 | 38.0% | 1.08 |
| **Golden Hybrid (50D + Close $\ge 70\%$ + Darvas)**| +26.51% (-11.7%) | +29.79% (-12.9%) | +38.95% (-16.3%) | +192.90% (-30.2%) | ₹2,92,900.55 | 1.88 | 39.0% | 0.85 |
| **Screener 20D Box (RVOL $\ge 1.5$, 2x Low)** | +35.25% (-11.0%) | +23.20% (-15.7%) | +56.80% (-14.9%) | +177.56% (-26.6%) | ₹2,77,562.47 | 1.85 | 34.4% | 0.76 |
| **Screener 20D Box Tight ($\le 15\%$)** | +12.41% (-7.1%) | +9.68% (-12.9%) | +13.31% (-12.8%) | +107.04% (-18.9%) | ₹2,07,044.23 | 2.06 | 42.0% | 0.61 |

---

#### 💡 Key Quantitative Findings & Practical Insights:

1. **Classic Darvas 3-Day State Machine Slashes Drawdown by Nearly Half (-17.2% vs -29.7%)**:
   - The true **Nicolas Darvas 3-day pivot box** with a **step-ladder trailing stop** is a remarkably robust risk-managed model. Over 5 years, it compounded ₹1 Lakh to **₹5.05 Lakhs (+405.13%, 38.3% CAGR)** while containing maximum portfolio drawdown to just **-17.19%** (compared to -29.67% in the Baseline).
   - In 2026 YTD, the Classic Darvas model produced **+36.21% return with only -6.31% max drawdown**, delivering an exceptional Sharpe ratio (1.63).
   - *Why it works*: When a stock ascends into higher boxes, the step-ladder trailing stop progressively locks in profit at the floor of each new box without waiting for a broad moving average breakdown.
2. **Golden Hybrid + Adaptive 1.5x Low Outperforms in 12M Horizon (+57.21% vs +50.78%)**:
   - In the Last 12 Months, combining the 50D breakout with candle closing strength ($\ge 70\%$ of bar range) and requiring stocks to be $\ge 50\%$ above their 52W low achieved the highest 12M return (**+57.21%, CAGR 57.5%**) with single-digit drawdown (**-9.74%**) and a peak Sharpe of **1.95**.
   - However, over 5 years, Classic Darvas remains superior (+405.1% vs +274.9%) because Darvas's 3-day pivot rules inherently select consolidations with balanced risk/reward floors.
3. **Impact of the Screener.in "2x Above 52-Week Low" Filter (`Close >= 2.0 * Low_52W`)**:
   - In the **Last 2 Years**, adding the 2x 52W Low rule dramatically boosted returns from **+74.88% to +91.80%** and Profit Factor from 2.95 to 3.47, because it strictly concentrated capital in the fiercest momentum market leaders (stocks that had already doubled).
   - Over **5 Years**, however, requiring a stock to have already doubled from its 52W low resulted in a mild opportunity drag (+326.1% vs +424.3%), because it prevents entering monster turnarounds early in new bull cycles when stocks have only risen 40%–60% from cyclical bottoms.
4. **20-Day Box vs. 50-Day Donchian Breakout**:
   - A naive 20-day breakout generates higher whipsaws in Indian mid-caps (win rate drops to 34%–37%), whereas the 50-day breakout provides the necessary structural filter to confirm genuine Stage 2 accumulation.
5. **Tight Base Filter ($\le 15\%$) Destroys Compounding**:
   - Forcing boxes to be $\le 15\%$ tight reduced 5-year returns from +424% down to +107%, confirming our earlier Volatility Contraction research: top momentum leaders often exhibit wider consolidation bases before exploding to new highs.

---

### 🔬 CAPITAL INFUSION & SIP COMPOUNDING RESEARCH (REAL-LIFE CAPITAL ADDITIONS)

> **Correction (2026-12-24):** Max DD below was measured on the portfolio value including the deposits. New money hides losses, so the smaller falls of the SIP rows, and finding 1, are not reliable. See the last entry of this log for a test that takes the deposits out.

A rigorous multi-horizon backtest was conducted (`scripts/test_capital_infusion.py`) across the Nifty 500 universe simulating real-life capital additions over time. The engine dynamically scales position sizing ($\text{Risk Budget} = \text{Total Equity} \times 1.25\%$, $\text{Max Position} = \text{Total Equity} \times 15\%$) as cash is infused.

Tested Models (Starting Capital: ₹1,00,000):
1. **Baseline (Zero Injections)**: Pure trading profits compound without any added capital.
2. **Monthly SIP (+₹10,000/month)**: Adding ₹10,000 on the 1st trading day of each month.
3. **Monthly SIP (+₹20,000/month)**: Adding ₹20,000 on the 1st trading day of each month.
4. **Quarterly Infusion (+₹50,000/quarter)**: Adding ₹50,000 at the start of each quarter.

#### 📊 4-Horizon Comparative Performance & Capital Scaling Matrix:

| Horizon | Model | Initial | Total Invested | Ending Equity | Net Profit | Net Return | XIRR | Max DD | Profit Factor | Win Rate | Trades | Avg Trade Size |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **2026 YTD** | Baseline (Zero Injections) | ₹1,00,000 | ₹1,00,000 | **₹1,41,745.68** | +₹41,745.68 | +41.75% | 50.44% | -8.82% | 3.47 | 43.9% | 57 | ₹10,327 |
| **2026 YTD** | Monthly SIP (+₹10k/mo) | ₹1,00,000 | ₹2,00,000 | **₹2,63,108.89** | +₹63,108.89 | +31.55% | **53.28%** | **-8.42%** | 3.70 | 51.0% | 51 | ₹17,669 |
| **2026 YTD** | Monthly SIP (+₹20k/mo) | ₹1,00,000 | ₹3,00,000 | **₹3,95,568.56** | +₹95,568.56 | +31.86% | **62.53%** | **-8.33%** | **4.51** | **52.8%** | 53 | ₹22,274 |
| **2026 YTD** | Quarterly (+₹50k/qtr) | ₹1,00,000 | ₹2,50,000 | **₹3,26,009.37** | +₹76,009.37 | +30.40% | 58.62% | -8.20% | 4.49 | 47.2% | 53 | ₹17,989 |
| **Last 12M** | Baseline (Zero Injections) | ₹1,00,000 | ₹1,00,000 | **₹1,50,324.18** | +₹50,324.18 | +50.32% | 50.53% | -10.06% | 3.46 | 48.5% | 68 | ₹10,803 |
| **Last 12M** | Monthly SIP (+₹10k/mo) | ₹1,00,000 | ₹2,20,000 | **₹2,96,941.37** | +₹76,941.37 | +34.97% | 50.25% | **-8.74%** | 3.51 | 52.4% | 63 | ₹18,969 |
| **Last 12M** | Monthly SIP (+₹20k/mo) | ₹1,00,000 | ₹3,40,000 | **₹4,65,586.77** | +₹1,25,586.77| +36.94% | **61.18%** | **-8.91%** | **4.08** | 50.0% | 64 | ₹25,108 |
| **Last 12M** | Quarterly (+₹50k/qtr) | ₹1,00,000 | ₹3,00,000 | **₹3,97,066.41** | +₹97,066.41 | +32.36% | 51.40% | -8.85% | 3.39 | 50.0% | 66 | ₹22,417 |
| **Last 2Y** | Baseline (Zero Injections) | ₹1,00,000 | ₹1,00,000 | **₹1,81,527.39** | +₹81,527.39 | +81.53% | 34.87% | -11.18% | 3.66 | 51.4% | 109 | ₹12,424 |
| **Last 2Y** | Monthly SIP (+₹10k/mo) | ₹1,00,000 | ₹3,40,000 | **₹5,62,709.56** | +₹2,22,709.56| +65.50% | **44.93%** | **-8.88%** | 3.37 | 50.9% | 112 | ₹30,556 |
| **Last 2Y** | Monthly SIP (+₹20k/mo) | ₹1,00,000 | ₹5,80,000 | **₹9,14,983.29** | +₹3,34,983.29| +57.76% | **44.82%** | **-9.01%** | 3.39 | 51.4% | 109 | ₹47,264 |
| **Last 2Y** | Quarterly (+₹50k/qtr) | ₹1,00,000 | ₹5,00,000 | **₹7,67,736.31** | +₹2,67,736.31| +53.55% | 40.73% | -10.17% | 3.05 | 50.5% | 109 | ₹39,959 |
| **Last 5Y** | Baseline (Zero Injections) | ₹1,00,000 | ₹1,00,000 | **₹6,61,631.63** | +₹5,61,631.63| +561.63% | 45.96% | -29.53% | 3.80 | 49.3% | 288 | ₹26,024 |
| **Last 5Y** | Monthly SIP (+₹10k/mo) | ₹1,00,000 | ₹7,00,000 | **₹23,38,351.36**| +₹16,38,351.36| +234.05% | **44.40%** | **-13.18%** | 3.48 | 45.9% | 292 | ₹80,936 |
| **Last 5Y** | Monthly SIP (+₹20k/mo) | ₹1,00,000 | ₹13,00,000 | **₹39,90,426.34**| +₹26,90,426.34| +206.96% | **43.79%** | **-12.85%** | 3.46 | 46.4% | 295 | ₹1,35,295 |
| **Last 5Y** | Quarterly (+₹50k/qtr) | ₹1,00,000 | ₹1,10,000 | **₹34,54,566.14**| +₹23,54,566.14| +214.05% | 44.13% | -24.72% | 3.41 | 44.2% | 301 | ₹1,13,250 |

#### 💡 Key Quantitative Findings & Practical Insights:

1. **Drawdown Dampening (The Biggest Psychological Advantage)**:
   - In the Baseline 5-year run, the maximum portfolio drawdown was **-29.53%**.
   - With a systematic **Monthly SIP (+₹10k/mo)**, the maximum drawdown dropped by more than half to **-13.18%** (and **-12.85%** for +₹20k/mo).
   - *Why*: Adding cash periodically provides regular dry powder during market consolidations, cushioning portfolio equity drops and allowing the system to enter the earliest leaders of the subsequent market recovery.
2. **Massive Absolute Wealth Generation at Consistent ~44% XIRR**:
   - Starting with ₹1 Lakh and adding ₹10,000/month (total principal ₹7.0 Lakhs) compounded to **₹23.38 Lakhs (+₹16.38 Lakhs net profit)** over 5 years.
   - Adding ₹20,000/month (total principal ₹13.0 Lakhs) compounded to **₹39.90 Lakhs (+₹26.90 Lakhs net profit)**.
   - The money-weighted annualized return (**XIRR: ~44%–45%**) remains remarkably rock-solid regardless of the amount added.
3. **Seamless Dynamic Position Sizing Without Overtrading**:
   - Total trade count remained nearly constant (~288 to 295 trades over 5 years). The system does **not** churn or overtrade when extra capital is injected; it simply sizes up each trade proportionately.
   - Average trade size naturally grew from **₹10,000** at launch to **₹30,000–₹47,000** by Year 2, and reached **₹80,000–₹1,35,000** by Year 5.

---

### 🔬 FIXED SIZING VS DYNAMIC PROFIT COMPOUNDING BENCHMARK

A comparative multi-horizon backtest (`scripts/test_fixed_vs_dynamic.py`) was conducted across the Nifty 500 universe with starting capital ₹1,00,000 (0 external additions) comparing:
1. **Fixed Sizing (Profits Kept Idle / Withdrawn)**: Every trade receives a flat ₹10,000 (10 slots). Profits accumulate in cash but are **never** reinvested into larger trade sizes.
2. **Fixed Risk on Initial ₹1L**: Trade risk is pegged to the initial ₹1L (₹1,250 risk / max ₹15k per trade). Profits are not compounded into larger lot sizes.
3. **Dynamic Compounding (Current System Baseline)**: Reinvests 100% of realized profits. Sizing continuously adapts to current total equity ($\text{Risk Budget} = \text{Equity} \times 1.25\%$, $\text{Max Allocation} = \text{Equity} \times 15\%$).

#### 📊 4-Horizon Comparative Matrix:

| Horizon | Model | Ending Equity | Net Profit | Total Return | CAGR | Max DD | Profit Factor | Win Rate | Trades |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **2026 YTD** | Fixed Sizing (Flat ₹10k/stock) | ₹1,31,454.74 | +₹31,454.74 | +31.45% | 38.42% | **-8.69%** | 2.46 | 45.7% | 46 |
| **2026 YTD** | Fixed Risk on Initial ₹1L | ₹1,45,335.60 | +₹45,335.60 | +45.34% | 55.96% | -9.28% | **3.55** | 43.3% | 30 |
| **2026 YTD** | **Dynamic Compounding (Reinvest All)** | ₹1,37,459.11 | +₹37,459.11 | +37.46% | 45.96% | -8.80% | 2.84 | 46.5% | 43 |
| **Last 12M** | Fixed Sizing (Flat ₹10k/stock) | ₹1,42,702.61 | +₹42,702.61 | +42.70% | 43.32% | **-8.64%** | **3.29** | 49.1% | 55 |
| **Last 12M** | Fixed Risk on Initial ₹1L | ₹1,39,659.32 | +₹39,659.32 | +39.66% | 40.22% | -10.51% | 2.47 | 40.9% | 44 |
| **Last 12M** | **Dynamic Compounding (Reinvest All)** | ₹1,40,543.23 | +₹40,543.23 | +40.54% | 41.12% | -10.08% | 2.59 | 36.8% | 57 |
| **Last 2Y** | Fixed Sizing (Flat ₹10k/stock) | ₹1,46,874.35 | +₹46,874.35 | +46.87% | 21.62% | -12.94% | 2.25 | 45.5% | 112 |
| **Last 2Y** | Fixed Risk on Initial ₹1L | ₹1,87,391.30 | +₹87,391.30 | +87.39% | 37.67% | **-11.93%** | **3.15** | 48.3% | 89 |
| **Last 2Y** | **Dynamic Compounding (Reinvest All)** | ₹1,79,864.55 | +₹79,864.55 | +79.86% | 34.83% | -12.81% | 3.01 | 46.2% | 104 |
| **Last 5Y** | Fixed Sizing (Flat ₹10k/stock) | ₹2,44,614.63 | +₹1,44,614.63| +144.61% | 19.92% | **-28.68%** | 2.36 | 44.1% | 306 |
| **Last 5Y** | Fixed Risk on Initial ₹1L | ₹3,04,570.20 | +₹2,04,570.20| +204.57% | 25.38% | -29.49% | 2.49 | 43.4% | 258 |
| **Last 5Y** | **Dynamic Compounding (Reinvest All)** | **₹5,67,659.24** | **+₹4,67,659.24**| **+467.66%** | **42.27%** | -29.53% | **3.09** | 44.6% | 289 |

#### 💡 Key Takeaways:
1. **Geometric Compounding Generates +₹3.23 Lakhs More Wealth Over 5 Years**:
   - In Fixed Sizing, leaving profits idle produced **₹2.45 Lakhs** (+₹1.45L profit).
   - Dynamic Compounding produced **₹5.68 Lakhs** (+₹4.68L profit) — a **+223% higher net gain**!
   - As portfolio equity doubles from ₹1.0L to ₹2.0L, the engine automatically doubles the position allocation (from ₹15k to ₹30k per stock). When a secular winner surges +40% or +60%, the rupee gains are twice as large.
2. **Short-Term (1-Year) Parity**:
   - Over 12 to 18 months, the difference between fixed and dynamic sizing is minor (₹1.42L vs ₹1.40L) because total equity has not yet doubled.
   - The exponential explosion of dynamic compounding becomes dominant after Month 24, when the base equity expands significantly.
3. **Conclusion**:
   - The engine's active configuration (`sizing_mode: "risk_pct"`) is mathematically optimal for multi-year compounding.

---

### 🔬 RSI(14) ON EMA < 10 GAP-UP STRATEGY BENCHMARK & RESEARCH

A multi-horizon backtest (`scripts/test_rsi_ema_gap_up.py`) was conducted across the Nifty 500 universe (capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 concurrent slots, max 3 per sector, `Prev Close >= ₹100`, `20D Avg Vol >= 50,000`) testing the **RSI-on-EMA Gap-Up Strategy**:
- **Indicator**: `RSI(14)` applied to `EMA(close)` (TradingView `Source: EMA`) instead of raw `Close`. Tested with both `EMA(21)` and TradingView default `EMA(9)`.
- **Entry (Zero Lookahead)**: Prior day `RSI_on_EMA[t-1] < 10.0` AND Day `t` opens on a gap up (`Open[t] > Close[t-1]`). Buy at `Open[t]`.
- **Stop Loss**: Gap distance `Open[t] - Close[t-1]` $\implies$ `Stop Price = Close[t-1]` (previous day's close / gap-fill level), checked intraday (`Low <= Stop`) and on gap-downs (`Open <= Stop`).
- **21 EMA Exit Modes**:
  - **Unlatched (Raw)**: Exit at next day's open whenever `Close < 21 EMA`.
  - **Latched (Reclaim-then-Break)**: Hold with the Gap-Fill Stop (`Prev Close`) until price closes $\ge 21\text{ EMA}$, then exit at next day's open when `Close < 21 EMA`.

#### 📊 4-Horizon Comparative Performance Matrix:

| Strategy Variant | 2026 YTD Return (DD) | Last 12M Return (DD) | Last 2Y Return (DD) | Last 5Y Return (DD) | 5Y Ending Equity | 5Y PF | 5Y Win Rate | 5Y Avg Hold |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline (50D Donchian, 2-Tier)** | **+37.46%** (**-8.8%**) | **+40.54%** (**-10.1%**) | **+79.86%** (**-12.8%**) | **+467.66%** (-29.5%) | **₹5,67,659.24** | **3.09** | **44.6%** (289T) | 47.0d |
| **Var 1: Raw EMA21 (Gap>0, Unlatched)** | +6.06% (-13.2%) | -8.07% (-22.1%) | -29.21% (-43.3%) | -54.49% (-60.4%) | ₹45,506.22 | 0.83 | 19.4% (4,993T) | 1.8d |
| **Var 2: Raw EMA9 (Gap>0, Unlatched)** | -16.73% (-20.3%) | -24.22% (-27.5%) | -30.31% (-38.3%) | -38.98% (-45.3%) | ₹61,021.76 | 0.88 | 19.8% (5,280T) | 0.8d |
| **Var 3: EMA21 (Gap>0, Latched 21EMA)** | +6.49% (-15.6%) | -3.68% (-21.8%) | -19.42% (-34.8%) | -33.24% (-45.6%) | ₹66,756.19 | 0.86 | 12.4% (3,286T) | 3.5d |
| **Var 4: EMA21 (Gap>=2%, Latched)** | +20.68% (-14.5%) | +14.92% (-14.6%) | +15.92% (-18.4%) | +48.40% (-26.7%) | ₹1,48,402.28 | 1.15 | 26.5% (756T) | 8.7d |
| **Var 5: EMA21 (Gap>=2%, Latched+Reg)** | +4.75% (-9.3%) | +1.08% (-12.9%) | +22.93% (-13.9%) | +50.53% (**-14.0%**) | ₹1,50,528.61 | 1.41 | 30.2% (311T) | 10.7d |
| **Var 6: EMA9 (Gap>=2%, Latched)** | -2.12% (-13.9%) | -4.27% (-15.6%) | -1.59% (-16.9%) | +20.72% (-24.7%) | ₹1,20,724.79 | 1.10 | 25.3% (462T) | 7.7d |

#### 🔍 Key Quantitative Findings & Failure Mechanics:

1. **The Oversold-Exit Paradox (`83%`–`96%` Still Below 21 EMA on Entry Day)**:
   - Because `RSI(14)` on an EMA only drops below `10` during a sustained multi-week downtrend, **83.0%** of `EMA(21)` gap-ups (and **95.8%** of `EMA(9)` gap-ups) STILL close **below the 21 EMA** on the gap-up day itself.
   - An unlatched `Close < 21 EMA` exit therefore liquidates almost every survivor on Day 1–2 (`0.8d`–`1.8d` average hold), generating ~5,000+ churn trades and `-38.98%` to `-54.49%` 5-year losses.
2. **The Micro-Gap Stop-Out Trap (Median Gap is Only `+0.49%`)**:
   - Counting any `Open > Prev Close` includes tiny `+0.1%` to `+0.5%` gaps whose Gap-Fill Stop (`Prev Close`) sits inside normal opening noise. Across 5 years, **73%–84%** of un-filtered trades get stopped out intraday at `Low <= Prev Close`.
3. **Filtering for Meaningful Gaps (`Gap >= 2%`) + Latched 21 EMA Turns the Strategy Profitable**:
   - Requiring `Gap >= +2.0%` + Latched 21 EMA (`Var 4`) flips 5-year performance from `-54.49%` to **+48.40%** (`+20.68%` in 2026 YTD, `PF 1.15`, `26.5%` win rate, `3.16x` payout ratio).
   - Adding the Nifty 500 `>= 50 EMA` Regime Filter (`Var 5`) improves 5-year return slightly to **+50.53%**, cuts 5-year Max Drawdown nearly in half from **-26.66% to -13.97%**, and raises Profit Factor to **1.41** (`30.2%` win rate), though it still trails the **Baseline 50D Donchian (+467.66%, PF 3.09)** by a wide margin because buying beaten-down downtrend bounces has lower follow-through than buying Stage-2 breakouts near 52-week highs.

---

### 🔬 VOLATILITY CONTRACTION PATTERN (VCP) BENCHMARK & RESEARCH

A multi-horizon backtest (`scripts/test_vcp.py`) was conducted across the Nifty 500 universe (496 cached stocks, capital ₹1,00,000, 1.25% risk/trade, max 15% allocation cap, max 10 concurrent slots, max 3 per sector, `Close >= ₹100`, `20D Avg Vol >= 50,000`, Nifty 500 `>= 50 EMA` regime filter, Day T close signal $\to$ Day T+1 open execution):
- **Prior Uptrend**: Cross-sectional Relative Strength Rank $\ge 70$ across Nifty 500 + Stage 2 (`Close > 50 EMA > 200 SMA`).
- **The Base**: 3+ weeks consolidation (`20D` or `30D` window), base depth $\le 35\%$.
- **Contractions**: 2nd half `ATR%` $\le 0.9 \times$ 1st half `ATR%`.
- **Volume Dry-Up**: 2nd half avg volume $\le 0.9 \times$ 1st half avg volume.
- **Breakout**: Fresh close above base pivot (`Close[t] > Pivot` and `Close[t-1] <= Pivot`).

| Horizon | Baseline (50D Donchian) | VCP-20D (2-Tier Exit) | VCP-20D Strict (RVOL$\ge$1.2 + Range + UpVol) | VCP-30D (2-Tier Exit) | VCP-20D (20 EMA Trail) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **2026 YTD** | **+35.55%** (-8.23% DD, PF 2.39) | -1.53% (-12.79% DD, PF 0.94, 54T) | +2.21% (PF 1.14, 40.9% WR, 44T) | **+33.45%** (**PF 3.78**) | -3.06% (-9.40% DD) |
| **Last 12 Months** | **+51.68%** (-8.35% DD, PF 3.22) | +5.16% (-8.46% DD, PF 1.17, 66T) | +9.04% (PF 1.48, 40.4% WR, 52T) | **+41.79%** (**PF 3.69**) | -2.45% (-11.23% DD) |
| **Last 2 Years** | **+87.65%** (-9.39% DD, PF 2.88) | -6.76% (-15.69% DD, PF 0.86, 107T) | +6.73% (PF 1.17, 40.2% WR, 92T) | **+52.31%** (PF 2.51) | +5.16% (-14.57% DD) |
| **Last 5 Years** | **+418.30%** (-29.72% DD, PF 2.79) | +99.35% (-23.17% DD, PF 1.43, 303T) | +21.14% (PF 1.13, 36.2% WR, 287T) | **+138.09%** (PF 1.86) | +10.53% (-40.04% DD) |

#### 🔍 Key Takeaways:
1. **Base Duration Matters Enormously (`30D` vs `20D`)**: Extending the VCP base from 20 trading days (4 weeks) to 30 trading days (6 weeks) jumped returns from **-1.53% to +33.45% (YTD)** and **+5.16% to +41.79% (12M)** with an exceptional **3.78 / 3.69 Profit Factor**. Short 20-day bases catch minor pullbacks rather than true institutional consolidations.
2. **2-Tier Exit Outperforms Pure 20 EMA Trail**: Using the repository's 2-tier exit + 20-day tenure cut outperformed a pure `Close < 20 EMA` trail across every horizon (`+99.35%` vs `+10.53%` over 5 years).
3. **Baseline 50D Donchian Remains Superior**: While `VCP-30D` achieves higher Profit Factor in 2026 YTD (`3.78` vs `2.39`) and Last 12M (`3.69` vs `3.22`), the Baseline 50D Donchian Engine delivers higher total returns across all 4 horizons (`+418.30%` vs `+138.09%` over 5 years) because requiring simultaneous 2nd-half ATR% and volume contraction filters out many high-momentum Stage-2 leaders that break out on expanding volatility.

---

### 🔬 200 EMA + RSI(30) CROSSOVER STRATEGY BENCHMARK & RESEARCH

A multi-horizon backtest (`scripts/test_ema200_rsi30.py`) was conducted across the Nifty 500 universe (496 cached stocks, capital ₹1,00,000, max 10 concurrent slots, max 3 per sector, `Close >= ₹100`, `20D Avg Vol >= 50,000`, Day T close signal $\to$ Day T+1 open execution):
- **Entry Rule**: `Close > 200 EMA` AND `RSI` crosses above `30` (`RSI[t-2] <= 30` and `RSI[t-1] > 30`).
- **Exit Rule**: `RSI` crosses below `30` (either unlatched, or latched so `RSI` must first rise above `50` before the `30` cross-below exit arms) OR `Close < 200 EMA`.

| Strategy Variant | 2026 YTD Return (DD) | Last 12M Return (DD) | Last 2Y Return (DD) | Last 5Y Return (DD) | 5Y Ending Equity | 5Y PF | 5Y Win Rate | 5Y Avg Hold |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline (50D Donchian)** | **+35.55%** (**-8.23%**) | **+51.68%** (**-8.35%**) | **+87.65%** (**-9.39%**) | **+418.30%** (-29.72%) | **₹5,18,302.11** | **2.79** | **44.6%** (298T) | 46.2d |
| **Var 1: Unlatched (`RSI14 >30`)** | +17.19% (-8.28%) | +8.74% (-11.25%) | -5.62% (-25.69%) | +87.58% (-30.01%) | ₹1,87,580.12 | 1.36 | 18.7% (198T) | 62.6d |
| **Var 2: Latched `50->30` (Exact)** | +17.48% (-8.24%) | +8.75% (-11.26%) | -3.96% (-25.55%) | +42.41% (-43.83%) | ₹1,42,409.73 | 1.08 | 16.6% (199T) | 60.4d |
| **Var 3: Latched `50->30` + 15% -8% SL** | +29.19% (-9.89%) | -1.21% (-12.09%) | +0.17% (-19.91%) | +42.15% (-30.39%) | ₹1,42,152.54 | 1.17 | 18.6% (204T) | 53.1d |
| **Var 4: Latched `50->30` + Regime** | +5.11% (-3.83%) | -0.90% (-8.78%) | -4.88% (-13.94%) | +50.92% (**-25.36%**) | ₹1,50,917.05 | 1.53 | 19.8% (96T) | 75.2d |
| **Var 5: `RSI2` Latched `50->30`** | +23.37% (-15.09%) | +18.78% (-17.42%) | +44.05% (-19.93%) | +129.08% (-30.02%) | ₹2,29,082.73 | 1.24 | 41.9% (1,479T) | 11.3d |

#### 🔍 Key Takeaways:
1. **Effect of `50 -> 30` Latch on `RSI(14)`**:
   - Slightly improves 2026 YTD (`+17.48%` vs `+17.19%`), 12M (`+8.75%` vs `+8.74%`), and 2Y (`-3.96%` vs `-5.62%`), but hurts 5Y (`+42.41%` vs `+87.58%`, Max DD `-43.83%` vs `-30.01%`) because failed bounces that never reach RSI 50 are forced to hold until `Close < 200 EMA` (`84.9%` of exits vs `58.1%` unlatched).
2. **Effect of `50 -> 30` Latch on `RSI(2)`**:
   - Transforms `RSI(2)` from negative/flat in recent horizons (`-3.16%` YTD, `-3.48%` 12M, `+0.54%` 2Y) to **+23.37% (YTD)**, **+18.78% (12M)**, **+44.05% (2Y)**, and **+129.08% (5Y)** by giving short-term mean-reversion bounces room to reach `RSI(2) > 50` before arming the exit.
3. **Significantly Trails Baseline 50D Donchian**:
   - Across all 4 horizons, all variants trail the Baseline 50D Donchian Engine (`+418.30%` 5Y, `PF 2.79`, `44.6%` WR).
4. **Volume Confirmation (`RVOL >= 1.2x / 1.5x`)**:
   - On `RSI(14)` Latched `50->30`, adding `RVOL >= 1.2x` cuts 5Y Max Drawdown sharply from **-43.83% to -28.12%** and improves 5Y Win Rate (`16.6%` $\to$ `21.1%`) and Profit Factor (`1.08` $\to$ `1.32`), though total returns drop slightly (`+39.11%` vs `+42.41%` over 5Y; `+6.78%` vs `+17.48%` YTD) due to fewer entries (`133` vs `199` trades over 5Y).
   - On `RSI(2)` Latched `50->30`, `RVOL >= 1.2x` cuts 5Y Max DD (`-30.02%` $\to$ `-24.22%`) and edges 5Y return up (`+129.08%` $\to$ `+130.26%`), but hurts 2026 YTD (`+23.37%` $\to$ `-2.05%`) and 12M (`+18.78%` $\to$ `-0.35%`).

---

### 🔬 NATIVE WEEKLY DONCHIAN (22/20 & 5/5) vs. DAILY BASELINE (2020–PRESENT)

A full 2020–present backtest (`scripts/test_weekly_donchian_2020.py`) was run using **native exchange weekly candles** (`interval="week"`, fetched directly from Kite without daily-to-weekly stitching, 2016–present for 200-week SMA warmup) and fresh daily candles (`interval="day"`, 2019–present), with all indicators and exits converted to the weekly timeframe under identical `config/settings.yaml` portfolio rules (`₹2,00,000` capital, `1.25%` risk/trade, `15%` max position, max `10` slots, max `3` per sector, Stage 2 `50W EMA > 200W SMA`, within `10%` of `52W High`, Nifty 500 `50W EMA` regime, `-8%` stop, `20w` tenure cut, `+25%` profit lock `< 20W EMA`, `< 50W EMA` Stage 2 exit, `partial_tp_enabled: false`):

| Metric | Daily Baseline (50/20) | Weekly (22/20) | Weekly (5/5) |
| :--- | :--- | :--- | :--- |
| **Date Range** | 2020-01-01 $\to$ 2026-12-04 | 2020-01-06 $\to$ 2026-12-04 | 2020-01-06 $\to$ 2026-12-04 |
| **Ending Equity** (from ₹2,00,000) | **₹17,71,956.63** | ₹9,75,283.96 | ₹10,53,370.88 |
| **Total Return / CAGR** | **+785.98% / +37.63%** | +387.64% / +25.77% | +426.69% / +27.18% |
| **Max Drawdown** | **-27.04%** | -46.54% | -42.84% |
| **Sharpe / Sortino / Calmar** | **1.31 / 1.69 / 1.39** | 0.77 / 1.24 / 0.55 | 0.62 / 0.95 / 0.63 |
| **Trades (W/L) & Win Rate** | 430 (193W/237L), 44.88% | 128 (48W/80L), 37.50% | 174 (81W/93L), **46.55%** |
| **Profit Factor** | **2.64** | 2.26 | 2.05 |
| **Avg Winner / Avg Loser** | +20.58% / **-6.41%** | **+58.72%** / -10.75% | +39.29% / -9.87% |
| **Avg Holding Period** | 44.9d | 161.3d | 112.7d |

**Key Takeaways:**
1. **Daily Baseline (50/20) substantially outperforms both native weekly variants** on total return (`+785.98%` vs `+387.64%` / `+426.69%`), CAGR (`+37.63%` vs `+25.77%` / `+27.18%`), Max Drawdown (`-27.04%` vs `-46.54%` / `-42.84%`), and Sharpe (`1.31` vs `0.77` / `0.62`).
2. **Weekly (5/5) edges Weekly (22/20)** on total return (`+426.69%` vs `+387.64%`), win rate (`46.55%` vs `37.50%`), and drawdown (`-42.84%` vs `-46.54%`) due to faster entries and shorter holding periods (`112.7d` vs `161.3d`).
3. **Why weekly trails on risk-adjusted metrics:** Evaluating `-8%` stops, `20`-bar tenure cuts (~20 weeks vs 20 days), and `50W EMA` Stage 2 exits only on weekly closes causes larger gap-through losses (`-10.75%` / `-9.87%` avg loser vs `-6.41%` daily) and slower bear-market exits (2022: `-12.02%` / `-19.34%` weekly vs `+8.89%` daily).

---

### 🔬 INNA ROSPUTNIA CONCEPTS vs. DAILY BASELINE (MULTI-HORIZON)

A multi-horizon backtest (`scripts/test_inna_rosputnia.py`) tested Inna Rosputnia's public quantitative concepts adapted to Nifty 500 OHLCV equities (496 cached stocks, `₹1,00,000` capital, `partial_tp=False`, end date `2026-12-04`) against the Baseline 50D Donchian Engine:

| Variant | 2026 YTD | Last 12M | Last 2Y | Last 5Y (CAGR / Max DD) |
| :--- | :--- | :--- | :--- | :--- |
| **0. Baseline (Current Prod)** | **+49.58%** (DD -11.72%) | +68.39% (DD -12.14%) | **+84.78%** (DD -12.86%) | +391.77% (+38.19% / -30.20%) |
| **1. ProGo Filter (Inst > Retail)** | +40.76% (DD -11.99%) | +50.23% (DD -15.69%) | +64.99% (DD -13.46%) | **+436.12%** (**+40.63%** / -30.30%) |
| **2. ProGo-Weighted Ranking** | +45.47% (DD -11.34%) | +66.78% (DD -12.14%) | +73.29% (DD -12.46%) | +395.93% (+38.42% / -33.42%) |
| **3. POIV Proxy (CMF20>0 & OBV)** | +44.14% (DD -12.21%) | +57.29% (DD -12.54%) | +61.08% (DD -12.32%) | +403.62% (+38.86% / -32.31%) |
| **4. Extension Guard (<=3 ATR)** | +29.17% (DD -9.79%) | +65.05% (DD -11.48%) | +86.94% (DD -12.10%) | +214.61% (+26.21% / -27.62%) |
| **5. ATR Volatility Sizing (2*ATR)** | +49.42% (DD -11.89%) | **+71.01%** (DD -12.14%) | +82.91% (DD -13.01%) | +301.74% (+32.63% / -28.26%) |
| **6. Equity-Curve DD Throttle** | **+52.93%** (DD -10.96%) | +60.09% (DD -12.60%) | +57.06% (DD -15.13%) | +301.84% (+32.64% / **-24.98%**) |

**Key Takeaways:**
1. **No Rosputnia variant outperformed Baseline consistently across all 4 horizons**, so production `config/settings.yaml` remains unchanged.
2. **ProGo Filter** (`EMA14((Close-Open)/Close) > EMA14((Open-PrevClose)/PrevClose)` & `> 0`) improved 5Y compounding (`+436.12%` vs `+391.77%`, Sharpe `1.41` vs `1.32`), but trailed in 2026 YTD, 12M, and 2Y by skipping gap-up momentum breakouts.
3. **Equity-Curve Drawdown Throttle** (halving size when `equity < 20D EMA(equity)`) improved 2026 YTD (`+52.93%`, PF `3.58`) and lowered 5Y Max DD (`-24.98%` vs `-30.20%`), but slowed post-drawdown recovery in 2Y and 5Y. Follow-up testing of gentler throttles (`--dd-only`: `DD <= -10%` at `0.75x`/`0.50x`, `DD <= -12%` at `0.50x`, `Eq < 50 EMA` at `0.75x`) confirmed the same pattern: `Eq < 50 EMA -> 0.75x` edged YTD (`+50.55%`) and 12M (`+73.40%`), and `DD <= -10%/-12% -> 0.50x` trimmed 5Y Max DD to `-25.17%..-25.85%`, but all throttles reduced 2Y (`+67.6%..+81.2%` vs `+84.78%`) and 5Y (`+301.8%..+328.4%` vs `+391.77%`) returns because the Nifty 500 `>= 50 EMA` regime filter already handles macro risk and throttling clips early recovery leaders.
4. **Overextension Guard (`<= 3 ATR`)** and **ATR Sizing** hurt 5Y compounding by capping or under-sizing high-momentum multi-baggers.











---

### 🔬 PRODUCTION BASELINE — FULL 2020 → PRESENT BACKTEST (run 2026-12-12)

`venv/bin/python scripts/backtest.py --start 2020-01-01` on daily candles cached from 2019-01-01 (`scripts/fetch_5yr_data.py --start 2019-01-01`, 496/496 stocks, data to 2026-12-11). Live `config/settings.yaml`: ₹2,00,000 capital, 1.25% risk/trade, 15% max position, 12 slots, 3 per sector, partial TP disabled.

| Metric | Value |
| :--- | :--- |
| Ending equity | **₹23,98,493.54** (from ₹2,00,000) |
| Total return / CAGR | **+1099.25% / +43.72%** |
| Max drawdown | −28.29% (₹2,10,729) |
| Sharpe / Sortino / Calmar | 1.51 / 1.96 / 1.55 |
| Profit factor | 2.91 |
| Trades | 473 (217W / 256L, 45.9% WR) |
| Avg winner / avg loser | +21.36% / −6.14% (3.48x) |
| Avg holding period | 47.4 days |
| Avg capital deployed | ₹6,79,654 (82.1%) |
| MFE winners / exit capture | +38.39% / 43.3% |
| Best / worst trade | TITAGARH +117.22% (2023) / ASTERDM −25.16% (2024, gap through stop) |

| Year | Year-end equity | Return |
| :--- | :--- | :--- |
| 2020 | ₹2,79,201 | +39.60% |
| 2021 | ₹4,35,161 | +55.86% |
| 2022 | ₹5,01,758 | +15.30% |
| 2023 | ₹8,45,555 | +68.52% |
| 2024 | ₹12,28,109 | +45.24% |
| 2025 | ₹14,87,054 | +21.08% |
| 2026 (to 11 Dec) | ₹23,98,494 | +61.29% |

Compared with the earlier 10-slot run over the same window (+785.98%, CAGR +37.63%, max DD −27.04%, see native weekly study above): the 12-slot config adds ~+313 pp total return for ~1.3 pp extra drawdown.

**Caveats:** (1) survivorship bias — the universe is the current Nifty 500 constituent list, so stocks that entered the index after rallying are included retroactively, which inflates early-year results; (2) no brokerage, STT or slippage is modelled; (3) the −25% worst trade shows the −8% stop can gap through.

---

### 🔬 IMPACT OF ZERODHA DELIVERY CHARGES & PATH SENSITIVITY (2020 → PRESENT, run 2026-12-12)

Production config, ₹2,00,000, 2020-01-01 → 2026-12-11, `scripts/backtest.py` with the new `charges:` model (STT 0.1% both sides, NSE 0.00307%, SEBI ₹10/cr, stamp 0.015% buy, 18% GST, ₹15.34 DP/sell).

| Metric | Frictionless | With delivery charges |
| :--- | :--- | :--- |
| Ending equity | ₹23,98,494 | **₹18,19,197** |
| Total return / CAGR | +1099.25% / +43.72% | **+809.60% / +38.04%** |
| Max drawdown | −28.29% | −26.18% |
| Sharpe / PF | 1.51 / 2.91 | 1.28 / 2.64 |
| Trades (WR) | 473 (45.9%) | 476 (39.3%) |
| Charges paid | ₹0 | ₹64,024 (STT ₹50,982 · DP ₹7,302 · stamp ₹3,834 · NSE ₹1,565 · GST ₹291 · SEBI ₹51) |

| Year | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 YTD |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Net return | +5.83% | +47.42% | +14.86% | +80.99% | +49.94% | +15.24% | +62.31% |
| Charges | ₹3,979 | ₹5,955 | ₹5,267 | ₹6,765 | ₹12,125 | ₹13,670 | ₹16,263 |

**Path-sensitivity finding:** enabling the charges engine with all-zero rates reproduces the frictionless run exactly (code verified), but a ₹0.01 DP charge alone changes the trade count (473 → 470) and 0.0001% STT lifts equity to ₹24.3L. Because cash is ~100% deployed, rupee-level differences change which candidates fill. 7-run ensembles:

| Model | Median ending equity | Range | CAGR range |
| :--- | :--- | :--- | :--- |
| Frictionless (DP ₹0–1 noise) | ₹23,98,494 | ₹17,16,358 – ₹28,60,068 | 36.87% – 47.46% |
| Zerodha charges (DP ₹15.00–15.75) | ₹16,98,499 | ₹14,60,246 – ₹18,43,614 | 33.68% – 38.31% |

**Takeaways:** (1) charges are dominated by STT (80%); at ~11–12× annual turnover the structural cost is roughly 1.5 CAGR points/yr, but the observed ensemble gap is larger (≈5–7 points), so treat "realistic" expectations as ~34–38% CAGR on this (survivorship-biased) universe; (2) single backtest runs are not precise to better than ±15–20% of ending equity — compare strategy variants with perturbation ensembles; (3) all earlier `scripts/test_*.py` studies in this log are frictionless.

---

### 🔬 AFTER-TAX RESULTS: CHARGES + CAPITAL-GAINS TAX (2020 → PRESENT, run 2026-12-12)

Production config, ₹2,00,000, 2020-01-01 → 2026-12-11. Tax paid from portfolio cash each April (see `doc/STRATEGY.md` §7).

| Metric | No charges, no tax | After charges | After charges & tax |
| :--- | :--- | :--- | :--- |
| Ending equity | ₹23,98,494 | ₹18,19,197 | **₹11,66,146** |
| Total return / CAGR | +1099.25% / +43.72% | +809.60% / +38.04% | **+483.07% / +29.36%** |
| Max drawdown | −28.29% | −26.18% | −29.97% |
| Sharpe | 1.51 | 1.28 | 0.98 |
| Charges / tax paid | ₹0 / ₹0 | ₹64,024 / ₹0 | ₹53,310 / ₹1,88,120 |

| FY | 19-20 | 20-21 | 21-22 | 22-23 | 23-24 | 24-25 | 25-26 | 26-27 (accrued) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Tax | ₹0 | ₹0 (losses c/f) | ₹14,864 | ₹7,996 | ₹41,484 | ₹29,887 | ₹41,293 | ₹52,596 |

7-run perturbation ensemble (DP ₹15.00–15.75) after charges & tax: median ₹11,66,146, range ₹10,05,804–₹17,03,074, CAGR 26.6%–36.7%.

**Takeaways:** (1) **every gain was short-term** — no trade lasted > 12 months, so the 12.5% LTCG rate and ₹1.25L exemption never applied; tax at 15–20% of every net gain, paid annually, is the single largest drag (≈ −9 CAGR points vs −6 for charges + path); (2) realistic expectation on this survivorship-biased universe is ~27–37% CAGR after all costs; (3) ideas that lengthen holding periods past 12 months for the biggest winners would cut tax materially — worth a dedicated study.

---

### 🔬 CLASSIC TURTLE TRADING (SYSTEM 1 & 2) vs. PRODUCTION (run 2026-12-13)

Script: `scripts/test_turtle_classic.py` (standalone simulator; production backtester untouched). Rules from the original 1983 Turtle rules — the Groww article (groww.in/blog/turtle-trading) omits the numbers:
- N = 20-day ATR (Wilder); Unit = floor(1% of equity / N) shares; stop 2N below the latest fill (raised on every add); +1 unit per 0.5N advance, max 4 units/stock, 6 units/sector, 12 units total.
- S1: Close > 20D high, skip if the previous S1 breakout in that stock was a (hypothetical) winner unless it is also a 55D breakout; exit Close < 10D low. S2: Close > 55D high; exit Close < 20D low.
- Forced adaptations for CNC: long only, no leverage (cash caps every buy). Same universe/filters as production (Nifty 500, ≥ ₹100, 20D vol ≥ 50,000), T close → T+1 open fills, no regime/Stage-2/52W filters.

₹2,00,000, Zerodha charges on, pre-tax, end 2026-12-11; median of a 3-run ensemble (DP ±₹0.5). CAGR/PF/WR from the middle run.

| Horizon | Variant | Median end | Ensemble range | Max DD | PF | WR | Trades | Avg hold |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026 YTD | **Production** | **₹3,06,132** | ₹3,06,112–₹3,06,136 | −9.0% | 2.92 | 41.7% | 48 | 47d |
| 2026 YTD | Turtle S1 (20/10) | ₹1,57,503 | ₹1,57,495–₹1,75,803 | −31.6% | 0.32 | 14.5% | 62 | 23d |
| 2026 YTD | Turtle S2 (55/20) | ₹1,54,756 | ₹1,42,914–₹1,80,002 | −30.8% | 0.25 | 11.1% | 54 | 30d |
| Last 12M | **Production** | **₹3,45,083** | ₹3,45,060–₹3,45,136 | −11.5% | 3.67 | 37.5% | 56 | 44d |
| Last 12M | Turtle S1 | ₹2,37,643 | ₹2,00,107–₹2,84,503 | −31.7% | 0.92 | 25.0% | 52 | 31d |
| Last 12M | Turtle S2 | ₹1,94,140 | ₹1,65,737–₹2,43,844 | −37.7% | 0.47 | 14.0% | 43 | 35d |
| Last 2Y | **Production** | **₹3,74,971** | ₹3,74,940–₹3,80,151 | −12.0% | 2.53 | 36.8% | 125 | 44d |
| Last 2Y | Turtle S1 | ₹1,53,550 | ₹1,33,002–₹2,33,659 | −32.3% | 1.06 | 17.0% | 112 | 29d |
| Last 2Y | Turtle S2 | ₹1,61,172 | ₹1,31,466–₹1,87,256 | −33.8% | 0.54 | 18.5% | 81 | 44d |
| Last 5Y | **Production** | **₹8,65,296** | ₹8,54,164–₹9,15,867 | −29.4% | 2.59 | 36.5% | 337 | 45d |
| Last 5Y | Turtle S1 | ₹6,83,685 | ₹1,31,024–₹8,32,988 | −58.1% | 1.67 | 22.0% | 232 | 32d |
| Last 5Y | Turtle S2 | ₹4,75,513 | ₹2,99,305–₹5,34,971 | −36.6% | 1.49 | 23.4% | 145 | 52d |

**Verdict: Rejected** — production beats both Turtle systems on all 4 horizons, with roughly ⅓ of the drawdown; Turtle loses money on 2026 YTD and the last 2Y. Why: (1) **unit size explodes in cash equities** — a stock's daily ATR is ~2–3% of price, so a 1%-risk unit is ~30–50% of equity; cash is ~99% deployed in 2–3 stocks, so it is a concentrated, path-dependent bet (5Y S1 ensemble spans ₹1.31L–₹8.33L from ±₹0.5 DP noise); (2) with no trend/52W/regime filters, most breakouts fail (WR 11–25%); (3) the original edge relied on shorting and leverage across ~20 uncorrelated futures markets, neither of which exists in CNC. Production's Stage-2 + 52W + regime filters, 12 slots and 15% cap are what make breakout trading work on Nifty 500 stocks.

---

### 🔬 BONUS / SPLIT EVENT BLACKOUT vs. PRODUCTION (run 2026-12-18)

Script: `scripts/test_event_blackout.py` (uses `PortfolioBacktester(skip_entries=...)`). Idea: don't buy a stock just before a bonus or stock-split ex-date; enter only after the event. Prompted by the CHOICEIN 1:1 bonus (ex-date 2026-12-18), whose live alert looked wrong only because of an unadjusted candle cache (fixed in `src/market_data.py`).

- Events: NSE corporate-actions export `data/corporate_actions.csv`, purposes containing "bonus"/"split" → **141 events** in the Nifty 500 universe, 2020-01 → 2026-12. Cache check: 0 unadjusted ex-date gaps (Kite candles are back-adjusted).
- "Skip N": a signal is ignored when its T+1 fill would land in the N trading days before the ex-date (a fill on the ex-date is allowed). N = 5 / 10 / 20 blocks 705 / 1,410 / 2,820 (symbol, signal-day) pairs.
- ₹2,00,000, Zerodha charges on, pre-tax, end 2026-12-11; median of a 3-run ensemble (DP ±₹0.5). CAGR/PF/WR from the middle run.

| Horizon | Variant | Median end | Ensemble range | Max DD | PF | WR | Trades |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026 YTD | Production = Skip 5d = 10d = 20d | ₹3,06,132 | ₹3,06,112–₹3,06,136 | −9.0% | 2.92 | 41.7% | 48 |
| Last 12M | Production = Skip 5d = 10d = 20d | ₹3,45,083 | ₹3,45,060–₹3,45,136 | −11.5% | 3.67 | 37.5% | 56 |
| Last 2Y | Production = Skip 5d = 10d = 20d | ₹3,74,971 | ₹3,74,940–₹3,80,151 | −12.0% | 2.53 | 36.8% | 125 |
| Last 5Y | **Production** (= Skip 5d / 10d median) | **₹8,65,296** | ₹8,54,164–₹9,15,867 | −29.4% | 2.59 | 36.5% | 337 |
| Last 5Y | Skip 20d | ₹8,59,628 | ₹7,69,018–₹8,75,051 | −29.4% | 2.29 | 37.3% | 332 |

Production 5Y trades filled within N days before an ex-date: **0** (≤5d), **0** (≤10d), **1** (≤20d, −7.33%, −₹320).

**Verdict: Rejected — no effect.** In 5 years production never bought within 10 trading days before a bonus/split, so the 5d/10d filters change nothing; the 20d filter removes one small loser but the changed path costs ₹5,668 at the median and widens the range. Expected: ~141 events × 10 days over ~496 stocks × ~1,750 days ≈ 0.16% of stock-days, i.e. < 1 of 337 trades. Because candles are back-adjusted, the event itself never hurts a position; the real live risk was the stale cache, now fixed by the overlap check in `MarketDataFetcher.fetch_daily_candles`.

---

### 🔬 QUARTERLY-RESULTS BLACKOUT vs. PRODUCTION (run 2026-12-18)

Script: `scripts/test_event_blackout.py --events results [--windows 2,3,4,6,7 --horizon "Last 2Y"]`. Idea: don't buy just before a company's quarterly results; enter after them. Events: NSE board-meetings export `data/corporate-board-meetings.csv`, purposes containing "Financial Results" → **5,659 results dates** for 496 universe stocks, **2024-01 → 2026-12 only** (NSE export limit), so no 5Y horizon. Event day = trading day after the meeting (results often come during/after market hours, so a fill on the meeting day is pre-event). "Skip N" ignores a signal whose T+1 fill lands in the N trading days before the event. Same setup as the bonus study: ₹2,00,000, charges on, pre-tax, 3-run DP ensemble, end 2026-12-11.

| Horizon | Production | Skip 5d | Skip 10d | Skip 20d |
| :--- | :--- | :--- | :--- | :--- |
| 2026 YTD | ₹3,06,132 (DD −9.0%) | ₹3,20,344 (−8.3%) | ₹2,95,102 (−7.9%) | ₹2,50,074 (−6.9%) |
| Last 12M | ₹3,45,083 (−11.5%) | ₹3,67,064 (−11.5%) | ₹3,42,959 (−13.6%) | ₹2,85,364 (−13.6%) |
| Last 2Y | ₹3,74,971 (−12.0%) | ₹3,89,253 (−12.0%) | ₹3,47,853 (−12.0%) | ₹3,00,915 (−11.4%) |

Window sweep, Last 2Y (median end): 2d ₹3,84,453 · 3d ₹3,82,830 · 4d ₹3,84,732 · 5d ₹3,89,253 · 6d ₹3,56,799 · 7d ₹3,49,542 · 10d ₹3,47,853 · 20d ₹3,00,915.

Production Last 2Y trades filled before a results date (DP +0 run):

| Window | Trades | Win rate | Avg P&L % | Total P&L | Effect on ending equity |
| :--- | :--- | :--- | :--- | :--- | :--- |
| ≤ 2d | 3 | 33.3% | −3.90% | −₹47 | +₹9,482 |
| ≤ 5d | 8 | 12.5% | −5.29% | −₹2,751 | +₹14,282 |
| ≤ 6d | 10 | 20.0% | −1.85% | +₹5,793 | −₹18,172 |
| ≤ 10d | 15 | 33.3% | +0.64% | +₹18,277 | −₹27,118 |
| ≤ 20d | 35 | 42.9% | +4.71% | +₹79,792 | −₹74,056 |

**Verdict: Rejected (inconclusive) — not adopted.** Skip 2–5d beats production on all three (overlapping) horizons, but the gain is **path noise, not avoided losses**: skipping 2d removes 3 trades worth −₹47 yet moves ending equity +₹9.5k, and the edge flips sign between 5d (+₹14k) and 6d (−₹18k). Only 3–8 trades in 2 years are affected, far too few to separate from the ±15–20% path sensitivity. Longer windows clearly hurt: breakouts 1–4 weeks before results are among the best trades (≤20d group: +4.71% avg, 42.9% WR) — the pre-results run-up is momentum the strategy should keep. Revisit with ≥ 5 years of results dates (or when more quarters accumulate).

---

### 🔬 12-MONTH MOMENTUM RANKING vs. PRODUCTION RANKING (run 2026-12-19)

Script: `../Research/momentum_rank_check.py` (production engine, not modified). Idea from "151 Trading Strategies" §3.1; review in `../Research/notes/2018-kakushadze-151-trading-strategies.md`.
- **One change:** candidates are ranked by return from 12 months ago to 1 month ago (since listing for newer stocks) instead of Breakout % × RVOL. Entries, exits and sizing unchanged.
- **Control:** random ranking.
- ₹2,00,000 start in each period, after Zerodha charges and capital-gains tax, no slippage. 7 runs per ranking (DP ₹15.00–15.75), 21 for random. 2025–2026 was held back and run once.
- 20 stocks with an opening gap above 20% (mostly demergers and bad data) were left out of every version, so compare only within this table.

All columns are medians except the range.

| Period | Ranking | Median end | Range | CAGR | Max DD | WR | Trades |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2020–2024 | **Production** | ₹7,06,088 | ₹6,17,494–₹8,08,848 | 29.1% | −31.8% | 39% | 364 |
| 2020–2024 | Momentum | **₹9,73,741** | ₹8,84,783–₹10,02,134 | 37.8% | −31.5% | 35% | 355 |
| 2020–2024 | Random | ₹5,79,822 | ₹3,51,892–₹9,41,942 | 24.1% | −29.1% | 36% | 355 |
| 2025 – 2026-12-11 | **Production** | **₹3,56,226** | ₹3,54,564–₹3,56,737 | 35.1% | −12.1% | 46% | 113 |
| 2025 – 2026-12-11 | Momentum | ₹2,70,149 | ₹2,43,445–₹2,83,062 | 17.0% | −13.0% | 32% | 129 |
| 2025 – 2026-12-11 | Random | ₹2,88,451 | ₹2,24,676–₹3,57,981 | 21.1% | −11.7% | 35% | 118 |

**Verdict: Rejected** — momentum passed 2020–2024 but lost to production in every 2025–2026 run and fell below the random median. Its 2020–2024 win may be partly survivorship bias (not measured). Production ranking beat the random median in both periods, though earlier studies had already used 2025–2026 when choosing the live rules. 2025–2026 is now used up for ranking ideas: do not tune the momentum window on it.

---

### 🔬 RESULTS-DAY REACTION: DO JUMPS KEEP GOING? (event study, run 2026-12-19)

Script: `scripts/test_earnings_reaction.py` (event study, not a portfolio backtest; rules and pass mark fixed before the only run).
- **Events:** 5,659 results meeting dates (2024-01 → 2026-11) → 5,591 after merging meetings ≤ 21 days apart (latest notice kept). 66 had fewer than 50 earlier events to rank against, 1 had a known bad price jump (VEDL). Ranked: 5,524.
- **Surprise:** stock minus Nifty 500, last close before the meeting day → close of the first trading day after it. Ranked into fifths against events of the previous 90 days only.
- **Return:** stock minus Nifty 500, open of the following day → close of the 45th trading day held. 494 events had no full 45-day window, 2 hit a known bad jump (SIEMENS, HEGAM).
- **Gap:** top fifth after 0.31% round-trip charges (₹16,667 position) minus the average of all events, averaged over results seasons. t is from the season gaps.

45 trading days, return minus Nifty 500, before charges:

| Group | (a) All events: n | Average | Median | (b) Production signals 1–60 days after results: n | Average | Median |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| All | 5,028 | +1.08% | −0.55% | 1,635 | +2.54% | +1.01% |
| Fifth 1 (worst) | 1,025 | −0.31% | −1.66% | 190 | +1.13% | +0.92% |
| Fifth 2 | 998 | +0.25% | −1.56% | 271 | +2.42% | +0.86% |
| Fifth 3 | 1,006 | +0.92% | −0.59% | 306 | +1.53% | −0.95% |
| Fifth 4 | 1,006 | +1.28% | +0.15% | 385 | +2.25% | +0.82% |
| Fifth 5 (best) | 993 | +3.30% | +1.40% | 483 | +4.03% | +2.33% |

Top fifth after charges minus all events (20 and 60 days are information only):

| Hold | (a) Gap | (a) t | (a) Seasons > 0 | (b) Gap | (b) t | (b) Seasons > 0 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 20d | +0.90pp | 2.31 | 9 of 12 | +0.52pp | 1.50 | 8 of 12 |
| **45d (main)** | **+1.79pp** | **5.26** | **10 of 11** | **+0.99pp** | 1.99 | 8 of 11 |
| 60d | +1.64pp | 3.16 | 9 of 11 | +1.43pp | 2.45 | 8 of 11 |

**Verdict: PASS** (marks: (a) gap ≥ 1pp, t ≥ 1.96, (b) gap > 0). No rule was adopted. Limits:
- Only 11 seasons in under three years; 2025 Q1 was negative in both samples.
- In (b) the gap is about half as large and was close to zero or negative in 2025 Q4, 2026 Q1 and 2026 Q2. Production already buys many of the top fifth (483 of 1,635 signals).
- Survivorship bias: today's Nifty 500 list. Stocks that fell out are missing and later winners are included, so the averages are too high (all events +1.08%). The effect on the gap between fifths is unknown.
- No slippage or tax. ASTERDM's 22% drop on 2024-04-23 is not on the data README's bad-jump list, so it was left in.
- This data is now used: do not tune the windows or cut-offs on it.

---

### 🔬 BREAK-EVEN STOP AT 1R (run 2026-12-21)

Script: `scripts/test_breakeven_stop.py` (option `PortfolioBacktester(breakeven_at_r=…, breakeven_trigger=…)`, default off).
- **R** = entry open − initial stop (max(20D low[1], −8% hard stop), floored at 2% of entry), the same distance production sizes risk with.
- **Rule:** once armed, a close ≤ entry price exits at the next open (EOD like every other exit, so a gap can fill below entry). All production exits stay on.
- **Variants:** armed when the close reaches entry + 1R; when the intraday high reaches entry + 1R; when the close reaches entry + 2R (sensitivity).
- ₹2,00,000, 12 slots, Zerodha charges, pre-tax, data to 2026-12-11. Each row is a 3-run ensemble (DP charge −0.5 / 0 / +0.5); CAGR, PF, WR, trades from the DP +0 run.

| Horizon | Variant | Median end | Range | Median ret | CAGR | Max DD | PF | WR | Trades | BE exits |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026 YTD | Production | ₹3,06,132 | ₹3,06,112–₹3,06,136 | +53.1% | 58.1% | −9.0% | 2.92 | 41.7% | 48 | 0 |
| 2026 YTD | BE @ 1R close | ₹2,98,559 | ₹2,98,443–₹2,98,584 | +49.3% | 54.0% | −9.4% | 2.63 | 40.8% | 49 | 3 |
| 2026 YTD | BE @ 1R high | ₹2,72,811 | ₹2,67,189–₹2,72,926 | +36.4% | 39.8% | −9.4% | 2.24 | 37.9% | 58 | 8 |
| 2026 YTD | BE @ 2R close | ₹3,06,132 | ₹3,06,112–₹3,06,136 | +53.1% | 58.1% | −9.0% | 2.92 | 41.7% | 48 | 0 |
| Last 12M | Production | ₹3,45,083 | ₹3,45,060–₹3,45,136 | +72.5% | 74.1% | −11.5% | 3.67 | 37.5% | 56 | 0 |
| Last 12M | BE @ 1R close | ₹3,38,368 | ₹3,38,341–₹3,38,395 | +69.2% | 70.6% | −11.5% | 3.36 | 44.4% | 54 | 3 |
| Last 12M | BE @ 1R high | ₹3,04,093 | ₹3,03,964–₹3,05,876 | +52.0% | 53.0% | −11.5% | 2.79 | 41.4% | 58 | 8 |
| Last 12M | BE @ 2R close | ₹3,45,083 | ₹3,45,060–₹3,45,136 | +72.5% | 74.1% | −11.5% | 3.67 | 37.5% | 56 | 0 |
| Last 2Y | Production | ₹3,74,971 | ₹3,74,940–₹3,80,151 | +87.5% | 37.5% | −12.0% | 2.53 | 36.8% | 125 | 0 |
| Last 2Y | BE @ 1R close | ₹3,36,473 | ₹3,36,353–₹3,39,371 | +68.2% | 30.2% | −12.0% | 2.05 | 37.3% | 126 | 3 |
| Last 2Y | BE @ 1R high | ₹3,41,246 | ₹3,18,593–₹3,43,569 | +70.6% | 26.6% | −11.4% | 1.94 | 36.4% | 132 | 15 |
| Last 2Y | BE @ 2R close | ₹3,74,971 | ₹3,74,940–₹3,80,151 | +87.5% | 37.5% | −12.0% | 2.53 | 36.8% | 125 | 0 |
| Last 5Y | Production | ₹8,65,296 | ₹8,54,164–₹9,15,867 | +332.6% | 34.3% | −29.4% | 2.59 | 36.5% | 337 | 0 |
| Last 5Y | BE @ 1R close | ₹7,16,274 | ₹6,89,306–₹8,15,546 | +258.1% | 33.0% | −29.8% | 2.42 | 40.0% | 325 | 18 |
| Last 5Y | BE @ 1R high | ₹6,00,595 | ₹5,88,764–₹6,37,866 | +200.3% | 25.0% | −30.0% | 1.94 | 36.0% | 361 | 52 |
| Last 5Y | BE @ 2R close | ₹8,65,296 | ₹8,44,528–₹9,15,867 | +332.6% | 34.0% | −29.4% | 2.61 | 38.3% | 334 | 1 |

**Verdict: Rejected** — both 1R variants lose on 4/4 horizons (5Y median ₹7.16L close / ₹6.01L high vs ₹8.65L) and max DD does not improve. Breakouts often dip back to the entry price after a +1R push before trending; the stop sells those at break-even and the slot goes to a weaker candidate. At 2R the rule almost never fires (the 50 EMA / 20D-low exits come first), so it is a no-op.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION A (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version A`, a separate monthly loop; the live strategy is untouched. Rules and pass mark were fixed before running.
- **Refresh:** last Monday of the month, or the next trading day. 60 refreshes, the first on 2020-01-27, so the money sits in cash until then.
- **Ranking:** average percentile of the 1, 3, 6 and 12-month returns, on closes up to the previous trading day. Stocks need 12 months of prices.
- **Trades at that day's open:** sell holdings ranked 51st or worse, then buy the best ranked until 20 are held, each with portfolio value / 20 or the cash left. No resizing, stop, market filter or sector cap.
- **Test:** ₹2,00,000, 2020-01-01 to 2024-12-31 only (this replaces the usual 4 horizons). After Zerodha charges, capital-gains tax and 0.1% slippage per side. 7 runs (DP ₹15.00–15.75) for version A and production.
- **Random:** 100 portfolios with version A's own number of sales and holdings at each refresh, drawn from all eligible stocks.
- **Nifty 500:** raw index, no costs or tax. Dividends are not counted for anything here.
- **Left out of every version** (opening gap above 20% up to 2024): ABREL, ASTERDM, BEML, COHANCE, FORCEMOT, IIFL, NMDC, PAYTM, PRIVISCL, RAINBOW, SCI, SUZLON, TATACHEM, TATACOMM, VBL, YESBANK. 445 stocks remain. The 12-month momentum study left out 20 because it also looked at 2025–2026 gaps.

> ⚠️ **Survivorship bias: these results look better than reality.** The test uses today's Nifty 500 list, so stocks that fell out are missing and stocks that joined because they had already risen are included. Random picks from the list made 30.0% a year against 18.0% for the index; part of that gap comes from equal weighting and smaller companies, which this test cannot separate. Momentum probably gains even more from this, because it buys exactly the stocks that rose into the index.

Median, with the range in brackets, after charges, tax and slippage:

| | Version A | Production | Random (100) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | **₹18,46,372** (₹17,95,181–₹18,58,647) | ₹6,78,202 (₹6,04,504–₹7,47,035) | ₹7,29,629 (₹4,93,861–₹13,55,570) | ₹4,52,122 |
| CAGR | 56.9% (56.0–57.1) | 28.1% (25.1–30.6) | 30.0% (20.1–47.4) | 18.0% |
| Max drawdown | **−40.6%** (all runs) | −28.2% (−39.1 to −26.5) | −41.2% (−50.1 to −31.9) | −38.3% |
| Sharpe | 1.53 (1.51–1.53) | 0.92 (0.81–1.02) | 1.05 (0.65–1.59) | 0.65 |
| t score | 3.41 (3.37–3.42) | 2.06 (1.82–2.27) | 2.35 (1.45–3.55) | 1.45 |
| Win rate | 46.3% (45.9–47.2) | 39.3% (37.4–40.3) | 58.8% (54.1–64.5) | - |
| Trades per year | 96 (95–96) | 72 (70–75) | 96 (95–96) | - |
| Average holding (days) | 72 (72–72) | 46 (44–47) | 72 (71–73) | - |
| Charges | ₹43,040 (₹42,423–₹44,092) | ₹32,086 (₹29,466–₹33,059) | ₹28,618 (₹23,113–₹41,429) | - |
| Slippage | ₹31,966 (₹31,626–₹32,955) | ₹24,085 (₹21,623–₹24,662) | ₹19,145 (₹14,085–₹30,624) | - |
| Tax | ₹2,52,640 (₹2,45,261–₹2,55,745) | ₹91,041 (₹77,088–₹1,02,522) | ₹99,276 (₹56,442–₹2,04,493) | - |
| Average cash | 1.5% (1.4–1.6) | 15.2% (15.0–16.3) | 4.6% (3.5–6.0) | 0% |
| 2020 | 40.5% (40.3 to 40.5) | 3.8% (3.8 to 9.2) | 20.1% (−7.0 to 59.1) | 16.4% |
| 2021 | 131.7% (131.2 to 135.9) | 62.4% (46.8 to 70.2) | 52.3% (23.9 to 85.0) | 30.2% |
| 2022 | 2.4% (1.9 to 4.6) | −1.0% (−6.3 to 2.5) | 5.8% (−14.2 to 35.5) | 3.0% |
| 2023 | 91.3% (91.1 to 95.4) | 67.4% (57.5 to 70.0) | 55.2% (26.4 to 84.7) | 25.8% |
| 2024 | 41.4% (39.8 to 44.5) | 24.2% (21.7 to 32.1) | 18.8% (−0.8 to 37.8) | 15.2% |

Without slippage (charges and tax still included):

| | Version A | Production | Random (100) |
| :--- | :--- | :--- | :--- |
| Ending value | ₹19,42,686 (₹17,94,019–₹19,63,907) | ₹6,83,031 (₹6,08,346–₹8,35,832) | ₹7,29,735 (₹4,91,319–₹11,14,004) |
| CAGR | 58.6% | 28.3% | 30.0% |
| Max drawdown | −40.6% | −31.3% | −41.2% |
| Sharpe / t score | 1.56 / 3.49 | 0.94 / 2.10 | 1.05 / 2.35 |

| Pass mark (medians, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown at most 5 points worse than production | **Fail** (12.4 points worse) |

**Verdict: FAIL.** Version A made far more money, but its worst fall was too deep, so it does not pass. Nothing was adopted.
- **Where it fell:** −40.6% from 2020-02-20 to 2020-03-24. With no market filter or stop it stayed fully invested through the COVID crash. It also fell 34.0% within 2022, against 19.5% for production (one run each, DP ₹15.375).
- **t score:** 3.41 clears 3.29, but only just, and survivorship bias inflates it. One of the 100 random portfolios also cleared 3.29.
- **The stock list and equal weighting do much of the work:** all 100 random portfolios beat the Nifty 500, and 63 ended above production's median.
- **A few stocks matter:** the top 10 made about half of the pre-tax gain (TARIL 9.9%, CUPID 6.1%, GVT&D 5.4%). Those shares are from the check run without tax. With tax paid: CUPID 6.9%, GVT&D 5.8%, TITAGARH 5.2% and TARIL only 2.1%, because less cash was left when TARIL was bought in August 2023 (one run, DP ₹15.375).
- **April tax:** there is no cash set aside, so paying tax pushes cash below zero until the late-April sales, by at most about 7.3% of the portfolio (2024). Production's engine does the same. In real life that money must come from somewhere else or from early sales.
- **Small positions:** winners are not trimmed, so cash often ran short: 68 of 499 buys were under half the target amount.
- **Not deducted:** about ₹67,147 more tax if everything had been sold on the last day (production ₹7,077).
- **Checks:** a separate rewrite of the rules gave the same rankings, sales and pre-tax ending value for one run. It caught one bug: tied scores were ordered by rounding noise. The first full run had it (median ₹18,92,641, t 3.45, same verdict); the tables above are after the fix.
- 2025–2026 was not part of this run. The full-period run below came afterwards and is the main result.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION A: ALL AVAILABLE DATA (run 2026-12-22)

Same script, rules, costs and pass mark as the entry above, as one unbroken run from 2020-01-01 to 2026-12-11. Candles start on 2019-01-01 and the ranking needs 12 months, so it cannot start earlier. 83 refreshes, 476 stocks.
- **Left out of every version** (opening gap above 20%, now checked to 2026-12-11): the 16 above plus HEGAM, KFINTECH, SIEMENS and VEDL.
- ⚠️ **Survivorship bias: these results look better than reality**, for the reasons given above.

Median, with the range in brackets, after charges, tax and slippage:

| | Version A | Production | Random (100) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | **₹23,78,083** (₹22,85,342–₹24,44,580) | ₹10,87,283 (₹7,66,376–₹11,97,696) | ₹7,53,656 (₹4,88,279–₹12,32,844) | ₹4,89,541 |
| CAGR | 43.5% (42.7–44.1) | 28.0% (21.7–29.9) | 21.4% (13.9–30.4) | 14.0% |
| Max drawdown | **−40.6%** (all runs) | −29.2% (−40.1 to −27.4) | −40.4% (−48.4 to −33.4) | −38.3% |
| Sharpe | 1.24 (1.21–1.25) | 0.95 (0.74–1.02) | 0.74 (0.44–1.09) | 0.48 |
| t score | 3.26 (3.20–3.29) | 2.50 (1.94–2.68) | 1.95 (1.17–2.87) | 1.26 |
| Win rate | 46.3% (45.2–47.0) | 38.7% (36.7–39.9) | 55.9% (51.3–60.4) | - |
| Trades per year | 96 (95–97) | 70 (68–72) | 96 (95–97) | - |
| Average holding (days) | 73 (72–73) | 46 (44–47) | 73 (72–74) | - |
| Charges | ₹77,796 (₹76,532–₹80,013) | ₹52,681 (₹43,434–₹53,643) | ₹46,972 (₹35,809–₹60,685) | - |
| Slippage | ₹60,804 (₹59,647–₹63,015) | ₹40,349 (₹32,447–₹41,900) | ₹32,901 (₹22,967–₹45,169) | - |
| Tax | ₹3,17,951 (₹3,07,575–₹3,32,613) | ₹1,74,143 (₹1,08,287–₹1,95,446) | ₹1,13,053 (₹56,528–₹2,27,269) | - |
| Average cash | 1.2% (1.1–1.3) | 17.8% (17.7–18.7) | 4.0% (2.9–5.1) | 0% |
| 2020 | 39.4% (38.0 to 40.7) | 3.8% (3.8 to 9.2) | 19.4% (−3.9 to 54.0) | 16.4% |
| 2021 | 129.0% (127.9 to 133.1) | 59.5% (44.7 to 66.7) | 51.1% (22.0 to 101.7) | 30.2% |
| 2022 | 2.2% (−0.5 to 3.1) | −1.5% (−10.6 to 4.1) | 6.0% (−10.1 to 23.8) | 3.0% |
| 2023 | 93.3% (91.5 to 97.0) | 66.2% (53.2 to 69.1) | 55.9% (28.3 to 89.7) | 25.8% |
| 2024 | 48.3% (45.1 to 50.7) | 26.6% (21.7 to 44.7) | 24.7% (1.2 to 55.5) | 15.2% |
| 2025 | −9.5% (−11.3 to −7.9) | 2.5% (−3.9 to 9.0) | −0.4% (−15.3 to 23.5) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9 to 41.4) | 48.9% (44.5 to 52.9) | 1.0% (−11.9 to 14.8) | 1.5% |

Without slippage (charges and tax still included):

| | Version A | Production | Random (100) |
| :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715–₹25,11,214) | ₹11,44,173 (₹9,93,029–₹13,51,648) | ₹8,03,549 (₹5,09,750–₹12,64,297) |
| CAGR | 43.9% | 29.0% | 22.5% |
| Max drawdown | −40.6% | −31.8% | −40.3% |
| Sharpe / t score | 1.25 / 3.28 | 1.01 / 2.65 | 0.79 / 2.08 |

| Pass mark (medians, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown at most 5 points worse than production | **Fail** (11.4 points worse) |

**Verdict: FAIL**, nothing adopted. The t score of 3.26 is below 3.29: **could be luck**.
- **Production did better in both 2025 and 2026.** Version A's lead was built before 2025.
- **Falls:** the worst was again the COVID crash (2020-02-20 to 2020-03-24). It also fell 33.2% within 2025, against 13.2% for production (one run each, DP ₹15.375).
- **A few stocks matter more:** CUPID alone made 16.5% of the pre-tax gain and the top 10 about 53%.
- **April tax** pushed cash down to about −7.4% of the portfolio (2024).
- **Not deducted:** about ₹1,32,671 more tax if everything had been sold on the last day (production ₹28,237).
- **Check:** the separate rewrite of the rules again gave the same rankings, 662 sales and pre-tax ending value.
- 2025–2026 is now used for this idea: later versions have no unseen data left here.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION B vs. VERSION A (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version B`. One change from version A: sell holdings ranked 21st or worse, instead of 51st or worse. Dates (2020-01-01 to 2026-12-11), stocks, costs, comparisons and pass mark are the same as the full-period entry above.
- **Buys:** version A never buys below its sell cutoff, so B only buys from the top 20. If a stock there cannot be bought, the cash is kept; B ends some refreshes with 17 to 19 stocks.
- **Random:** 100 new portfolios matched to B's own sales and holdings at each refresh, so this column differs from version A's entry.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

Median, with the range in brackets, after charges, tax and slippage:

| | Version A | Version B | Production | Random (100, matched to B) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | **₹23,78,083** (₹22,85,342–₹24,44,580) | ₹21,31,660 (₹21,12,893–₹21,73,569) | ₹10,87,283 (₹7,66,376–₹11,97,696) | ₹7,44,719 (₹4,75,091–₹10,38,385) | ₹4,89,541 |
| CAGR | 43.5% (42.7–44.1) | 41.3% (41.1–41.7) | 28.0% (21.7–29.9) | 21.2% (13.5–27.2) | 14.0% |
| Max drawdown | −40.6% (all runs) | **−39.5%** (all runs) | −29.2% (−40.1 to −27.4) | −36.8% (−43.0 to −29.2) | −38.3% |
| Sharpe | 1.24 (1.21–1.25) | 1.18 (1.17–1.19) | 0.95 (0.74–1.02) | 0.75 (0.42–1.01) | 0.48 |
| t score | 3.26 (3.20–3.29) | 3.11 (3.09–3.13) | 2.50 (1.94–2.68) | 1.96 (1.11–2.66) | 1.26 |
| Win rate | 46.3% (45.2–47.0) | 52.4% (52.2–52.5) | 38.7% (36.7–39.9) | 55.3% (51.2–59.0) | - |
| Trades per year | 96 (95–97) | 145 (145–146) | 70 (68–72) | 145 (145–146) | - |
| Average holding (days) | 73 (72–73) | 47 (47–47) | 46 (44–47) | 48 (47–48) | - |
| Charges | ₹77,796 (₹76,532–₹80,013) | ₹1,18,281 (₹1,16,814–₹1,19,587) | ₹52,681 (₹43,434–₹53,643) | ₹69,637 (₹53,851–₹90,683) | - |
| Slippage | ₹60,804 (₹59,647–₹63,015) | ₹92,133 (₹91,026–₹93,762) | ₹40,349 (₹32,447–₹41,900) | ₹48,677 (₹34,137–₹67,318) | - |
| Tax | ₹3,17,951 (₹3,07,575–₹3,32,613) | ₹3,56,574 (₹3,52,490–₹3,64,643) | ₹1,74,143 (₹1,08,287–₹1,95,446) | ₹1,14,862 (₹61,080–₹1,78,660) | - |
| Extra tax if all sold at the end | ₹1,32,671 | ₹69,553 | ₹28,237 | ₹3,731 | - |
| Average cash | 1.2% (1.1–1.3) | 1.0% (1.0–1.0) | 17.8% (17.7–18.7) | 6.3% (5.6–7.2) | 0% |
| 2020 | 39.4% (38.0 to 40.7) | 35.7% (35.1 to 37.8) | 3.8% (3.8 to 9.2) | 25.4% (−5.5 to 65.9) | 16.4% |
| 2021 | 129.0% (127.9 to 133.1) | 107.1% (103.2 to 108.0) | 59.5% (44.7 to 66.7) | 46.0% (24.7 to 74.9) | 30.2% |
| 2022 | 2.2% (−0.5 to 3.1) | 5.3% (4.6 to 5.5) | −1.5% (−10.6 to 4.1) | 7.0% (−10.7 to 29.9) | 3.0% |
| 2023 | 93.3% (91.5 to 97.0) | 93.0% (92.9 to 93.4) | 66.2% (53.2 to 69.1) | 50.2% (23.6 to 96.5) | 25.8% |
| 2024 | 48.3% (45.1 to 50.7) | 58.0% (57.8 to 58.1) | 26.6% (21.7 to 44.7) | 20.9% (−2.1 to 54.4) | 15.2% |
| 2025 | −9.5% (−11.3 to −7.9) | −5.4% (−5.5 to −5.3) | 2.5% (−3.9 to 9.0) | 1.2% (−13.4 to 25.5) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9 to 41.4) | 25.5% (25.4 to 25.8) | 48.9% (44.5 to 52.9) | 0.3% (−11.1 to 17.1) | 1.5% |

What B costs on top of A (difference between medians):

| | With slippage | Without slippage |
| :--- | :--- | :--- |
| Charges | +₹40,485 | +₹44,975 |
| Slippage | +₹31,329 | - |
| Tax | +₹38,623 | +₹64,640 |
| **Ending value** | **−₹2,46,423** | −₹86,658 |

Without slippage (charges and tax still included):

| | Version A | Version B | Production | Random (100, matched to B) |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715–₹25,11,214) | ₹23,36,466 (₹23,00,396–₹23,68,741) | ₹11,44,173 (₹9,93,029–₹13,51,648) | ₹7,99,711 (₹5,45,940–₹11,23,114) |
| CAGR | 43.9% | 43.2% | 29.0% | 22.4% |
| Max drawdown | −40.6% | −39.3% | −31.8% | −36.7% |
| Sharpe / t score | 1.25 / 3.28 | 1.23 / 3.23 | 1.01 / 2.65 | 0.81 / 2.13 |

| Pass mark for B (medians, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown at most 5 points worse than production | **Fail** (10.3 points worse) |

**Verdict: FAIL**, nothing adopted. The t score of 3.11 is below 3.29: **could be luck**.
- **B is not better than A:** it ended lower in all 7 DP runs, by ₹1.12 lakh to ₹3.32 lakh. The max drawdown is only 1.1 points better.
- **Most of the gap is trading cost:** without slippage B is only ₹86,658 behind and the two ranges overlap, so the ranking cutoff itself makes little clear difference.
- **Part of the extra tax is only paid earlier:** if everything were sold on the last day, A would owe ₹63,118 more than B in final tax, which cuts B's shortfall to about ₹1.83 lakh.
- **Year by year is mixed:** B did better in 2022, 2024 and 2025, worse in 2020, 2021 and 2026. Production beat both in 2025 and 2026.
- **Falls:** worst again in the COVID crash (2020-02-20 to 2020-03-24), and 32.8% within 2025 (one run, DP ₹15.375).
- **A few stocks matter:** CUPID made 14.2% of the pre-tax gain and the top 10 about 53%.
- **April tax** pushed cash down to about −8.4% of the portfolio (2024).
- **Checks:** 145 sales a year against a rough 160 expected. A separate rewrite of the rules gave the same rankings, 1,008 sales and pre-tax ending value for one run. Version A and production were identical to the entry above.
- B was tested on data already used for A, so it is a second look at the same history, not fresh evidence.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION C vs. VERSION A (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version C`. One change from version A: hold 50 stocks, bought from the top 50 with portfolio value / 50 each. It still sells holdings ranked 51st or worse. Dates (2020-01-01 to 2026-12-11), stocks, costs, comparisons and pass mark are the same as the entries above.
- **Two starting amounts:** ₹2,00,000 and ₹10,00,000, because a fiftieth of ₹2,00,000 is only ₹4,000. Every comparison was run at both. The pass mark uses ₹2,00,000 only.
- **Random:** 100 new portfolios at each amount, matched to C's own sales and holdings at each refresh.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

**₹2,00,000**, median and range, after charges, tax and slippage:

| | Version A | Version C | Production | Random (100, matched to C) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹19,51,027 (₹18,96,052 to ₹19,80,420) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹6,72,608 (₹5,07,609 to ₹8,91,818) | ₹4,89,541 |
| CAGR | 43.5% (42.7% to 44.1%) | 39.5% (38.9% to 39.8%) | 28.0% (21.7% to 29.9%) | 19.4% (14.6% to 24.4%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −35.1% (−35.1% to −35.1%) | −29.2% (−40.1% to −27.4%) | −37.6% (−42.7% to −33.1%) | −38.3% |
| Sharpe | 1.24 (1.21 to 1.25) | 1.26 (1.24 to 1.26) | 0.95 (0.74 to 1.02) | 0.72 (0.51 to 0.94) | 0.48 |
| t score | 3.26 (3.20 to 3.29) | 3.31 (3.26 to 3.33) | 2.50 (1.94 to 2.68) | 1.90 (1.33 to 2.47) | 1.26 |
| Win rate | 46.3% (45.2% to 47.0%) | 49.4% (49.2% to 49.6%) | 38.7% (36.7% to 39.9%) | 55.0% (53.2% to 57.5%) | - |
| Trades per year | 96 (95 to 97) | 287 (286 to 289) | 70 (68 to 72) | 287 (286 to 289) | - |
| Average holding (days) | 73 (72 to 73) | 59 (59 to 59) | 46 (44 to 47) | 59 (59 to 59) | - |
| Charges | ₹77,796 (₹76,532 to ₹80,013) | ₹1,07,902 (₹1,07,763 to ₹1,08,618) | ₹52,681 (₹43,434 to ₹53,643) | ₹70,738 (₹62,514 to ₹80,979) | - |
| Slippage | ₹60,804 (₹59,647 to ₹63,015) | ₹69,644 (₹68,606 to ₹70,530) | ₹40,349 (₹32,447 to ₹41,900) | ₹36,072 (₹29,154 to ₹45,935) | - |
| Tax | ₹3,17,951 (₹3,07,575 to ₹3,32,613) | ₹2,69,355 (₹2,67,177 to ₹2,74,225) | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹98,839 (₹60,592 to ₹1,43,606) | - |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098) | ₹86,591 (₹83,750 to ₹87,688) | ₹28,237 (₹19,932 to ₹31,043) | ₹1,845 (₹0 to ₹7,575) | - |
| Average cash | 1.2% (1.1% to 1.3%) | 1.4% (1.4% to 1.4%) | 17.8% (17.7% to 18.7%) | 10.3% (9.3% to 11.5%) | 0.0% |
| 2020 | 39.4% (38.0% to 40.7%) | 21.1% (21.0% to 21.4%) | 3.8% (3.8% to 9.2%) | 20.1% (−2.0% to 37.3%) | 16.4% |
| 2021 | 129.0% (127.9% to 133.1%) | 97.9% (96.1% to 100.1%) | 59.5% (44.7% to 66.7%) | 45.3% (30.2% to 73.2%) | 30.2% |
| 2022 | 2.2% (−0.5% to 3.1%) | 17.0% (16.6% to 17.5%) | −1.5% (−10.6% to 4.1%) | 6.2% (−4.3% to 19.0%) | 3.0% |
| 2023 | 93.3% (91.5% to 97.0%) | 96.2% (95.5% to 96.7%) | 66.2% (53.2% to 69.1%) | 51.6% (36.1% to 70.3%) | 25.8% |
| 2024 | 48.3% (45.1% to 50.7%) | 54.8% (51.0% to 55.2%) | 26.6% (21.7% to 44.7%) | 20.5% (8.3% to 31.0%) | 15.2% |
| 2025 | −9.5% (−11.3% to −7.9%) | −7.0% (−7.1% to −6.9%) | 2.5% (−3.9% to 9.0%) | 1.0% (−10.6% to 8.7%) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9% to 41.4%) | 23.6% (23.4% to 23.7%) | 48.9% (44.5% to 52.9%) | −0.9% (−11.2% to 8.4%) | 1.5% |

**₹10,00,000**, median and range, after charges, tax and slippage:

| | Version A | Version C | Production | Random (100, matched to C) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹1,18,29,682 (₹1,14,01,046 to ₹1,29,76,257) | ₹98,24,285 (₹97,24,899 to ₹99,82,673) | ₹57,52,371 (₹51,04,929 to ₹67,77,725) | ₹34,53,061 (₹26,93,771 to ₹45,13,713) | ₹24,47,704 |
| CAGR | 43.4% (42.7% to 45.4%) | 39.6% (39.4% to 39.9%) | 29.1% (26.9% to 32.2%) | 19.8% (15.6% to 24.6%) | 14.0% |
| Max drawdown | −40.8% (−40.8% to −40.8%) | −38.0% (−38.0% to −38.0%) | −30.4% (−31.6% to −25.2%) | −40.4% (−45.9% to −35.4%) | −38.3% |
| Sharpe | 1.23 (1.21 to 1.27) | 1.25 (1.24 to 1.26) | 0.99 (0.91 to 1.09) | 0.72 (0.53 to 0.93) | 0.48 |
| t score | 3.24 (3.18 to 3.36) | 3.29 (3.27 to 3.31) | 2.60 (2.39 to 2.88) | 1.89 (1.40 to 2.44) | 1.26 |
| Win rate | 45.9% (45.6% to 46.3%) | 49.9% (49.7% to 50.1%) | 39.1% (38.0% to 40.7%) | 55.4% (52.7% to 57.7%) | - |
| Trades per year | 96 (96 to 97) | 281 (279 to 283) | 69 (68 to 70) | 281 (279 to 283) | - |
| Average holding (days) | 73 (72 to 73) | 59 (59 to 59) | 46 (45 to 46) | 60 (59 to 60) | - |
| Charges | ₹3,51,224 (₹3,41,779 to ₹3,67,068) | ₹4,21,384 (₹4,19,421 to ₹4,23,727) | ₹2,32,325 (₹2,18,163 to ₹2,75,836) | ₹2,36,223 (₹1,98,062 to ₹2,84,366) | - |
| Slippage | ₹3,06,468 (₹2,98,178 to ₹3,20,765) | ₹3,51,901 (₹3,50,561 to ₹3,53,436) | ₹2,02,409 (₹1,89,357 to ₹2,41,200) | ₹1,85,604 (₹1,51,067 to ₹2,29,378) | - |
| Tax | ₹16,05,198 (₹15,34,593 to ₹17,87,435) | ₹13,91,302 (₹13,84,218 to ₹14,41,044) | ₹9,33,610 (₹7,97,296 to ₹11,27,013) | ₹5,11,871 (₹3,39,196 to ₹7,33,766) | - |
| Extra tax if all sold at the end | ₹6,62,303 (₹6,38,740 to ₹7,33,975) | ₹4,37,899 (₹4,21,396 to ₹4,45,254) | ₹1,49,378 (₹1,32,987 to ₹1,67,898) | ₹11,715 (₹0 to ₹34,754) | - |
| Average cash | 1.0% (1.0% to 1.2%) | 0.9% (0.9% to 0.9%) | 17.7% (17.4% to 17.8%) | 7.9% (6.9% to 8.7%) | 0.0% |
| 2020 | 38.2% (38.1% to 39.5%) | 21.9% (21.8% to 22.3%) | 16.3% (8.3% to 20.3%) | 19.4% (4.1% to 37.3%) | 16.4% |
| 2021 | 132.0% (128.1% to 132.8%) | 101.9% (100.0% to 103.7%) | 39.4% (29.4% to 68.7%) | 48.6% (29.1% to 73.3%) | 30.2% |
| 2022 | 0.9% (−1.1% to 2.4%) | 15.6% (14.3% to 16.4%) | 0.9% (−3.2% to 4.1%) | 7.5% (−1.4% to 23.8%) | 3.0% |
| 2023 | 95.9% (93.4% to 98.6%) | 97.7% (97.1% to 98.3%) | 67.9% (60.8% to 77.5%) | 52.0% (34.5% to 66.4%) | 25.8% |
| 2024 | 47.8% (45.2% to 65.2%) | 51.5% (50.2% to 54.4%) | 30.5% (28.0% to 36.3%) | 20.1% (9.4% to 39.7%) | 15.2% |
| 2025 | −9.6% (−12.7% to −9.0%) | −6.8% (−7.5% to −6.7%) | 4.2% (1.9% to 6.3%) | 0.3% (−9.1% to 8.8%) | 6.7% |
| 2026 (to 11 Dec) | 39.6% (39.0% to 40.8%) | 23.6% (23.4% to 23.8%) | 49.9% (47.5% to 51.9%) | −0.1% (−8.2% to 9.8%) | 1.5% |

Without slippage (charges and tax still included), ₹2,00,000:

| | Version A | Version C | Production | Random (100, matched to C) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹20,80,649 (₹20,60,015 to ₹20,85,330) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹7,17,608 (₹5,25,962 to ₹9,85,140) | ₹4,89,541 |
| CAGR | 43.9% (43.2% to 44.7%) | 40.8% (40.6% to 40.8%) | 29.0% (26.4% to 32.2%) | 20.5% (15.2% to 26.2%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −35.0% (−35.0% to −35.0%) | −31.8% (−33.6% to −27.9%) | −37.6% (−42.7% to −33.0%) | −38.3% |
| Sharpe | 1.25 (1.23 to 1.27) | 1.30 (1.29 to 1.30) | 1.01 (0.89 to 1.10) | 0.78 (0.53 to 1.02) | 0.48 |
| t score | 3.28 (3.23 to 3.33) | 3.42 (3.40 to 3.43) | 2.65 (2.35 to 2.90) | 2.04 (1.38 to 2.70) | 1.26 |

Without slippage, ₹10,00,000:

| | Version A | Version C | Production | Random (100, matched to C) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹1,31,65,514 (₹1,22,68,023 to ₹1,43,90,788) | ₹1,06,01,226 (₹1,03,34,550 to ₹1,07,51,749) | ₹59,36,768 (₹52,44,759 to ₹75,27,455) | ₹37,43,238 (₹27,29,221 to ₹48,64,980) | ₹24,47,704 |
| CAGR | 45.7% (44.2% to 47.6%) | 41.2% (40.6% to 41.4%) | 29.7% (27.4% to 34.3%) | 21.3% (15.8% to 26.0%) | 14.0% |
| Max drawdown | −40.8% (−40.8% to −40.8%) | −37.9% (−37.9% to −37.9%) | −27.2% (−32.8% to −26.2%) | −40.3% (−45.8% to −35.3%) | −38.3% |
| Sharpe | 1.28 (1.25 to 1.33) | 1.29 (1.27 to 1.30) | 1.01 (0.93 to 1.17) | 0.79 (0.55 to 0.99) | 0.48 |
| t score | 3.39 (3.29 to 3.51) | 3.40 (3.36 to 3.43) | 2.67 (2.46 to 3.08) | 2.09 (1.45 to 2.60) | 1.26 |

**How often a stock was unaffordable** (medians, with slippage, over 83 refreshes):

| | A, ₹2,00,000 | C, ₹2,00,000 | A, ₹10,00,000 | C, ₹10,00,000 |
| :--- | :--- | :--- | :--- | :--- |
| One share cost more than the amount per stock | 1 time | **29 times (1% of tries)** | 0 | 6 times |
| Cash had run out | 440 times | 170 times | 568 times | 253 times |
| Buys made | 687 | 2,037 | 685 | 1,995 |
| Stocks held after a refresh, average | 19.8 | 47.6 | 19.8 | 46.9 |
| Average cash | 1.2% | 1.4% | 1.0% | 0.9% |

- **Few stocks were too dear, but this understates it.** Prices are adjusted for later splits and bonuses, so old prices look lower than what a buyer really paid. The amount per stock also grew with the portfolio, from ₹4,000 to about ₹39,000.
- **Starting today would be harder:** at the 2026-11-30 refresh, 9 of the top 50 cost more than ₹4,000 a share, against none at the first refresh.
- **Running out of cash was the bigger limit.** Winners are not trimmed, so some slots stayed empty. After the first miss, every lower-ranked stock tried that day also counts, so these are tries, not separate events.
- About 1 point of the average cash is January 2020, before the first refresh.

| Pass mark for C (medians, ₹2,00,000, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown at most 5 points worse than production | **Fail** (5.95 points worse) |

**Verdict: FAIL**, nothing adopted. It is the closest of the three versions, but the miss should not be read as nearly a pass:
- **The smaller fall at ₹2,00,000 is partly leftover cash.** Whole-share rounding left C with about 10% cash in February and March 2020, against 0.4% at ₹10,00,000. At ₹10,00,000 it fell 38.0%, 7.6 points worse than production.
- **t score:** 3.31 clears 3.29 by a hair at ₹2,00,000, and some of its 7 runs did not (3.26 to 3.33). It is the third version tried on the same history, and survivorship bias inflates it.
- **C ended below A in all 7 runs at both amounts:** ₹4,27,056 lower in the median at ₹2,00,000 and ₹20,05,397 lower at ₹10,00,000.
- **The cause is mostly not costs.** At ₹2,00,000 C paid ₹30,107 more in charges and ₹8,840 more in slippage, but ₹48,596 less tax. Without slippage it was still ₹3,42,475 behind. Spreading over 50 stocks dilutes the few big winners.
- **In return it was steadier:** a shallower worst fall than A and about the same Sharpe. It did better in 2022 to 2025, worse in 2020, 2021 and 2026. Production beat both in 2025 and 2026.
- **No buffer:** C buys and sells at the same rank 50, so it made 287 sales a year against 96 for A.
- **Falls:** worst again in the COVID crash (2020-02-20 to 2020-03-23), and 27.1% within 2025 (one run, DP ₹15.375).
- **One stock still matters:** CUPID made 12.9% of the pre-tax gain.
- **April tax** pushed cash down to about −7.6% of the portfolio (2024).
- **Checks:** a separate rewrite of the rules gave the same rankings, sales (2,013 and 1,971) and pre-tax ending values at both amounts, for one run each. Version A and production at ₹2,00,000 were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION D vs. VERSION A (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version D`. One change from version A: rank on the 12-month return alone, with the latest month included, instead of the average of the 1, 3, 6 and 12-month rankings. Dates (2020-01-01 to 2026-12-11), stocks, costs, comparisons and pass mark are the same as the entries above.
- **Related idea, already Rejected:** the 2026-12-19 study ranked the live strategy's breakouts by 12-month momentum (without the latest month). It won 2020–2024 but lost in 2025–2026. That is a different use of the signal, but D is not a new idea on this data.
- **Random:** 100 new portfolios matched to D's own sales and holdings at each refresh.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above. It may favour D most, because stocks often join the index after a strong year.

Median and range, after charges, tax and slippage:

| | Version A | Version D | Production | Random (100, matched to D) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹28,09,523 (₹28,02,415 to ₹37,41,471) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹10,23,383 (₹5,91,173 to ₹24,23,583) | ₹4,89,541 |
| CAGR | 43.5% (42.7% to 44.1%) | 47.1% (47.0% to 53.4%) | 28.0% (21.7% to 29.9%) | 26.9% (17.1% to 43.9%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −41.9% (−41.9% to −41.9%) | −29.2% (−40.1% to −27.4%) | −41.2% (−48.8% to −32.7%) | −38.3% |
| Sharpe | 1.24 (1.21 to 1.25) | 1.33 (1.33 to 1.49) | 0.95 (0.74 to 1.02) | 0.94 (0.59 to 1.47) | 0.48 |
| t score | 3.26 (3.20 to 3.29) | 3.52 (3.51 to 3.94) | 2.50 (1.94 to 2.68) | 2.49 (1.55 to 3.87) | 1.26 |
| Win rate | 46.3% (45.2% to 47.0%) | 56.1% (55.1% to 56.6%) | 38.7% (36.7% to 39.9%) | 60.6% (52.0% to 66.3%) | - |
| Trades per year | 96 (95 to 97) | 28 (28 to 29) | 70 (68 to 72) | 28 (28 to 29) | - |
| Average holding (days) | 73 (72 to 73) | 236 (232 to 237) | 46 (44 to 47) | 233 (219 to 240) | - |
| Charges | ₹77,796 (₹76,532 to ₹80,013) | ₹26,815 (₹26,510 to ₹27,056) | ₹52,681 (₹43,434 to ₹53,643) | ₹16,427 (₹11,773 to ₹28,080) | - |
| Slippage | ₹60,804 (₹59,647 to ₹63,015) | ₹21,439 (₹21,143 to ₹21,518) | ₹40,349 (₹32,447 to ₹41,900) | ₹12,067 (₹7,823 to ₹22,613) | - |
| Tax | ₹3,17,951 (₹3,07,575 to ₹3,32,613) | ₹1,41,114 (₹1,41,057 to ₹1,55,913) | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹77,221 (₹31,383 to ₹3,06,437) | - |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098) | ₹1,58,651 (₹1,57,762 to ₹2,70,198) | ₹28,237 (₹19,932 to ₹31,043) | ₹4,470 (₹0 to ₹1,76,493) | - |
| Average cash | 1.2% (1.1% to 1.3%) | 2.5% (2.4% to 2.5%) | 17.8% (17.7% to 18.7%) | 4.7% (3.1% to 7.3%) | 0.0% |
| 2020 | 39.4% (38.0% to 40.7%) | 57.3% (57.3% to 57.3%) | 3.8% (3.8% to 9.2%) | 21.9% (0.7% to 60.3%) | 16.4% |
| 2021 | 129.0% (127.9% to 133.1%) | 167.6% (167.6% to 167.6%) | 59.5% (44.7% to 66.7%) | 61.3% (26.8% to 290.7%) | 30.2% |
| 2022 | 2.2% (−0.5% to 3.1%) | −10.0% (−10.0% to −10.0%) | −1.5% (−10.6% to 4.1%) | 8.5% (−26.6% to 42.1%) | 3.0% |
| 2023 | 93.3% (91.5% to 97.0%) | 88.4% (88.4% to 90.0%) | 66.2% (53.2% to 69.1%) | 61.6% (35.1% to 110.8%) | 25.8% |
| 2024 | 48.3% (45.1% to 50.7%) | 61.4% (61.3% to 68.5%) | 26.6% (21.7% to 44.7%) | 31.9% (15.1% to 80.5%) | 15.2% |
| 2025 | −9.5% (−11.3% to −7.9%) | −14.5% (−14.5% to −7.1%) | 2.5% (−3.9% to 9.0%) | 1.3% (−11.1% to 36.8%) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9% to 41.4%) | 42.5% (42.3% to 74.1%) | 48.9% (44.5% to 52.9%) | 2.9% (−10.6% to 102.6%) | 1.5% |

Without slippage (charges and tax still included):

| | Version A | Version D | Production | Random (100, matched to D) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹26,03,600 (₹24,51,637 to ₹38,78,940) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹10,77,177 (₹5,46,603 to ₹22,50,886) | ₹4,89,541 |
| CAGR | 43.9% (43.2% to 44.7%) | 45.5% (44.2% to 54.2%) | 29.0% (26.4% to 32.2%) | 27.9% (15.8% to 42.4%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −41.9% (−41.9% to −41.9%) | −31.8% (−33.6% to −27.9%) | −41.1% (−53.1% to −32.7%) | −38.3% |
| Sharpe | 1.25 (1.23 to 1.27) | 1.28 (1.26 to 1.49) | 1.01 (0.89 to 1.10) | 0.98 (0.52 to 1.50) | 0.48 |
| t score | 3.28 (3.23 to 3.33) | 3.38 (3.32 to 3.93) | 2.65 (2.35 to 2.90) | 2.59 (1.37 to 3.96) | 1.26 |

**Holdings shared by A and D:** 7.7 of about 20 on average after each refresh (7.6 to 7.8 across the 7 runs).

| 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 8.8 | 7.6 | 6.2 | 7.2 | 7.6 | 7.4 | 8.5 |

They still move together: the daily returns have a correlation of 0.86 (one run, DP ₹15.375).

| Pass mark for D (medians, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown at most 5 points worse than production | **Fail** (12.7 points worse) |

**Verdict: FAIL**, nothing adopted. D ended above A in all 7 runs, with and without slippage, but it has the deepest worst fall of the four versions.
- **One stock decides the range.** On 2025-08-25 D bought CUPID, which has since risen about 13 times and is still held. Four runs had cash for about ₹29,500 of it and ended near ₹28 lakh; three had about ₹99,000 and ended near ₹37 lakh. CUPID was 13% of the pre-tax gain in the first group and 33% in the second. The only difference between runs is a DP charge change of under ₹1 per sale.
- **The top 10 stocks** made 64% to 72% of the pre-tax gain, more than in A.
- **t score:** 3.52 clears 3.29, and all 7 runs do. But 3 of the 100 random portfolios cleared it too, D is the fourth version tried on the same history, and survivorship bias inflates it.
- **Far less trading:** 28 sales a year against 96, because the 12-month return changes slowly. That saved ₹50,981 in charges, ₹39,365 in slippage and ₹1,76,837 in tax against A. About 14% of sales were held over 12 months and taxed at the lower long-term rate, against almost none in A.
- **Not deducted:** about ₹1,58,651 more tax if everything had been sold on the last day (A ₹1,32,671).
- **Year by year is mixed:** D did better in 2020, 2021, 2024 and 2026, worse in 2022, 2023 and 2025. Production beat it in 2022, 2025 and 2026.
- **Falls:** worst in the COVID crash (2020-02-20 to 2020-03-23), then 36.5% within 2022 and 34.3% within 2025 (one run, DP ₹15.375).
- **Less trading also helped random picks:** their median (₹10,23,383) is close to production's, and 41 of 100 ended above it.
- **Checks:** a separate rewrite of the rules gave the same rankings, 197 sales and pre-tax ending value for one run, and the shared holdings were recounted from the trade lists. Version A and production were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION E vs. VERSION C (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version E`. Same 50 stocks and ranking as version C, but 8% of the portfolio goes in each stock ranked 1-10 and 0.5% in each ranked 11-50. Every refresh resizes all holdings to these targets, selling before buying, in whole shares. Dates (2020-01-01 to 2026-12-11), stocks, costs, comparisons and pass mark are the same as the entries above.
- **Costs of resizing:** every trim and top-up pays charges and slippage. Trims are taxed on the oldest shares first, using each purchase's own date.
- **Below one share:** if a target is less than one share, the money stays in cash. A holding whose target falls that low is sold.
- **Trades:** one trade runs from a stock's first purchase until it is fully sold. Trims and top-ups are counted separately.
- **Random:** 100 portfolios at each amount, with random ranks and the same 8% / 0.5% split. Each month they copy how many stocks enter, leave and move between E's top 10 and the rest. Completely new ranks every month would have made them trade far more than E.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

**₹2,00,000**, median and range, after charges, tax and slippage:

| | Version C | Version E | Production | Random (100, matched to E) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹19,51,027 (₹18,96,052 to ₹19,80,420) | ₹14,71,281 (₹14,70,033 to ₹14,75,710) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹5,95,894 (₹3,50,259 to ₹10,29,532) | ₹4,89,541 |
| CAGR | 39.5% (38.9% to 39.8%) | 33.8% (33.8% to 33.9%) | 28.0% (21.7% to 29.9%) | 17.3% (8.5% to 27.0%) | 14.0% |
| Max drawdown | −35.1% (−35.1% to −35.1%) | −39.5% (−39.5% to −39.5%) | −29.2% (−40.1% to −27.4%) | −39.7% (−46.6% to −31.5%) | −38.3% |
| Sharpe | 1.26 (1.24 to 1.26) | 0.99 (0.99 to 0.99) | 0.95 (0.74 to 1.02) | 0.58 (0.20 to 0.97) | 0.48 |
| t score | 3.31 (3.26 to 3.33) | 2.61 (2.61 to 2.62) | 2.50 (1.94 to 2.68) | 1.53 (0.51 to 2.54) | 1.26 |
| Win rate | 49.4% (49.2% to 49.6%) | 44.7% (44.7% to 44.8%) | 38.7% (36.7% to 39.9%) | 52.8% (50.2% to 55.3%) | - |
| Trades per year | 287 (286 to 289) | 282 (281 to 282) | 70 (68 to 72) | 273 (255 to 283) | - |
| Average holding (days) | 59 (59 to 59) | 57 (57 to 57) | 46 (44 to 47) | 57 (56 to 58) | - |
| Charges | ₹1,07,902 (₹1,07,763 to ₹1,08,618) | ₹1,39,505 (₹1,38,848 to ₹1,40,483) | ₹52,681 (₹43,434 to ₹53,643) | ₹88,381 (₹67,416 to ₹1,16,485) | - |
| Slippage | ₹69,644 (₹68,606 to ₹70,530) | ₹86,784 (₹86,692 to ₹87,041) | ₹40,349 (₹32,447 to ₹41,900) | ₹46,052 (₹29,895 to ₹69,951) | - |
| Tax | ₹2,69,355 (₹2,67,177 to ₹2,74,225) | ₹2,47,107 (₹2,46,906 to ₹2,48,100) | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹84,115 (₹35,843 to ₹1,78,920) | - |
| Extra tax if all sold at the end | ₹86,591 (₹83,750 to ₹87,688) | ₹29,886 (₹29,846 to ₹29,922) | ₹28,237 (₹19,932 to ₹31,043) | ₹2,224 (₹0 to ₹10,282) | - |
| Average cash | 1.4% (1.4% to 1.4%) | 5.7% (5.7% to 5.7%) | 17.8% (17.7% to 18.7%) | 7.8% (5.9% to 9.9%) | 0.0% |
| 2020 | 21.1% (21.0% to 21.4%) | 16.2% (16.1% to 16.5%) | 3.8% (3.8% to 9.2%) | 19.9% (−12.8% to 75.2%) | 16.4% |
| 2021 | 97.9% (96.1% to 100.1%) | 85.6% (85.3% to 85.6%) | 59.5% (44.7% to 66.7%) | 42.4% (9.7% to 92.9%) | 30.2% |
| 2022 | 17.0% (16.6% to 17.5%) | 25.7% (25.6% to 25.7%) | −1.5% (−10.6% to 4.1%) | 4.1% (−16.1% to 34.4%) | 3.0% |
| 2023 | 96.2% (95.5% to 96.7%) | 102.6% (102.3% to 102.6%) | 66.2% (53.2% to 69.1%) | 47.9% (17.3% to 83.7%) | 25.8% |
| 2024 | 54.8% (51.0% to 55.2%) | 34.7% (34.6% to 34.7%) | 26.6% (21.7% to 44.7%) | 18.1% (−3.2% to 38.5%) | 15.2% |
| 2025 | −7.0% (−7.1% to −6.9%) | −11.0% (−11.1% to −11.0%) | 2.5% (−3.9% to 9.0%) | −0.4% (−14.4% to 17.3%) | 6.7% |
| 2026 (to 11 Dec) | 23.6% (23.4% to 23.7%) | 11.9% (11.9% to 12.0%) | 48.9% (44.5% to 52.9%) | −2.1% (−20.7% to 13.1%) | 1.5% |

**₹10,00,000**, median and range, after charges, tax and slippage:

| | Version C | Version E | Production | Random (100, matched to E) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹98,24,285 (₹97,24,899 to ₹99,82,673) | ₹82,76,259 (₹82,74,319 to ₹82,84,560) | ₹57,52,371 (₹51,04,929 to ₹67,77,725) | ₹33,44,577 (₹20,21,043 to ₹56,27,306) | ₹24,47,704 |
| CAGR | 39.6% (39.4% to 39.9%) | 36.1% (36.1% to 36.2%) | 29.1% (26.9% to 32.2%) | 19.3% (10.8% to 28.7%) | 14.0% |
| Max drawdown | −38.0% (−38.0% to −38.0%) | −41.6% (−41.6% to −41.6%) | −30.4% (−31.6% to −25.2%) | −41.5% (−48.0% to −33.7%) | −38.3% |
| Sharpe | 1.25 (1.24 to 1.26) | 1.03 (1.03 to 1.03) | 0.99 (0.91 to 1.09) | 0.64 (0.30 to 1.00) | 0.48 |
| t score | 3.29 (3.27 to 3.31) | 2.72 (2.72 to 2.72) | 2.60 (2.39 to 2.88) | 1.69 (0.78 to 2.65) | 1.26 |
| Win rate | 49.9% (49.7% to 50.1%) | 46.7% (46.7% to 46.7%) | 39.1% (38.0% to 40.7%) | 54.9% (52.9% to 57.1%) | - |
| Trades per year | 281 (279 to 283) | 305 (305 to 305) | 69 (68 to 70) | 303 (300 to 304) | - |
| Average holding (days) | 59 (59 to 59) | 58 (58 to 58) | 46 (45 to 46) | 58 (58 to 58) | - |
| Charges | ₹4,21,384 (₹4,19,421 to ₹4,23,727) | ₹5,96,125 (₹5,95,426 to ₹5,97,213) | ₹2,32,325 (₹2,18,163 to ₹2,75,836) | ₹3,36,256 (₹2,34,471 to ₹4,76,211) | - |
| Slippage | ₹3,51,901 (₹3,50,561 to ₹3,53,436) | ₹4,90,683 (₹4,90,587 to ₹4,91,174) | ₹2,02,409 (₹1,89,357 to ₹2,41,200) | ₹2,62,404 (₹1,72,687 to ₹3,87,980) | - |
| Tax | ₹13,91,302 (₹13,84,218 to ₹14,41,044) | ₹14,11,432 (₹14,11,190 to ₹14,12,797) | ₹9,33,610 (₹7,97,296 to ₹11,27,013) | ₹4,98,817 (₹2,37,140 to ₹9,96,309) | - |
| Extra tax if all sold at the end | ₹4,37,899 (₹4,21,396 to ₹4,45,254) | ₹1,77,132 (₹1,76,953 to ₹1,77,520) | ₹1,49,378 (₹1,32,987 to ₹1,67,898) | ₹14,751 (₹0 to ₹57,881) | - |
| Average cash | 0.9% (0.9% to 0.9%) | 1.8% (1.7% to 1.8%) | 17.7% (17.4% to 17.8%) | 2.4% (1.9% to 3.1%) | 0.0% |
| 2020 | 21.9% (21.8% to 22.3%) | 19.6% (19.5% to 19.7%) | 16.3% (8.3% to 20.3%) | 23.1% (−9.4% to 77.0%) | 16.4% |
| 2021 | 101.9% (100.0% to 103.7%) | 93.9% (93.8% to 93.9%) | 39.4% (29.4% to 68.7%) | 46.3% (13.3% to 99.5%) | 30.2% |
| 2022 | 15.6% (14.3% to 16.4%) | 26.9% (26.9% to 26.9%) | 0.9% (−3.2% to 4.1%) | 5.2% (−15.2% to 35.6%) | 3.0% |
| 2023 | 97.7% (97.1% to 98.3%) | 105.4% (105.4% to 105.4%) | 67.9% (60.8% to 77.5%) | 51.3% (21.1% to 89.0%) | 25.8% |
| 2024 | 51.5% (50.2% to 54.4%) | 36.9% (36.9% to 36.9%) | 30.5% (28.0% to 36.3%) | 19.8% (−1.8% to 40.5%) | 15.2% |
| 2025 | −6.8% (−7.5% to −6.7%) | −11.5% (−11.5% to −11.5%) | 4.2% (1.9% to 6.3%) | 0.4% (−13.8% to 18.0%) | 6.7% |
| 2026 (to 11 Dec) | 23.6% (23.4% to 23.8%) | 13.1% (13.0% to 13.1%) | 49.9% (47.5% to 51.9%) | −1.7% (−20.8% to 14.5%) | 1.5% |

Without slippage (charges and tax still included), ₹2,00,000:

| | Version C | Version E | Production | Random (100, matched to E) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹20,80,649 (₹20,60,015 to ₹20,85,330) | ₹16,24,070 (₹16,22,692 to ₹16,32,187) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹6,60,248 (₹3,84,447 to ₹11,34,471) | ₹4,89,541 |
| CAGR | 40.8% (40.6% to 40.8%) | 35.8% (35.8% to 35.9%) | 29.0% (26.4% to 32.2%) | 19.0% (10.0% to 28.8%) | 14.0% |
| Max drawdown | −35.0% (−35.0% to −35.0%) | −39.6% (−39.6% to −39.6%) | −31.8% (−33.6% to −27.9%) | −39.6% (−46.5% to −31.4%) | −38.3% |
| Sharpe | 1.30 (1.29 to 1.30) | 1.04 (1.04 to 1.05) | 1.01 (0.89 to 1.10) | 0.65 (0.26 to 1.03) | 0.48 |
| t score | 3.42 (3.40 to 3.43) | 2.75 (2.75 to 2.76) | 2.65 (2.35 to 2.90) | 1.72 (0.70 to 2.72) | 1.26 |

Without slippage, ₹10,00,000:

| | Version C | Version E | Production | Random (100, matched to E) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹1,06,01,226 (₹1,03,34,550 to ₹1,07,51,749) | ₹91,18,490 (₹91,11,047 to ₹91,26,569) | ₹59,36,768 (₹52,44,759 to ₹75,27,455) | ₹36,76,243 (₹22,15,718 to ₹62,07,500) | ₹24,47,704 |
| CAGR | 41.2% (40.6% to 41.4%) | 38.1% (38.1% to 38.1%) | 29.7% (27.4% to 34.3%) | 20.9% (12.3% to 30.5%) | 14.0% |
| Max drawdown | −37.9% (−37.9% to −37.9%) | −41.5% (−41.5% to −41.5%) | −27.2% (−32.8% to −26.2%) | −41.4% (−48.0% to −33.7%) | −38.3% |
| Sharpe | 1.29 (1.27 to 1.30) | 1.08 (1.08 to 1.08) | 1.01 (0.93 to 1.17) | 0.71 (0.36 to 1.07) | 0.48 |
| t score | 3.40 (3.36 to 3.43) | 2.85 (2.85 to 2.85) | 2.67 (2.46 to 3.08) | 1.87 (0.95 to 2.82) | 1.26 |

**What the resizing did** (version E medians, with slippage):

| | ₹2,00,000 | ₹10,00,000 |
| :--- | :--- | :--- |
| Full sales a year | 282 | 305 |
| Trims a year | 122 | 167 |
| Top-ups a year | 58 | 76 |
| Charges and slippage on trims and top-ups | ₹94,557 | ₹5,12,050 |
| Target was below one share | 408 times (10% of targets) | 21 times (1%) |
| Stocks held after a refresh, average | 45.1 | 49.7 |
| Top 10 as a share of the portfolio after a refresh | 79% | 80% |
| Holdings shared with version C, average | 43.3 | 46.7 |

| Pass mark for E (medians, ₹2,00,000, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown at most 5 points worse than production | **Fail** (10.4 points worse) |

**Verdict: FAIL**, nothing adopted. E is worse than C on return, worst fall, Sharpe and t score at both amounts.
- **E ended below C in all 7 runs at both amounts:** ₹4,79,746 lower in the median at ₹2,00,000 and ₹15,48,026 lower at ₹10,00,000.
- **The split itself hurt.** With no charges, slippage or tax at all, E still ended lower: ₹26,66,230 against ₹31,34,832 at ₹2,00,000, and ₹1,40,69,892 against ₹1,49,27,409 at ₹10,00,000 (one run each).
- **Costs added to it.** At ₹2,00,000 E paid ₹31,603 more in charges and ₹17,140 more in slippage than C, but ₹22,248 less tax. At ₹10,00,000 it paid ₹1,74,741, ₹1,38,783 and ₹20,131 more.
- **t score:** 2.61, below 3.29, so it could be luck. It is also the fifth version tried on the same history, and survivorship bias inflates it.
- **Low spread between runs is not extra proof.** Resizing every month pulls all 7 runs back to the same weights, so small cost changes matter little. The history is still a single one.
- **More depends on a few stocks:** the top 10 made 67% of the pre-tax gain against 39% for C, and CUPID alone 19.8% against 13.1% (one run, ₹2,00,000).
- **Year by year:** E beat C in 2022 and 2023 only. Production beat E in 2025 and 2026.
- **Falls:** worst in the COVID crash (2020-02-20 to 2020-03-24), and 32.6% within 2025 (one run, ₹2,00,000).
- **Small targets at ₹2,00,000:** 0.5% is only ₹1,000 at the start, so 10% of targets stayed in cash. Prices adjusted for later splits understate this.
- **April tax** pushed cash down to about −5.6% of the portfolio at ₹2,00,000 and −9.1% at ₹10,00,000 (2024, one run each). The next refresh sells to cover it. No interest is charged.
- **Checks:** a separate rewrite of the rules gave the same rankings, full sales (1,972 and 2,120), resizes (1,265 and 1,680) and pre-tax ending values at both amounts, for one run each. That rewrite has no tax; oldest-first tax is covered by a unit test. Version C and production were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSIONS A TO E: FINAL COMPARISON ON 2020–2024 (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --compare`. Same rules, costs and pass mark as the entries above, ₹2,00,000, 2020-01-01 to 2024-12-31, after charges, tax and 0.1% slippage per side. No later price is loaded, not even to choose the stocks, so 445 are used and the same 16 are left out as in the first entry. Version A is the main one; B to E are alternatives. Random picks are matched to each version's own trading.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

| Median (range) | A (main) | B | C | D | E | Production | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹18,46,372 (₹17,95,181 to ₹18,58,647) | ₹16,97,942 (₹16,73,042 to ₹17,02,990) | ₹15,91,256 (₹15,82,971 to ₹16,03,880) | ₹22,08,143 (₹22,07,490 to ₹23,29,209) | ₹14,42,235 (₹14,40,962 to ₹14,43,767) | ₹6,78,202 (₹6,04,504 to ₹7,47,035) | ₹4,52,122 |
| CAGR | 56.9% (56.0% to 57.1%) | 54.3% (53.8% to 54.4%) | 52.3% (52.1% to 52.5%) | 62.7% (62.7% to 64.5%) | 49.3% (49.2% to 49.3%) | 28.1% (25.1% to 30.6%) | 18.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −39.5% (−39.5% to −39.5%) | −35.1% (−35.1% to −35.1%) | −41.9% (−41.9% to −41.9%) | −39.5% (−39.5% to −39.5%) | −28.2% (−39.1% to −26.5%) | −38.3% |
| Sharpe | 1.53 (1.51 to 1.53) | 1.46 (1.45 to 1.47) | 1.57 (1.56 to 1.57) | 1.72 (1.72 to 1.77) | 1.37 (1.36 to 1.37) | 0.92 (0.81 to 1.02) | 0.65 |
| t score | 3.41 (3.37 to 3.42) | 3.27 (3.25 to 3.28) | 3.51 (3.49 to 3.52) | 3.85 (3.84 to 3.95) | 3.05 (3.05 to 3.05) | 2.06 (1.82 to 2.27) | 1.45 |
| Win rate | 46.3% (45.9% to 47.2%) | 54.5% (54.5% to 54.8%) | 51.7% (51.4% to 51.9%) | 60.9% (60.2% to 61.4%) | 46.6% (46.5% to 46.8%) | 39.3% (37.4% to 40.3%) | - |
| Trades per year | 96 (95 to 96) | 145 (145 to 145) | 277 (276 to 277) | 27 (26 to 27) | 271 (271 to 271) | 72 (70 to 75) | - |
| Average holding (days) | 72 (72 to 72) | 47 (47 to 47) | 60 (60 to 60) | 247 (246 to 248) | 57 (57 to 57) | 46 (44 to 47) | - |
| Charges | ₹43,040 (₹42,423 to ₹44,092) | ₹62,994 (₹62,614 to ₹63,421) | ₹59,235 (₹58,611 to ₹59,607) | ₹13,909 (₹13,780 to ₹13,956) | ₹82,025 (₹81,369 to ₹82,696) | ₹32,086 (₹29,466 to ₹33,059) | - |
| Slippage | ₹31,966 (₹31,626 to ₹32,955) | ₹46,781 (₹46,229 to ₹46,830) | ₹34,001 (₹33,910 to ₹34,123) | ₹10,671 (₹10,497 to ₹10,674) | ₹46,441 (₹46,372 to ₹46,498) | ₹24,085 (₹21,623 to ₹24,662) | - |
| Tax | ₹2,52,640 (₹2,45,261 to ₹2,55,745) | ₹2,60,626 (₹2,56,332 to ₹2,61,416) | ₹2,30,261 (₹2,23,642 to ₹2,32,383) | ₹1,56,696 (₹1,56,627 to ₹1,61,761) | ₹2,22,987 (₹2,22,753 to ₹2,23,340) | ₹91,041 (₹77,088 to ₹1,02,522) | - |
| Extra tax if all sold at the end | ₹67,147 (₹65,968 to ₹69,327) | ₹43,150 (₹42,497 to ₹43,447) | ₹47,081 (₹46,650 to ₹49,836) | ₹89,688 (₹89,650 to ₹1,04,581) | ₹26,010 (₹26,006 to ₹26,020) | ₹7,077 (₹5,397 to ₹7,700) | - |
| Average cash | 1.5% (1.4% to 1.6%) | 1.5% (1.4% to 1.5%) | 2.0% (2.0% to 2.0%) | 3.1% (3.0% to 3.2%) | 6.3% (6.2% to 6.3%) | 15.2% (15.0% to 16.3%) | 0.0% |
| 2020 | 40.5% (40.3% to 40.5%) | 35.3% (35.1% to 35.3%) | 21.1% (21.0% to 21.4%) | 57.3% (57.3% to 57.3%) | 16.2% (16.1% to 16.5%) | 3.8% (3.8% to 9.2%) | 16.4% |
| 2021 | 131.7% (131.2% to 135.9%) | 107.1% (104.3% to 107.1%) | 97.3% (95.8% to 98.3%) | 167.6% (167.6% to 167.6%) | 85.6% (85.4% to 85.7%) | 62.4% (46.8% to 70.2%) | 30.2% |
| 2022 | 2.4% (1.9% to 4.6%) | 5.4% (4.6% to 5.5%) | 16.4% (16.1% to 16.6%) | −10.0% (−10.0% to −10.0%) | 25.6% (25.5% to 25.6%) | −1.0% (−6.3% to 2.5%) | 3.0% |
| 2023 | 91.3% (91.1% to 95.4%) | 93.3% (93.1% to 93.3%) | 97.6% (96.9% to 97.9%) | 88.4% (88.4% to 90.0%) | 102.8% (102.7% to 102.9%) | 67.4% (57.5% to 70.0%) | 25.8% |
| 2024 | 41.4% (39.8% to 44.5%) | 49.2% (48.9% to 49.2%) | 45.6% (43.9% to 45.7%) | 54.6% (54.6% to 61.8%) | 31.3% (31.2% to 31.3%) | 24.2% (21.7% to 32.1%) | 15.2% |
| Its 100 random picks: ending value | ₹7,29,629 (₹4,93,861 to ₹13,55,570) | ₹6,82,730 (₹3,82,095 to ₹10,56,797) | ₹6,49,793 (₹5,10,339 to ₹8,55,669) | ₹9,08,968 (₹4,48,783 to ₹24,18,971) | ₹6,01,806 (₹3,44,997 to ₹9,72,802) | - | - |
| Its 100 random picks: max drawdown | −41.2% (−50.1% to −31.9%) | −38.1% (−43.7% to −31.6%) | −38.4% (−42.0% to −32.9%) | −41.1% (−48.9% to −34.4%) | −40.1% (−49.9% to −31.5%) | - | - |

| Pass mark (medians, after all costs) | A | B | C | D | E |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ends above the Nifty 500 | Pass | Pass | Pass | Pass | Pass |
| Ends above production | Pass | Pass | Pass | Pass | Pass |
| Beats at least 95% of random picks | Pass (100%) | Pass (100%) | Pass (100%) | Pass (99%) | Pass (100%) |
| Max drawdown at most 5 points worse than production (−28.2%) | **Fail** (12.4 worse) | **Fail** (11.3) | **Fail** (6.9) | **Fail** (13.7) | **Fail** (11.3) |
| t score against 3.29 (reported, not part of the pass mark) | 3.41 | 3.27, could be luck | 3.51 | 3.85 | 3.05, could be luck |

**Does the profit depend on one year or a few stocks?** Medians. Without the best year means the yearly return over the other four. Without the top 5 means each run is repeated with its own 5 most profitable stocks never bought, so the next ranked stocks take their place.

| | Best year | CAGR | Yearly return without it | Top 5 stocks' share of profit | Ending value without them | CAGR without them | Max drawdown without them |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| A | 2021 | 56.9% | 40.8% | 27% | ₹14,82,671 | 50.1% | −40.6% |
| B | 2021 | 54.3% | 42.4% | 32% | ₹14,58,984 | 49.6% | −39.5% |
| C | 2023 (2021 almost equal) | 52.3% | 41.6% | 19% | ₹14,54,339 | 49.5% | −35.1% |
| D | 2021 | 62.7% | 42.5% | 38% | ₹18,53,051 | 57.0% | −41.9% |
| E | 2023 | 49.3% | 37.3% | 31% | ₹11,31,624 | 42.1% | −39.5% |
| Production | 2023 | 28.1% | 20.5% | 38% | ₹5,12,144 | 21.0% | −30.1% |
| Nifty 500 | 2021 | 18.0% | 14.8% | - | - | - | - |

**Verdict: all five versions are Rejected.** Each made much more than production and the index, but each fell too far on the way.
- **The profit does not rest on one year or five stocks.** Every version stays ahead of production without either. 2021 and 2023 together still gave most of it, and removing the best stocks does not remove survivorship bias, because the replacements come from the same list.
- **The falls are the problem.** The worst was the COVID crash of February and March 2020 for all five. With no market filter or stop they stayed invested. In 2022 A fell another 34.0% and D 36.5% within the year (one run each).
- **C came closest,** but a smaller miss is still a miss, and some of its smaller fall at ₹2,00,000 comes from leftover cash (see its entry). D earned the most and had the deepest fall.
- **D's edge over random is weaker than its return suggests:** 11 of its 100 random portfolios had a t score of 3.29 or more, and 90 ended above production. Rarely trading helped them too.
- **Production's own fall varies** from −26.5% to −39.1% across its 7 runs. The pass mark uses the median, as fixed before any run.
- **No 2025–2026 test was run.** The rule was to stop if none passed. Version A's full-period run was repeated only to check the code change, and gave the recorded figures exactly. It is not unseen data: the full-period entries above already include those years for all five versions, and all five lost money in 2025.
- **Checks:** version A, production and its random picks match the first 2020–2024 entry exactly. The top 5 test was repeated separately for one run of each version.

**Update, 2026-12-22: the user dropped the drawdown limit** ("ignore the drawdown. i can afford the drawdown"). This was decided after seeing the results, so it is a change of the pass mark, not a pass under the original one.
- **On the other three parts, all five versions pass on 2020–2024.** B (t 3.27) and E (t 3.05) are below 3.29, so they could be luck.
- **Choice: version A**, by the rule fixed earlier: A if it passes. D is not chosen for its higher return.
- **Status: approved by the user and run once; result in the next entry.** Those years are already in the full-period entries, so a good result would be weak evidence. Nothing is adopted.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION A: ONE CHECK ON 2025–2026 (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version A --start 2025-01-01`. A fresh ₹2,00,000 on 2025-01-01, to 2026-12-11, with 23 refreshes. Rules, costs, comparisons and the 476 stocks are the same as the full-period entry; rankings still use earlier prices. Run once, nothing changed after seeing it.
- **Not unseen data:** the full-period entries already covered these years, so even a good result would have been weak evidence.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

Median, with the range in brackets, after charges, tax and slippage:

| | Version A | Production | Random (100, matched to A) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹3,04,285 (₹3,04,220 to ₹3,04,382) | **₹3,52,363** (₹3,35,476 to ₹3,55,972) | ₹2,22,226 (₹1,71,569 to ₹2,56,018) | ₹2,16,548 |
| CAGR | 24.5% (24.5% to 24.5%) | 34.4% (31.0% to 35.1%) | 5.7% (−7.7% to 13.8%) | 4.2% |
| Max drawdown | −16.4% (all runs) | −13.0% (−13.0% to −12.0%) | −17.1% (−27.1% to −11.9%) | −14.8% |
| Sharpe | 0.80 | 1.26 (1.23 to 1.29) | 0.04 (−0.73 to 0.48) | −0.09 |
| t score | 1.11 | 1.76 (1.71 to 1.80) | 0.06 (−1.02 to 0.67) | −0.13 |
| Win rate | 44.3% | 43.8% (39.2% to 43.9%) | 48.6% (39.5% to 56.8%) | - |
| Trades per year | 95 | 59 (58 to 62) | 95 | - |
| Average holding (days) | 67 | 48 (45 to 48) | 68 (65 to 70) | - |
| Charges | ₹7,128 | ₹7,160 | ₹7,200 | - |
| Slippage | ₹3,837 | ₹4,823 | ₹3,887 | - |
| Tax | ₹8,033 | ₹30,146 | ₹5,303 | - |
| Extra tax if all sold at the end | ₹15,997 | ₹8,706 | ₹292 | - |
| Average cash | 5.5% | 24.6% | 9.6% | 0% |
| 2025 | 7.6% | 19.0% | 8.4% | 6.7% |
| 2026 (to 11 Dec) | 41.4% | 48.1% | −0.2% | 1.5% |

Without slippage the medians were ₹3,08,497 for A, ₹3,56,226 for production and ₹2,25,133 for random.

| Pass mark (medians, after all costs) | Result |
| :--- | :--- |
| Ends above the Nifty 500 | Pass |
| Ends above production | **Fail** (₹48,078 lower, below in all 7 runs) |
| Beats at least 95% of random runs | Pass (100 of 100) |
| Max drawdown (limit dropped by the user, reported only) | 3.4 points worse than production |

**Verdict: FAIL, so version A stays Rejected.** This does not depend on the drawdown limit: production made more, with a smaller fall and more cash unused.
- **t score 1.11:** could be luck. Under two years is too short to reach 3.29 without an extreme result.
- **One stock carries it:** CUPID made 45% of A's pre-tax gain. With A's 5 best stocks never bought, it ended at ₹2,22,473 (one run each).
- **2025 differs from the full-period run** (+7.6% here, −9.5% there) because this one starts in cash until 2025-01-27 with no older holdings. From the end of 2024 the full run gained 24.6% in total, against 52.1% here, so the start date matters a lot.
- **The narrow range is not extra proof:** all 7 runs made nearly the same trades.
- **B to E were not run here,** because the rule allowed only the chosen version. Trying the others until one passes would make the result meaningless.
- **Checks:** a separate rewrite of the rules gave the same 185 sales and pre-tax ending value for one run, and the rankings equal those of the full-period run.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSIONS A TO E: ALL DATA IN ONE RUN, DRAWDOWN NOT JUDGED (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --compare --all-data`. The user asked to "ignore the year gap. test all data", so this is one unbroken run from 2020-01-01 to 2026-12-11. It starts once with ₹2,00,000 and reinvests all profits. Rules and costs are unchanged. These are the same results as the full-period entries above, now in one table; only the test without the best year and top 5 stocks is new.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

Medians after charges, tax and slippage, with the range in brackets for the main figures:

| | A (main) | B | C | D | E | Production | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹21,31,660 (₹21,12,893 to ₹21,73,569) | ₹19,51,027 (₹18,96,052 to ₹19,80,420) | ₹28,09,523 (₹28,02,415 to ₹37,41,471) | ₹14,71,281 (₹14,70,033 to ₹14,75,710) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹4,89,541 |
| CAGR | 43.5% (42.7% to 44.1%) | 41.3% (41.1% to 41.7%) | 39.5% (38.9% to 39.8%) | 47.1% (47.0% to 53.4%) | 33.8% (33.8% to 33.9%) | 28.0% (21.7% to 29.9%) | 14.0% |
| Max drawdown (reported only) | −40.6% (−40.6% to −40.6%) | −39.5% (−39.5% to −39.5%) | −35.1% (−35.1% to −35.1%) | −41.9% (−41.9% to −41.9%) | −39.5% (−39.5% to −39.5%) | −29.2% (−40.1% to −27.4%) | −38.3% |
| Sharpe | 1.24 | 1.18 | 1.26 | 1.33 | 0.99 | 0.95 | 0.48 |
| t score | 3.26 (3.20 to 3.29) | 3.11 (3.09 to 3.13) | 3.31 (3.26 to 3.33) | 3.52 (3.51 to 3.94) | 2.61 (2.61 to 2.62) | 2.50 (1.94 to 2.68) | 1.26 |
| 2020 | 39.4% | 35.7% | 21.1% | 57.3% | 16.2% | 3.8% | 16.4% |
| 2021 | 129.0% | 107.1% | 97.9% | 167.6% | 85.6% | 59.5% | 30.2% |
| 2022 | 2.2% | 5.3% | 17.0% | −10.0% | 25.7% | −1.5% | 3.0% |
| 2023 | 93.3% | 93.0% | 96.2% | 88.4% | 102.6% | 66.2% | 25.8% |
| 2024 | 48.3% | 58.0% | 54.8% | 61.4% | 34.7% | 26.6% | 15.2% |
| 2025 | −9.5% | −5.4% | −7.0% | −14.5% | −11.0% | 2.5% | 6.7% |
| 2026 (to 11 Dec) | 39.7% | 25.5% | 23.6% | 42.5% | 11.9% | 48.9% | 1.5% |
| Its 100 random picks: ending value | ₹7,53,656 | ₹7,44,719 | ₹6,72,608 | ₹10,23,383 | ₹5,95,894 | - | - |

| Pass mark, drawdown limit dropped by the user | A | B | C | D | E |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ends above the Nifty 500 | Pass | Pass | Pass | Pass | Pass |
| Ends above production | Pass | Pass | Pass | Pass | Pass |
| Beats at least 95% of random picks | Pass (100%) | Pass (100%) | Pass (100%) | Pass (100%) | Pass (100%) |
| t score against 3.29 (reported) | 3.26, could be luck | 3.11, could be luck | 3.31 | 3.52 | 2.61, could be luck |

| | Best year | Yearly return without it | Top 5 stocks' share of profit | Ending value without them | CAGR without them |
| :--- | :--- | :--- | :--- | :--- | :--- |
| A | 2021 | 31.5% | 40% | ₹16,62,900 | 36.2% |
| B | 2021 | 31.5% | 40% | ₹14,62,912 | 33.7% |
| C | 2021 | 30.5% | 27% | ₹15,06,975 | 34.3% |
| D | 2021 | 31.8% | 43% | ₹19,63,242 | 39.6% |
| E | 2023 | 24.0% | 49% | ₹10,08,318 | 26.6% |
| Production | 2023 | 21.5% | 29% | ₹8,96,847 | 24.5% |
| Nifty 500 | 2021 | 11.1% | - | - | - |

**Verdict: all five pass the changed pass mark, and version A is the choice** by the rule fixed earlier (A if it passes). Nothing is adopted.
- **It is a changed mark.** The drawdown limit was dropped after the results were seen. Under the original one all five are Rejected.
- **The lead was built in 2020–2024.** Production beat all five in 2025 and again in 2026, and beat A in the separate 2025–2026 check above.
- **A's t score is just under 3.29,** so it could be luck. C and D clear it, but they are among five versions tried on the same history, and survivorship bias inflates them all.
- **Not one year or five stocks:** every version stays ahead of production without either. CUPID was the most profitable stock in every version.
- **No unseen data is left.** Only new months, followed on paper, could test this properly.
- **Checks:** every version, its random picks and production match the earlier full-period files.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION F: MARKET FILTER ON VERSION A (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version F`. One change from version A: when the Nifty 500 closed below its 200-day average on the previous trading day, that monthly check buys nothing. It still sells holdings ranked 51st or worse. Dates (2020-01-01 to 2026-12-11), stocks, costs and comparisons are the same as the entries above.
- **Aim, fixed before running:** a worst fall at least 10 points smaller than A's, while still ending above production. Only this one filter was tried.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

After charges, tax and slippage:

| Median (range) | Version A | Version F | Production | Random (100, matched to F) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹16,13,791 (₹15,81,385 to ₹17,81,995) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹4,55,624 (₹3,00,322 to ₹6,96,263) | ₹4,89,541 |
| CAGR | 43.5% (42.7% to 44.1%) | 35.6% (35.2% to 37.6%) | 28.0% (21.7% to 29.9%) | 12.8% (6.1% to 20.0%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −40.6% (−40.6% to −40.6%) | −29.2% (−40.1% to −27.4%) | −40.4% (−48.4% to −33.4%) | −38.3% |
| Sharpe | 1.24 (1.21 to 1.25) | 1.09 (1.08 to 1.14) | 0.95 (0.74 to 1.02) | 0.40 (0.07 to 0.74) | 0.48 |
| t score | 3.26 (3.20 to 3.29) | 2.87 (2.83 to 3.01) | 2.50 (1.94 to 2.68) | 1.06 (0.19 to 1.94) | 1.26 |
| Win rate | 46.3% (45.2% to 47.0%) | 44.6% (44.2% to 45.1%) | 38.7% (36.7% to 39.9%) | 52.8% (48.3% to 58.5%) | - |
| Trades per year | 96 (95 to 97) | 79 (79 to 80) | 70 (68 to 72) | 79 (79 to 80) | - |
| Average holding (days) | 73 (72 to 73) | 74 (74 to 75) | 46 (44 to 47) | 75 (74 to 75) | - |
| Charges | ₹77,796 (₹76,532 to ₹80,013) | ₹52,951 (₹52,173 to ₹55,628) | ₹52,681 (₹43,434 to ₹53,643) | ₹30,478 (₹24,073 to ₹37,521) | - |
| Slippage | ₹60,804 (₹59,647 to ₹63,015) | ₹39,909 (₹39,292 to ₹42,521) | ₹40,349 (₹32,447 to ₹41,900) | ₹19,826 (₹14,134 to ₹26,029) | - |
| Tax | ₹3,17,951 (₹3,07,575 to ₹3,32,613) | ₹2,30,941 (₹2,25,000 to ₹2,59,196) | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹58,274 (₹25,725 to ₹1,02,402) | - |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098) | ₹61,573 (₹60,791 to ₹68,311) | ₹28,237 (₹19,932 to ₹31,043) | ₹0 (₹0 to ₹5,167) | - |
| Average cash | 1.2% (1.1% to 1.3%) | 15.2% (14.9% to 15.3%) | 17.8% (17.7% to 18.7%) | 19.2% (18.0% to 20.6%) | 0.0% |
| 2020 | 39.4% (38.0% to 40.7%) | 33.3% (32.6% to 33.4%) | 3.8% (3.8% to 9.2%) | 0.3% (−25.3% to 27.5%) | 16.4% |
| 2021 | 129.0% (127.9% to 133.1%) | 123.8% (120.7% to 125.4%) | 59.5% (44.7% to 66.7%) | 55.5% (20.0% to 107.4%) | 30.2% |
| 2022 | 2.2% (−0.5% to 3.1%) | −7.7% (−9.3% to −5.4%) | −1.5% (−10.6% to 4.1%) | −0.8% (−15.1% to 20.2%) | 3.0% |
| 2023 | 93.3% (91.5% to 97.0%) | 77.7% (77.3% to 80.7%) | 66.2% (53.2% to 69.1%) | 40.2% (19.5% to 64.1%) | 25.8% |
| 2024 | 48.3% (45.1% to 50.7%) | 47.2% (47.0% to 58.3%) | 26.6% (21.7% to 44.7%) | 24.6% (1.8% to 55.6%) | 15.2% |
| 2025 | −9.5% (−11.3% to −7.9%) | −8.1% (−9.8% to −6.5%) | 2.5% (−3.9% to 9.0%) | −7.0% (−21.2% to 3.1%) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9% to 41.4%) | 22.0% (21.4% to 23.5%) | 48.9% (44.5% to 52.9%) | −7.7% (−19.0% to 16.6%) | 1.5% |

Without slippage (charges and tax still included):

| Median (range) | Version A | Version F | Production | Random (100, matched to F) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹17,09,124 (₹15,95,422 to ₹18,54,034) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹4,82,344 (₹3,14,322 to ₹8,16,529) | ₹4,89,541 |
| CAGR | 43.9% (43.2% to 44.7%) | 36.8% (35.4% to 38.4%) | 29.0% (26.4% to 32.2%) | 13.7% (6.8% to 22.8%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −40.6% (−40.6% to −40.6%) | −31.8% (−33.6% to −27.9%) | −40.3% (−48.3% to −33.2%) | −38.3% |
| Sharpe | 1.25 (1.23 to 1.27) | 1.12 (1.08 to 1.17) | 1.01 (0.89 to 1.10) | 0.45 (0.11 to 0.87) | 0.48 |
| t score | 3.28 (3.23 to 3.33) | 2.95 (2.85 to 3.08) | 2.65 (2.35 to 2.90) | 1.20 (0.29 to 2.28) | 1.26 |

| Aim (medians, after all costs) | Result |
| :--- | :--- |
| Worst fall at least 10 points smaller than A's | **Fail** (no change) |
| Ends above production | Pass |

**Verdict: Rejected.** The filter did not reduce the worst fall and cost ₹7,64,292 of ending value. F ended below A in all 7 runs, with and without slippage.
- **Too late for the crash:** the worst fall ran from 2020-02-20 to 2020-03-24. The index was still above its average at the check on 2020-02-24, and the first blocked check was 2020-03-30, after the low.
- **It stops buying but does not sell strong holdings,** so the portfolio stays mostly invested while prices fall.
- **Falls within each year** (one run, DP ₹15.375): 2022 was unchanged (34.6% against 34.7%). 2025 improved (24.0% against 33.2%).
- **It missed recoveries:** buying was blocked at 22 of 83 checks, and average cash rose from 1.2% to 15.2%. F did worse than A in every year except 2025.
- **t score 2.87:** below 3.29, so it could be luck.
- **Checks:** a separate rewrite of the rules gave the same 550 sales, 22 blocked checks and pre-tax ending value for one run. Version A and production were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION G: 25% KEPT IN CASH (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version G`. One change from version A: at each monthly check a quarter of the portfolio's value cannot be used for buying, and each new stock gets 75% of the portfolio / 20. Nothing is sold just to refill the cash; normal sales refill it. Cash earns no interest. Dates (2020-01-01 to 2026-12-11), stocks, costs and comparisons are the same as the entries above.
- **Aim, fixed before running:** a worst fall at least 10 points smaller than A's, while still ending above production. Only 25% was tried.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

After charges, tax and slippage:

| Median (range) | Version A | Version G | Production | Random (100, matched to G) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹12,82,608 (₹12,42,765 to ₹13,11,283) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹5,78,682 (₹3,82,943 to ₹7,72,145) | ₹4,89,541 |
| CAGR | 43.5% (42.7% to 44.1%) | 31.2% (30.6% to 31.6%) | 28.0% (21.7% to 29.9%) | 16.8% (9.9% to 21.8%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −30.3% (−30.3% to −30.3%) | −29.2% (−40.1% to −27.4%) | −30.2% (−36.3% to −24.8%) | −38.3% |
| Sharpe | 1.24 (1.21 to 1.25) | 1.13 (1.11 to 1.14) | 0.95 (0.74 to 1.02) | 0.68 (0.29 to 0.96) | 0.48 |
| t score | 3.26 (3.20 to 3.29) | 2.97 (2.92 to 3.01) | 2.50 (1.94 to 2.68) | 1.80 (0.76 to 2.52) | 1.26 |
| Win rate | 46.3% (45.2% to 47.0%) | 45.8% (45.7% to 46.6%) | 38.7% (36.7% to 39.9%) | 55.8% (51.1% to 59.6%) | - |
| Trades per year | 96 (95 to 97) | 96 (95 to 96) | 70 (68 to 72) | 96 (95 to 96) | - |
| Average holding (days) | 73 (72 to 73) | 73 (72 to 73) | 46 (44 to 47) | 73 (72 to 74) | - |
| Charges | ₹77,796 (₹76,532 to ₹80,013) | ₹42,737 (₹41,846 to ₹43,398) | ₹52,681 (₹43,434 to ₹53,643) | ₹32,556 (₹27,924 to ₹39,410) | - |
| Slippage | ₹60,804 (₹59,647 to ₹63,015) | ₹29,309 (₹28,631 to ₹29,748) | ₹40,349 (₹32,447 to ₹41,900) | ₹20,095 (₹15,958 to ₹26,052) | - |
| Tax | ₹3,17,951 (₹3,07,575 to ₹3,32,613) | ₹1,65,033 (₹1,57,785 to ₹1,72,156) | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹74,413 (₹40,868 to ₹1,11,937) | - |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098) | ₹55,238 (₹52,948 to ₹58,845) | ₹28,237 (₹19,932 to ₹31,043) | ₹1,335 (₹0 to ₹7,870) | - |
| Average cash | 1.2% (1.1% to 1.3%) | 25.6% (25.6% to 25.7%) | 17.8% (17.7% to 18.7%) | 28.4% (27.5% to 29.6%) | 0.0% |
| 2020 | 39.4% (38.0% to 40.7%) | 29.5% (29.5% to 29.5%) | 3.8% (3.8% to 9.2%) | 16.9% (3.1% to 41.2%) | 16.4% |
| 2021 | 129.0% (127.9% to 133.1%) | 87.0% (85.1% to 87.0%) | 59.5% (44.7% to 66.7%) | 36.7% (15.8% to 76.4%) | 30.2% |
| 2022 | 2.2% (−0.5% to 3.1%) | 1.0% (−0.9% to 1.0%) | −1.5% (−10.6% to 4.1%) | 5.9% (−6.0% to 25.1%) | 3.0% |
| 2023 | 93.3% (91.5% to 97.0%) | 64.8% (64.2% to 66.4%) | 66.2% (53.2% to 69.1%) | 38.7% (19.7% to 56.9%) | 25.8% |
| 2024 | 48.3% (45.1% to 50.7%) | 32.4% (29.5% to 33.4%) | 26.6% (21.7% to 44.7%) | 15.9% (0.6% to 41.3%) | 15.2% |
| 2025 | −9.5% (−11.3% to −7.9%) | −5.7% (−6.4% to −4.9%) | 2.5% (−3.9% to 9.0%) | 0.4% (−8.1% to 17.6%) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9% to 41.4%) | 27.6% (26.8% to 29.9%) | 48.9% (44.5% to 52.9%) | −0.2% (−9.6% to 12.3%) | 1.5% |

Without slippage (charges and tax still included):

| Median (range) | Version A | Version G | Production | Random (100, matched to G) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹13,05,847 (₹12,93,530 to ₹13,45,518) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹5,77,524 (₹3,47,525 to ₹8,53,018) | ₹4,89,541 |
| CAGR | 43.9% (43.2% to 44.7%) | 31.5% (31.3% to 32.1%) | 29.0% (26.4% to 32.2%) | 16.7% (8.4% to 23.6%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −30.6% (−30.6% to −30.6%) | −31.8% (−33.6% to −27.9%) | −30.1% (−36.4% to −25.0%) | −38.3% |
| Sharpe | 1.25 (1.23 to 1.27) | 1.14 (1.14 to 1.16) | 1.01 (0.89 to 1.10) | 0.68 (0.19 to 1.02) | 0.48 |
| t score | 3.28 (3.23 to 3.33) | 3.01 (2.99 to 3.06) | 2.65 (2.35 to 2.90) | 1.80 (0.51 to 2.69) | 1.26 |

| Check (medians, after all costs) | Result |
| :--- | :--- |
| Aim: worst fall at least 10 points smaller than A's | Met (10.3 points) |
| Original pass mark: ends above the Nifty 500 | Pass |
| Original pass mark: ends above production | Pass |
| Original pass mark: beats at least 95% of random runs | Pass (100 of 100) |
| Original pass mark: worst fall at most 5 points worse than production | Pass (1.2 points worse) |

**Verdict: passes, including the original drawdown limit.** It is the first version to do so. Nothing is adopted.
- **The price is high:** ₹10,95,475 less than A in the median, which is 31.2% a year instead of 43.5%.
- **The smaller fall comes from the cash, not from better stocks.** Its random picks, which hold about the same cash, also fell about 30%.
- **It helped in every year:** falls within the year were 30.3% against 40.6% in 2020, 27.9% against 34.7% in 2022, and 24.9% against 33.2% in 2025 (one run, DP ₹15.375).
- **The lead over production is small:** G's lowest run (₹12,42,765) ended just above production's highest (₹11,97,696). Production was better in 2023, 2025 and 2026.
- **t score 2.97:** below 3.29, so it could be luck. It is also the seventh version tried on the same history.
- **April tax is covered:** cash never fell below about 18% of the portfolio (one run), while A's goes below zero.
- **Setting ₹50,000 aside once instead,** with ₹1,50,000 in version A and no refilling: median ₹18,15,984, 38.0% a year, worst fall 32.0%. That fall looks good mainly because the 2020 crash came early. The cash shrinks to about 3% of the total by the end, so later falls are barely reduced (31.7% within 2025 against 33.2% for A).
- **Checks:** a separate rewrite of the rules gave the same 664 sales and pre-tax ending value for one run. Version A and production were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO: HALF IN VERSION A, HALF IN THE LIVE STRATEGY (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --split`. ₹1,00,000 in version A and ₹1,00,000 in the live strategy, 2020-01-01 to 2026-12-11. Rules, stocks and costs of both are the same as in the entries above.
- **Half and half (the main test):** two separate pots that never exchange money. Each pays its own tax, so a loss in one does not reduce the other's tax.
- **Reset every January:** the two are put back to equal size at each year start. This is an estimate from the daily returns, without the charges and tax of moving money.
- **Random:** version A's pot is replaced with its matched random picks; the other half stays in the live strategy.
- **Aim, fixed before running:** a worst fall at least 10 points smaller than A's, while still ending above production. Only an equal split was tried.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

After charges, tax and slippage:

| Median (range) | Version A | Production | Half and half | Reset every January (estimate) | Half random, half production (100) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹17,34,051 (₹16,79,954 to ₹19,35,504) | ₹16,92,250 (₹16,30,012 to ₹18,50,298) | ₹9,39,883 (₹8,06,985 to ₹11,72,803) | ₹4,89,541 |
| CAGR | 43.5% (42.7% to 44.1%) | 28.0% (21.7% to 29.9%) | 37.1% (36.4% to 39.3%) | 36.6% (35.8% to 38.4%) | 25.3% (22.6% to 29.5%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −29.2% (−40.1% to −27.4%) | −28.6% (−30.3% to −27.8%) | −26.4% (−28.5% to −26.3%) | −27.1% (−31.9% to −23.2%) | −38.3% |
| Sharpe | 1.24 (1.21 to 1.25) | 0.95 (0.74 to 1.02) | 1.23 (1.20 to 1.29) | 1.26 (1.23 to 1.32) | 1.00 (0.86 to 1.17) | 0.48 |
| t score | 3.26 (3.20 to 3.29) | 2.50 (1.94 to 2.68) | 3.24 (3.17 to 3.40) | 3.32 (3.24 to 3.48) | 2.63 (2.28 to 3.09) | 1.26 |
| Win rate | 46.3% (45.2% to 47.0%) | 38.7% (36.7% to 39.9%) | 43.1% (42.6% to 43.5%) | - | 48.6% (46.1% to 50.7%) | - |
| Trades per year | 96 (95 to 97) | 70 (68 to 72) | 166 (164 to 167) | - | 166 (164 to 167) | - |
| Average holding (days) | 73 (72 to 73) | 46 (44 to 47) | 62 (61 to 62) | - | 62 (61 to 62) | - |
| Charges | ₹77,796 (₹76,532 to ₹80,013) | ₹52,681 (₹43,434 to ₹53,643) | ₹73,845 (₹72,165 to ₹77,225) | - | ₹57,902 (₹53,038 to ₹65,403) | - |
| Slippage | ₹60,804 (₹59,647 to ₹63,015) | ₹40,349 (₹32,447 to ₹41,900) | ₹50,437 (₹48,972 to ₹53,180) | - | ₹36,056 (₹31,725 to ₹43,201) | - |
| Tax | ₹3,17,951 (₹3,07,575 to ₹3,32,613) | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹2,49,701 (₹2,40,800 to ₹2,78,619) | - | ₹1,47,134 (₹1,16,168 to ₹1,93,745) | - |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098) | ₹28,237 (₹19,932 to ₹31,043) | ₹79,287 (₹76,021 to ₹93,848) | - | ₹15,965 (₹14,023 to ₹21,695) | - |
| Average cash | 1.2% (1.1% to 1.3%) | 17.8% (17.7% to 18.7%) | 7.4% (6.9% to 7.5%) | - | 12.0% (10.4% to 14.0%) | 0.0% |
| 2020 | 39.4% (38.0% to 40.7%) | 3.8% (3.8% to 9.2%) | 22.7% (22.0% to 24.2%) | 22.7% (22.0% to 24.2%) | 14.2% (1.4% to 31.4%) | 16.4% |
| 2021 | 129.0% (127.9% to 133.1%) | 59.5% (44.7% to 66.7%) | 99.3% (95.3% to 101.4%) | 95.3% (91.0% to 97.6%) | 54.5% (41.5% to 87.9%) | 30.2% |
| 2022 | 2.2% (−0.5% to 3.1%) | −1.5% (−10.6% to 4.1%) | 0.4% (−1.3% to 2.6%) | −0.3% (−2.4% to 2.2%) | 1.9% (−7.9% to 19.6%) | 3.0% |
| 2023 | 93.3% (91.5% to 97.0%) | 66.2% (53.2% to 69.1%) | 86.3% (77.8% to 89.1%) | 80.2% (71.1% to 86.7%) | 60.1% (43.2% to 77.7%) | 25.8% |
| 2024 | 48.3% (45.1% to 50.7%) | 26.6% (21.7% to 44.7%) | 42.2% (39.4% to 52.0%) | 39.2% (34.5% to 46.7%) | 25.8% (15.3% to 44.5%) | 15.2% |
| 2025 | −9.5% (−11.3% to −7.9%) | 2.5% (−3.9% to 9.0%) | −6.9% (−7.4% to −4.4%) | −3.1% (−4.2% to −0.3%) | 2.6% (−5.4% to 15.7%) | 6.7% |
| 2026 (to 11 Dec) | 39.7% (38.9% to 41.4%) | 48.9% (44.5% to 52.9%) | 43.3% (41.1% to 44.2%) | 45.3% (43.2% to 46.0%) | 26.2% (13.1% to 38.8%) | 1.5% |

Without slippage (charges and tax still included):

| Median (range) | Version A | Production | Half and half | Reset every January (estimate) | Half random, half production (100) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹18,44,650 (₹17,96,902 to ₹19,34,059) | ₹17,96,078 (₹17,46,669 to ₹18,56,544) | ₹9,95,896 (₹8,57,950 to ₹12,90,412) | ₹4,89,541 |
| CAGR | 43.9% (43.2% to 44.7%) | 29.0% (26.4% to 32.2%) | 38.3% (37.8% to 39.3%) | 37.8% (37.2% to 38.4%) | 26.4% (23.7% to 31.3%) | 14.0% |
| Max drawdown | −40.6% (−40.6% to −40.6%) | −31.8% (−33.6% to −27.9%) | −29.3% (−30.7% to −27.9%) | −26.6% (−28.9% to −26.5%) | −27.1% (−34.5% to −23.2%) | −38.3% |
| Sharpe | 1.25 (1.23 to 1.27) | 1.01 (0.89 to 1.10) | 1.26 (1.25 to 1.28) | 1.29 (1.28 to 1.31) | 1.04 (0.92 to 1.23) | 0.48 |
| t score | 3.28 (3.23 to 3.33) | 2.65 (2.35 to 2.90) | 3.33 (3.30 to 3.37) | 3.40 (3.36 to 3.44) | 2.74 (2.42 to 3.25) | 1.26 |

| Check (medians, after all costs) | Half and half | Reset every January |
| :--- | :--- | :--- |
| Aim: worst fall at least 10 points smaller than A's | Met (12.1 points) | Met (14.2 points) |
| Ends above the Nifty 500 | Pass | Pass |
| Ends above production | Pass | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) | Pass (100 of 100) |
| Worst fall at most 5 points worse than production | Pass (0.6 points better) | Pass (2.7 points better) |

**Verdict: passes, including the original drawdown limit.** Nothing is adopted.
- **Better than keeping 25% in cash (version G):** ₹17,34,051 against ₹12,82,608, with a slightly smaller worst fall (28.6% against 30.3%).
- **Why the fall is smaller:** the two are often hurt at different times. In 2020 A's half fell 39.9% while the live half fell 17.4%, because the live strategy has stops and stops buying in weak markets. Their daily returns have a correlation of 0.59.
- **The smaller fall comes from the live strategy's half, not from A:** half random picks and half live strategy also fell only about 27%.
- **The pots drift apart:** A's pot grew to 67% of the money by the end. Without a reset, later falls look more like A's: 26.6% within 2025 against 22.5% with the reset (one run, DP ₹15.375).
- **t score:** 3.24 for half and half, just below 3.29, so it could be luck. The reset estimate is 3.32. This is the eighth idea tried on the same history, and survivorship bias inflates both halves.
- **Recent years:** production alone was better in 2025 (+2.5% against −6.9%) and 2026.
- **Both halves can own the same stock,** which this test does not limit.
- **Checks:** a separate script that adds the two pots, and one that resets them day by day, gave the same ending values for one run. Version A and production were identical to the entries above.

---

### 🔬 HALF IN VERSION A, HALF IN THE LIVE STRATEGY, NO SHARED STOCKS (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --split --unique`. The same test as the entry above, with one new rule asked for by the user, because both pots would sit in one real account: **a stock can be in only one pot.** In the first test the pots shared 2.5 stocks a day on average, out of about 9 held by the live pot (one run, DP ₹15.375).
- **First to own it keeps it.** While one pot holds a stock the other cannot buy it. After it is sold, either can.
- **The blocked pot takes its next choice:** version A the next rank, down to 50, and the live strategy its next breakout.
- **Both want it at the same open:** the live strategy goes first.
- **Random:** version A's pot is replaced with random picks matched to it, under the same rule. Each needs its own full live backtest, so random was run with slippage only.
- **Aim, fixed before running:** as above.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used, as in the entries above.

After charges, tax and slippage:

| Median (range) | Half and half, shared stocks allowed | **Half and half, no shared stocks** | No shared stocks, reset every January (estimate) | Production | Half random, half production, no shared stocks (100) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹17,34,051 (₹16,79,954 to ₹19,35,504) | ₹16,30,899 (₹14,98,597 to ₹17,14,648) | ₹13,76,822 (₹13,02,187 to ₹14,36,207) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹8,88,468 (₹6,39,129 to ₹13,03,767) | ₹4,89,541 |
| CAGR | 37.1% (36.4% to 39.3%) | 35.9% (34.2% to 36.8%) | 32.5% (31.5% to 33.4%) | 28.0% (21.7% to 29.9%) | 24.3% (18.5% to 31.5%) | 14.0% |
| Max drawdown | −28.6% (−30.3% to −27.8%) | −30.3% (−30.7% to −28.5%) | −26.4% (−27.8% to −26.4%) | −29.2% (−40.1% to −27.4%) | −27.2% (−34.4% to −23.2%) | −38.3% |
| Sharpe | 1.23 (1.20 to 1.29) | 1.18 (1.12 to 1.22) | 1.17 (1.12 to 1.21) | 0.95 (0.74 to 1.02) | 0.96 (0.69 to 1.27) | 0.48 |
| t score | 3.24 (3.17 to 3.40) | 3.11 (2.96 to 3.21) | 3.08 (2.96 to 3.19) | 2.50 (1.94 to 2.68) | 2.53 (1.83 to 3.34) | 1.26 |
| Win rate | 43.1% (42.6% to 43.5%) | 42.5% (41.9% to 42.9%) | - | 38.7% (36.7% to 39.9%) | 48.1% (44.6% to 51.2%) | - |
| Trades per year | 166 (164 to 167) | 165 (164 to 167) | - | 70 (68 to 72) | 167 (162 to 170) | - |
| Average holding (days) | 62 (61 to 62) | 61 (61 to 61) | - | 46 (44 to 47) | 61 (60 to 63) | - |
| Charges | ₹73,845 (₹72,165 to ₹77,225) | ₹68,159 (₹66,664 to ₹69,463) | - | ₹52,681 (₹43,434 to ₹53,643) | ₹57,460 (₹48,850 to ₹65,787) | - |
| Slippage | ₹50,437 (₹48,972 to ₹53,180) | ₹45,639 (₹43,679 to ₹46,712) | - | ₹40,349 (₹32,447 to ₹41,900) | ₹35,432 (₹27,463 to ₹43,254) | - |
| Tax | ₹2,49,701 (₹2,40,800 to ₹2,78,619) | ₹2,16,438 (₹2,03,832 to ₹2,30,175) | - | ₹1,74,143 (₹1,08,287 to ₹1,95,446) | ₹1,35,342 (₹86,506 to ₹1,90,074) | - |
| Extra tax if all sold at the end | ₹79,287 (₹76,021 to ₹93,848) | ₹85,790 (₹55,095 to ₹94,819) | - | ₹28,237 (₹19,932 to ₹31,043) | ₹15,320 (₹9,460 to ₹45,341) | - |
| Average cash | 7.4% (6.9% to 7.5%) | 6.5% (6.0% to 7.1%) | - | 17.8% (17.7% to 18.7%) | 11.8% (9.4% to 13.2%) | 0.0% |
| 2020 | 22.7% (22.0% to 24.2%) | 19.4% (18.1% to 22.7%) | 19.4% (18.1% to 22.7%) | 3.8% (3.8% to 9.2%) | 17.7% (4.6% to 30.9%) | 16.4% |
| 2021 | 99.3% (95.3% to 101.4%) | 79.9% (73.8% to 83.5%) | 74.0% (66.2% to 75.8%) | 59.5% (44.7% to 66.7%) | 46.4% (23.8% to 68.2%) | 30.2% |
| 2022 | 0.4% (−1.3% to 2.6%) | 2.3% (0.6% to 3.2%) | −1.3% (−2.6% to −0.3%) | −1.5% (−10.6% to 4.1%) | 2.4% (−7.8% to 18.4%) | 3.0% |
| 2023 | 86.3% (77.8% to 89.1%) | 83.7% (77.9% to 88.9%) | 72.8% (66.9% to 77.1%) | 66.2% (53.2% to 69.1%) | 61.6% (41.7% to 96.6%) | 25.8% |
| 2024 | 42.2% (39.4% to 52.0%) | 48.6% (42.6% to 59.6%) | 43.3% (37.6% to 51.5%) | 26.6% (21.7% to 44.7%) | 25.2% (10.2% to 44.4%) | 15.2% |
| 2025 | −6.9% (−7.4% to −4.4%) | −5.5% (−7.7% to −1.6%) | −2.9% (−6.8% to −0.2%) | 2.5% (−3.9% to 9.0%) | 1.4% (−7.4% to 16.3%) | 6.7% |
| 2026 (to 11 Dec) | 43.3% (41.1% to 44.2%) | 42.4% (28.8% to 44.5%) | 43.0% (34.5% to 46.5%) | 48.9% (44.5% to 52.9%) | 23.5% (11.9% to 38.4%) | 1.5% |

Without slippage (charges and tax still included):

| Median (range) | Half and half, shared stocks allowed | **Half and half, no shared stocks** | No shared stocks, reset every January (estimate) | Production | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹18,44,650 (₹17,96,902 to ₹19,34,059) | ₹16,56,344 (₹15,68,171 to ₹18,54,194) | ₹14,54,016 (₹14,26,333 to ₹16,62,065) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹4,89,541 |
| CAGR | 38.3% (37.8% to 39.3%) | 36.2% (35.1% to 38.4%) | 33.6% (33.2% to 36.2%) | 29.0% (26.4% to 32.2%) | 14.0% |
| Max drawdown | −29.3% (−30.7% to −27.9%) | −30.0% (−30.4% to −28.9%) | −26.9% (−27.6% to −26.3%) | −31.8% (−33.6% to −27.9%) | −38.3% |
| Sharpe | 1.26 (1.25 to 1.28) | 1.20 (1.17 to 1.28) | 1.20 (1.19 to 1.29) | 1.01 (0.89 to 1.10) | 0.48 |
| t score | 3.33 (3.30 to 3.37) | 3.15 (3.07 to 3.39) | 3.16 (3.13 to 3.39) | 2.65 (2.35 to 2.90) | 1.26 |

Median ending value of each pot, from ₹1,00,000 each, with slippage:

| | Shared stocks allowed | No shared stocks |
| :--- | :--- | :--- |
| Version A's pot | ₹11,51,027 | ₹13,02,151 |
| Live strategy's pot | ₹5,80,120 | ₹3,28,748 |

| Check (medians, after all costs) | No shared stocks | Reset every January |
| :--- | :--- | :--- |
| Aim: worst fall at least 10 points smaller than A's | Met (10.4 points) | Met (14.2 points) |
| Ends above the Nifty 500 | Pass | Pass |
| Ends above production | Pass | Pass |
| Beats at least 95% of random runs | Pass (100 of 100) | Pass (100 of 100) |
| Worst fall at most 5 points worse than production | Pass (1.1 points worse) | Pass (2.7 points better) |

**Verdict: still passes, but weaker than with shared stocks.** Nothing is adopted.
- **It costs about ₹1 lakh:** ₹16,30,899 against ₹17,34,051 in the median, with a slightly deeper worst fall (30.3% against 28.6%).
- **The live strategy's pot pays for it.** It ended lower in all 7 runs, in the median ₹3,28,748 against ₹5,80,120. Version A often owns the strongest stocks already, so the live strategy has to take weaker breakouts.
- **More depends on version A:** its pot was 80% of the money at the end, against 67% before.
- **Resetting every January now costs more:** ₹13,76,822 against ₹16,30,899, because it keeps moving money into the weaker pot. Its worst fall is smaller, 26.4%. This is an estimate without the cost of moving money.
- **t score 3.11:** below 3.29 in all 7 runs with slippage, so it could be luck. It is the ninth idea tried on the same history.
- **Checks:** for one run, holdings rebuilt from the trade lists showed no stock in both pots at any time, and every sale by version A followed its rules. Version A, production and the first half-and-half test are unchanged by the code change.
- **Before live use:** the live code cannot tell two pots apart in one account. `PortfolioManager.sync_with_exchange()` adds every unknown stock it finds at Zerodha to the live portfolio (up to `max_positions`), so version A's stocks would take live slots and get the live strategy's sell signals.

---

### 📌 DECISION: VERSION A GOES LIVE (2026-12-22)

The user chose to replace the live breakout strategy with monthly momentum version A, without a paper-trading period. This is the user's decision, not a passed test: version A failed the original pass mark on drawdown (−40.6%), its t score is 3.26 against 3.29, and production did better in 2025 and 2026. Orders are placed by hand.

Check: the live planner (`src/momentum.py`) was run beside the backtest on real prices for 82 monthly checks (1,336 trades). Every share count was the same.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION H: AT MOST 5 STOCKS PER SECTOR (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version H`. One change from version A: a stock is not bought when 5 stocks of its sector are already held; the next rank is taken, never past rank 50. Nothing is sold because of the limit. Sectors are the `Industry` column of `data/nifty500.csv`. Dates (2020-01-01 to 2026-12-11), stocks, costs and comparisons are the same as the entries above; random picks obey the limit too.
- **Aim, fixed before running:** a worst fall at least 10 points smaller than A's, while still ending above production. Only 5 was tried (5 of 20 is the breakout strategy's 3 of 12).
- **Why this one:** of the breakout strategy's conditions, it was the only one that filled a gap. Without it, A held more than 5 stocks of one sector after 43 of 83 checks, and up to 13.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list and today's sector labels are used.

After charges, tax and slippage:

| Median (range)                   | Version A                             | Version H                             | Production                           | Random (100, matched to H)          | Nifty 500   |
|:---------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:------------------------------------|:------------|
| Ending value                     | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹23,06,883 (₹20,58,377 to ₹24,22,265) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹7,37,263 (₹5,26,279 to ₹13,00,802) | ₹4,89,541   |
| CAGR                             | 43.5% (42.7% to 44.1%)                | 42.9% (40.5% to 43.9%)                | 28.0% (21.7% to 29.9%)               | 21.0% (15.2% to 31.4%)              | 14.0%       |
| Max drawdown                     | −40.6% (−40.6% to −40.6%)             | −40.6% (−40.6% to −40.6%)             | −29.2% (−40.1% to −27.4%)            | −40.3% (−48.4% to −34.6%)           | −38.3%      |
| Sharpe                           | 1.24 (1.21 to 1.25)                   | 1.23 (1.16 to 1.25)                   | 0.95 (0.74 to 1.02)                  | 0.73 (0.49 to 1.12)                 | 0.48        |
| t score                          | 3.26 (3.20 to 3.29)                   | 3.24 (3.07 to 3.30)                   | 2.50 (1.94 to 2.68)                  | 1.91 (1.28 to 2.96)                 | 1.26        |
| Win rate                         | 46.3% (45.2% to 47.0%)                | 44.8% (44.1% to 45.9%)                | 38.7% (36.7% to 39.9%)               | 55.8% (51.7% to 59.9%)              | -           |
| Trades per year                  | 96 (95 to 97)                         | 98 (97 to 99)                         | 70 (68 to 72)                        | 98 (97 to 99)                       | -           |
| Average holding (days)           | 73 (72 to 73)                         | 71 (70 to 71)                         | 46 (44 to 47)                        | 71 (70 to 72)                       | -           |
| Charges                          | ₹77,796 (₹76,532 to ₹80,013)          | ₹78,806 (₹74,635 to ₹82,035)          | ₹52,681 (₹43,434 to ₹53,643)         | ₹47,327 (₹37,938 to ₹69,086)        | -           |
| Slippage                         | ₹60,804 (₹59,647 to ₹63,015)          | ₹61,186 (₹57,554 to ₹64,658)          | ₹40,349 (₹32,447 to ₹41,900)         | ₹33,226 (₹24,833 to ₹52,745)        | -           |
| Tax                              | ₹3,17,951 (₹3,07,575 to ₹3,32,613)    | ₹2,98,725 (₹2,64,524 to ₹3,21,033)    | ₹1,74,143 (₹1,08,287 to ₹1,95,446)   | ₹1,08,667 (₹63,131 to ₹2,23,786)    | -           |
| Average cash                     | 1.2% (1.1% to 1.3%)                   | 1.2% (1.1% to 1.2%)                   | 17.8% (17.7% to 18.7%)               | 4.2% (3.4% to 5.0%)                 | 0.0%        |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098)    | ₹1,27,572 (₹1,21,013 to ₹1,39,813)    | ₹28,237 (₹19,932 to ₹31,043)         | ₹3,093 (₹0 to ₹14,790)              | -           |
| 2020                             | 39.4% (38.0% to 40.7%)                | 38.0% (36.6% to 38.9%)                | 3.8% (3.8% to 9.2%)                  | 21.4% (−9.7% to 58.0%)              | 16.4%       |
| 2021                             | 129.0% (127.9% to 133.1%)             | 133.7% (131.1% to 137.4%)             | 59.5% (44.7% to 66.7%)               | 51.3% (27.3% to 91.3%)              | 30.2%       |
| 2022                             | 2.2% (−0.5% to 3.1%)                  | −0.1% (−2.3% to 2.4%)                 | −1.5% (−10.6% to 4.1%)               | 6.2% (−12.7% to 30.8%)              | 3.0%        |
| 2023                             | 93.3% (91.5% to 97.0%)                | 94.3% (84.9% to 98.4%)                | 66.2% (53.2% to 69.1%)               | 53.8% (30.1% to 80.0%)              | 25.8%       |
| 2024                             | 48.3% (45.1% to 50.7%)                | 53.2% (39.3% to 53.8%)                | 26.6% (21.7% to 44.7%)               | 24.7% (4.9% to 50.7%)               | 15.2%       |
| 2025                             | −9.5% (−11.3% to −7.9%)               | −11.9% (−14.3% to −8.2%)              | 2.5% (−3.9% to 9.0%)                 | −0.7% (−11.3% to 19.0%)             | 6.7%        |
| 2026 (to 11 Dec)                 | 39.7% (38.9% to 41.4%)                | 36.5% (33.8% to 38.8%)                | 48.9% (44.5% to 52.9%)               | 0.2% (−11.4% to 16.2%)              | 1.5%        |

Without slippage (charges and tax still included):

| Median (range)                   | Version A                             | Version H                             | Production                           | Random (100, matched to H)          | Nifty 500   |
|:---------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:------------------------------------|:------------|
| Ending value                     | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹24,71,769 (₹22,60,607 to ₹25,07,466) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹8,22,017 (₹5,10,235 to ₹13,54,701) | ₹4,89,541   |
| CAGR                             | 43.9% (43.2% to 44.7%)                | 44.4% (42.5% to 44.7%)                | 29.0% (26.4% to 32.2%)               | 22.9% (14.7% to 32.2%)              | 14.0%       |
| Max drawdown                     | −40.6% (−40.6% to −40.6%)             | −40.6% (−40.6% to −40.6%)             | −31.8% (−33.6% to −27.9%)            | −40.3% (−48.3% to −34.5%)           | −38.3%      |
| Sharpe                           | 1.25 (1.23 to 1.27)                   | 1.27 (1.21 to 1.27)                   | 1.01 (0.89 to 1.10)                  | 0.80 (0.46 to 1.13)                 | 0.48        |
| t score                          | 3.28 (3.23 to 3.33)                   | 3.34 (3.20 to 3.35)                   | 2.65 (2.35 to 2.90)                  | 2.10 (1.22 to 2.97)                 | 1.26        |
| Win rate                         | 46.3% (46.1% to 46.9%)                | 45.2% (44.3% to 45.8%)                | 39.1% (38.2% to 41.0%)               | 56.7% (52.5% to 60.3%)              | -           |
| Trades per year                  | 96 (96 to 97)                         | 99 (98 to 100)                        | 70 (67 to 72)                        | 99 (98 to 100)                      | -           |
| Average holding (days)           | 72 (72 to 73)                         | 71 (70 to 71)                         | 45 (45 to 47)                        | 71 (70 to 72)                       | -           |
| Charges                          | ₹79,936 (₹77,926 to ₹81,289)          | ₹82,927 (₹78,004 to ₹83,411)          | ₹53,206 (₹49,466 to ₹57,558)         | ₹49,957 (₹38,167 to ₹72,228)        | -           |
| Tax                              | ₹3,30,761 (₹3,14,574 to ₹3,44,320)    | ₹3,26,113 (₹2,95,461 to ₹3,32,045)    | ₹1,86,744 (₹1,55,662 to ₹2,27,043)   | ₹1,26,818 (₹60,262 to ₹2,42,872)    | -           |
| Average cash                     | 1.2% (1.1% to 1.4%)                   | 1.2% (1.0% to 1.2%)                   | 17.8% (17.6% to 18.0%)               | 4.1% (3.1% to 5.1%)                 | 0.0%        |
| Extra tax if all sold at the end | ₹1,38,227 (₹1,30,815 to ₹1,44,283)    | ₹1,46,953 (₹1,35,414 to ₹1,50,673)    | ₹30,251 (₹26,213 to ₹35,836)         | ₹2,181 (₹0 to ₹23,772)              | -           |
| 2020                             | 40.1% (38.3% to 40.3%)                | 38.2% (36.7% to 39.7%)                | 5.8% (5.6% to 7.1%)                  | 21.6% (−4.2% to 65.0%)              | 16.4%       |
| 2021                             | 135.4% (132.6% to 136.2%)             | 136.3% (135.9% to 141.2%)             | 67.3% (41.2% to 72.8%)               | 53.1% (23.8% to 99.0%)              | 30.2%       |
| 2022                             | 1.5% (0.2% to 3.7%)                   | 1.0% (0.4% to 1.2%)                   | 0.6% (−8.0% to 3.3%)                 | 7.5% (−8.9% to 34.5%)               | 3.0%        |
| 2023                             | 93.7% (89.9% to 95.0%)                | 96.3% (86.3% to 99.0%)                | 72.5% (62.4% to 76.8%)               | 54.5% (30.8% to 83.4%)              | 25.8%       |
| 2024                             | 49.2% (44.8% to 50.3%)                | 54.9% (42.8% to 55.4%)                | 29.6% (25.5% to 38.0%)               | 25.1% (10.0% to 61.7%)              | 15.2%       |
| 2025                             | −9.0% (−12.0% to −7.3%)               | −11.3% (−13.7% to −7.6%)              | 3.3% (−1.8% to 7.1%)                 | 1.4% (−10.6% to 26.8%)              | 6.7%        |
| 2026 (to 11 Dec)                 | 39.7% (39.3% to 41.7%)                | 38.1% (37.2% to 38.7%)                | 50.7% (46.1% to 54.0%)               | 0.3% (−9.0% to 15.3%)               | 1.5%        |

| Check (medians, after all costs) | Result |
| :--- | :--- |
| Aim: worst fall at least 10 points smaller than A's | **Fail** (no change) |
| Original pass mark: ends above the Nifty 500 | Pass |
| Original pass mark: ends above production | Pass |
| Original pass mark: beats at least 95% of random runs | Pass (100 of 100) |
| Original pass mark: worst fall at most 5 points worse than production | **Fail** (11.4 points worse) |

**Verdict: Rejected.** The limit did not reduce the worst fall and did not add profit.
- **The worst fall is the same one:** 2020-02-20 to 2020-03-24. A and H held the same stocks until the check on 2020-03-30, because no sector was over 5. The whole market fell, which a sector limit cannot avoid.
- **Falls within other years barely changed** (one run, DP ₹15.375): 35.9% against 34.7% for A in 2022, 18.8% against 16.0% in 2024, 31.2% against 33.2% in 2025.
- **Profit is slightly lower or the same:** H ended below A in 7 of 7 runs with slippage (median ₹71,200 less), but above it in 4 of 7 without. That is too small and mixed to call a real difference.
- **The two are nearly the same portfolio:** they share 17.4 of 20 stocks on average.
- **t score 3.24:** below 3.29, so it could be luck. It is the tenth idea tried on the same history.
- **Checks:** a separate rewrite of the rules gave the same 674 sales and pre-tax ending value for one run, never more than 5 in a sector. Version A and production were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION V: THE ZERODHA VARSITY RECIPE (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version V`. Rules from the [Varsity chapter](https://zerodha.com/varsity/chapter/momentum-portfolios/): rank on the 12-month return, hold the top 12 with 1/12 of the portfolio in each new one, sell whatever leaves the top 12, trade at the open of the first trading day of the month. The first trade is on 2020-02-01, the first month with a full year of prices before it. Winners are not trimmed. Universe, costs and comparisons are the same as the entries above.
- **Aim, fixed before running:** ends above version A in all 7 runs after costs. Drawdown is reported, not judged (the user dropped that limit).
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 includes stocks because they had already risen. Buying the biggest 12-month winners probably gains the most from that.

After charges, tax and slippage:

| Median (range)                   | Version A                             | Version V                             | Production                           | Random (100, matched to V)          | Nifty 500   |
|:---------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:------------------------------------|:------------|
| Ending value                     | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹58,41,509 (₹57,08,642 to ₹59,28,101) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹7,13,997 (₹4,31,372 to ₹14,21,517) | ₹4,89,541   |
| CAGR                             | 43.5% (42.7% to 44.1%)                | 63.7% (63.1% to 64.0%)                | 28.0% (21.7% to 29.9%)               | 20.4% (11.9% to 33.2%)              | 14.0%       |
| Max drawdown                     | −40.6% (−40.6% to −40.6%)             | −51.1% (−52.0% to −51.1%)             | −29.2% (−40.1% to −27.4%)            | −40.4% (−49.4% to −32.9%)           | −38.3%      |
| Sharpe                           | 1.24 (1.21 to 1.25)                   | 1.57 (1.56 to 1.57)                   | 0.95 (0.74 to 1.02)                  | 0.71 (0.35 to 1.16)                 | 0.48        |
| t score                          | 3.26 (3.20 to 3.29)                   | 4.15 (4.11 to 4.15)                   | 2.50 (1.94 to 2.68)                  | 1.86 (0.91 to 3.06)                 | 1.26        |
| Win rate                         | 46.3% (45.2% to 47.0%)                | 51.7% (50.4% to 52.1%)                | 38.7% (36.7% to 39.9%)               | 55.8% (48.1% to 62.9%)              | -           |
| Trades per year                  | 96 (95 to 97)                         | 41 (40 to 41)                         | 70 (68 to 72)                        | 41 (40 to 41)                       | -           |
| Average holding (days)           | 73 (72 to 73)                         | 95 (93 to 96)                         | 46 (44 to 47)                        | 96 (93 to 97)                       | -           |
| Charges                          | ₹77,796 (₹76,532 to ₹80,013)          | ₹68,717 (₹68,372 to ₹69,985)          | ₹52,681 (₹43,434 to ₹53,643)         | ₹29,449 (₹20,639 to ₹52,122)        | -           |
| Slippage                         | ₹60,804 (₹59,647 to ₹63,015)          | ₹57,900 (₹57,699 to ₹58,903)          | ₹40,349 (₹32,447 to ₹41,900)         | ₹22,579 (₹14,774 to ₹43,060)        | -           |
| Tax                              | ₹3,17,951 (₹3,07,575 to ₹3,32,613)    | ₹3,03,113 (₹2,94,719 to ₹3,15,915)    | ₹1,74,143 (₹1,08,287 to ₹1,95,446)   | ₹1,02,053 (₹49,805 to ₹2,70,678)    | -           |
| Average cash                     | 1.2% (1.1% to 1.3%)                   | 1.5% (1.5% to 1.5%)                   | 17.8% (17.7% to 18.7%)               | 8.7% (6.5% to 10.2%)                | 0.0%        |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098)    | ₹4,99,785 (₹4,85,841 to ₹5,06,441)    | ₹28,237 (₹19,932 to ₹31,043)         | ₹422 (₹0 to ₹38,651)                | -           |
| 2020                             | 39.4% (38.0% to 40.7%)                | 76.0% (76.0% to 76.1%)                | 3.8% (3.8% to 9.2%)                  | 17.2% (−4.6% to 91.6%)              | 16.4%       |
| 2021                             | 129.0% (127.9% to 133.1%)             | 262.0% (262.0% to 262.1%)             | 59.5% (44.7% to 66.7%)               | 52.4% (16.7% to 164.0%)             | 30.2%       |
| 2022                             | 2.2% (−0.5% to 3.1%)                  | −25.2% (−26.5% to −25.2%)             | −1.5% (−10.6% to 4.1%)               | 7.3% (−21.5% to 27.3%)              | 3.0%        |
| 2023                             | 93.3% (91.5% to 97.0%)                | 83.8% (83.1% to 87.7%)                | 66.2% (53.2% to 69.1%)               | 49.4% (22.7% to 86.1%)              | 25.8%       |
| 2024                             | 48.3% (45.1% to 50.7%)                | 67.3% (56.6% to 67.4%)                | 26.6% (21.7% to 44.7%)               | 24.3% (−2.8% to 74.8%)              | 15.2%       |
| 2025                             | −9.5% (−11.3% to −7.9%)               | −2.0% (−2.1% to 4.6%)                 | 2.5% (−3.9% to 9.0%)                 | 1.0% (−19.3% to 22.5%)              | 6.7%        |
| 2026 (to 11 Dec)                 | 39.7% (38.9% to 41.4%)                | 103.1% (102.2% to 103.6%)             | 48.9% (44.5% to 52.9%)               | −0.1% (−19.4% to 21.3%)             | 1.5%        |

Without slippage (charges and tax still included):

| Median (range)                   | Version A                             | Version V                             | Production                           | Random (100, matched to V)          | Nifty 500   |
|:---------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:------------------------------------|:------------|
| Ending value                     | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹59,61,337 (₹57,63,034 to ₹61,70,230) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹7,56,703 (₹4,15,244 to ₹15,22,178) | ₹4,89,541   |
| CAGR                             | 43.9% (43.2% to 44.7%)                | 64.2% (63.3% to 65.0%)                | 29.0% (26.4% to 32.2%)               | 21.4% (11.3% to 34.5%)              | 14.0%       |
| Max drawdown                     | −40.6% (−40.6% to −40.6%)             | −50.5% (−51.0% to −50.0%)             | −31.8% (−33.6% to −27.9%)            | −40.6% (−49.2% to −32.8%)           | −38.3%      |
| Sharpe                           | 1.25 (1.23 to 1.27)                   | 1.59 (1.57 to 1.61)                   | 1.01 (0.89 to 1.10)                  | 0.74 (0.32 to 1.22)                 | 0.48        |
| t score                          | 3.28 (3.23 to 3.33)                   | 4.18 (4.13 to 4.24)                   | 2.65 (2.35 to 2.90)                  | 1.95 (0.84 to 3.20)                 | 1.26        |
| Win rate                         | 46.3% (46.1% to 46.9%)                | 53.0% (52.8% to 53.8%)                | 39.1% (38.2% to 41.0%)               | 56.5% (45.7% to 61.0%)              | -           |
| Trades per year                  | 96 (96 to 97)                         | 41 (40 to 41)                         | 70 (67 to 72)                        | 41 (40 to 41)                       | -           |
| Average holding (days)           | 72 (72 to 73)                         | 95 (95 to 96)                         | 45 (45 to 47)                        | 96 (93 to 97)                       | -           |
| Charges                          | ₹79,936 (₹77,926 to ₹81,289)          | ₹74,006 (₹72,908 to ₹74,659)          | ₹53,206 (₹49,466 to ₹57,558)         | ₹30,418 (₹21,424 to ₹55,884)        | -           |
| Tax                              | ₹3,30,761 (₹3,14,574 to ₹3,44,320)    | ₹3,19,546 (₹3,18,745 to ₹3,39,811)    | ₹1,86,744 (₹1,55,662 to ₹2,27,043)   | ₹1,06,557 (₹44,928 to ₹2,67,240)    | -           |
| Average cash                     | 1.2% (1.1% to 1.4%)                   | 1.5% (1.5% to 1.5%)                   | 17.8% (17.6% to 18.0%)               | 8.1% (6.8% to 9.8%)                 | 0.0%        |
| Extra tax if all sold at the end | ₹1,38,227 (₹1,30,815 to ₹1,44,283)    | ₹5,09,103 (₹4,68,255 to ₹5,27,913)    | ₹30,251 (₹26,213 to ₹35,836)         | ₹892 (₹0 to ₹32,731)                | -           |
| 2020                             | 40.1% (38.3% to 40.3%)                | 76.8% (76.8% to 76.8%)                | 5.8% (5.6% to 7.1%)                  | 19.0% (−11.8% to 101.3%)            | 16.4%       |
| 2021                             | 135.4% (132.6% to 136.2%)             | 280.7% (280.7% to 280.8%)             | 67.3% (41.2% to 72.8%)               | 53.7% (20.4% to 178.8%)             | 30.2%       |
| 2022                             | 1.5% (0.2% to 3.7%)                   | −25.0% (−25.7% to −24.5%)             | 0.6% (−8.0% to 3.3%)                 | 6.2% (−21.3% to 40.1%)              | 3.0%        |
| 2023                             | 93.7% (89.9% to 95.0%)                | 87.1% (83.1% to 88.8%)                | 72.5% (62.4% to 76.8%)               | 50.1% (21.3% to 99.3%)              | 25.8%       |
| 2024                             | 49.2% (44.8% to 50.3%)                | 53.4% (50.7% to 67.9%)                | 29.6% (25.5% to 38.0%)               | 24.7% (−1.9% to 71.5%)              | 15.2%       |
| 2025                             | −9.0% (−12.0% to −7.3%)               | 1.0% (−1.4% to 1.2%)                  | 3.3% (−1.8% to 7.1%)                 | 1.0% (−16.1% to 47.1%)              | 6.7%        |
| 2026 (to 11 Dec)                 | 39.7% (39.3% to 41.7%)                | 103.4% (96.6% to 103.5%)              | 50.7% (46.1% to 54.0%)               | −0.4% (−18.4% to 22.7%)             | 1.5%        |

| Check (medians, after all costs) | Result |
| :--- | :--- |
| Aim: ends above version A in all runs | Met (7 of 7) |
| Original pass mark: ends above the Nifty 500 | Pass |
| Original pass mark: ends above production | Pass |
| Original pass mark: beats at least 95% of random runs | Pass (100 of 100) |
| Original pass mark: worst fall at most 5 points worse than production | **Fail** (21.9 points worse) |

Stress tests, chosen after seeing the result (one run each, DP ₹15.375). A, D and V were each traded on the 1st to the 18th trading day of the month, 18 portfolios per version:

| Median of 18 trading days (range) | Version A | Version D (12-month rank, 20 stocks, sell below 50) | Version V |
| :--- | :--- | :--- | :--- |
| Ending value | ₹23.96L (₹17.11L to ₹42.07L) | ₹40.93L (₹29.35L to ₹51.35L) | ₹51.88L (₹32.96L to ₹67.22L) |
| Ending value without CUPID | ₹18.82L (₹14.14L to ₹28.42L) | ₹31.29L (₹24.86L to ₹37.14L) | ₹27.76L (₹16.22L to ₹36.24L) |
| Ending value without its 5 best stocks | ₹14.45L (₹10.09L to ₹23.81L) | ₹23.97L (₹19.87L to ₹45.63L) | ₹15.81L (₹11.75L to ₹25.91L) |
| Days on which it beat A | - | 17 of 18 | 18 of 18 |
| Days on which it beat A, without CUPID | - | 18 of 18 | 14 of 18 |
| Days on which it beat A, without the 5 best stocks | - | 17 of 18 | 9 of 18 |
| Profit from the 5 best stocks | 40% | 53% | 67% |
| Largest holding on the last day | 16% | 32% | 47% |

**Verdict: aim met, nothing adopted.** The profit is large, but much of the lead over A comes from a few stocks.
- **Half the portfolio was one stock:** CUPID, bought 2025-09-01, was up 13.4 times and 50% of the money on the last day. Without CUPID the main run ends at ₹30.67L instead of ₹59.28L (A: ₹20.06L instead of ₹24.01L).
- **Without the 5 best stocks V is no better than A:** it won on 9 of 18 trading days, a coin toss.
- **The worst fall is over half:** −51.1%, from 2022-01-11 to 2023-02-27, and 2022 lost 25.2% while A gained 2.2%. This was a slow fall over 13 months, not the 2020 crash.
- **The 12-month ranking is the part that holds up:** version D beat A on almost every trading day, even without CUPID or its 5 best stocks. The version D entry above used only the last Monday, which gave one of its lower results. The survivorship bias cannot be measured here and may explain part of it.
- **The trading day matters a lot for every version:** the same rules ended between ₹17.11L and ₹42.07L for A. A difference of a few lakh between versions on one trading day means little.
- **Other sizes** of the same recipe (holding and keeping the top 8, 10, 15 or 20) ended at ₹42.2L to ₹51.2L, all below 12.
- **Orders that could not fill are not the reason:** blocking trades on one-price days, or buys after an opening rise of 4.9% or more, left the ending value at ₹60.4L and ₹61.9L.
- **Tax:** about ₹4,99,785 more would be due if everything were sold on the last day (A: ₹1,32,671).
- **t score 4.15** clears 3.29, but this is the eleventh idea tried on the same history, the list is biased, and one stock dominates.
- **Checks:** a separate rewrite of the rules gave the same 286 sales and pre-tax ending value for one run. Version A and production were identical to the entries above.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION A FROM JANUARY 2019: BEFORE AND AFTER CORONA (run 2026-12-22)

Script: `scripts/live_strategy_report.py`, which writes `reports/live_strategy_2019_present.html`. Version A's rules, costs and tax are unchanged; only the start moves to 2019-01-01 (first check 2019-01-28, 328 stocks ranked). Prices come from the new `../backtest-data/stocks-nse/daily-from-2017/`. The phases and the risk scale were fixed before running. This describes the live strategy; it is not a new idea or a pass/fail test.
- **Note (2026-12-24):** run before the candle-time fix described in the last entry of this log, and not rerun. For version X the fix lowered the ending value by 4%.
- ⚠️ **Survivorship bias: these results look better than reality,** and more so than in the 2020 test, because today's Nifty 500 list is almost 8 years newer than the first purchase. Random picks from the same list ended at a median ₹8,05,422 against ₹4,76,429 for the Nifty 50.
- **Left out** (opening gap above 20%), beyond the 20 stocks of the 2020 test: ADANIENT, AVANTIFEED, HOMEFIRST, MAZDOCK.

Middle one of 7 runs (range ₹31,72,300 to ₹34,23,208), ₹2,00,000 to 2026-12-11, after charges, tax and slippage. Annualized over calendar time, so slightly lower than the 252-day CAGR used in the entries above. The indices have no dividends, costs or tax.

| | Version A | Nifty 50 | Nifty 500 |
| :--- | :--- | :--- | :--- |
| Ending value | ₹32,25,160 | ₹4,76,429 | ₹5,27,442 |
| Total return | +1512.6% | +138.2% | +163.7% |
| Annualized return | +41.9% | +11.5% | +13.0% |
| Sharpe | 1.27 | 0.37 | 0.44 |
| Beta against the Nifty 50 | 0.89 | 1.00 | 0.97 |
| Max drawdown | −38.9% | −38.4% | −38.3% |
| Volatility per year | 25.7% | 17.3% | 17.1% |
| Risk rating (own scale) | Very high | High | High |

| Period | Version A | Nifty 50 | Version A worst fall | Nifty 50 worst fall |
| :--- | :--- | :--- | :--- | :--- |
| Before corona: 2019-01-01 to 2020-02-19 | +34.6% | +11.4% | −16.6% | −11.4% |
| Crash: 2020-02-20 to 2020-03-23 | −38.6% | −37.2% | −38.9% | −37.2% |
| Recovery: 2020-03-24 to 2020-12-31 | +133.0% | +83.7% | −11.6% | −10.5% |
| After corona: 2021-01-01 to 2026-12-11 | +738.0% | +85.4% | −33.4% | −17.2% |

- **No protection in the crash:** it fell as much as the market, then regained its peak on 2020-06-23.
- **2019 was ordinary:** +12.6% against +11.8% for the Nifty 50. It is the only year not used when the rules were chosen.
- **Its own deep falls came later:** −33.4% in 2022 (535 days below the peak) and −31.4% in 2025 (489 days), while the Nifty 50 fell 15.0% and 7.7% between the same days.
- **Five stocks made 39% of the profit** (CUPID, BSE, MTARTECH, SANSERA, TARIL). Without them one run ends at ₹21,66,040.
- **Checks:** a separate rewrite of the rules gave the same 750 sales and pre-tax ending value for one run, and the same Sharpe, beta and worst fall.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION W: BUY ONLY NEAR THE 52-WEEK HIGH (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version W`. One change from version A: a stock is bought only if its previous close is within 10% of its 52-week high (the breakout strategy's rule and limit). Others are skipped for the next rank, never past rank 50. Ranking and selling do not change. Dates (2020-01-01 to 2026-12-11), stocks, costs and comparisons are the same as the entries above; random picks obey the rule too.
- **Aim, fixed before running:** ends above version A in all 7 runs after costs, and on at least 14 of the first 18 trading days of the month when each is used as the refresh day.
- ⚠️ **Survivorship bias: these results look better than reality.** Today's Nifty 500 list is used.

After charges, tax and slippage:

| Median (range)                   | Version A                             | Version W                             | Production                           | Random (100, matched to W)          | Nifty 500   |
|:---------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:------------------------------------|:------------|
| Ending value                     | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹22,85,349 (₹21,01,901 to ₹23,64,232) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹6,58,604 (₹4,46,988 to ₹10,98,932) | ₹4,89,541   |
| CAGR                             | 43.5% (42.7% to 44.1%)                | 42.7% (41.0% to 43.4%)                | 28.0% (21.7% to 29.9%)               | 19.0% (12.5% to 28.2%)              | 14.0%       |
| Max drawdown                     | −40.6% (−40.6% to −40.6%)             | −39.3% (−39.3% to −39.3%)             | −29.2% (−40.1% to −27.4%)            | −35.6% (−43.9% to −28.6%)           | −38.3%      |
| Sharpe                           | 1.24 (1.21 to 1.25)                   | 1.25 (1.20 to 1.26)                   | 0.95 (0.74 to 1.02)                  | 0.69 (0.38 to 1.09)                 | 0.48        |
| t score                          | 3.26 (3.20 to 3.29)                   | 3.28 (3.16 to 3.33)                   | 2.50 (1.94 to 2.68)                  | 1.81 (1.00 to 2.88)                 | 1.26        |
| Win rate                         | 46.3% (45.2% to 47.0%)                | 49.0% (48.4% to 49.9%)                | 38.7% (36.7% to 39.9%)               | 55.5% (51.6% to 60.3%)              | -           |
| Trades per year                  | 96 (95 to 97)                         | 97 (97 to 98)                         | 70 (68 to 72)                        | 97 (97 to 98)                       | -           |
| Average holding (days)           | 73 (72 to 73)                         | 71 (71 to 72)                         | 46 (44 to 47)                        | 72 (71 to 72)                       | -           |
| Charges                          | ₹77,796 (₹76,532 to ₹80,013)          | ₹76,145 (₹72,757 to ₹77,365)          | ₹52,681 (₹43,434 to ₹53,643)         | ₹41,333 (₹33,510 to ₹55,970)        | -           |
| Slippage                         | ₹60,804 (₹59,647 to ₹63,015)          | ₹59,237 (₹56,265 to ₹60,037)          | ₹40,349 (₹32,447 to ₹41,900)         | ₹27,699 (₹20,763 to ₹41,258)        | -           |
| Tax                              | ₹3,17,951 (₹3,07,575 to ₹3,32,613)    | ₹3,32,194 (₹3,05,228 to ₹3,38,314)    | ₹1,74,143 (₹1,08,287 to ₹1,95,446)   | ₹90,694 (₹52,135 to ₹1,84,438)      | -           |
| Average cash                     | 1.2% (1.1% to 1.3%)                   | 1.5% (1.4% to 1.6%)                   | 17.8% (17.7% to 18.7%)               | 5.9% (4.4% to 7.4%)                 | 0.0%        |
| Extra tax if all sold at the end | ₹1,32,671 (₹1,27,297 to ₹1,43,098)    | ₹1,06,537 (₹98,787 to ₹1,20,676)      | ₹28,237 (₹19,932 to ₹31,043)         | ₹6,911 (₹0 to ₹24,246)              | -           |
| 2020                             | 39.4% (38.0% to 40.7%)                | 32.3% (28.9% to 32.4%)                | 3.8% (3.8% to 9.2%)                  | 5.3% (−16.9% to 20.3%)              | 16.4%       |
| 2021                             | 129.0% (127.9% to 133.1%)             | 110.9% (110.8% to 113.5%)             | 59.5% (44.7% to 66.7%)               | 52.7% (23.1% to 90.3%)              | 30.2%       |
| 2022                             | 2.2% (−0.5% to 3.1%)                  | −1.2% (−1.4% to −0.2%)                | −1.5% (−10.6% to 4.1%)               | 2.9% (−12.9% to 22.7%)              | 3.0%        |
| 2023                             | 93.3% (91.5% to 97.0%)                | 101.9% (96.1% to 103.0%)              | 66.2% (53.2% to 69.1%)               | 54.6% (33.1% to 85.3%)              | 25.8%       |
| 2024                             | 48.3% (45.1% to 50.7%)                | 58.2% (48.6% to 59.8%)                | 26.6% (21.7% to 44.7%)               | 21.2% (0.5% to 55.5%)               | 15.2%       |
| 2025                             | −9.5% (−11.3% to −7.9%)               | −5.6% (−6.5% to −3.5%)                | 2.5% (−3.9% to 9.0%)                 | 2.9% (−6.5% to 21.9%)               | 6.7%        |
| 2026 (to 11 Dec)                 | 39.7% (38.9% to 41.4%)                | 36.0% (35.6% to 39.9%)                | 48.9% (44.5% to 52.9%)               | 5.6% (−13.1% to 21.6%)              | 1.5%        |

Without slippage (charges and tax still included):

| Median (range)                   | Version A                             | Version W                             | Production                           | Random (100, matched to W)          | Nifty 500   |
|:---------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:------------------------------------|:------------|
| Ending value                     | ₹24,23,124 (₹23,39,715 to ₹25,11,214) | ₹23,77,781 (₹23,47,784 to ₹24,65,325) | ₹11,44,173 (₹9,93,029 to ₹13,51,648) | ₹7,15,121 (₹4,56,300 to ₹11,81,462) | ₹4,89,541   |
| CAGR                             | 43.9% (43.2% to 44.7%)                | 43.5% (43.3% to 44.3%)                | 29.0% (26.4% to 32.2%)               | 20.4% (12.8% to 29.6%)              | 14.0%       |
| Max drawdown                     | −40.6% (−40.6% to −40.6%)             | −39.2% (−39.2% to −39.2%)             | −31.8% (−33.6% to −27.9%)            | −35.5% (−43.8% to −28.3%)           | −38.3%      |
| Sharpe                           | 1.25 (1.23 to 1.27)                   | 1.27 (1.26 to 1.29)                   | 1.01 (0.89 to 1.10)                  | 0.75 (0.41 to 1.12)                 | 0.48        |
| t score                          | 3.28 (3.23 to 3.33)                   | 3.34 (3.32 to 3.40)                   | 2.65 (2.35 to 2.90)                  | 1.98 (1.07 to 2.94)                 | 1.26        |
| Win rate                         | 46.3% (46.1% to 46.9%)                | 49.7% (49.4% to 50.4%)                | 39.1% (38.2% to 41.0%)               | 56.4% (52.8% to 60.4%)              | -           |
| Trades per year                  | 96 (96 to 97)                         | 97 (97 to 98)                         | 70 (67 to 72)                        | 97 (97 to 98)                       | -           |
| Average holding (days)           | 72 (72 to 73)                         | 71 (71 to 72)                         | 45 (45 to 47)                        | 72 (71 to 72)                       | -           |
| Charges                          | ₹79,936 (₹77,926 to ₹81,289)          | ₹78,464 (₹77,987 to ₹79,323)          | ₹53,206 (₹49,466 to ₹57,558)         | ₹43,069 (₹32,266 to ₹55,992)        | -           |
| Tax                              | ₹3,30,761 (₹3,14,574 to ₹3,44,320)    | ₹3,50,249 (₹3,39,817 to ₹3,68,588)    | ₹1,86,744 (₹1,55,662 to ₹2,27,043)   | ₹1,03,590 (₹48,601 to ₹1,96,554)    | -           |
| Average cash                     | 1.2% (1.1% to 1.4%)                   | 1.5% (1.4% to 1.5%)                   | 17.8% (17.6% to 18.0%)               | 5.7% (4.6% to 6.9%)                 | 0.0%        |
| Extra tax if all sold at the end | ₹1,38,227 (₹1,30,815 to ₹1,44,283)    | ₹1,12,167 (₹1,10,732 to ₹1,25,059)    | ₹30,251 (₹26,213 to ₹35,836)         | ₹7,013 (₹0 to ₹24,610)              | -           |
| 2020                             | 40.1% (38.3% to 40.3%)                | 31.7% (29.8% to 31.7%)                | 5.8% (5.6% to 7.1%)                  | 6.5% (−14.1% to 22.9%)              | 16.4%       |
| 2021                             | 135.4% (132.6% to 136.2%)             | 113.4% (113.3% to 117.0%)             | 67.3% (41.2% to 72.8%)               | 56.6% (18.5% to 92.4%)              | 30.2%       |
| 2022                             | 1.5% (0.2% to 3.7%)                   | −0.1% (−0.2% to 1.0%)                 | 0.6% (−8.0% to 3.3%)                 | 4.1% (−12.1% to 24.3%)              | 3.0%        |
| 2023                             | 93.7% (89.9% to 95.0%)                | 103.5% (103.5% to 105.1%)             | 72.5% (62.4% to 76.8%)               | 58.1% (33.2% to 84.5%)              | 25.8%       |
| 2024                             | 49.2% (44.8% to 50.3%)                | 60.1% (57.6% to 60.6%)                | 29.6% (25.5% to 38.0%)               | 23.5% (5.5% to 55.1%)               | 15.2%       |
| 2025                             | −9.0% (−12.0% to −7.3%)               | −5.5% (−6.1% to −3.6%)                | 3.3% (−1.8% to 7.1%)                 | 2.8% (−6.7% to 17.8%)               | 6.7%        |
| 2026 (to 11 Dec)                 | 39.7% (39.3% to 41.7%)                | 37.4% (36.4% to 40.4%)                | 50.7% (46.1% to 54.0%)               | 6.7% (−12.3% to 25.4%)              | 1.5%        |

| Check | Result |
| :--- | :--- |
| Aim: ends above version A in all 7 runs | **Fail** (0 of 7) |
| Aim: ends above version A on at least 14 of 18 refresh days | **Fail** (10 of 18) |
| Original pass mark: ends above the Nifty 500 | Pass |
| Original pass mark: ends above production | Pass |
| Original pass mark: beats at least 95% of random runs | Pass (100 of 100) |
| Original pass mark: worst fall at most 5 points worse than production | **Fail** (10.1 points worse) |

Stress tests (one run each, DP ₹15.375), 18 portfolios per rule:

| Median of 18 refresh days (range) | Version A | Version W | Also sells when more than 10% below the high |
| :--- | :--- | :--- | :--- |
| Ending value | ₹23.96L (₹17.11L to ₹42.07L) | ₹24.52L (₹14.29L to ₹44.32L) | ₹21.80L (₹14.75L to ₹38.56L) |
| Ending value without its 5 best stocks | ₹14.45L | ₹14.72L | ₹14.06L |
| Worst fall | −37.4% | −36.3% | −35.8% |
| Days on which it beat A | - | 10 of 18 | 6 of 18 |

**Verdict: Rejected.** The filter makes no real difference to profit.
- **The ranking already does most of this job:** a median 73% of all ranked stocks are too far below their high at a check, but only about a quarter of version A's purchases are. A and W share 16.3 of 20 stocks on average.
- **Slightly smaller falls:** the worst fall was smaller on 16 of 18 refresh days, but only by about 1 point. Within 2022 it was 31.3% against 34.7%, within 2025 30.1% against 33.2%.
- **It missed part of the 2020 recovery:** at the check on 2020-03-30 every ranked stock was more than 10% below its high, so nothing could be bought. W made less in 2020 and 2021.
- **Selling on the same rule is worse:** about a third more sales, and on the last Monday it ended at ₹14.70L against ₹24.01L.
- **Other limits** on the last Monday (5%, 15%, 20%, 25%) ended at ₹17.45L, ₹23.89L, ₹23.35L and ₹23.57L, all below A.
- **From January 2019:** ₹30.34L against ₹33.87L for A (one run).
- **Without slippage** W ended above A in 2 of 7 runs.
- **t score 3.28:** just below 3.29. It is the twelfth idea tried on the same history.
- **Checks:** a separate rewrite of the rules gave the same 675 sales and pre-tax ending value for one run. Version A and production were identical to the entries above.

### 🔬 MONTHLY MOMENTUM PORTFOLIO: HOW MANY STOCKS TO HOLD (run 2026-12-22)

Scripts: `scripts/test_portfolio_size.py`, then `scripts/portfolio_size_html.py` (writes `reports/portfolio_size.html`). Version A with every size from 5 to 30, then 35, 40, 45 and 50. Only the number of stocks changes; it still sells below rank 50. 2020-01-01 to 2026-12-11, ₹2,00,000, after charges, tax and 0.1% slippage per side.

- **Rule, fixed before running:** take the size with the highest median ending value over 18 refresh days (1st to 18th trading day of the month). It replaces 20 only if it passes all four checks below. Worst fall is not judged (limit dropped by the user on 2026-12-22).
- **Check of the script:** on the last Monday, 20 and 50 stocks gave ₹23,78,083 and ₹19,51,027, the same as versions A and C.

Medians of 18 refresh days:

| Stocks | Ending value | CAGR | Worst fall | Worst fall, unluckiest day | Sharpe | Ends above 20 | 2020–2024 | 2025–2026 | Profit from 5 stocks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 5 | ₹29,44,284 | 48.1% | −47.4% | −52.8% | 1.13 | 13 of 18 | 896% | 55% | 92% |
| 6 | ₹31,96,065 | 49.9% | −43.8% | −53.3% | 1.19 | 14 of 18 | 967% | 46% | 84% |
| 7 | ₹34,32,184 | 51.4% | −43.2% | −52.8% | 1.26 | 15 of 18 | 987% | 43% | 76% |
| 8 | ₹33,78,283 | 51.0% | −42.1% | −49.9% | 1.28 | 15 of 18 | 928% | 47% | 71% |
| 9 | ₹33,70,550 | 51.0% | −42.4% | −50.1% | 1.32 | 15 of 18 | 1023% | 36% | 64% |
| 10 | ₹28,96,336 | 47.7% | −41.5% | −50.1% | 1.25 | 14 of 18 | 999% | 34% | 61% |
| 11 | ₹30,16,885 | 48.6% | −40.3% | −47.5% | 1.27 | 16 of 18 | 1018% | 34% | 58% |
| 12 | ₹31,24,155 | 49.4% | −40.3% | −47.5% | 1.31 | 15 of 18 | 945% | 36% | 56% |
| 13 | ₹30,16,556 | 48.6% | −40.6% | −45.0% | 1.31 | 16 of 18 | 1004% | 33% | 54% |
| 14 | ₹29,25,378 | 47.9% | −40.4% | −44.3% | 1.29 | 12 of 18 | 915% | 33% | 51% |
| 15 | ₹28,59,198 | 47.5% | −39.9% | −43.5% | 1.29 | 13 of 18 | 966% | 28% | 51% |
| 16 | ₹25,48,581 | 45.0% | −39.5% | −43.5% | 1.25 | 11 of 18 | 950% | 29% | 48% |
| 17 | ₹25,88,424 | 45.3% | −39.3% | −43.1% | 1.27 | 13 of 18 | 872% | 24% | 47% |
| 18 | ₹26,49,381 | 45.8% | −39.4% | −42.1% | 1.27 | 12 of 18 | 875% | 28% | 44% |
| 19 | ₹25,89,866 | 45.3% | −39.4% | −41.2% | 1.27 | 10 of 18 | 816% | 25% | 42% |
| 20 | ₹25,19,612 | 44.7% | −39.2% | −40.9% | 1.26 | - | 816% | 26% | 41% |
| 21 | ₹26,13,145 | 45.5% | −39.1% | −40.9% | 1.29 | 12 of 18 | 868% | 24% | 38% |
| 22 | ₹25,44,057 | 45.0% | −39.1% | −40.7% | 1.27 | 11 of 18 | 846% | 27% | 37% |
| 23 | ₹25,09,506 | 44.7% | −39.2% | −40.0% | 1.28 | 9 of 18 | 909% | 28% | 35% |
| 24 | ₹25,32,511 | 44.9% | −38.8% | −39.9% | 1.28 | 9 of 18 | 895% | 27% | 35% |
| 25 | ₹22,69,746 | 42.6% | −38.8% | −40.1% | 1.23 | 4 of 18 | 817% | 24% | 32% |
| 26 | ₹23,16,822 | 43.0% | −38.9% | −39.9% | 1.25 | 4 of 18 | 834% | 24% | 33% |
| 27 | ₹22,39,395 | 42.3% | −38.7% | −39.8% | 1.24 | 4 of 18 | 812% | 25% | 31% |
| 28 | ₹21,92,796 | 41.9% | −38.5% | −39.7% | 1.23 | 2 of 18 | 813% | 24% | 31% |
| 29 | ₹22,38,106 | 42.3% | −38.6% | −39.8% | 1.25 | 3 of 18 | 816% | 24% | 30% |
| 30 | ₹21,23,914 | 41.2% | −38.7% | −40.2% | 1.22 | 2 of 18 | 826% | 23% | 29% |
| 35 | ₹21,53,870 | 41.5% | −38.7% | −40.5% | 1.25 | 2 of 18 | 801% | 21% | 26% |
| 40 | ₹20,59,458 | 40.6% | −38.2% | −40.6% | 1.25 | 3 of 18 | 750% | 21% | 26% |
| 45 | ₹19,56,865 | 39.5% | −38.3% | −41.2% | 1.23 | 2 of 18 | 760% | 15% | 24% |
| 50 | ₹20,22,774 | 40.2% | −35.4% | −38.6% | 1.28 | 1 of 18 | 785% | 15% | 23% |

Ending value under other conditions:

| Stocks | Last Monday (7 runs) | Sells below 2.5 × size | From ₹10,00,000 | Without the 5 best stocks | Random 20% of stocks missing (90 runs) | Ends above 20 then |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 5 | ₹46,44,814 | ₹19,11,678 | ₹1,40,44,323 | ₹10,46,857 | ₹31,81,385 | 67% |
| 7 | ₹37,08,055 | ₹20,89,636 | ₹1,82,94,973 | ₹11,95,091 | ₹32,74,877 | 73% |
| 10 | ₹32,17,037 | ₹24,51,016 | ₹1,54,45,959 | ₹14,63,955 | ₹28,46,641 | 66% |
| 12 | ₹27,34,836 | ₹24,47,732 | ₹1,49,03,268 | ₹14,29,299 | ₹27,84,968 | 66% |
| 15 | ₹25,09,188 | ₹22,20,619 | ₹1,44,94,037 | ₹14,96,773 | ₹28,33,077 | 67% |
| 20 | ₹23,78,083 | ₹25,19,612 | ₹1,26,10,933 | ₹15,77,095 | ₹25,80,766 | - |
| 25 | ₹23,27,816 | ₹26,87,779 | ₹1,18,42,192 | ₹15,70,384 | ₹24,70,798 | 28% |
| 30 | ₹24,23,691 | ₹30,26,093 | ₹1,10,14,993 | ₹16,03,836 | ₹23,26,729 | 19% |
| 35 | ₹19,76,191 | ₹30,89,652 | ₹1,08,85,537 | ₹16,05,015 | ₹21,86,738 | 16% |
| 40 | ₹18,10,738 | ₹27,63,391 | ₹1,02,01,119 | ₹15,63,299 | ₹21,42,189 | 11% |
| 50 | ₹19,51,027 | ₹28,01,494 | ₹99,53,501 | ₹15,01,746 | ₹20,45,816 | 7% |

| Check for 7 stocks, the highest median | Result |
| :--- | :--- |
| The sizes next to it (6 and 8) also beat 20 | Pass |
| Ends above 20 on at least 14 of 18 days (did on 15) | Pass |
| Better than 20 in 2020-2024 and also in 2025-2026 | Pass |
| Still better than 20 without the 5 best stocks | **Fail** |

**Verdict: keep 20.** Fewer stocks made more, but not reliably.
- **10 against 20:** ₹28,96,336 against ₹25,19,612, ahead on 14 of 18 days. The Sharpe is the same (1.25 and 1.26), so the extra return came with extra risk. The worst fall on the unluckiest day was −50.1% against −40.9%.
- **A few winners explain the lead:** five stocks made 61% of the profit with 10 stocks and 41% with 20. Without the 5 best stocks, 10 ended below 20 (₹14.64L against ₹15.77L).
- **The sell rule matters as much as the size:** when the sell cutoff shrinks with the size (10 stocks, sell below rank 25), small portfolios lose their lead. A small portfolio with the rank 50 cutoff mostly gains by holding winners longer.
- **More than about 24 is worse** with the rank 50 cutoff: 25 beat 20 on 4 of 18 days and 30 on 2.
- **Check 4 is hard on small portfolios by design.** The random-removal test was added after seeing the results as a fairer view: 10 beat 20 in 66% of 90 pairs, 12 in 66%, 7 in 73%. That is a tilt, not proof.
- **Limits:** survivorship bias helps small portfolios most, the 18 days share the same stocks and years, and this is the thirteenth idea on the same history.

### 🔬 MONTHLY MOMENTUM PORTFOLIO: NUMBER OF STOCKS AND SELL CUTOFF TOGETHER (run 2026-12-22)

Script: `scripts/test_size_and_cutoff.py` (then `--follow-up`), shown in `reports/portfolio_size.html`. 62 pairs of 10 to 40 stocks and a sell cutoff of rank 30 to 150. Buying also stops at the cutoff. Same period, costs and 18 refresh days as the entry above.

- **Rule, fixed before running:** the pair with the highest median ending value replaces 20 / 50 only if its neighbours in the grid also win, it wins on at least 14 of 18 days, it is better in both 2020–2024 and 2025–2026, and it still wins without the 5 best stocks (chosen across all 62 pairs, so the figures differ a little from the entry above).

Median ending value:

| Stocks | below 30 | below 40 | below 50 | below 60 | below 75 | below 100 | below 125 | below 150 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | ₹23,39,453 | ₹26,42,558 | ₹28,96,336 | ₹31,17,757 | ₹36,26,992 | ₹44,29,096 | ₹45,01,005 | ₹41,47,490 |
| 12 | ₹24,47,732 | ₹24,12,873 | ₹31,24,155 | ₹29,01,543 | ₹36,17,637 | ₹44,05,092 | ₹41,05,106 | ₹42,35,409 |
| 15 | ₹23,25,072 | ₹23,98,417 | ₹28,59,198 | ₹32,13,120 | ₹34,97,896 | ₹41,37,845 | ₹37,46,445 | ₹40,01,615 |
| 20 | ₹22,13,900 | ₹22,75,811 | ₹25,19,612 | ₹27,07,893 | ₹30,50,665 | ₹36,71,525 | ₹35,51,608 | ₹36,80,253 |
| 25 | ₹20,80,862 | ₹21,99,144 | ₹22,69,746 | ₹25,85,195 | ₹31,03,407 | ₹33,61,564 | ₹33,94,017 | ₹35,38,671 |
| 30 | ₹21,16,096 | ₹20,78,618 | ₹21,23,914 | ₹24,47,355 | ₹30,26,093 | ₹29,89,487 | ₹31,69,786 | ₹32,11,922 |
| 35 | - | ₹21,50,114 | ₹21,53,870 | ₹22,61,897 | ₹27,56,203 | ₹28,39,376 | ₹30,64,246 | ₹32,34,343 |
| 40 | - | ₹20,86,791 | ₹20,59,458 | ₹23,82,930 | ₹26,76,444 | ₹27,63,391 | ₹28,41,342 | ₹29,09,673 |

Days (of 18) on which it ends above 20 / 50:

| Stocks | below 30 | below 40 | below 50 | below 60 | below 75 | below 100 | below 125 | below 150 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | 7 | 9 | 14 | 16 | 16 | 18 | 17 | 16 |
| 12 | 7 | 10 | 15 | 14 | 17 | 18 | 17 | 17 |
| 15 | 5 | 8 | 13 | 13 | 12 | 17 | 16 | 17 |
| 20 | 3 | 4 | 0 | 11 | 13 | 15 | 17 | 18 |
| 25 | 3 | 4 | 4 | 8 | 13 | 15 | 18 | 18 |
| 30 | 2 | 2 | 2 | 5 | 14 | 15 | 16 | 17 |
| 35 | - | 3 | 2 | 3 | 8 | 14 | 15 | 17 |
| 40 | - | 2 | 3 | 4 | 8 | 12 | 11 | 14 |

| Stocks / cutoff | Ending value | If all sold and taxed | CAGR | Worst fall | Unluckiest worst fall | Sharpe | Sales a year | Profit from 5 stocks | Without the 5 best stocks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 20 / 50 | ₹25,19,612 | ₹24,13,685 | 44.7% | −39.2% | −40.9% | 1.26 | 96 | 41% | ₹16,33,495 |
| 20 / 75 | ₹30,50,665 | ₹28,75,529 | 48.8% | −40.3% | −49.8% | 1.38 | 68 | 56% | ₹17,63,484 |
| 20 / 100 | ₹36,71,525 | ₹34,09,262 | 52.9% | −39.5% | −41.5% | 1.51 | 52 | 57% | ₹17,97,092 |
| 20 / 150 | ₹36,80,253 | ₹34,24,419 | 53.0% | −40.1% | −52.7% | 1.52 | 36 | 61% | ₹20,89,151 |
| 30 / 100 | ₹29,89,487 | ₹28,22,435 | 48.4% | −38.9% | −43.2% | 1.43 | 82 | 46% | ₹18,64,663 |
| 15 / 100 | ₹41,37,845 | ₹38,25,517 | 55.6% | −40.3% | −44.7% | 1.50 | 38 | 67% | ₹18,08,345 |
| 10 / 125 | ₹45,01,005 | ₹41,53,101 | 57.5% | −46.7% | −64.5% | 1.47 | 21 | 77% | ₹16,96,150 |

**Result: passes, nothing adopted.** The highest pair, 10 / 125, passes all four checks, and so do 20 others.
- **The sell cutoff matters more than the number of stocks.** Below rank 100 or later beats 20 / 50 at every size.
- **10 / 125 carries the most risk:** worst fall −64.5% on its unluckiest refresh day against −40.9%, five stocks made 77% of the profit, and 10 is the edge of the grid.
- **20 / 100 is the smallest change that passes:** ahead on 15 of 18 days, also after selling everything and paying the tax. The worst fall is about the same and sales drop from 96 to 52 a year. Preferring it is a judgement made after seeing the results.
- **Expect deeper falls all the same:** on the unluckiest day 20 / 75 fell 49.8% and 20 / 125 fell 56.5%, so the 41.5% of 20 / 100 is probably lucky.
- **Year by year** 20 / 100 was worse than 20 / 50 in 2022, 2024 and 2025, and much better in 2026 (75.6% against 34.6%).
- **Best pair of 2020–2024, 20 / 150,** was number 16 of 62 in 2025–2026 and still ahead of 20 / 50 (50% against 26%).

Follow-up, added after seeing the grid, because holding longer also gains most from using today's stock list:

| 20 stocks, CAGR | below 50 | below 75 | below 100 | below 150 | below 200 | below 300 | below 500 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| The ranking | 44.7% | 48.8% | 52.9% | 53.0% | 56.0% | 51.0% | 51.0% |
| Random stocks, same trades (90 runs) | 22.2% | 22.4% | 24.8% | 25.7% | 25.9% | 27.3% | 30.5% |
| The ranking, no costs or tax | 54.3% | 56.7% | 58.9% | 57.6% | 58.6% | 53.1% | 51.0% |
| June 2018 to December 2019 | −0.5% | 1.1% | 3.2% | 5.5% | 7.8% | 4.3% | 1.8% |

- **Part of the gain is not skill.** From rank 50 to 100 the ranking gained 8.2 points a year and random stocks with the same trades 2.6. Without costs and tax the ranking gained 4.6, so lower costs and tax are close to half of it.
- **It also worked in June 2018 to December 2019,** which the grid did not use: 20 / 100 beat 20 / 50 on 17 of 18 days. This uses the same stock list, so it has the same bias.
- **Later than about rank 200 the gain fades,** so the ranking's sell signal does have value.
- **Limits:** 62 pairs were tried at once, the 18 days share the same stocks and years, and this is the fourteenth idea on the same history.

---

### 📌 DECISION: SELL BELOW RANK 100 (VERSION L) GOES LIVE (2026-12-22)

The user changed the live sell cutoff from rank 50 to 100 after the entry above (`momentum.sell_below_rank: 100`). Still 20 stocks. No monthly check had been traded with the old cutoff.

Check: the live planner (`src/momentum.py`) with the live settings gave the same holdings and share counts as the backtest on real prices for 83 monthly checks (733 trades).

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION L: THE LIVE RULE (run 2026-12-22)

Script: `scripts/test_monthly_momentum.py --version L`; reports `reports/monthly_momentum_L.html` and `reports/live_strategy_2019_present.html`. This describes the live rule. It is not a fresh test, because the cutoff was chosen on the same data.

₹2,00,000 from 2020-01-01 to 2026-12-11, last Monday of the month, after charges, tax and 0.1% slippage:

| Median (range) | Version A | Version L | Production | Random (100, matched to L) | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 (₹22,85,342 to ₹24,44,580) | ₹43,86,921 (₹43,54,201 to ₹46,90,426) | ₹10,87,283 (₹7,66,376 to ₹11,97,696) | ₹8,72,232 (₹5,86,095 to ₹20,06,097) | ₹4,89,541 |
| CAGR | 43.5% | 57.0% | 28.0% | 24.0% | 14.0% |
| Max drawdown | −40.6% | −40.0% | −29.2% | −40.6% | −38.3% |
| Sharpe | 1.24 | 1.57 | 0.95 | 0.84 | 0.48 |
| t score | 3.26 | 4.14 | 2.50 | 2.22 | 1.26 |
| Win rate | 46.3% | 49.1% | 38.7% | 58.0% | - |
| Trades per year | 96 | 50 | 70 | 50 | - |
| Average holding (days) | 73 | 137 | 46 | 138 | - |
| Tax | ₹3,17,951 | ₹2,66,662 | ₹1,74,143 | ₹1,02,719 | - |
| Extra tax if all sold at the end | ₹1,32,671 | ₹3,33,237 | ₹28,237 | ₹2,657 | - |
| 2020 | 39.4% | 68.0% | 3.8% | 25.2% | 16.4% |
| 2021 | 129.0% | 152.6% | 59.5% | 59.1% | 30.2% |
| 2022 | 2.2% | 13.2% | −1.5% | 7.6% | 3.0% |
| 2023 | 93.3% | 87.0% | 66.2% | 61.0% | 25.8% |
| 2024 | 48.3% | 57.6% | 26.6% | 25.0% | 15.2% |
| 2025 | −9.5% | −7.4% | 2.5% | 1.0% | 6.7% |
| 2026 (to 11 Dec) | 39.7% | 72.4% | 48.9% | 2.1% | 1.5% |

Without its biggest winners (one run per refresh day, DP ₹15.375):

| Ending value | Version A | Version L | L ahead on |
| :--- | :--- | :--- | :--- |
| Last Monday | ₹24,01,050 | ₹43,54,201 | - |
| Last Monday, CUPID never bought | ₹20,05,877 | ₹26,87,638 | - |
| Median of 18 refresh days | ₹25,19,612 | ₹36,71,525 | 15 of 18 |
| Median of 18, CUPID never bought | ₹19,83,253 | ₹22,56,485 | 13 of 18 |
| Median of 18, each run's 5 best stocks never bought | ₹16,11,155 | ₹17,38,047 | 13 of 18 |

- **Original pass mark:** fails only on the worst fall (10.8 points worse than production; the user dropped that limit). It beat 100 of 100 random runs.
- **CUPID is most of the lead over version A.** It made 37% of the profit and was 40% of the portfolio at the end (15% with version A). Without it L still leads, but on 13 of 18 days, one short of the 14 used as a bar in earlier entries.
- **From January 2019** (middle of 7 runs): ₹47,80,720, 49.1% a year, worst fall −39.5%, Sharpe 1.46, beta 0.87. Version A: ₹32,25,160, 41.9%, −38.9%, 1.27, 0.89. 2019 itself was the same (12.1% against 12.6%).
- **Survivorship bias** inflates this more than version A, because it holds longer.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION S: RANK ON THE 6-MONTH RETURN ALONE (run 2026-12-23)

Script: `scripts/test_monthly_momentum.py --version S`. The only change from the live version L: rank on the 6-month return instead of the average of 1, 3, 6 and 12 months. Stocks still need 12 months of prices. The checks were fixed before running; worst fall is not judged.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage:

| Last Monday, median of 7 runs | Version L (live) | Version S | Nifty 500 |
| :--- | :--- | :--- | :--- |
| Ending value (range) | ₹43,86,921 (₹43,54,201 to ₹46,90,426) | ₹37,22,819 (₹35,45,635 to ₹40,35,554) | ₹4,89,541 |
| CAGR | 57.0% | 53.2% | 14.0% |
| Max drawdown | −40.0% | −37.7% | −38.3% |
| Sharpe | 1.57 | 1.50 | 0.48 |
| t score | 4.14 | 3.96 | 1.26 |
| Win rate | 49.1% | 51.6% | - |
| Trades per year | 50 | 37 | - |
| Average holding (days) | 137 | 187 | - |
| 2020 | 68.0% | 64.9% | 16.4% |
| 2021 | 152.6% | 109.9% | 30.2% |
| 2022 | 13.2% | 8.8% | 3.0% |
| 2023 | 87.0% | 108.6% | 25.8% |
| 2024 | 57.6% | 54.6% | 15.2% |
| 2025 | −7.4% | −5.0% | 6.7% |
| 2026 (to 11 Dec) | 72.4% | 65.1% | 1.5% |

| Median of 18 other refresh days | Version L | Version S | S ahead on |
| :--- | :--- | :--- | :--- |
| Ending value | ₹36,71,525 | ₹41,49,764 | 13 of 18 |
| Max drawdown (unluckiest day) | −39.5% (−41.5%) | −39.1% (−41.6%) | - |
| Return 2020-2024 | 1,028% | 1,173% | - |
| Return 2025-2026 | 63.0% | 60.4% | - |
| CUPID never bought | ₹22,56,485 | ₹28,14,880 | 16 of 18 |
| Each run's 5 best stocks never bought | ₹17,38,047 | ₹19,40,707 | 9 of 18 |

| Check, fixed before running | Result |
| :--- | :--- |
| Ends higher in 7 of 7 runs on the last Monday | **Fail** (0 of 7) |
| Higher median over 18 other refresh days | Pass |
| Ends higher on at least 14 of those days | **Fail** (13) |
| Higher median in 2020-2024 and also in 2025-2026 | **Fail** (not in 2025-2026) |
| Higher median without the 5 best stocks | Pass |

- **Verdict: no clear winner, so version L stays.** S loses on the live refresh day and wins on most other days. The gap changes sign with the day of the month, so it is mostly noise.
- **They are similar portfolios:** 12 of 20 stocks are shared after an average refresh.
- **S trades about a quarter less,** and it does better without CUPID.
- **Limits:** this is the fifteenth idea on the same history, and today's stock list flatters both. It also beat 100 of 100 random runs, and fails the original pass mark only on the worst fall.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION M: FIRST TRADING DAY OF THE MONTH (run 2026-12-23)

Script: `scripts/test_monthly_momentum.py --version M`. The only change from the live version L: the monthly check is on the first trading day of the month instead of the last Monday. Winners are still left to grow; holdings are not made equal again. The checks were fixed before running; worst fall is not judged.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage:

| Median of 7 runs | Version L (last Monday, live) | Version M (first trading day) | Nifty 500 |
| :--- | :--- | :--- | :--- |
| Ending value (range) | ₹43,86,921 (₹43,54,201 to ₹46,90,426) | ₹37,61,908 (₹25,22,688 to ₹45,32,044) | ₹4,89,541 |
| CAGR | 57.0% | 53.5% | 14.0% |
| Max drawdown | −40.0% | −38.2% | −38.3% |
| Sharpe | 1.57 | 1.50 | 0.48 |
| t score | 4.14 | 3.96 | 1.26 |
| Win rate | 49.1% | 46.8% | - |
| Trades per year | 50 | 50 | - |
| Average holding (days) | 137 | 137 | - |
| 2020 | 68.0% | 73.0% | 16.4% |
| 2021 | 152.6% | 114.8% | 30.2% |
| 2022 | 13.2% | 0.1% | 3.0% |
| 2023 | 87.0% | 109.0% | 25.8% |
| 2024 | 57.6% | 41.8% | 15.2% |
| 2025 | −7.4% | −5.0% | 6.7% |
| 2026 (to 11 Dec) | 72.4% | 80.5% | 1.5% |

| Middle run (DP ₹15.375) | Version L | Version M |
| :--- | :--- | :--- |
| Ending value | ₹43,54,201 | ₹37,76,445 |
| CUPID never bought | ₹26,87,638 | ₹24,88,842 |
| Its own 5 best stocks never bought | ₹21,78,386 | ₹16,90,210 |
| Median of 90 draws with a random 20% of the stocks missing | ₹33,33,578 | ₹34,86,842 |

| Check, fixed before running | Result |
| :--- | :--- |
| Ends higher in 7 of 7 runs | **Fail** (1 of 7) |
| Higher return in 2020-2024 and also in 2025-2026 | **Fail** (1,009% against 1,290%; 71% against 59%) |
| Ends higher without the 5 best stocks | **Fail** |
| Ends higher in at least 70 of 90 draws with missing stocks | **Fail** (48) |
| The 2nd and 3rd trading days also end above L | **Fail** (₹32,24,710 and ₹35,66,604) |

- **Verdict: not better, so the last Monday stays.** The 48 of 90 draws are close to a coin toss: the day itself hardly matters.
- **The day of the month moves the result a lot by luck:** the 1st to 18th trading days end between ₹23,70,379 (5th) and ₹47,43,291 (17th). The last Monday is one of the lucky ones, so expect less than its ₹43.87 lakh.
- **One run ended at ₹25,22,688** because of tiny changes in costs: it made 32.6% in 2026 against about 80% in the other six.
- **Limits:** the sixteenth idea on the same history, and today's stock list flatters both. The first check is 1 February 2020 for M (a special Saturday session) and 27 January for L.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO: ALSO SELL BELOW THE 200-DAY EMA (run 2026-12-23)

Script: `scripts/test_ema_exit.py`. The idea: sell a stock when its rank falls below 50 **or** it closes below its own 200-day EMA. The rank is checked monthly. The EMA was tested in two ways:

- **Daily:** sell at the next open after any close below the EMA. The cash waits for the next monthly check.
- **Monthly:** look at the EMA only at the monthly check.

A stock below its EMA is not bought either, otherwise it would be bought straight back. The checks were fixed before running; worst fall is not judged. The last two columns add the EMA to the live rule and are information only.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage. Nifty 500: ₹4,89,541, worst fall −38.3%.

| Last Monday, median of 7 runs | A: rank 50 | L: rank 100 (live) | Rank 50 + EMA daily | Rank 50 + EMA monthly | Rank 100 + EMA daily | Rank 100 + EMA monthly |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹23,78,083 | ₹43,86,921 | ₹23,80,210 | ₹24,30,594 | ₹38,61,375 | ₹42,47,950 |
| CAGR | 43.5% | 57.0% | 43.6% | 44.0% | 54.1% | 56.2% |
| Max drawdown | −40.6% | −40.0% | −35.8% | −40.6% | −34.6% | −40.0% |
| Sharpe | 1.24 | 1.57 | 1.27 | 1.25 | 1.58 | 1.55 |
| t score | 3.26 | 4.14 | 3.36 | 3.29 | 4.16 | 4.10 |
| Win rate | 46.3% | 49.1% | 45.5% | 46.0% | 46.9% | 50.1% |
| Trades per year | 96 | 50 | 98 | 97 | 55 | 52 |
| Average holding (days) | 73 | 137 | 70 | 72 | 122 | 133 |
| Sales made by the EMA rule | - | - | 55 | 1 | 70 | 10 |
| 2020 | 39.4% | 68.0% | 42.6% | 37.9% | 60.9% | 57.8% |
| 2021 | 129.0% | 152.6% | 130.2% | 134.1% | 139.9% | 148.8% |
| 2022 | 2.2% | 13.2% | 0.9% | 0.7% | 4.3% | 14.0% |
| 2023 | 93.3% | 87.0% | 94.0% | 96.1% | 88.3% | 87.8% |
| 2024 | 48.3% | 57.6% | 49.4% | 53.9% | 58.1% | 59.8% |
| 2025 | −9.5% | −7.4% | −12.2% | −10.8% | −7.9% | −7.8% |
| 2026 (to 11 Dec) | 39.7% | 72.4% | 40.2% | 39.2% | 72.8% | 72.1% |

| 18 other refresh days, medians | A | L | Rank 50 + EMA daily | Rank 50 + EMA monthly | Rank 100 + EMA daily | Rank 100 + EMA monthly |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹25,19,612 | ₹36,71,525 | ₹24,01,786 | ₹23,69,630 | ₹30,40,826 | ₹33,81,369 |
| Max drawdown (unluckiest day) | −39.2% (−40.9%) | −39.5% (−41.5%) | −35.9% (−39.9%) | −39.0% (−40.9%) | −38.8% (−43.0%) | −39.4% (−41.5%) |
| Return 2020-2024 | 816% | 1,028% | 769% | 829% | 879% | 1,011% |
| Return 2025-2026 | 25.9% | 63.0% | 23.2% | 23.4% | 59.8% | 59.8% |
| Each run's 5 best stocks never bought | ₹16,11,155 | ₹17,38,047 | ₹13,97,455 | ₹15,29,686 | ₹14,40,298 | ₹16,98,737 |
| CUPID never bought | ₹19,83,253 | ₹22,56,485 | ₹17,84,148 | ₹19,33,554 | ₹19,05,276 | ₹21,43,888 |
| Days ahead of L | 3 | - | 2 | 2 | 1 | 6 |
| Days ahead of A | - | 15 | 4 | 6 | 16 | 15 |

| Check, fixed before running | EMA daily vs L | EMA monthly vs L | EMA daily vs A | EMA monthly vs A |
| :--- | :--- | :--- | :--- | :--- |
| Ends higher in 7 of 7 runs on the last Monday | **Fail** (0) | **Fail** (0) | **Fail** (3) | **Fail** (3) |
| Ends higher on at least 14 of 18 other days | **Fail** (2) | **Fail** (2) | **Fail** (4) | **Fail** (6) |
| Higher in 2020-2024 and also in 2025-2026 | **Fail** | **Fail** | **Fail** | **Fail** |
| Higher without the 5 best stocks | **Fail** | **Fail** | **Fail** | **Fail** |
| Higher in at least 70 of 90 draws with missing stocks | **Fail** (12) | **Fail** (18) | **Fail** (6) | **Fail** (30) |

- **Verdict: rejected.** The rank-50 cutoff causes almost all of the gap to L. The EMA adds nothing to it.
- **The monthly EMA check hardly ever acts:** one sale in seven years. A stock in the top 50 is almost never below its 200-day EMA.
- **The daily check sells near the bottom.** Over all 19 refresh days it made 972 mid-month sales (many are the same sale seen on several days). The stocks were on average 21% higher 63 trading days later, 8.7 points more than the Nifty 500, and 21% of them were bought again within three months.
- **It does soften a crash.** The worst fall is about 5 points smaller on the last Monday because it sold in March 2020. After 2020 it made no difference: −34.6% against −34.7% for A.
- **Limits:** the seventeenth idea on the same history. Today's stock list leaves out stocks that collapsed and dropped out, which flatters holding on and understates what an exit rule is worth. With prices from 2017, so that the EMA is fully warmed up (one-off check, 472 stocks), the order is the same: L ₹38,37,261, A ₹23,10,462, EMA daily ₹23,26,768, EMA monthly ₹22,88,742.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION L: ALSO SELL BELOW THE SUPERTREND (run 2026-12-23)

Script: `scripts/test_supertrend_exit.py`. The idea: keep the live rule (sell below rank 100) and also sell a stock that closes below its Supertrend. The setting is 10, 3 on daily candles, TradingView's default. Checked in two ways:

- **Daily:** sell at the next open. The cash waits for the next monthly check.
- **Monthly:** look at the Supertrend only at the monthly check.

A stock in the sell state is not bought either. The settings and checks were fixed before running; worst fall is not judged. The last two columns are information only: the faster 7, 3 setting, and 10, 3 on weekly candles.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage. Nifty 500: ₹4,89,541, worst fall −38.3%.

| Last Monday, median of 7 runs | L (live) | Supertrend daily | Supertrend monthly | Daily, 7, 3 | Weekly candles |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹43,86,921 | ₹18,11,643 | ₹18,43,282 | ₹18,24,462 | ₹35,51,096 |
| CAGR | 57.0% | 38.0% | 38.3% | 38.1% | 52.2% |
| Max drawdown | −40.0% | −24.2% | −41.6% | −24.7% | −33.6% |
| Sharpe | 1.57 | 1.36 | 1.15 | 1.37 | 1.52 |
| t score | 4.14 | 3.58 | 3.03 | 3.60 | 4.01 |
| Win rate | 49.1% | 45.7% | 48.0% | 45.8% | 48.8% |
| Trades per year | 50 | 101 | 92 | 99 | 54 |
| Average holding (days) | 137 | 56 | 77 | 58 | 125 |
| Sales made by the Supertrend rule | - | 628 | 334 | 611 | 67 |
| Average cash | 1.4% | 18.8% | 2.1% | 18.3% | 2.9% |
| 2020 | 68.0% | 45.9% | 21.2% | 39.6% | 36.2% |
| 2021 | 152.6% | 104.3% | 125.4% | 107.9% | 155.8% |
| 2022 | 13.2% | 15.6% | 15.1% | 19.0% | 6.7% |
| 2023 | 87.0% | 85.5% | 92.5% | 85.1% | 91.2% |
| 2024 | 57.6% | 32.1% | 53.0% | 35.6% | 52.0% |
| 2025 | −7.4% | −0.3% | −12.1% | −0.8% | −3.0% |
| 2026 (to 11 Dec) | 72.4% | 7.7% | 12.7% | 7.6% | 72.6% |

| 18 other refresh days, medians | L (live) | Supertrend daily | Supertrend monthly | Daily, 7, 3 | Weekly candles |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹36,71,525 | ₹14,06,342 | ₹22,11,816 | ₹13,02,394 | ₹31,06,849 |
| Max drawdown (unluckiest day) | −39.5% (−41.5%) | −27.9% (−33.5%) | −36.6% (−43.7%) | −28.0% (−30.6%) | −35.1% (−38.5%) |
| Return 2020-2024 | 1,028% | 552% | 869% | 497% | 856% |
| Return 2025-2026 | 63.0% | 7.0% | 17.6% | 9.1% | 61.8% |
| Each run's 5 best stocks never bought | ₹17,38,047 | ₹11,05,025 | ₹15,97,326 | ₹9,95,547 | ₹14,29,380 |
| CUPID never bought | ₹22,56,485 | ₹12,52,106 | ₹18,49,603 | ₹11,58,024 | ₹17,71,903 |
| Days ahead of L | - | 0 | 0 | 0 | 1 |

| Check, fixed before running | Daily vs L | Monthly vs L |
| :--- | :--- | :--- |
| Ends higher in 7 of 7 runs on the last Monday | **Fail** (0) | **Fail** (0) |
| Ends higher on at least 14 of 18 other days | **Fail** (0) | **Fail** (0) |
| Higher in 2020-2024 and also in 2025-2026 | **Fail** | **Fail** |
| Higher without the 5 best stocks | **Fail** | **Fail** |
| Higher in at least 70 of 90 draws with missing stocks | **Fail** (0) | **Fail** (5) |

- **Verdict: rejected.** It more than halves the ending value, and trades about twice as often.
- **It sells stocks that then rise.** Mid-month sales by the daily check were followed by an average rise of 10.8% over the next 63 trading days, 7.0 points more than the Nifty 500 (all 19 refresh days, many sales repeated between days). Normal pullbacks of strong stocks are enough to set it off.
- **The smaller worst fall is real, but holding cash does the same.** One-off check, version L with a fixed part never invested:

| 18 other refresh days, medians | Ending value | Max drawdown | Sharpe |
| :--- | :--- | :--- | :--- |
| Supertrend daily | ₹14,06,342 | −27.9% | 1.16 |
| L with 25% in cash | ₹18,91,237 | −30.6% | 1.41 |
| L with 35% in cash | ₹14,22,578 | −27.0% | 1.37 |

- **On the last Monday alone** the Supertrend did better than cash: ₹18,11,643 with −24.2%, against ₹16,64,289 with −26.1% for 35% in cash.
- **Weekly candles** do the least damage, but still lose to L on 17 of 18 days.
- **Limits:** the eighteenth idea on the same history. Today's stock list leaves out stocks that collapsed and dropped out, which understates what an exit rule is worth.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION R: RANK ON RETURN PER UNIT OF VOLATILITY (run 2026-12-23)

Scripts: `scripts/test_volatility_rank.py` and `scripts/test_monthly_momentum.py --version R`. The only change from the live version L is the ranking:

**score = (3-month return + 6-month return + 9-month return) / 3-month volatility**

- Volatility is the standard deviation of daily returns over the last 3 months. Making it yearly would not change the order.
- The returns are added as they are. Version L averages percentile ranks of the 1, 3, 6 and 12-month returns instead.
- Stocks still need 12 months of prices, so both versions choose from the same stocks.
- "Returns only" is the same sum without the division. Information only.

The settings and checks were fixed before running; worst fall is not judged.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage. Nifty 500: ₹4,89,541, worst fall −38.3%.

| Last Monday, median of 7 runs | L (live) | R | Returns only |
| :--- | :--- | :--- | :--- |
| Ending value | ₹43,86,921 | ₹32,75,798 | ₹42,60,250 |
| Range | ₹43,54,201 to ₹46,90,426 | ₹28,63,136 to ₹36,37,843 | ₹41,47,801 to ₹50,14,195 |
| CAGR | 57.0% | 50.4% | 56.3% |
| Max drawdown | −40.0% | −36.4% | −37.4% |
| Sharpe | 1.57 | 1.56 | 1.61 |
| t score | 4.14 | 4.12 | 4.24 |
| Win rate | 49.1% | 54.4% | 51.1% |
| Trades per year | 50 | 31 | 28 |
| Average holding (days) | 137 | 216 | 245 |
| 2020 | 68.0% | 69.3% | 61.5% |
| 2021 | 152.6% | 116.1% | 179.6% |
| 2022 | 13.2% | 7.8% | −4.4% |
| 2023 | 87.0% | 88.6% | 127.4% |
| 2024 | 57.6% | 50.2% | 52.9% |
| 2025 | −7.4% | −7.1% | −11.0% |
| 2026 (to 11 Dec) | 72.4% | 57.8% | 69.1% |

| 18 other refresh days, medians | L (live) | R | Returns only |
| :--- | :--- | :--- | :--- |
| Ending value | ₹36,71,525 | ₹33,48,301 | ₹36,30,776 |
| Max drawdown (unluckiest day) | −39.5% (−41.5%) | −37.2% (−42.8%) | −39.3% (−45.5%) |
| Sharpe | 1.51 | 1.55 | 1.48 |
| Return 2020-2024 | 1,028% | 943% | 1,026% |
| Return 2025-2026 | 63.0% | 58.2% | 55.7% |
| Each run's 5 best stocks never bought | ₹17,38,047 | ₹15,85,938 | ₹20,74,103 |
| CUPID never bought | ₹22,56,485 | ₹22,38,172 | ₹24,19,016 |
| Days ahead of L | - | 6 | 8 |

| Check, fixed before running | R vs L |
| :--- | :--- |
| Ends higher in 7 of 7 runs on the last Monday | **Fail** (0) |
| Ends higher on at least 14 of 18 other days | **Fail** (6) |
| Higher in 2020-2024 and also in 2025-2026 | **Fail** (neither) |
| Higher without the 5 best stocks | **Fail** |
| Higher in at least 70 of 90 draws with missing stocks | **Fail** (32) |

- **Verdict: rejected.** Less profit on the live day and on most other days.
- **It is a good ranking, just not a better one.** It beat 100 of 100 random runs and fails the original pass mark only on the worst fall. About 10 of 20 stocks are shared with L after an average refresh.
- **It is a little calmer:** worst fall 2 to 4 points smaller at the median, about 40% fewer trades. Sharpe is about the same, so the lower risk only pays for the lower return.
- **The division probably costs profit.** "Returns only" ended above R in 73 of 90 draws with missing stocks, though on only 11 of 18 other days. Without the division the result is level with L. Probably because it pushes down volatile stocks, and big winners are often volatile (not measured).
- **"Returns only" is not a replacement either:** ahead of L on 8 of 18 days and in 57 of 90 draws, below the bars used here. It was run for information, not as a candidate.
- **A quirk of the formula:** when the summed return is negative, dividing by a larger volatility gives a better score. Negative scores never reached the top 20, and reached the top 100 at 3 of 83 refreshes (March to May 2020), so they affected only which holdings were kept.
- **Limits:** the nineteenth idea on the same history, and today's stock list flatters every version.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION X: ADD THE 12-MONTH RETURN, 4-MONTH VOLATILITY (run 2026-12-23)

Scripts: `scripts/test_volatility_rank.py` and `scripts/test_monthly_momentum.py --version X`. A follow-up to version R, chosen by the user after seeing its result. The only change from the live version L is the ranking:

**score = (3-month + 6-month + 9-month + 12-month return) / 4-month volatility**

Same definitions, costs and five checks as version R above. "Returns only" is this sum without the division, for information.

| Last Monday, median of 7 runs | L (live) | R | X | X, returns only |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹43,86,921 | ₹32,75,798 | ₹41,53,408 | ₹41,09,531 |
| Range | ₹43,54,201 to ₹46,90,426 | ₹28,63,136 to ₹36,37,843 | ₹41,06,765 to ₹41,86,754 | ₹31,17,476 to ₹42,54,795 |
| CAGR | 57.0% | 50.4% | 55.7% | 55.5% |
| Max drawdown | −40.0% | −36.4% | −36.3% | −37.8% |
| Sharpe | 1.57 | 1.56 | 1.68 | 1.58 |
| t score | 4.14 | 4.12 | 4.44 | 4.16 |
| Win rate | 49.1% | 54.4% | 55.4% | 54.3% |
| Trades per year | 50 | 31 | 24 | 20 |
| Average holding (days) | 137 | 216 | 276 | 324 |
| 2020 | 68.0% | 69.3% | 68.1% | 69.0% |
| 2021 | 152.6% | 116.1% | 140.2% | 120.8% |
| 2022 | 13.2% | 7.8% | −0.9% | 23.6% |
| 2023 | 87.0% | 88.6% | 96.8% | 87.7% |
| 2024 | 57.6% | 50.2% | 67.0% | 46.9% |
| 2025 | −7.4% | −7.1% | −4.8% | −10.9% |
| 2026 (to 11 Dec) | 72.4% | 57.8% | 65.8% | 78.5% |

| 18 other refresh days, medians | L (live) | R | X | X, returns only |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹36,71,525 | ₹33,48,301 | ₹38,54,567 | ₹45,09,032 |
| Max drawdown (unluckiest day) | −39.5% (−41.5%) | −37.2% (−42.8%) | −36.7% (−40.2%) | −38.8% (−42.7%) |
| Sharpe | 1.51 | 1.55 | 1.62 | 1.60 |
| Return 2020-2024 | 1,028% | 943% | 1,095% | 1,228% |
| Return 2025-2026 | 63.0% | 58.2% | 60.9% | 64.6% |
| Each run's 5 best stocks never bought | ₹17,38,047 | ₹15,85,938 | ₹20,21,989 | ₹24,52,752 |
| CUPID never bought | ₹22,56,485 | ₹22,38,172 | ₹26,64,695 | ₹30,07,139 |
| Days ahead of L | - | 6 | 9 | 11 |

| Check, fixed before running | X vs L | X, returns only (not judged) |
| :--- | :--- | :--- |
| Ends higher in 7 of 7 runs on the last Monday | **Fail** (0) | 0 |
| Ends higher on at least 14 of 18 other days | **Fail** (9) | 11 |
| Higher in 2020-2024 and also in 2025-2026 | **Fail** (not in 2025-2026) | Yes |
| Higher without the 5 best stocks | Pass | Yes |
| Higher in at least 70 of 90 draws with missing stocks | **Fail** (55) | 73 |

- **Verdict: no clear winner, so version L stays.** Profit is about level: slightly less on the live day, slightly more on a typical other day, ahead on half of them.
- **It is better than R:** ahead of it on 13 of 18 other days and in 67 of 90 draws.
- **It takes less risk for that profit:** higher Sharpe than L on 13 of 18 other days and in 73 of 90 draws, and a smaller worst fall on 17 of 18 days and in 77 of 90 draws. Half the trades. The checks judge profit only, so this did not count.
- **It depends less on single winners.** Without CUPID it is ahead of L on 17 of 18 days.
- **The division again lowers profit on most other days, and risk.** On the last Monday it made no real difference. "Returns only" ended above X on 12 of 18 days and in 69 of 90 draws, with a deeper worst fall. It does not pass all five checks either.
- **It beat 100 of 100 random runs** and fails the original pass mark only on the worst fall. Negative scores: never in the top 20, in the top 100 at 3 of 83 refreshes.
- **Limits:** the twentieth idea on the same history, adjusted after seeing the first formula's result, so any lead deserves extra doubt. Today's stock list flatters every version, most of all those that hold longest.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSIONS L AND X CHECKED ON THE 21ST (run 2026-12-23)

Script: `scripts/test_volatility_rank.py --date 21`. The user asked for this to decide whether version X can be used. Both versions are checked on the 21st of the month, or the next trading day, instead of the last Monday. Nothing else changes. Both were also run on every date from the 1st to the 28th, to see whether the 21st is a lucky date. The checks were fixed before running.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage:

| Medians | L, 21st (7 runs) | X, 21st (7 runs) | L, dates 1-28 | X, dates 1-28 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹34,38,084 | ₹43,60,646 | ₹37,04,804 | ₹37,61,915 |
| Range | ₹33,36,835 to ₹36,92,562 | ₹34,86,096 to ₹44,62,001 | ₹25,62,050 to ₹52,84,752 | ₹22,32,278 to ₹49,54,632 |
| CAGR | 51.5% | 56.8% | 53.1% | 53.5% |
| Max drawdown (deepest) | −40.1% (−41.2%) | −35.5% (−35.5%) | −39.6% (−42.6%) | −36.4% (−40.7%) |
| Sharpe | 1.44 | 1.70 | 1.49 | 1.61 |
| t score | 3.78 | 4.48 | 3.92 | 4.25 |
| Win rate | 50.0% | 54.9% | 48.3% | 54.6% |
| Trades per year | 52 | 23 | 52 | 24 |
| Average holding (days) | 134 | 283 | 133 | 278 |
| 2020 | 55.5% | 73.9% | 66.2% | 68.1% |
| 2021 | 164.3% | 145.6% | 132.6% | 159.7% |
| 2022 | −5.7% | 3.6% | 1.5% | 0.2% |
| 2023 | 115.6% | 80.4% | 108.1% | 71.7% |
| 2024 | 28.4% | 66.8% | 44.4% | 62.7% |
| 2025 | −4.7% | −7.8% | −9.3% | −5.7% |
| 2026 (to 11 Dec) | 70.7% | 70.5% | 71.5% | 73.5% |
| Return 2020-2024 | 962% | 1,231% | 1,043% | 1,109% |
| Return 2025-2026 | 62.2% | 62.0% | 57.4% | 63.8% |

| Other tests on the 21st, medians | L | X |
| :--- | :--- | :--- |
| Each run's 5 best stocks never bought | ₹18,01,821 | ₹20,78,018 |
| CUPID never bought | ₹23,39,387 | ₹29,35,275 |
| A random 20% of the stocks missing, 90 draws | ₹30,48,429 | ₹37,40,665 |

| Check, fixed before running | X vs L on the 21st |
| :--- | :--- |
| Ends higher in 7 of 7 runs | **Fail** (6) |
| Higher in 2020-2024 and also in 2025-2026 | **Fail** (level in 2025-2026) |
| Higher without the 5 best stocks | Pass |
| Higher in at least 70 of 90 draws with missing stocks | Pass (82) |
| Higher on at least 22 of the 28 dates | **Fail** (13) |

- **Verdict: X is not confirmed as more profitable.** It is clearly ahead on the 21st, but over all dates it is a coin toss.
- **The 21st is a good date for X and a below-average one for L.** X is also ahead on the 20th and 22nd, and behind on the 19th and from the 23rd to the 27th.
- **X on the 21st equals L on the last Monday:** ₹43,60,646 against ₹43,86,921.
- **Lower risk over the whole period** (not from 2024 on, see the next entry). X had a smaller worst fall on 26 of 28 dates and a higher Sharpe on 21. On the 21st its Sharpe was higher in 90 of 90 draws.
- **X depends on the date as much as L:** one run per date ends between ₹22,32,278 and ₹49,54,632.
- **Limits:** the same history again, so this is not new evidence from unseen data. The 28 dates overlap heavily and are not 28 separate tests. Today's stock list flatters X more, because it holds longer.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSIONS L AND X FROM JANUARY 2024 (run 2026-12-23)

Scripts: `scripts/test_volatility_rank.py --date 0 --start 2024-01-01` (last Monday) and `--date 21 --start 2024-01-01`; production and random portfolios from `scripts/test_monthly_momentum.py --version X --start 2024-01-01`. Both versions start fresh with ₹2,00,000 on 2024-01-01 and run to 2026-12-11. Rankings use earlier prices. Same costs and the same five checks as the previous entry.

| Medians | L, last Monday | X, last Monday | L, 21st | X, 21st | L, dates 1-28 | X, dates 1-28 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹5,19,793 | ₹4,77,457 | ₹4,57,960 | ₹5,56,878 | ₹4,64,403 | ₹5,55,192 |
| CAGR | 38.9% | 34.9% | 33.0% | 42.3% | 33.7% | 42.1% |
| Max drawdown | −30.3% | −33.8% | −31.6% | −35.1% | −31.4% | −34.4% |
| Sharpe | 1.10 | 1.09 | 0.93 | 1.26 | 0.97 | 1.27 |
| t score | 1.89 | 1.87 | 1.60 | 2.17 | 1.66 | 2.18 |
| Win rate | 41.5% | 39.1% | 41.1% | 43.0% | 40.7% | 47.7% |
| Trades per year | 55 | 30 | 59 | 27 | 58 | 27 |
| 2024 | 52.3% | 49.2% | 45.7% | 50.2% | 45.3% | 57.5% |
| 2025 | −2.8% | −0.7% | −6.7% | 0.9% | −7.1% | −0.5% |
| 2026 (to 11 Dec) | 75.5% | 61.2% | 68.5% | 83.7% | 72.4% | 76.0% |
| 5 best stocks never bought | ₹2,60,511 | ₹2,63,429 | ₹2,43,086 | ₹2,90,176 | - | - |
| CUPID never bought | ₹3,13,414 | ₹3,57,735 | ₹2,88,705 | ₹3,75,061 | - | - |

Over dates 1 to 28 the ending values range from ₹2,92,160 to ₹5,68,719 for L and from ₹4,36,927 to ₹6,21,409 for X. Same period: breakout strategy ₹4,27,962 with a worst fall of −13.5% and Sharpe 1.06; Nifty 500 ₹2,49,098, −18.8%.

| Check, fixed before running | X vs L, last Monday | X vs L, 21st |
| :--- | :--- | :--- |
| Ends higher in 7 of 7 runs | **Fail** (0) | Pass (7) |
| Higher in 2024 and also in 2025-2026 | **Fail** (neither) | Pass |
| Higher without the 5 best stocks | Pass | Pass |
| Higher in at least 70 of 90 draws with missing stocks | **Fail** (69) | Pass (89) |
| Higher on at least 22 of the 28 dates | Pass (26) | Pass (26) |

- **Verdict: X did better in this period on most dates, but not on the live one.** The last Monday is a good date for L and a poor one for X.
- **From 2020 X was ahead on only 13 of 28 dates,** so its lead comes from the recent years; L did better in 2023.
- **X fell further this time.** Its worst fall was deeper on 26 of 28 dates, always in the early-2025 fall. Within single years of the run from 2020 (one-off check) it fell less in 2020, 2021, 2022 and 2024 and more in 2025. So a smaller worst fall is not dependable.
- **Tax explains little:** if everything were sold at the end, X would still lead on 25 of 28 dates.
- **The breakout strategy fell far less** than both in this period, with about the same Sharpe as the last-Monday runs.
- **Limits:** under three years, no t score near 3.29. This is part of the same history that both rules were chosen on, not new evidence. The 28 dates overlap heavily.

---

### 🔬 VERSION X ON THE 21ST GOES LIVE (2026-12-23)

The user chose version X, checked on the 21st, over version L on the last Monday. The tests above show about the same profit, half the trades and no dependable difference in the worst fall.

- **Live code against the backtest, on real prices from 2020 (one-off check):** the live list used the same prices and gave the same ranking at 81 of 83 checks. At the other two (January and May 2024) a special Saturday session came just before the check, so the live list would use prices one session older.
- **From January 2019** (`scripts/live_strategy_report.py`, middle of 7 runs): ₹48,99,101, 49.6% a year, worst fall −38.4%, Sharpe 1.58, beta 0.87. *Corrected on 2026-12-24 (candle times, see the last entry): ₹47,03,608, 48.8%, −38.8%, 1.56, 0.86; the version L figures here were not rerun.* Version L on the last Monday: ₹47,80,720, 49.1%, −39.5%, 1.46, 0.87. It beat 100 of 100 random runs.
- **`momentum.start_date` is 2026-12-24.** Breakout holdings carry 2026-12-22, the day the Zerodha sync imported them, so the first list still clears them.
- **Known gap:** if both weekdays before the 21st are market holidays, no list is sent. Use `--rebalance`. It did not happen from 2020 to 2026.

---

### 🔬 MONTHLY MOMENTUM PORTFOLIO, VERSION X: SELL BELOW RANK 50, 75 OR 100 (run 2026-12-23)

Script: `scripts/test_exit_rank.py`. The user asked for this comparison. The live strategy (version X, 20 stocks, checked on the 21st) sells below rank 100. Only that cutoff changes; buying also stops at it. The earlier cutoff tests used version L's ranking. The checks were fixed before running. The rank-100 runs equal the X runs of the 21st entry above, all 138 of them.

₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage:

| Medians | 50, 21st (7 runs) | 75, 21st (7 runs) | 100, 21st (7 runs) | 50, dates 1-28 | 75, dates 1-28 | 100, dates 1-28 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹47,04,556 | ₹40,18,892 | ₹43,60,646 | ₹38,14,496 | ₹35,63,005 | ₹37,61,915 |
| Lowest | ₹42,00,148 | ₹39,24,201 | ₹34,86,096 | ₹25,72,936 | ₹21,49,666 | ₹22,32,278 |
| Highest | ₹48,20,478 | ₹41,92,530 | ₹44,62,001 | ₹51,22,280 | ₹41,46,213 | ₹49,54,632 |
| CAGR | 58.6% | 55.0% | 56.8% | 53.8% | 52.3% | 53.5% |
| Max drawdown (deepest) | −37.0% (−37.2%) | −36.8% (−36.8%) | −35.5% (−35.5%) | −38.3% (−41.2%) | −37.4% (−39.8%) | −36.4% (−40.7%) |
| Sharpe | 1.73 | 1.65 | 1.70 | 1.63 | 1.58 | 1.61 |
| t score | 4.55 | 4.35 | 4.48 | 4.29 | 4.16 | 4.25 |
| Win rate | 51.6% | 52.9% | 54.9% | 49.9% | 51.0% | 54.6% |
| Trades per year | 36 | 28 | 23 | 37 | 29 | 24 |
| Average holding (days) | 186 | 240 | 283 | 181 | 228 | 278 |
| Charges | ₹72,795 | ₹45,221 | ₹44,700 | ₹64,842 | ₹49,168 | ₹42,358 |
| Tax | ₹2,32,204 | ₹1,40,832 | ₹1,62,670 | ₹1,80,314 | ₹1,36,798 | ₹1,44,285 |
| 2020 | 76.9% | 70.8% | 73.9% | 65.6% | 67.4% | 68.1% |
| 2021 | 204.5% | 121.2% | 145.6% | 175.3% | 162.6% | 159.7% |
| 2022 | −7.5% | 6.9% | 3.6% | −6.0% | −2.0% | 0.2% |
| 2023 | 100.6% | 68.3% | 80.4% | 92.4% | 74.6% | 71.7% |
| 2024 | 34.0% | 64.3% | 66.8% | 45.9% | 51.8% | 62.7% |
| 2025 | −3.5% | −0.7% | −7.8% | −8.8% | −8.5% | −5.7% |
| 2026 (to 11 Dec) | 81.3% | 81.9% | 70.5% | 78.4% | 74.2% | 73.5% |
| Return 2020-2024 | 1,229% | 1,024% | 1,231% | 1,105% | 1,030% | 1,109% |
| Return 2025-2026 | 75.1% | 80.5% | 62.0% | 63.2% | 60.8% | 63.8% |

| Other tests on the 21st, medians | 50 | 75 | 100 |
| :--- | :--- | :--- | :--- |
| Each run's 5 best stocks never bought | ₹22,42,060 | ₹19,30,510 | ₹20,78,018 |
| CUPID never bought | ₹30,42,218 | ₹27,88,350 | ₹29,35,275 |
| A random 20% of the stocks missing, 90 draws | ₹36,22,955 | ₹38,15,445 | ₹37,40,665 |

| Check, fixed before running | 50 vs 100 | 75 vs 100 |
| :--- | :--- | :--- |
| Ends higher in 7 of 7 runs on the 21st | **Fail** (6) | **Fail** (2) |
| Higher in 2020-2024 and also in 2025-2026 | **Fail** (level in 2020-2024) | **Fail** (lower in 2020-2024) |
| Higher without the 5 best stocks | Pass | **Fail** |
| Higher in at least 70 of 90 draws with missing stocks | **Fail** (37) | **Fail** (39) |
| Higher on at least 22 of the 28 dates | **Fail** (16) | **Fail** (12) |

- **Verdict: no clear winner; nothing changes.** Rank 50 ends higher on the 21st itself, but over other dates and with missing stocks the three are about level.
- **Rank 100 trades least:** about a third fewer sales than rank 50 and lower charges. Its worst fall is about 2 points smaller than rank 50's, on 22 of 28 dates.
- **The cutoff matters much less with X's ranking than with L's,** where rank 100 clearly beat 50. The runs do not show why.
- **Tax on unsold gains does not change this (one-off check).** If everything were sold at the end, the medians over the 28 dates would be ₹35,35,543 (50), ₹33,00,585 (75) and ₹34,88,895 (100), with 50 ahead of 100 on 15 dates and 75 on 12.
- **Limits:** the same history again, so this is not new evidence. The 28 dates overlap heavily. Today's stock list flatters longer holding, so rank 100 most. No random portfolios were run.

**Follow-up: dates 15 to 25, and rank 50 on the 22nd.** The user asked which date from the 15th to the 25th and which cutoff work best. One run per date, medians over the 11 dates: rank 50 ₹41,52,034, rank 75 ₹38,64,354, rank 100 ₹37,83,719. Rank 50 beat rank 100 on 8 of the 11. The highest of the 33 combinations was the 22nd with rank 50 (₹51,22,280), and its neighbours were good too. It was picked after seeing the results, so it was then tested with missing stocks (`scripts/test_exit_rank.py --missing 22`): 90 draws, the same random 20% of the stocks missing from every version. Pass mark, fixed before running: higher in at least 70 of 90.

| Medians of 90 draws | 22nd, 50 | 22nd, 75 | 22nd, 100 | 21st, 50 | 21st, 75 | 21st, 100 (live) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹39,37,999 | ₹32,70,285 | ₹34,81,916 | ₹36,87,761 | ₹35,96,799 | ₹37,03,256 |
| One draw in ten ends below | ₹25,28,866 | ₹23,19,667 | ₹23,44,671 | ₹24,44,241 | ₹24,54,008 | ₹25,29,670 |
| Max drawdown | −37.6% | −36.2% | −36.4% | −38.0% | −36.2% | −36.5% |
| Sharpe | 1.63 | 1.53 | 1.57 | 1.59 | 1.58 | 1.61 |
| Trades per year | 34 | 26 | 22 | 34 | 26 | 21 |
| Draws in which 50 on the 22nd ends higher | - | 65 | **64, fail** | 58 | 55 | **48, fail** |

- **Verdict: not confirmed; the 21st with rank 100 stays.** Against the live rule it is about a coin toss, and the middle draw ends only 1% higher.
- **Most of the ₹7 lakh lead on the full stock list was luck** of which stocks each version held.

---

### 🔬 LIVE STRATEGY WITH ₹5,000 ADDED EVERY MONTH (run 2026-12-24)

Script: `scripts/sip_report.py`, report: `reports/live_strategy_sip.html`. The user asked for this comparison. Both sides follow the live strategy (version X, 20 stocks, checked on the 21st, sell below rank 100) from 2019-01-01 to 2026-12-11, starting with ₹2,00,000, after charges, tax and 0.1% slippage. The SIP side gets ₹5,000 before the open of the first trading day of each month, 95 times from February 2019. The money waits for the next check and only makes new purchases bigger; holdings are never topped up, as in the live strategy. The live side equals `scripts/live_strategy_report.py`.

Returns, Sharpe and falls marked * have the additions taken out (daily return = value / (previous value + addition)).

| Middle of 7 runs | SIP | Live, nothing added | Same SIP in Nifty 50 | Same SIP in Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Money put in | ₹6,75,000 | ₹2,00,000 | ₹6,75,000 | ₹6,75,000 |
| Ending value | ₹90,33,510 | ₹47,03,608 | ₹12,12,483 | ₹13,27,753 |
| Range of 7 runs | ₹86,47,333 to ₹92,26,848 | ₹44,54,331 to ₹50,20,216 | - | - |
| Profit | ₹83,58,510 | ₹45,03,608 | ₹5,37,483 | ₹6,52,753 |
| XIRR | 51.3% | 48.8% | 11.3% | 13.0% |
| Return per year* | 50.1% | 48.8% | 11.5% | 13.0% |
| Max drawdown* | −34.1% | −38.8% | −38.4% | −38.3% |
| Sharpe* | 1.62 | 1.56 | 0.37 | 0.44 |
| Average cash | 3.4% | 2.0% | - | - |
| Charges / tax | ₹48,847 / ₹4,04,557 | ₹28,351 / ₹2,10,357 | - | - |

| Fresh start | Put in, SIP | End, SIP | End, live | Live + additions as cash | Return, SIP* | Return, live | Worst fall, SIP* | Worst fall, live | Runs with the higher return: SIP* |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026 so far | ₹2,55,000 | ₹3,61,202 | ₹3,04,298 | ₹3,59,298 | 45.7% | 52.1% | −11.9% | −12.4% | 0 of 7 |
| Last 12 months | ₹2,60,000 | ₹3,57,473 | ₹2,91,704 | ₹3,51,704 | 40.6% | 45.9% | −10.6% | −11.3% | 0 of 7 |
| Last 2 years | ₹3,20,000 | ₹5,55,467 | ₹2,98,670 | ₹4,18,670 | 74.5% | 49.3% | −28.6% | −29.6% | 7 of 7 |
| Last 5 years | ₹5,00,000 | ₹20,18,308 | ₹11,64,185 | ₹14,64,185 | 472.8% | 482.1% | −33.6% | −33.7% | 1 of 7 |
| Since January 2019 | ₹6,75,000 | ₹90,33,510 | ₹47,03,608 | ₹51,78,608 | 2,423.2% | 2,251.8% | −34.1% | −38.8% | 6 of 7 |

| Checked on days 1 to 28, since January 2019, medians | SIP | Live | SIP better |
| :--- | :--- | :--- | :--- |
| Ending value | ₹79,77,629 | ₹42,47,273 | - |
| Return per year* | 47.7% | 46.9% | 16 of 28 |
| Max drawdown* | −34.6% | −37.7% | 27 of 28 |
| Sharpe* | 1.55 | 1.51 | 18 of 28 |

- **Verdict: adding money works, and no rule has to change.** The ₹4,75,000 added became ₹43,29,902. The SIP ended above live plus the additions kept as cash on all 28 dates.
- **It does not make the strategy itself better.** With the additions taken out, the return per year is about the same.
- **The smaller worst fall is not general.** It is about 3 to 5 points from 2019, but 0.1 to 1 point from the four later starts.
- **Limits:** today's stock list flatters both sides, the rules were chosen after seeing most of this period, and the 28 dates overlap heavily. Tax on unsold gains is not included. No random portfolios were run.

**Follow-up: fresh start on 2024-01-01, and is the added money used?** (`scripts/sip_report.py --start 2024-01-01`, report `reports/live_strategy_sip_from_2024-01-01.html`, run 2026-12-24.) Same rules, 35 additions. Both reports now show margin invested, cash and cumulative P&L month by month.

| Middle of 7 runs, 2024-01-01 to 2026-12-11 | SIP | Live, nothing added | Same SIP in Nifty 50 |
| :--- | :--- | :--- | :--- |
| Money put in | ₹3,75,000 | ₹2,00,000 | ₹3,75,000 |
| Ending value | ₹7,95,512 | ₹5,29,012 | ₹4,27,362 |
| Profit | ₹4,20,512 | ₹3,29,012 | ₹52,362 |
| XIRR | 37.3% | 39.2% | 5.9% |
| Return per year* | 34.8% | 39.1% | 6.2% |
| Max drawdown* | −34.0% | −35.1% | −15.8% |
| Sharpe* | 1.08 | 1.20 | 0.05 |
| Average cash | 5.0% | 3.6% | - |

| End of | Put in | Margin invested | Value of stocks | Cash | Account value | Cumulative P&L |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2024 | ₹2,55,000 | ₹2,46,072 | ₹3,57,978 | ₹73 | ₹3,58,051 | +₹1,03,051 |
| 2025 | ₹3,15,000 | ₹3,25,863 | ₹4,18,529 | ₹6,436 | ₹4,24,965 | +₹1,09,965 |
| 2026 (to 11 Dec) | ₹3,75,000 | ₹3,58,225 | ₹7,90,504 | ₹5,008 | ₹7,95,512 | +₹4,20,512 |

- **The money is used, often with a delay.** In 19 of 35 checks less than ₹5,000 was left afterwards; the most left was ₹28,105 (August 2025). Four checks bought nothing.
- **The SIP earned a lower rate here:** behind live on 26 of 28 dates (median 37.5% vs 42.1% a year*). It still ended above live plus the additions as cash on all 28.
- **The profit is not secured.** Closed trades made −₹10,983 and open ones +₹4,31,495. CUPID alone is 32% of the account and ₹2,36,264 of the profit. Selling everything would add about ₹39,446 of tax.
- **The 7 runs hardly differ here** (SIP by ₹75, live by ₹674), so they say little about luck. The 28 dates are the better guide.

**Follow-up: all the data, from 2018-06-01** (`scripts/sip_report.py --start 2018-06-01`, report `reports/live_strategy_sip_from_2018-06-01.html`, run 2026-12-24.) Prices begin on 2017-06-01 and the ranking needs 12 months, so this is the earliest possible start. First check 2018-06-21, 312 stocks ranked; 102 additions.

- **Bug found and fixed:** up to November 2018, 10 stocks have candles stamped 09:15 or later instead of 00:00. Joined with the others, one trading day became two rows, which disturbed the rankings that look back into 2018. `load_universe_data()` now drops the time. The January 2019 figures above are the corrected ones (before: SIP ₹91,36,033, live ₹48,99,101). `daily/`, used by all backtests from 2020, has no such stamps, and the 2024 run did not change.

| Middle of 7 runs, 2018-06-01 to 2026-12-11 | SIP | Live, nothing added | Same SIP in Nifty 50 | Same SIP in Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Money put in | ₹7,10,000 | ₹2,00,000 | ₹7,10,000 | ₹7,10,000 |
| Ending value | ₹91,31,619 | ₹44,70,053 | ₹13,01,628 | ₹14,11,864 |
| Range of 7 runs | ₹87,38,534 to ₹1,00,23,720 | ₹41,74,468 to ₹46,13,581 | - | - |
| XIRR | 46.7% | 43.9% | 10.9% | 12.4% |
| Return per year* | 44.2% | 43.9% | 10.9% | 11.9% |
| Max drawdown* | −34.5% | −38.6% | −38.4% | −38.3% |
| Sharpe* | 1.49 | 1.44 | 0.33 | 0.39 |
| Tax | ₹4,19,133 | ₹1,93,425 | - | - |

| SIP, by year | 2018 (Jun) | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (11 Dec) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Return* | −3.4% | 14.1% | 82.2% | 114.4% | 2.9% | 93.4% | 75.3% | −10.8% | 69.8% |
| Realised P&L in the year | −₹11,822 | −₹12,293 | ₹12,250 | ₹3,43,296 | ₹3,31,875 | ₹8,29,770 | ₹19,12,876 | ₹6,21,710 | −₹4,53,561 |
| Account value at the end | ₹2,21,742 | ₹3,20,508 | ₹6,84,101 | ₹15,60,667 | ₹16,68,980 | ₹33,18,816 | ₹58,94,531 | ₹53,24,001 | ₹91,31,619 |

- **Same picture as from 2019:** over dates 1 to 28 the return per year* is 42.4% against 42.1% (SIP ahead on 17), worst fall −35.7% against −38.6%. The SIP ended above live plus the additions as cash on all 28.
- **The start was slow:** below the August 2018 peak for 490 days (−19.0%), and the realised P&L so far was still negative at the end of 2020.
- **Where the profit is:** ₹35,74,098 realised, ₹52,66,654 unrealised, ₹4,19,133 tax. CUPID made ₹32,88,090, 37% of it. Selling everything would add about ₹6,50,781 of tax.
- **Random picks:** 100 portfolios with the same money and as many trades ended between ₹13,73,732 and ₹63,57,309 (middle ₹23,51,750, against ₹13,01,628 for the Nifty 50). The SIP beat all 100. That gap over the index shows how much today's stock list flatters everything here.

### Live strategy on MidSmallcap 400 + Microcap 250 (650 stocks) instead of the Nifty 500

`scripts/test_universe.py`, run 2026-12-24. Version X, 20 stocks, sell below rank 100, checked on the 21st, ₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage. MidSmallcap 400 is the Nifty 500 without its 100 largest companies; Microcap 250 is the next 250. Lists of 2026-12-24. The Nifty 500 runs equal the earlier ones exactly. 611 of the 650 stocks are used (gaps above 20% or no prices); STLTECH has no prices in `daily/` and is missing everywhere.

| | Nifty 500 (live) | MidSmallcap 400 | Microcap 250 | 650 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹43,60,646 | ₹41,58,225 | ₹34,41,117 | ₹61,63,845 |
| CAGR | 56.8% | 55.7% | 51.5% | 65.0% |
| Worst fall | −35.5% | −36.9% | −41.1% | −40.2% |
| Sharpe | 1.70 | 1.68 | 1.49 | 1.85 |
| Win rate / trades a year / average holding | 54.9% / 23 / 283 days | 59.6% / 20 / 322 days | 64.0% / 13 / 477 days | 52.3% / 25 / 264 days |
| 2020-2024 / 2025-2026 | 1231% / 62% | 1090% / 80% | 1183% / 34% | 1662% / 81% |
| Ending value, dates 1 to 28, median | ₹37,61,915 | ₹36,41,368 | ₹29,76,480 | ₹57,13,991 |
| Without its 5 best stocks | ₹20,78,018 | ₹22,73,588 | ₹19,68,741 | ₹29,38,431 |
| 0.5% slippage, dates 1 to 28, median | ₹34,50,221 | ₹30,87,834 | ₹28,64,788 | ₹53,70,306 |
| Middle of 100 random portfolios | ₹9,92,879 | ₹10,10,056 | ₹11,91,692 | ₹11,14,164 |
| Ahead of live: runs / draws of 90 / dates of 28 | - | 2 / 62 / 12 | 1 / 10 / 6 | 7 / 80 / 25 |
| Pass mark (six checks fixed before running) | - | fails 5 | fails 6 | passes all 6 |

**Follow-up, added after the 650 list passed, to try to break it** (`--follow-up`). No trades on days with one price all day, and a stock is bought only if its median turnover over the 126 days before the check reached a limit; smaller ones are ranked after all others. "750" is the Nifty 500 plus Microcap 250. Medians over dates 1 to 28.

| Turnover needed, crore a day | Nifty 500 | 650 | 750 | 650 ahead: dates of 28 / draws of 90 |
| :--- | :--- | :--- | :--- | :--- |
| none | ₹36,91,034 | ₹54,26,925 | ₹51,08,105 | 25 / 78 |
| 1 | ₹35,40,014 | ₹43,66,206 | ₹47,55,206 | 25 / 51 |
| 5 | ₹28,52,348 | ₹25,29,716 | ₹27,85,508 | 6 / 4 |
| 10 | ₹24,34,536 | ₹17,89,213 | ₹21,47,414 | 0 / 0 |

- **Verdict: passed, but not reliable enough to adopt.** The lead depends on stocks that traded little at the time. With a limit of ₹1 crore a day it is smaller and close to a coin toss when stocks are missing; with ₹5 crore it is gone.
- **Why that matters:** today's lists include companies that were tiny in 2020 because they grew since. Of the Microcap 250, only 120 could be ranked in January 2020. Equally small companies that shrank or were delisted are missing. This data cannot separate a real small-company effect from that hindsight; lists as they were at the time could.
- **The limit is a rough test, not proof:** it also removes small stocks that could really have been bought. Orders here are small, about ₹10,000 at first and ₹3 lakh at the end. The live list also ends lower with a limit, so part of its own result has the same weakness.
- **The gain comes from adding microcaps, not from dropping the 100 largest:** MidSmallcap 400 alone does not beat the Nifty 500, and 750 does about as well as 650.
- **Risk:** a deeper worst fall than live on 20 of 28 dates, and a worse 2022 on 26 of 28 (median −11.9% against 0.2%).
- **Newer years, where hindsight matters less:** 650 is ahead on 20 of 28 dates in 2025-2026 (median 76% against 64%), below the 22 asked of the whole period.
- **Limits:** the 28 dates overlap heavily, and three stocks (CUPID, SIGMAADV, V2RETAIL) made about half of the 650 list's profit in one run.

### Live strategy on the Nifty Smallcap 500, compared with the other lists

`scripts/test_universe.py`, run 2026-12-24 after the results above, with the same rules and pass mark. Report: `scripts/universe_html.py` writes `reports/universe.html`. NSE's list of 2026-12-24 is close to Smallcap 250 plus Microcap 250, but 9 microcaps are not in it and 8 other companies were added to the prices (Raymond, 3M India, P&G Hygiene and others). 466 stocks used. All earlier numbers are unchanged.

| | Nifty 500 (live) | 650 | Smallcap 500 |
| :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹43,60,646 | ₹61,63,845 | ₹58,49,153 |
| CAGR / worst fall / Sharpe | 56.8% / −35.5% / 1.70 | 65.0% / −40.2% / 1.85 | 63.7% / −40.3% / 1.78 |
| Ending value, dates 1 to 28, median | ₹37,61,915 | ₹57,13,991 | ₹57,46,906 |
| Worst fall, dates 1 to 28, median | −36.4% | −38.4% | −40.4% |
| 2022 / 2025-2026, dates 1 to 28, median | 0.2% / 64% | −11.9% / 76% | −18.9% / 66% |
| Without its 5 best stocks | ₹20,78,018 | ₹29,38,431 | ₹26,70,012 |
| Middle of 100 random portfolios | ₹9,92,879 | ₹11,14,164 | ₹11,64,877 |
| Ahead of live: runs / draws of 90 / dates of 28 | - | 7 / 80 / 25 | 7 / 87 / 25 |
| Only stocks above ₹1 crore a day: ending value, dates / draws ahead | ₹35,40,014 | ₹43,66,206, 25 / 51 | ₹45,00,906, 23 / 61 |
| Only stocks above ₹5 crore a day | ₹28,52,348 | ₹25,29,716, 6 / 4 | ₹22,34,840, 4 / 3 |
| Only stocks above ₹10 crore a day | ₹24,34,536 | ₹17,89,213, 0 / 0 | ₹11,31,106, 0 / 0 |

- **Verdict: passed all six checks, but not reliable enough to adopt**, for the same reason as the 650 list: today's list includes companies that were tiny and grew.
- **The limits say less here.** Only 66 Smallcap 500 stocks traded ₹5 crore a day in January 2020 and 41 traded ₹10 crore, so the strategy had fewer than the 100 ranks it uses. ₹1 crore (156 stocks) is the fairer test.
- **About level with the 650 list:** ahead of it on 17 of 28 dates, but with a slightly lower Sharpe and deeper falls.
- **More risk than live:** 2022 was worse on 28 of 28 dates and the worst fall deeper on 23.
- **Little lead in recent years, where hindsight matters less:** ahead of live on 17 of 28 dates in 2025-2026.

### Live strategy with the index lists as they stood at the time

`scripts/test_dated_lists.py`, run 2026-12-24. Version X, 20 stocks, sell below rank 100, checked on the 21st, ₹2,00,000 from 2020-01-01 to 2026-12-11, after charges, tax and 0.1% slippage. At every check only the index members of that day can be bought; a holding that left the index is sold at the next check. "Today" uses the members of 2026-12-11 all along, as every earlier test did.

Data: member lists from github.com/marketcalls/india-index-pit-universe (unofficial, MIT, commit 10bd1e2); 137 former members from Zerodha; 28 that Zerodha no longer lists from NSE's daily price files, adjusted for splits and bonuses. Every member at the first check of each year has prices. Three property trusts that joined in September 2026 are left out. A stock is not bought in the 12 months after an opening gap above 20%, the live app's rule; the earlier tests removed such stocks from the start.

| | Nifty 500, dated | MidSmallcap 400, dated | Smallcap 250, dated | Nifty 500, today | MidSmallcap 400, today | Smallcap 250, today |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹14,67,604 | ₹15,21,621 | ₹11,93,438 | ₹43,68,547 | ₹37,23,354 | ₹41,78,822 |
| CAGR | 33.8% | 34.5% | 29.8% | 56.9% | 53.3% | 55.9% |
| Worst fall | −37.1% | −35.8% | −39.0% | −35.5% | −36.1% | −39.5% |
| Sharpe / t | 1.07 / 2.81 | 1.12 / 2.95 | 0.94 / 2.47 | 1.71 / 4.51 | 1.59 / 4.19 | 1.57 / 4.13 |
| Ending value, dates 1 to 28, median | ₹12,82,740 | ₹15,82,516 | ₹11,12,611 | ₹38,82,056 | ₹36,61,071 | ₹36,09,787 |
| Lowest to highest of the 28 dates | ₹10,07,520 to ₹15,89,389 | ₹12,54,734 to ₹23,56,509 | ₹9,60,589 to ₹14,37,846 | ₹29,04,195 to ₹53,34,866 | ₹21,60,482 to ₹46,12,949 | ₹22,70,143 to ₹52,24,511 |
| 2025 / 2026, dates 1 to 28, median | −15.5% / 27.9% | −15.4% / 36.8% | −17.2% / 25.0% | −2.2% / 74.1% | −4.9% / 71.3% | −4.8% / 75.3% |
| Without its 5 best stocks | ₹9,11,548 | ₹10,24,507 | ₹8,21,074 | ₹20,95,545 | ₹21,72,980 | ₹18,20,147 |
| Middle of 100 random portfolios | ₹5,42,821 | ₹5,48,680 | ₹5,92,891 | ₹10,16,611 | ₹10,99,477 | ₹13,12,175 |
| Random portfolios beaten | 100 | 100 | 99 | 99 | 99 | 100 |

- **Main finding: hindsight made about two thirds of the tested profit.** On the live list, ₹14.68 lakh instead of ₹43.69 lakh, and a CAGR of 33.8% instead of 56.9%. Today's list ends higher on 28 of 28 dates and in 90 of 90 draws with missing stocks, for all three indices.
- **Where it came from:** in one run with today's Nifty 500 list, 64 of 190 purchases were companies that were not in the index at the time. They made ₹32,01,822 of ₹43,43,344 profit. CUPID made ₹15,19,054; it joined the Nifty 500 in September 2026.
- **The strategy still worked:** the Nifty 500 index itself turned ₹2,00,000 into about ₹4,90,000 (13.8% a year, without dividends, charges or tax), and the dated run beats 100 of 100 random portfolios picked from the same dated lists. But t is 2.81 (3.29 needed), so luck is not ruled out, and the rules themselves were chosen on today's lists.
- **MidSmallcap 400 instead of the Nifty 500, both dated: not better under the pass mark.** It passes 5 of 6 checks (7 of 7 runs, 89 of 90 draws, 27 of 28 dates, a higher Sharpe on 26) and fails one: on the 21st it was behind in 2025-2026 (10.0% against 16.0%). Over the dates 1 to 28 it was ahead in those years (median 15.9% against 7.6%, 23 dates), so that failure may be specific to the 21st. It is not caused by demergers: on the 21st neither list held a stock through one. Turnover was not limited, and a limit is what removed the lead of the smaller-company lists above. **Smallcap 250 fails all six.**
- **Not covered:** Microcap 250, so the 650 and Smallcap 500 lists above are still untested without hindsight. The breakout strategy and the other studies in this log use today's lists too and are probably flattered as well; by how much is not measured.

**Checks.** With today's list and the earlier gap rule the script gives the earlier results exactly (₹37,61,915 median for the Nifty 500, ₹36,41,368 for MidSmallcap 400). A calculation without the backtest engine (top 20 each month, no costs) shows the same drop: 5.9 times the money dated, 18.3 times with today's list. The newest dated lists equal NSE's files except for HEGRAPHITE and its placeholder DUMMYHEG; the older dates were not checked against NSE's own lists. The method for the NSE files was tried on 6 companies Zerodha still lists: 5 match within 0.2%, and TATASTEEL differs by a few rupees a share because Zerodha also takes some dividends out of old prices (at least those of June 2024 and June 2025). The highest random runs with today's list (up to ₹10.44 crore) come from unusable prices, probably RAINBOW before May 2022; the middles are not affected.

### MidSmallcap 400 + Microcap 250 (650 stocks) with the lists as they stood at the time

`scripts/test_dated_650.py`, run 2026-12-24. Version X, 20 stocks, sell below rank 100, checked on the 21st, ₹2,00,000 from 2021-06-30 to 2026-12-11, after charges, tax and 0.1% slippage. Only members on the day of the check can be bought. New here: no trade on a day with one price all day, and for the lists marked "1 crore" a stock is bought only if its median turnover over 126 days was at least ₹1 crore a day. The live list has no such limit, as in the live app. The pass mark was fixed before running: the same six checks as above.

The Microcap 250 was launched in May 2021, so there is no older list and the 2020 crash is not in this test. Its members were rebuilt from NSE's notices (`scripts/build_microcap_lists.py`), starting from the official list of 2021-06-12: 33 change dates and 615 removals without a contradiction, never a stock that was also in the Nifty 500, and the last list equals NSE's own of 2026-12-24 except for one placeholder. Every member of every list has prices (218 more from Zerodha, 14 delisted ones from NSE's daily files).

| | Nifty 500 (live) | 650, 1 crore | MidSmallcap 400, 1 crore | Smallcap 250 + Microcap 250, 1 crore |
| :--- | :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹6,25,342 | ₹8,40,569 | ₹7,05,463 | ₹6,54,778 |
| CAGR / worst fall / Sharpe | 23.7% / −34.4% / 0.77 | 30.7% / −33.1% / 0.98 | 26.5% / −37.8% / 0.84 | 24.7% / −40.9% / 0.76 |
| Ending value, dates 1 to 28, median | ₹5,78,975 | ₹7,66,102 | ₹6,93,274 | ₹7,53,671 |
| CAGR / worst fall, dates 1 to 28, median | 21.9% / −36.7% | 28.4% / −34.0% | 26.1% / −37.6% | 28.0% / −34.9% |
| 2022 / 2023, dates 1 to 28, median | −0.1% / 51.4% | −12.2% / 83.3% | −6.4% / 67.9% | −15.1% / 90.7% |
| 2025 / 2026, dates 1 to 28, median | −13.0% / 28.3% | −16.5% / 47.1% | −13.2% / 36.0% | −17.4% / 44.0% |
| Without its 5 best stocks | ₹4,76,436 | ₹5,62,003 | ₹4,68,026 | ₹4,88,104 |
| Middle of 100 random portfolios / beaten | ₹3,58,924 / 100 | ₹3,81,107 / 100 | ₹3,52,949 / 100 | ₹3,79,151 / 98 |
| Ahead of live: runs / draws of 90 / dates of 28 | - | 7 / 80 / 27 | 7 / 90 / 27 | 7 / 67 / 28 |
| Pass mark (six checks) | - | passes all 6 | fails 2 | fails 2 |

- **Verdict: 650 passes all six checks without hindsight. Adopted by the user on 2026-12-24.** The live code gave the same 20 purchases in the same order as this test on 8 past check dates, one or two a year from July 2021 to November 2026.
- **But the lead could still be luck.** It is about 5 points a year (log returns, average of the 28 dates) with a t of only about 1, and resampling blocks of six months gives about 1 chance in 9 that there is no lead. This check was added after seeing the results, outside the script. The strategy itself has t 2.29 on this list (3.29 needed).
- **Bumpier years:** behind live in 2022 (−12.2% against −0.1%) and 2025, ahead in 2023, 2024 and 2026. The worst fall is a little smaller on all 28 dates.
- **The trading limit hardly matters now:** without a limit ₹7,75,604, with ₹5 crore ₹7,89,597 (27 and 28 dates ahead). In the earlier test on today's lists the lead was gone at ₹5 crore, because the limit was then removing companies that had been tiny. The largest order was 0.1% of a stock's daily turnover.
- **Costs:** with 1% slippage a side against 0.1% for live, 650 is still ahead on 26 of 28 dates (₹6,88,094).
- **Hindsight again:** with today's 650 list the same rules end at ₹16,05,607 instead of ₹7,66,102, and today's Nifty 500 at ₹14,59,986 instead of ₹5,78,975.
- **Limits:** five and a half years, mostly rising; the 28 dates overlap heavily; the Nifty 500, Midcap 150 and Smallcap 250 lists are from an unofficial source; the strategy's rules were chosen on today's Nifty 500. The Nifty 500 index ended at ₹3,58,570 (11.5% a year, worst fall −18.8%), so all these lists earned more but fell about twice as far.
- **Detailed report:** `scripts/live_650_report.py` (writes `reports/live_650_2021_present.html`) takes the middle run on the 21st: ₹8,40,569, 30.1% a year over calendar time (30.7% above counts 252 trading days a year), 177 closed trades, 44.6% winners, profit factor 1.99. Realised profit is ₹2,92,469 and ₹3,65,091 was still unrealised on 2026-12-11. Microcap 250 members made 63% of the profit before tax, Midcap 150 members 4%. The 21st ranks 6th of 28 days.
- **With ₹5,000 added every month:** `scripts/sip_report.py --live-650`, report `reports/live_650_sip.html`, run 2026-12-24. 66 additions, ₹5,30,000 put in, ended at ₹15,68,421 (range of 7 runs ₹15,45,424 to ₹15,81,898), against ₹8,40,569 with nothing added, ₹11,70,569 with the additions kept as cash, and ₹7,43,445 for the same money in the Nifty 50. XIRR 29.9%. With the additions taken out the SIP returned 29.6% a year against 30.1%, worst fall −33.7% against −33.0%; over dates 1 to 28 27.8% against 27.9%, ahead on 13. ₹6,39,998 of the ₹10,38,421 profit was unrealised at the end. It beat 100 of 100 random portfolios with the same money. Fresh starts on later days returned a little less than without additions in 7 of 7 runs each.

### Nifty 500 or 650 stocks over ten years, lists as they stood at the time

`scripts/test_10yr.py`, run 2026-12-25; the user's idea. Version X on the 21st, 20 stocks, sell below rank 100, ₹2,00,000, after charges, tax and 0.1% slippage, ₹1 crore trading limit for 650, 12 December 2016 to 11 December 2026. All prices are one fresh download. The pass mark was fixed before any return was seen. 2021 to 2026 had led to the choice of 650, so only the new years, 12 December 2016 to 30 June 2021 as a separate test, could confirm it.

The Microcap 250 did not exist before May 2021. Until June 2021 a stand-in is used (`scripts/build_10yr_data.py lists`): the 250 largest companies by market value outside the Nifty 500 among the 1,000 most traded, renewed each April and October. This recipe was chosen from four because it shares most companies with NSE's own list since October 2021 (205 of 250 on average); returns were not looked at. NSE's market values start in January 2019, so earlier ones are carried back with each share's price, and 8 to 23 companies per list before 2019 are estimated from their turnover (mostly ones that were gone by then).

| Median of dates 1 to 28 | Nifty 500, new years | 650, new years | Nifty 500, ten years | 650, ten years |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹7,03,316 | ₹8,95,133 | ₹19,81,590 | ₹35,29,866 |
| CAGR / worst fall / Sharpe | 32.4% / −43.8% / 1.13 | 39.8% / −47.8% / 1.29 | 26.2% / −43.8% / 0.87 | 33.9% / −47.8% / 1.07 |
| Lowest to highest end | ₹5,09,334 to ₹7,73,786 | ₹7,73,208 to ₹11,46,355 | ₹14,33,448 to ₹24,14,543 | ₹26,58,447 to ₹45,23,709 |
| The 21st, middle of 7 runs | ₹7,32,990 | ₹8,50,907 | ₹22,33,741 | ₹33,57,864 |
| Without its 5 best stocks, the 21st | ₹4,91,700 | ₹5,79,111 | ₹12,45,370 | ₹23,17,821 |
| 650 ahead: runs of 7 / draws of 90 / dates of 28 | - | 7 / 88 / 27 | - | 7 / 89 / 28 |
| The same dates with 0.5% slippage for 650 | - | 27 | - | 28 |
| Pass mark (six checks) | - | fails 1: worst fall | - | fails 1: worst fall (information) |

| Year, median of dates | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Nifty 500 | 83.9% | −26.7% | 14.0% | 68.4% | 85.8% | 2.4% | 47.6% | 27.8% | −16.2% | 28.8% |
| 650 | 97.3% | −23.1% | 2.5% | 86.7% | 131.7% | −17.3% | 85.8% | 39.8% | −18.8% | 48.6% |

- **Verdict: undecided, so the live 650 stays.** It passes the five profit checks in the new years, but its worst fall is 4 points deeper and the limit was 2.
- **Where the deeper fall comes from:** the small-company decline from January 2018 to February 2020 (−41.2% against −35.8%). In the corona crash alone 650 fell slightly less (−34.8% against −36.8%). Both were back at their old high in August or September 2020 on most dates.
- **Since July 2021 it is the other way round:** −33.5% against −37.0%, shallower on 28 of 28 dates.
- **The stand-in does not seem to flatter:** used from July 2021 on, it ends at 0.92 times the official list. The weaker method of the oldest lists, values carried back, was tried on October 2021 to March 2024 with only the March 2024 file: it shares 211 of 250 companies with NSE's lists (215 the normal way) and ends level with the official list (1.00 times; 37 of its companies had no prices and were left out). But 43% of the early purchases and 58% of the early profit come from it.
- **The fresh data repeats the earlier test:** from July 2021 the medians are ₹5,72,451 and ₹7,83,424 (₹5,78,975 and ₹7,66,102 before).
- **MidSmallcap 400 alone**, which needs no stand-in: ₹23,23,223 over ten years, but ₹6,83,289 in the new years, no better than the Nifty 500. So the lead in the new years rests on the rebuilt microcap list.

Added after seeing the result, outside the script (information only), medians of the dates over ten years: with 15% always in cash (reset daily, no cost or interest) 650 ends at ₹23,82,287 with a worst fall of −42.0%, better than the Nifty 500 on both. Without CUPID 650 ends at ₹30,44,240 and without ADANIGREEN at ₹29,53,853 (Nifty 500: ₹19,45,955 and ₹16,20,760), without GNFC and VEDL, whose old prices are distorted, at ₹34,70,504 (₹19,53,226); ahead on 28 of 28 dates each time. Of all 3-year periods ending at a month end, 650 was ahead in 88%.

The lead could still be luck: 5.7 points a year over ten years (monthly log returns, average of the 28 dates), t 1.70, and resampling blocks of six months gives about a 6% chance that there is no lead. New years alone: 5.8 points, t 1.28, 13%. Since July 2021: 5.6 points, t 1.15, 13%.

**Limits:** the rules were chosen on later data, so the returns themselves are probably too high for both lists; the 28 dates overlap heavily; stocks that stopped trading are sold at their last close (3 per run for 650, none for the Nifty 500; GEOMETRIC, GSKCONS, HEXAWARE, POLARIS, PRICOL and UPERGANGES, all mergers, buyouts or restructurings and none of them an insolvency); today's tax rules for long-term gains are used for 2017 too. The Nifty 500 index ended at ₹6,84,086 (13.3% a year without dividends, worst fall −38.3%).

### Adding the Nifty 500 to the live 650 stocks (750 stocks), lists as they stood at the time

`scripts/test_dated_650.py`, run 2026-12-24; the user's idea. The Nifty 500 already contains the MidSmallcap 400, so adding it to the 650 only adds the 100 largest companies. Same period, rules, costs and ₹1 crore trading limit as the section above. Fixed before running: the same six checks, but against the live 650, and with 0.5% slippage for both lists in the last check. All 1,400 earlier rows of the script came out identical.

| | 650 (live) | 750 |
| :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹8,40,569 | ₹7,42,171 |
| CAGR / worst fall / Sharpe | 30.7% / −33.1% / 0.98 | 27.7% / −32.5% / 0.88 |
| Ending value, dates 1 to 28, median | ₹7,66,102 | ₹6,65,796 |
| CAGR / worst fall / Sharpe, dates 1 to 28, median | 28.4% / −34.0% / 0.89 | 25.1% / −34.6% / 0.80 |
| 2022 / 2023 / 2024, dates 1 to 28, median | −12.2% / 83.3% / 38.0% | −12.1% / 68.4% / 32.9% |
| 2025 / 2026, dates 1 to 28, median | −16.5% / 47.1% | −15.9% / 43.5% |
| Without its 5 best stocks | ₹5,62,003 | ₹4,63,892 |
| 20% of the stocks missing, median of 90 draws | ₹7,18,673 | ₹7,02,977 |
| Ahead of 650: runs / draws of 90 / dates of 28 | - | 0 / 32 / 1 |
| Pass mark (six checks) | - | fails all 6 |

- **Verdict: rejected; keep the 650.**
- **Why:** about 8% of the purchases were large companies, and together they made about nothing (median −₹1,338 over the 28 dates, +₹1,847 on the 21st). They took places that smaller companies would have had.
- **No protection either:** the worst fall is smaller on only 8 of 28 dates and the Sharpe higher on 1. In 2022 the two are level.
- **The trading limit does not change it:** 750 ends at ₹6,67,479 without a limit and ₹6,81,115 with ₹5 crore, against ₹7,75,604 and ₹7,89,597 for 650.
- **Different from the follow-up on today's lists**, where 750 was ahead of 650 with a ₹1 crore limit (₹47,55,206 against ₹43,66,206): those lists use hindsight and cover 2020 to 2026, so this test counts for more.
- **Limits:** five and a half years, mostly good for small companies, and the 28 dates overlap heavily. With stocks missing the gap is small.

### The live 650 plus the 250 most traded companies below them (900 stocks), lists rebuilt every month

`scripts/test_dated_900.py`, run 2026-12-24; from the user's question about the Nifty 1000. That index is the Nifty 500, the Microcap 250 and 250 smaller companies. Its 100 largest companies were rejected in the section above, so only the 250 are new. Same period, rules, costs and ₹1 crore trading limit. Fixed before running: the same six checks against the live 650, with 0.5% slippage for 900 against 0.1% for 650 in the last one.

NSE launched the Nifty 1000 on 12 November 2026 and has no older list. `scripts/build_next250.py` uses a stand-in: on the 1st of each month, the 250 companies outside the 750 with the highest median turnover over the 126 trading days before, traded on 90% of those days and not in the BZ series. 1,086 companies were in it at some time; 548 had no prices yet (521 from Zerodha, 27 built from NSE's daily files). In December 2026 it shares 157 of 250 companies with NSE's own list, so this is a test of heavily traded smaller companies, not of the exact Nifty 1000.

| | 650 (live) | 900 |
| :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹8,40,569 | ₹10,88,882 |
| CAGR / worst fall / Sharpe | 30.7% / −33.1% / 0.98 | 37.1% / −37.5% / 1.16 |
| Ending value, dates 1 to 28, median | ₹7,66,102 | ₹10,60,680 |
| CAGR / worst fall / Sharpe, dates 1 to 28, median | 28.4% / −34.0% / 0.89 | 36.4% / −37.9% / 1.13 |
| 2022 / 2023 / 2024, dates 1 to 28, median | −12.2% / 83.3% / 38.0% | −16.8% / 81.9% / 60.0% |
| 2025 / 2026, dates 1 to 28, median | −16.5% / 47.1% | −19.1% / 71.9% |
| Without its 5 best stocks | ₹5,62,003 | ₹5,56,270 |
| 20% of the stocks missing, median of 90 draws | ₹7,33,538 | ₹10,82,349 |
| Middle of 100 random portfolios / beaten | ₹3,70,930 / 100 | ₹3,66,434 / 100 |
| Ahead of 650: runs / draws of 90 / dates of 28 | - | 7 / 87 / 27 |
| Pass mark (six checks) | - | fails 1: without its 5 best stocks |

Follow-up, added while the first run was going (information only), medians over dates 1 to 28:

| | Ending value | Worst fall | Dates ahead of 28 | Draws ahead of 90 | 2025-2026 (dates ahead) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 650 | ₹7,66,102 | −34.0% | - | - | 24% |
| 900 | ₹10,60,680 | −37.9% | 27 | 87 | 39% (25) |
| 900, the 250 changed twice a year as NSE does | ₹9,79,863 | −36.5% | 27 | 71 | 36% (24) |
| 650 without CUPID | ₹6,80,026 | −34.0% | - | - | 12% |
| 900 without CUPID | ₹7,28,158 | −40.1% | 19 | 73 | −7% (0) |
| 900 twice a year, without CUPID | ₹7,49,029 | −37.0% | 18 | 47 | −1% (3) |

- **Verdict: not better under the pass mark; keep the 650.** It fails narrowly, on one check: without the 5 best stocks the two are about level (900 is ahead in 3 of the 7 runs).
- **One stock explains most of the lead.** CUPID, bought in August or September 2025 when it was in neither index, made about ₹3.7 lakh of the ₹6.3 lakh the extra companies earned on the 21st. The rise is real (Zerodha's prices match NSE's), but without it the lead shrinks from ₹2.9 lakh to ₹0.5 lakh, and in 2025-2026 900 is behind on all 28 dates.
- **Not worthless:** up to 2024 900 is ahead on 25 of 28 dates even without CUPID, and costs do not explain it away (ahead on 25 dates with the higher slippage).
- **Rougher:** the worst fall is deeper on 26 of 28 dates, and 2022 was worse on 24 and 2025 on 20.
- **The trading limit:** at ₹5 crore a day 900 ends at ₹9,25,314 against ₹7,89,597, ahead on 23 dates.
- **Checks:** 125 runs of the 650 equal `reports/dated_650.csv`. Runs with missing stocks and random picks draw from more companies, so they differ. Every new Zerodha file was compared with NSE's daily files. Over all 28 dates, and in the runs behind the failed check, no extra stock was held through an opening gap above 20%; the STAR demerger of 2024-12-06 costs both lists about the same.
- **Limits:** the stand-in list; five and a half years, mostly good for small companies; the 28 dates overlap heavily.

### All 1,000 stocks of the Nifty 1000 against the live 650, five years

`scripts/test_nifty1000.py`, report `scripts/nifty1000_report.py` (`reports/nifty1000_vs_live.html`, and `reports/nifty1000_stocks.csv` with one row for each stock), run 2026-12-24. Asked for by the user as a fresh test: NSE's official list, all prices downloaded again, no stock left out for an earlier result. Version X, 20 stocks, sell below rank 100, checked on the 21st, ₹2,00,000 from 2021-12-23, after charges, tax and 0.1% slippage, bought only above ₹1 crore a day, as live.

- **Official lists:** NSE's Nifty 1000 of 2026-12-24 and the live app's 647 stocks of that day, all the way back, to 2026-12-23. This uses hindsight.
- **As it was:** the members on each check day, to 2026-12-11. The 250 smallest are the stand-in described in the section above. The fresh prices again, and older folders only for companies that have left the list.

Fixed before running: a separate verdict for each way, by the same six checks (1000 pays 0.5% slippage against 0.1% in the last one).

| | Official: 650 | Official: 1000 | As it was: 650 | As it was: 1000 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹12,72,479 | ₹9,28,204 | ₹6,02,048 | ₹6,33,659 |
| CAGR (252 days) / worst fall / Sharpe | 45.6% / −34.4% / 1.39 | 36.6% / −37.1% / 1.14 | 25.3% / −31.8% / 0.80 | 26.6% / −35.7% / 0.82 |
| Ending value, dates 1 to 28, median | ₹11,60,752 | ₹9,25,222 | ₹5,80,911 | ₹6,26,609 |
| 2022 / 2023 / 2024, dates 1 to 28 | −8.5% / 101.1% / 82.6% | −11.9% / 81.6% / 92.8% | −10.3% / 82.0% / 42.6% | −19.7% / 71.0% / 58.3% |
| 2025 / 2026, dates 1 to 28 | −8.3% / 82.9% | −13.5% / 73.5% | −15.8% / 47.9% | −18.3% / 70.1% |
| Without its 5 best stocks | ₹6,01,917 | ₹4,92,621 | ₹4,03,517 | ₹3,36,159 |
| Without its best stock, dates 1 to 28 | ₹8,79,224 | ₹7,08,509 | ₹5,17,659 | ₹4,31,719 |
| No trading limit, dates 1 to 28 | ₹12,68,512 | ₹13,61,107 | ₹5,91,875 | ₹6,11,702 |
| 1000 ahead: runs / draws of 90 / dates of 28 | - | 0 / 3 / 3 | - | 7 / 67 / 19 |
| Pass mark (six checks) | - | fails all 6 | - | fails 5 |

- **Verdict: not better either way; keep the 650.**
- **Official lists:** on the 21st the 353 stocks outside the live list were 58 of 181 purchases and made 6% of the profit, in places better 650 stocks would have had.
- **As it was, 1000 ends slightly higher** (ahead on 19 dates), but CUPID made 48% of its profit on the 21st. Without each run's best stock it is ahead on 2 of 28 dates. Its worst fall is deeper on 26 dates and 2022 was worse on 27.
- **Without the ₹1 crore rule** 1000 is ahead on 22 of 28 dates with the official lists. In the four dates examined about a third of that profit came from stocks trading under ₹1 crore a day when bought (SIGMAADV, NPST at about ₹7 lakh), which today's list only holds because they grew. With the lists as they were it is ahead on 17 dates.
- **Nothing skipped:** all 1,000 stocks have prices; 966 were ranked at least once, 711 reached the top 100 at some check and 163 were bought. The other 34 were listed under 12 months before the last check. At the first check, in January 2022, only 748 of the 1,000 were listed.
- **Price check:** against NSE's daily files 878 of 996 stocks have the same daily change (within 2 points) on every day, 107 differ on 1 to 3 days and 11 on 4 to 7; the 3 property trusts were not compared, and HINDWAREAP is itself built from NSE's files. The 650 with the lists as they were ends at ₹6,02,061 with the fresh prices and ₹6,09,698 with the old ones. The only false loss held was the STAR demerger, in both lists.
- **Different from the ₹8.41 lakh above** because this test starts in December 2021 and not in July 2021.
- **Limits:** five years, mostly good for smaller companies; the 28 dates overlap heavily; no dividends.

### Not buying stocks that are hard to sell: trade-to-trade series, or often locked at the daily price limit

`scripts/test_circuit_filter.py`, run 2026-12-24. The user saw flat candles in SIGMAADV, second on the dry-run list. They are days locked at the 5% price limit, not days without trading: on 2026-10-01 5,42,861 shares (about ₹58 crore) traded, all at ₹1,076.90. On the 24th it had 8 such days in the last 126 and was in the BE series (delivery only, no selling on the day of purchase).

Live 650-stock rule, lists as they stood, ₹1 crore a day, July 2021 to 11 December 2026. A flagged stock is not bought and the next rank takes its place; holdings are kept. Series come from NSE's daily files, always of the last trade before the check. Fixed before running: the six checks against the live rule, 0.5% slippage for both in the last one, worst fall reported but not judged. The limit of 5 days was set after seeing SIGMAADV, and before any returns.

| | Live | No BE/BZ | No locked (5+ days of 126) | Neither |
| :--- | :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹8,40,569 | ₹6,91,565 | ₹7,70,630 | ₹6,17,010 |
| CAGR / worst fall / Sharpe | 30.7% / −33.1% / 0.98 | 26.0% / −35.6% / 0.82 | 28.6% / −30.7% / 0.92 | 23.4% / −33.6% / 0.74 |
| Ending value, dates 1 to 28, median | ₹7,66,102 | ₹6,86,405 | ₹7,63,630 | ₹6,52,899 |
| CAGR / worst fall / Sharpe, dates 1 to 28, median | 28.4% / −34.0% / 0.89 | 25.8% / −34.7% / 0.81 | 28.3% / −32.9% / 0.91 | 24.7% / −33.6% / 0.78 |
| Without its 5 best stocks | ₹5,62,003 | ₹4,35,971 | ₹5,12,865 | ₹4,30,555 |
| 20% of the stocks missing, median of 90 draws | ₹7,18,673 | ₹6,57,599 | ₹6,82,441 | ₹6,25,535 |
| Ahead of live: runs of 7 / draws of 90 / dates of 28 | - | 0 / 15 / 4 | 0 / 20 / 13 | 0 / 5 / 4 |
| Smaller worst fall, dates of 28 | - | 11 | 20 | 17 |
| Pass mark (six checks) | - | fails all 6 | fails all 6 | fails all 6 |

Purchases of the live rule over all 28 dates, price change before costs (the dates overlap, so these are not independent):

| Bought while | Purchases | Stocks | Winners | Median | Mean | Mean without the best stock | Worst 5% |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| In BE or BZ | 850 | 45 | 54% | 3.5% | 31.8% | 19.1% | −33% |
| 5+ one-price days | 334 | 20 | 43% | −2.3% | 27.3% | 20.1% | −43% |
| None of these | 4,611 | 278 | 49% | 0.1% | 20.6% | 18.3% | −34% |

- **Verdict: rejected; keep the live rule.** Leaving out BE stocks clearly costs profit and does not reduce the worst fall. Leaving out locked stocks costs nothing over all dates but gains nothing either.
- **BE stocks did as well as the others,** also without the best one (CGPOWER).
- **Locked stocks had fewer winners and a worse bad end** (−43% against −34%), but that is 20 stocks, and BCG alone made 18 of the 33 purchases that lost 35% or more. The filter makes the worst fall about 1 point smaller and helped in 2022 (26 of 28 dates), but cost profit in 2021 (behind on all 28).
- **Getting stuck was very rare:** the backtest could not make 32 sales on the check day, of roughly 5,000 in 28 runs. 29 of them were at the upper limit, where a sale is normally possible; only 2 were at the lower limit (VEEDOL, August 2021, sold 10% and 15% lower a month later). One had no candle (TVSHLTD). This counts days locked from open to close; the stricter runs below also cover opens at the limit.
- **Other settings:** 1, 3 and 10 days end at ₹6,73,463, ₹7,73,779 and ₹7,60,625, ahead on 6, 13 and 9 dates. Selling flagged holdings too: ₹6,91,349, ahead on 6.
- **Stricter trading changes nothing** (no purchase at an open at the upper limit, no sale at an open at the lower limit): live ₹7,70,067, no BE ₹6,70,472 (ahead on 2 dates), no locked ₹7,61,956 (13).
- **SIGMAADV itself** was bought on all 28 dates, between October and December 2026, and is still held in each: too recent to say anything.
- **Checks:** 159 runs of the live rule equal `reports/dated_650.csv`; every ranked member had a known series before each check; in the no-BE run on the 21st, no BE stock was bought and BE holdings were kept.
- **Limits:** few cases, most from 2021 (about 9 of the top 20 were in BE at a check then, 1 to 3 since), so recent years say little: in 2025 and 2026 no BE is ahead on 15 of 28 dates each. A prevented sale waits a month here; by hand it can be tried again the next day. Purchases are about ₹10,000 to ₹40,000, so filling larger orders is not tested.

### Leaving the market on a weekly Nifty 500 Supertrend (1, 2.5) sell signal, into cash or gold

`scripts/test_regime_filter.py`, report `scripts/regime_filter_report.py`, run 2026-12-24. The user's idea: when the Nifty 500 closes a week below its weekly Supertrend (ATR 1, multiplier 2.5), sell every stock and buy nothing until a weekly close above it. Meanwhile hold cash, or GOLDBEES.

Live 650-stock rule, lists as they stood, ₹1 crore a day, July 2021 to 11 December 2026. The signal is used at the first open after the week has closed. Stocks are bought back at once from a fresh ranking, not at the next monthly check. Gold pays charges and slippage but no STT, and its gains (all short term) are taxed at 30% plus cess. Fixed before running: the six checks against the live rule, 0.5% slippage for both in the last one, worst fall and Sharpe reported but not judged.

| | Live | Cash | Gold |
| :--- | :--- | :--- | :--- |
| Ending value, the 21st, middle of 7 runs | ₹8,40,569 | ₹5,77,328 | ₹7,80,174 |
| CAGR (252 days) / worst fall / Sharpe | 30.7% / −33.1% / 0.98 | 21.8% / −18.0% / 0.88 | 28.9% / −24.4% / 1.01 |
| Ending value, dates 1 to 28, median | ₹7,66,102 | ₹5,72,923 | ₹7,73,519 |
| CAGR / worst fall / Sharpe, dates 1 to 28, median | 28.4% / −34.0% / 0.89 | 21.7% / −18.0% / 0.88 | 28.7% / −24.9% / 1.00 |
| 2022 / 2023 / 2024, dates 1 to 28 | −12.2% / 83.3% / 38.0% | −9.9% / 77.5% / 41.5% | −4.4% / 95.2% / 35.4% |
| 2025 / 2026, dates 1 to 28 | −16.5% / 47.1% | −9.0% / 22.4% | 25.4% / 6.3% |
| Without its 5 best stocks | ₹5,62,003 | ₹4,82,002 | ₹6,47,988 |
| 20% of the stocks missing, median of 90 draws | ₹7,18,673 | ₹5,61,533 | ₹7,39,272 |
| Ahead of live: runs of 7 / draws of 90 / dates of 28 | - | 0 / 0 / 1 | 0 / 50 / 16 |
| The same with 0.5% slippage, dates of 28 | - | 0 | 9 |
| Smaller worst fall / higher Sharpe, dates of 28 | - | 28 / 10 | 28 / 23 |
| Pass mark (six checks) | - | fails all 6 | fails 5 |

The six exits, change from the close before selling to the close before buying back, on the 21st:

| Sold | Bought back | Live strategy | Nifty 500 | GOLDBEES price | Gold version, after costs and April tax |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2021-11-29 | 2022-07-25 | 2.1% | −2.5% | 4.6% | −0.2% |
| 2022-12-26 | 2023-05-02 | 15.3% | 1.2% | 9.8% | 7.8% |
| 2024-10-21 | 2025-04-21 | −23.1% | −7.5% | 22.0% | 15.3% |
| 2025-08-04 | 2025-09-22 | 3.7% | 3.6% | 11.4% | 8.4% |
| 2026-01-27 | 2026-04-20 | 9.4% | 0.7% | −2.1% | −9.1% |
| 2026-09-15 | 2026-11-09 | 0.1% | 2.7% | −6.8% | −7.1% |

- **Verdict: not better on profit; nothing adopted.** With gold the profit is about the same as live and the worst fall about 9 points smaller; with cash the worst fall is about half but a quarter of the ending value is lost.
- **One exit decides it.** Only October 2024 to April 2025 avoided a large loss. In the other five the live strategy did not lose money. After costs and April tax the gold version did better in 2 of the 6. The filter was out of stocks 37% of the time.
- **Depends on the setting,** dates 1 to 28 with gold: (1, 2) ₹5,12,707, (1, 3) ₹6,92,644, (10, 3) ₹5,93,204, ahead of live on 0, 4 and 1 dates. With cash none is ahead on any date, and the worst falls are −28% to −35%.
- **Timing is not proven:** the same signal moved to 100 random other times ends at a median of ₹5,70,509 with gold; the real one beats 77 of them, and 90 on worst fall (cash: 82 and 93).
- **Gold rose from ₹40.52 to ₹104.37** in the period and gave ₹1,52,051 of profit before tax on the 21st. The gold version's own worst fall came from gold: −24.4% from 29 January to 23 March 2026.
- **More tax:** ₹17,031 live, ₹58,700 cash and ₹1,07,092 gold on the 21st.
- **Other ways** (dates 1 to 28): buying back at the next monthly check ends at ₹5,97,367 (cash) and ₹7,69,212 (gold); gold traded at the close ₹7,80,224; gold taxed at 20% ₹7,79,601.
- **With the 2020 crash,** Nifty 500 list as it stood, no trading limit, from January 2020, median of 28 dates: live ₹12,93,225 (worst fall −38.4%), cash ₹9,46,095 (−15.4%), gold ₹13,88,012 (−24.4%); gold ahead on 22 dates. 2021 was far worse with the filter (5.7% against 97.0%). Information only.
- **Checks:** 159 runs of the live rule equal `reports/dated_650.csv`; on the 21st every stock was sold on the signal day, none was held at a check while out, and 20 were bought at each return. The signal is the same with index history from 2017 and without the weekend sessions.
- **Limits:** six exits on the same days in every run, so the 28 dates and 90 draws are far from independent. Cash earns nothing. Gold is sold and stocks are bought at the same open, which needs the sale money to be usable at once.

### A fixed share in gold against the weekly Supertrend filter, judged on the worst fall

`scripts/test_gold_share.py`, report `scripts/gold_share_report.py`, run 2026-12-24, after the user said that reducing drawdowns matters (this ends the waiver of 2026-12-22). Live 650-stock rule with 20 to 50% in GOLDBEES, brought back to that share at the first check of each year by resizing every stock by the same factor, against the filter above. Full charges, slippage and tax: gold short term at 30% plus cess, long term (12 months since July 2024) at 12.5% without the ₹1.25 lakh exemption. "Sold" is the ending value less the tax due if everything were sold that day.

Fixed before this run, but after a rough version without gold tax had shown the likely order: six checks on the worst fall (7 runs, 22 of 28 dates, 70 of 90 draws, both periods, 22 of 28 dates on the Nifty 500 list from 2020, and at least 95% of the other's "sold" value).

| Dates 1 to 28, median | Live | Filter, cash | Filter, gold | 20% gold | 30% gold | 40% gold | 50% gold |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Worst fall | −34.0% | −18.0% | −24.9% | −26.8% | −22.9% | −19.4% | −18.8% |
| Average fall / days over 20% down | −11.7% / 29% | −5.8% / 0% | −4.8% / 1% | −7.1% / 4% | −5.6% / 1% | −4.4% / 0% | −3.8% / 0% |
| Ending value | ₹7,66,102 | ₹5,72,923 | ₹7,73,519 | ₹7,83,760 | ₹7,77,368 | ₹7,64,010 | ₹7,13,132 |
| Sold | ₹7,25,103 | ₹5,68,185 | ₹7,67,113 | ₹7,33,436 | ₹7,27,357 | ₹7,16,842 | ₹6,65,356 |
| Sharpe | 0.89 | 0.88 | 1.00 | 1.06 | 1.13 | 1.19 | 1.18 |
| Smaller fall than the filter with gold: dates of 28 / draws of 90 | 0 / 0 | 28 / 90 | - | 4 / 27 | 27 / 84 | 28 / 90 | 28 / 90 |
| Checks against the filter with gold | - | - | - | fails 5 | fails 3 | fails 2 | fails 1 |
| Checks against live | - | fails 1 (value) | passes | passes | passes | passes | fails 1 (value) |
| Nifty 500 list from January 2020: worst fall | −38.4% | −15.4% | −24.4% | −30.2% | −26.7% | −23.7% | −21.0% |
| The same: sold | ₹12,54,216 | ₹9,31,891 | ₹13,67,624 | ₹11,35,455 | ₹10,91,335 | ₹10,36,790 | ₹9,57,646 |
| Gold growing 8% a year: worst fall | −34.0% | −18.0% | −26.1% | −27.7% | −24.2% | −20.7% | −19.4% |
| The same: sold | ₹7,25,103 | ₹5,68,185 | ₹6,39,645 | ₹6,82,076 | ₹6,36,216 | ₹5,91,966 | ₹5,33,128 |
| Reset in July: worst fall / sold | - | - | - | −28.0% / ₹7,06,855 | −24.7% / ₹6,90,311 | −21.5% / ₹6,48,734 | −19.9% / ₹6,34,809 |
| Never reset: worst fall / sold | - | - | - | −28.7% / ₹6,83,533 | −25.7% / ₹6,57,192 | −22.3% / ₹6,42,712 | −19.8% / ₹6,05,053 |

- **Verdict: 20, 30 and 40% gold and the filter with gold are each better than live by this pass mark; no fixed share is better than the filter on all six checks.** Nothing adopted.
- **40% gold falls less than the filter** in every run, date and draw since 2021, but keeps 93.4% of its value (95% needed), and its worst fall in 2021 to 2024 alone was larger (−19.3% against −16.7%).
- **The 2020 crash favours the filter:** on that list 40% gold has a similar worst fall but three quarters of the filter's value.
- **The filter rests on its setting,** median worst fall with gold over dates 1 to 28 of −27% to −34% for (1, 2), (1, 3) and (10, 3); a fixed 40% stays between −19% and −22% whenever it is reset.
- **Gold grew about 19% a year.** At 8% all versions with gold end 6 to 26% below live; the smaller falls remain.
- **The January reset was lucky:** in 2026 it sold gold on the 21st at ₹127.00, days before the peak. In July 40% keeps 89% of live's value, below the 95% mark.
- **Corrects the rough check** of the same day, which made 30% look at least as good as the filter: with tax and the 2020 data it is not.
- **Checks:** 477 runs of live and the filter equal `reports/regime_filter.csv`. **Limits:** as for the filter above.

### The Supertrend filter with 100% gold, over all the data

An earlier version of `scripts/half_gold_report.py`, run 2026-12-24. The user first chose the filter of the two tests above with 100% gold, and changed it to half gold the same day (next section): all money in GOLDBEES while the Nifty 500 is below its weekly Supertrend (1, 2.5), otherwise all in stocks. (A fixed 40% was built first by misunderstanding. Neither went live.) Same rules, costs and tax. Three separate tests of ₹2,00,000, each to 2026-12-11; they must not be joined, because the stock lists differ. On the 21st, the first column is the middle of 7 runs with slightly different DP charges; the other two are single runs.

| | 650 as it stood, July 2021 | Nifty 500 as it stood, January 2020 | Today's Nifty 500, June 2018 |
| :--- | :--- | :--- | :--- |
| 21st, filter: ending value / a year / worst fall | ₹7,80,174 / 28.4% / −24.4% | ₹14,36,012 / 32.8% / −24.4% | ₹27,89,061 / 36.2% / −24.4% |
| 21st, stocks only | ₹8,40,569 / 30.1% / −33.0% | ₹14,89,031 / 33.5% / −37.2% | ₹44,53,933 / 43.9% / −38.6% |
| 21st, Nifty 500 index | ₹3,58,570 / 11.3% / −18.8% | ₹4,89,541 / 13.8% / −38.3% | ₹5,20,021 / 11.9% / −38.3% |
| Dates 1 to 28, median, filter | ₹7,73,519 / 28.2% / −24.9% | ₹13,88,012 / 32.2% / −24.4% | ₹25,09,003 / 34.5% / −24.4% |
| Dates 1 to 28, median, stocks only | ₹7,66,102 / 27.9% / −34.0% | ₹12,93,225 / 30.8% / −38.4% | ₹40,15,538 / 42.1% / −38.6% |
| Smaller worst fall / higher value, dates of 28 | 28 / 16 | 28 / 22 | 28 / 0 |
| Sold value against stocks only | 106% | 109% | 66% |

- **Smaller falls everywhere, profit about the same.** The 2018 test uses today's list, so its stock profit, and with it the cost of being out, is far too high.
- **2020:** worst fall in the year −10.8% against −36.0% for stocks only and −38.3% for the index. But 2021 on that list was +4.6% against +108.9%.
- **The worst fall is now gold's:** 29 January to 23 March 2026 −24.4% against −10.2% for stocks only. Both stays of 2026 lost money.
- **Every switch one trading day late** (a Friday holiday can do that live), dates 1 to 28: ₹8,21,004, worst fall −24.4%, so it did no harm. The gain is chance.
- **The live code written then was checked against the backtest** day by day over several exits and returns, with a monthly check while out and the whole scan with a fake Zerodha; it has since been removed. The 450 days of index candles used live give the same state as the full history on 411 of 411 days checked.
- **Not in the app:** the April tax.
- GOLDBEES has no price on 2018-11-07 and 2019-05-07; the day before is used. No gold trade falls on them.

### The filter with 50% gold and 50% cash

`scripts/half_gold_report.py`, report `reports/half_gold.html`, run 2026-12-24. The user's change: after a sell signal only half of the money buys GOLDBEES, the other half stays cash and earns nothing. The two are not rebalanced during a stay; a stock sold late also goes half into gold. Everything else as in the section above.

| Median of dates 1 to 28: ending value / a year / worst fall | 50% gold, 50% cash | 100% gold | Stocks only |
| :--- | :--- | :--- | :--- |
| 650 as it stood, July 2021 | ₹6,69,756 / 24.8% / −18.2% | ₹7,73,519 / 28.2% / −24.9% | ₹7,66,102 / 27.9% / −34.0% |
| Nifty 500 as it stood, January 2020 | ₹11,76,610 / 29.1% / −15.8% | ₹13,88,012 / 32.2% / −24.4% | ₹12,93,225 / 30.8% / −38.4% |
| Today's Nifty 500, June 2018 (hindsight) | ₹20,61,752 / 31.5% / −16.5% | ₹25,09,003 / 34.5% / −24.4% | ₹40,15,538 / 42.1% / −38.6% |

- **Smaller worst fall than stocks only on 28 of 28 dates in all three tests; higher ending value on 3, 7 and 0.** After tax it keeps 92%, 92% and 55% of the stocks-only value. The 95% mark used for the gold shares above is missed.
- **On the 21st, from July 2021:** ₹6,72,489 (24.9% a year, −18.0%, Sharpe 0.99) against ₹7,80,174 with 100% gold and ₹8,40,569 with stocks only. Tax ₹79,655 against ₹16,991 for stocks only.
- **It still rests on the setting:** (1, 2) ₹4,69,138 / −27.7%, (1, 3) ₹6,17,510 / −33.3%, (10, 3) ₹5,65,809 / −32.4%.
- **Other checks,** same dates: every switch one day late ₹7,26,076 / −16.4%; 0.5% slippage ₹6,09,254 / −19.9%; gold growing 8% a year ₹6,11,715 / −19.1%; 20% of the stocks missing ₹6,55,436 / −19.6% (90 draws).
- **What carries it,** a one-off check on 14 of the 28 dates: the full filter ends at ₹6,75,036. Without the October 2024 to April 2025 exit it ends at ₹5,27,654; without any one of the other five it ends higher (₹6,93,575 to ₹7,68,850). Stocks only: ₹7,65,269.
- **Timing not proven:** on the 21st it beats 79 of 100 copies with the signal moved to random times (median ₹5,04,886); 11 of the 100 beat stocks only.
- **The signal did pick weaker periods:** on the 21st the live stocks grew 1.5% a year during sell signals and 50.3% during buy signals; the Nifty 500 −1.2% and 19.6%; gold about 19% in both.
- **Years,** median of 28 dates, filter against stocks only: 2021 15.4% / 39.6%, 2022 −7.2% / −12.2%, 2023 86.1% / 83.3%, 2024 37.6% / 38.0%, 2025 8.1% / −16.5%, 2026 14.1% / 47.1%. Sharpe 0.99 / 0.89.
- **Verdict: rejected.** The user removed the filter on 2026-12-24 and the live strategy stays in stocks all the time. It was never committed or deployed from this session. The live code written for it (exit list, buy-back list, gold without a slot) was removed; only the research scripts remain.

### Buying when the weekly CCI (50) falls below −150

`scripts/test_weekly_cci.py`, run 2026-12-25; the user's idea. Buy when a stock's weekly CCI (length 50) crosses below −150, sell when it crosses below −100, at the first open of the next week. It is already below −100 at the purchase, so it must first recover above −100. The usual form, selling once CCI crosses above −100, was run beside it for information. The pass mark was fixed before running. 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, 20 stocks at 1/20 each, after charges, tax and 0.1% slippage, ₹1 crore a day limit for 650. Chosen here, not by the user: the number of stocks, lowest CCI first when places are short, and no stock with an opening gap above 20% in the last 12 months.

| Median of 7 runs | As written, 650 | Sell above −100, 650 | As written, Nifty 500 | Sell above −100, Nifty 500 | Live 650, 21st |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹4,61,791 | ₹89,095 | ₹6,16,063 | ₹1,24,207 | ₹33,57,864 |
| A year | 8.9% | −7.9% | 12.1% | −4.7% | 33.2% |
| Worst fall | −70.6% | −71.2% | −51.6% | −62.1% | −47.7% |
| Sharpe | 0.21 | −0.82 | 0.37 | −0.67 | 1.07 |
| Winning trades | 43% | 60% | 46% | 64% | 49% |
| Trades a year / days held | 21 / 312 | 59 / 83 | 17 / 376 | 60 / 79 | 31 / 220 |
| Cash | 4% | 39% | 2% | 41% | 1% |
| 2017-2021 / 2022-2026 | 28% / 83% | −50% / −10% | 73% / 80% | −43% / 11% | 479% / 189% |

The Nifty 500 index, without costs or dividends: ₹6,84,086, 13.3% a year, worst fall −38.3%.

- **Fails all five checks:** 0 of 7 runs, 0 of 90 draws with missing stocks, ₹2,48,060 against ₹23,17,821 without the 5 best stocks, behind in both halves, and a worst fall of −70.6% against −47.8%.
- **It buys falling stocks and holds them while they keep falling.** The worst fall runs from January 2018 to March 2020: 2018 −24.5%, 2019 −29.3%. There is no stop, and a stock that never recovers above −100 is never sold.
- **Order of the signals** (650 list, 100 random orders): as written ₹1,85,362 to ₹8,54,037, median ₹3,92,873; 3 of 100 beat the index. Sell above −100: ₹66,632 to ₹1,21,188, none.
- **Every signal as a trade of its own** (650, before costs): as written 2,735 trades, average +29.4% in 311 days, 14.1 points above the index, but the median is +0.6%, 4.7 points below it, and only 37% beat it. That lead comes from signals of 2020, 2022 and 2023 (+118, +23 and +39 points); in every other year the average was behind the index or within 1 point of it. Sell above −100: 2,850 trades, average +2.8% in 73 days, 0.3 points below the index.
- **Why the portfolio does worse than its signals:** good signals come in bulk during crashes, when the places are already taken by stocks bought earlier in the fall. As written, the 187 that got a place made 15.8% on average and those without one 30.4%; sell above −100: 496 with a place, −2.1% and +3.9%. (The other purchases, 38 and 110, were repeat signals of a stock whose earlier signal had found no place. All purchases: 13.6% and −1.4%.) Signals of 2020 averaged +195% as written, those of 2017 and 2018 −4% and −8%.
- **0.5% slippage:** ₹4,10,322 as written.
- **Limits:** before July 2021 the 650 list uses the rebuilt Microcap 250, and the worst fall lies in that time; the Nifty 500 list needs no such stand-in and also ends below the index. Stocks that stopped trading are sold at their last close, which flatters a rule that buys falling stocks.
- **Verdict: rejected.** Related: the older weekly CCI study above (buy when CCI crosses above −100, today's list) was also far behind.

### The live strategy over ten years, to 24 December 2026

`scripts/live_650_report.py --from-2016`, report `reports/live_650_2016_present.html`, run 2026-12-25. Not a new test: the rules of today (version X on the 21st, 20 stocks, sell below rank 100, 650 stocks with ₹1 crore a day), the data and list of the ten-year section above, with nine more trading days, so that the check of 21 December 2026 is in. 12 December 2016 to 24 December 2026, ₹2,00,000, after charges, tax and 0.1% slippage.

| Middle run, the 21st | Live 650 | Nifty 500 list, same rules | Nifty 50 | Nifty 500 index |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹33,36,671 | ₹22,62,638 | ₹6,14,299 | ₹6,68,183 |
| A year | 32.4% | 27.4% | 11.8% | 12.8% |
| Worst fall | −47.8% | −43.1% | −38.4% | −38.3% |
| Sharpe | 1.06 | 0.92 | 0.39 | 0.45 |

- **Dates 1 to 28:** median ₹35,12,385 (33.1% a year, −47.8%), from ₹26,59,137 to ₹44,93,510; the 21st ranks 13. 0.5% slippage: ₹30,86,555. 20% of the stocks missing: ₹31,21,562. Without its 5 best stocks: ₹24,02,970. 100 random portfolios: median ₹6,19,586, best ₹11,46,446.
- **Falls:** January 2018 to March 2020 −47.8%, regained in September 2020 (977 days); December 2024 to April 2025 −35.8%, regained in August 2026 (609 days); January to June 2022 −31.5% (525 days).
- **Held for 1, 3 and 5 years** (month ends): a loss in 30%, 0% and 0% of the periods; the worst were −39.2%, +4.2% and +19.3% a year.
- **312 closed trades,** 49.4% winners, profit factor 2.37, 220 days on average. Charges ₹37,862, slippage ₹29,764, tax ₹2,02,790, and ₹2,09,875 more if everything were sold on the last day.
- **Microcaps made 60% of the profit** and Midcap 150 stocks 1% (71 of 332 purchases).
- **Data:** the new days were checked against NSE's own files. Run only to 11 December, both lists still give the earlier results to the rupee. **Limits:** those of the ten-year section above.

### The live strategy over ten years with ₹5,000 added every month

`scripts/sip_report.py --from-2016`, report `reports/live_650_sip_from_2016.html`, run 2026-12-25. The run of the section above, with ₹5,000 added on the first trading day of each month from January 2017 to December 2026 (120 additions, ₹6,00,000). The money waits for the next check and only buys new stocks.

| Middle run, the 21st | SIP | Nothing added | Same SIP in Nifty 50 | Same SIP in Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Money put in | ₹8,00,000 | ₹2,00,000 | ₹8,00,000 | ₹8,00,000 |
| Ending value | ₹66,66,405 | ₹33,36,671 | ₹16,45,446 | ₹17,87,747 |
| Return per year on the money put in (XIRR) | 32.4% | 32.4% | 11.1% | 12.4% |
| Return per year, additions taken out | 32.2% | 32.4% | 11.8% | 12.8% |
| Worst fall, additions taken out | −45.5% | −47.8% | −38.4% | −38.3% |

- **The ₹6,00,000 added became ₹33,29,734.** Kept as cash beside the strategy, the total would be ₹39,36,671; the SIP is above that on 28 of 28 dates.
- **The rules do not get better or worse:** dates 1 to 28 give 33.1% a year for both; the SIP's worst fall is −46.2% against −47.8%, smaller on 26 dates.
- **Range:** 7 runs ₹64,96,048 to ₹77,03,782; median of dates 1 to 28 ₹71,00,107; beats 100 of 100 random portfolios with the same money (best ₹30,37,969).
- **At the end** ₹28,28,490 of the profit is not realised; selling everything would cost about ₹4,32,294 more tax. Tax paid ₹4,32,180, charges ₹69,839, slippage ₹58,530.
- **Limits:** those of the two ten-year sections above.

### Risking 2% of the portfolio on each purchase instead of equal amounts

`scripts/test_risk_sizing.py`, run 2026-12-26; the user's idea. Live rules (version X, 650 stocks, sell below rank 100), 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage. The pass mark was fixed before running. Risk needs a stop-loss and the live strategy has none, so this was chosen here, not by the user: stop = purchase price less 2 × ATR (20 days), never moved; a close below it is sold at the next open, and the cash waits for the next monthly check. Size = 2% of the portfolio / distance to the stop, highest rank first, no borrowing, and no purchase when the cash left covers less than half of it. The median ATR of the top 20 is 4.2%, so the stop is about 8% away and a purchase about 24% of the portfolio.

| Median of dates 1 to 28 | Ending value | A year | Worst fall | Sharpe | Stocks | Dates above live | Dates with a smaller fall |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Live: 1/20 each, no stop | ₹35,29,866 | 33.9% | −47.8% | 1.07 | 20 | | |
| **2% risk** | ₹25,60,526 | 29.6% | −58.0% | 0.84 | 4 | 4 | 0 |
| 2% sizes, never sold at the stop | ₹25,26,171 | 29.4% | −55.6% | 0.79 | 4 | 10 | 0 |
| 4 stocks at 1/4 each, no stop | ₹44,10,244 | 36.9% | −57.9% | 0.95 | 4 | 21 | 0 |
| 1/20 each with the stop | ₹27,97,434 | 30.7% | −47.5% | 1.04 | 20 | 1 | 16 |
| 2% risk, stop 3 ATR away | ₹28,05,686 | 30.8% | −55.2% | 0.93 | 6 | 4 | 0 |
| 2% risk, at most 15% a stock | ₹29,28,082 | 31.4% | −56.1% | 0.95 | 6 | 8 | 0 |
| 0.5% risk | ₹25,42,696 | 29.5% | −46.3% | 1.02 | 15 | 1 | 19 |
| 0.5% sizes, never sold at the stop | ₹33,16,416 | 33.0% | −46.6% | 1.07 | 15 | 11 | 19 |

- **Passes one of six checks.** 7 of 7 runs on the 21st (₹45,48,912 against ₹33,57,864), but ahead on only 4 of 28 dates, the same with 0.5% slippage, in 17 of 90 draws with missing stocks (median ₹21,76,571 against ₹31,15,429), behind without its 5 best stocks (₹17,82,345 against ₹23,17,821), and a worst fall 10 points deeper.
- **The 21st was lucky:** third best of the 28 dates, which run from ₹10,59,447 to ₹50,76,686 (live: ₹26,58,447 to ₹45,23,709).
- **What causes what.** The deeper fall comes with holding only 4 stocks: 4 equal ones fell just as far. The lower profit points to the risk-based sizes: with about 4 stocks and no stop, equal sizes ended higher on 22 of 28 dates (₹44,10,244 against ₹25,26,171).
- **The stop does not help.** Added to the live sizes it lowers the ending value on 27 of 28 dates and makes the median worst fall less than half a point smaller; with 0.5% sizes it is ahead on 1 dates. With 2% sizes it is about neutral, ahead on 12. With 2% risk about two thirds of the purchases end at the stop, and only 29% of the trades win (live: 51%).
- **It does not hold the loss at 2%.** The middle stopped trade lost 2.3% of the portfolio (1,978 trades of all dates, which overlap); 6% lost more than 4%. The worst, SHILPI in 2017, lost 23%: 43% of the money was in it, its stop was 4.5% away, and it was locked at the lower limit for days.
- **It puts the most money in the calmest stocks:** one purchase took up to 70% of the portfolio.
- **4 stocks at 1/4 each** ended higher on 21 dates, but that is a different idea: worst fall −57.9% (down to −65.3%), dates from ₹18,49,004 to ₹1,06,76,748, CUPID most often the best stock.
- **Limits:** a demerger can look like a fall and set off the stop (STAR, December 2024). Prices are checked at the close, not during the day. Those of the ten-year section above also apply.
- **Verdict: rejected.** Nothing changes live.

### Buying more of a stock after it has gone up

`scripts/test_add_to_winners.py`, run 2026-12-26; the user's idea, with the amount and moment to be found by the test. Live rules (version X, 650 stocks, sell below rank 100), 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage. A stock gets more at the monthly check when its last close is far enough above its last purchase price. Live has only about 2% in cash, so two ways to pay for it were chosen here, not by the user: **full first** (a new stock gets 1/20 as now; money from sales goes to the winners before new stocks) and **half first** (a new stock gets 1/40, the rest waits in cash). 60 settings, all fixed before running, as was the pass mark: choose on 2017 to 2021, confirm on 2022 to 2026, then the usual six checks.

Median of dates 1 to 28: ending value, worst fall, (dates of 28 above live). **Live: ₹35,29,866, −47.8%.**

| Full first: size, times | +10% | +20% | +30% | +50% | +100% |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1/4 of a purchase, once | ₹34,99,419, −50.2% (16) | ₹36,18,677, −50.0% (17) | ₹35,87,747, −49.8% (16) | ₹35,46,066, −49.1% (20) | **₹34,57,063, −48.9% (15)** |
| 1/4, up to 3 times | ₹34,03,295, −52.0% (14) | ₹32,61,427, −52.2% (10) | ₹35,33,191, −51.0% (13) | ₹34,23,581, −50.0% (15) | ₹33,72,241, −49.4% (12) |
| 1/2, once | ₹33,57,473, −51.4% (17) | ₹37,40,066, −51.1% (15) | ₹36,17,001, −51.4% (20) | ₹36,07,713, −50.3% (19) | ₹34,04,189, −49.3% (13) |
| 1/2, up to 3 times | ₹28,51,286, −55.2% (7) | ₹32,28,227, −54.3% (9) | ₹32,97,549, −53.0% (13) | ₹32,53,371, −52.1% (11) | ₹33,29,711, −49.6% (12) |
| full, once | ₹32,94,247, −53.7% (16) | ₹34,39,736, −53.2% (17) | ₹33,63,874, −53.4% (16) | ₹33,29,794, −52.4% (10) | ₹34,23,966, −50.5% (9) |
| full, up to 3 times | ₹27,02,507, −58.6% (5) | ₹27,51,057, −59.0% (0) | ₹27,09,643, −56.6% (2) | ₹30,86,092, −55.5% (9) | ₹28,99,427, −51.4% (5) |

Half first ends below live at every one of its 30 settings (₹13,86,065 to ₹31,19,646, ahead on at most 5 dates), as the waiting cash earns nothing: 20% of the portfolio on average.

- **No setting is reliably better:** the most dates ahead of live is 20 of 28 (22 needed). 8 of 60 settings beat live's median in 2017 to 2021, 27 in 2022 to 2026, 4 in both.
- **The setting chosen on 2017 to 2021** (bold: 1/4 of a purchase, once, after +100%) passes 2 of 8 checks: ahead on 11 of 28 dates in 2022 to 2026, 15 over ten years, 3 of 7 runs on the 21st, 57 of 90 draws with missing stocks, ₹22,29,525 against ₹23,17,821 without its 5 best stocks, 16 dates with 0.5% slippage. Chosen on 2022 to 2026 instead, the best is a quite different one (half first, a full purchase after +10%), ahead on 1 of 28 dates in 2017 to 2021.
- **All 30 full-first settings fall deeper than live,** by 1 to 11 points.
- **The profit condition adds nothing.** The highest median (1/2, once, after +20%; picked by looking) against its controls:

| Median of dates 1 to 28 | Ending value | Worst fall | Stocks | Dates above live |
| :--- | :--- | :--- | :--- | :--- |
| 1/2, once, after +20% | ₹37,40,066 | −51.1% | 15 | 15 |
| The same, whatever the price did | ₹37,37,045 | −50.0% | 13 | 20 |
| The same after +20%, on any day | ₹37,16,437 | −50.9% | 15 | 18 |
| 15 equal stocks, never more | ₹35,76,868 | −48.4% | 15 | 16 |

- **Why:** the live rule already lets winners grow: a stock is never trimmed, and the largest reaches 31% of the portfolio in the median run. More shares at a higher price take the money from a newly ranked stock, which did about as well.
- **Limits:** those of the ten-year section above. Percentages were tried as the trigger, not ATR.
- **Verdict: rejected.** Nothing changes live.

### Holding less when India VIX is high

`vix_regime_check.py` in the sibling `Research` project (not in this repo), run 2026-12-27; the idea is from a video by Kyle Schultz (Better System Trader, 9 August 2021), who names VIX bands but no sizes or results. Live rules (version X, 650 stocks, sell below rank 100), 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage. **VIX rule:** 100% invested while the 5-day average of India VIX, up to the day before, is below 20, 50% from 20 to 40, 0% above 40; the rest in cash or GOLDBEES. After a high-VIX spell the best 20 of a fresh ranking are bought. The sizes and the average are ours. Rules and pass marks were fixed before running.

| Median of dates 1 to 28 | Ending value | CAGR | Worst fall | Sharpe | t (bar 3.66) | Dates above live |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Live | ₹35,29,866 | 33.9% | −47.9% | 1.07 | 3.35 | - |
| VIX rule, cash | ₹19,94,560 | 26.3% | −43.2% | 0.91 | 2.84 | 0 |
| VIX rule, gold | ₹23,24,943 | 28.3% | −43.1% | 0.95 | 2.98 | 0 |
| Live, monthly purchases only while VIX is below its 20-day average | ₹27,88,112 | 30.7% | −46.3% | 1.03 | 3.22 | 1 |
| Live at the same average exposure every day (90.7%), no costs for it | ₹27,72,427 | 30.6% | −44.3% | 1.04 | 3.27 | not counted |

- **Meets one of seven pass marks, in cash and in gold:** a smaller worst fall, on 28 of 28 dates. Most of that comes from investing less, as the last row shows.
- **Missed marks (cash / gold):** ending value above live on 0 / 0 of 28 dates; return for its worst fall better than the same average exposure on 0 / 3, than live after the video on 14 / 8 and without 2020 on 0 / 0 (22 needed); better than 30 / 35 of 100 random timings (95 needed); t of the difference from live −2.41 / −1.70. The version that only limits purchases meets none of its six marks.
- **For it:** on the 21st the cash version was 15.3% below its February peak on 23 March 2020, live 34.0%.
- **Against it:** it missed the rebound. On 25 August 2020 live was 31.9% above that peak, the cash version 4.0%. Live rose in 12 of the 15 spells with VIX above 20.
- **Limits:** VIX above 40 is one event, 30 days from March to May 2020. The rule ran as two halves that were never rebalanced, so the 50% cut was about 22% by 2026; with a true 50% cut the cash version ends at ₹17,30,911 and no mark changes. Those of the ten-year section above also apply.
- **Verdict: none yet, the user decides.** Nothing changes live.

### Not buying the stocks with the highest P/E

`scripts/test_pe_filter.py`, run 2026-12-30, from the user's question whether valuation can be part of the live strategy. Live rules (version X, 650 stocks, sell below rank 100), 30 April 2024 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage. **Rule:** no purchase of a stock whose P/E is in the highest fifth of the stocks that may be bought that day (the limit was a P/E of 52 to 75 on the 21st); the next rank takes its place, holdings are kept. P/E is NSE's adjusted P/E as published before the check, median of the last 5 files. Rule and marks were fixed before running.

| Median of dates 1 to 28 | Ending value | CAGR | Worst fall | Sharpe | t (bar 3.66) | t of the gap to live | Dates above live |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Live | ₹2,85,341 | 14.8% | −33.6% | 0.43 | 0.69 | - | - |
| **No highest fifth (judged)** | ₹2,43,165 | 7.9% | −32.0% | 0.17 | 0.28 | −1.12 | 1 |
| No highest tenth | ₹2,54,408 | 9.8% | −31.8% | 0.25 | 0.40 | −0.96 | 2 |
| No highest three tenths | ₹2,09,568 | 1.8% | −32.6% | −0.06 | −0.10 | −1.84 | 0 |
| No highest half | ₹2,04,830 | 0.9% | −31.5% | −0.10 | −0.16 | −1.79 | 0 |
| No highest fifth, holdings sold too | ₹2,29,606 | 5.5% | −31.0% | 0.08 | 0.13 | −1.14 | 0 |
| No stock without a P/E | ₹2,51,698 | 9.3% | −36.2% | 0.23 | 0.37 | −1.44 | 1 |
| Opposite: no lowest fifth | ₹2,94,792 | 16.2% | −32.4% | 0.48 | 0.78 | 0.65 | 21 |

Nifty 500 index: ₹2,30,162, 5.6% a year, worst fall −18.8%. By year, live / rule: 2024 (May on) 17.9% / 10.8%, 2025 −15.3% / −9.4%, 2026 47.3% / 17.0%.

- **Meets 1 of 8 pass marks:** the median worst fall is not deeper. Missed: 0 of 7 runs on the 21st (₹2,61,165 against ₹2,71,101); behind in 2025 and 2026 together; ₹1,66,366 against ₹2,03,127 without the 5 best stocks; 17 of 90 draws with missing stocks (70 needed); 1 of 28 dates (22 needed), 0 with 0.5% slippage; above 25 of 100 runs that block as many random stocks (95 needed).
- **For it:** the worst fall is smaller on 23 of 28 dates, by about 1.6 points in the median, and 2025, a losing year, was better on 26.
- **Against it:** 2026 was worse on all 28 dates. Momentum stocks are mostly expensive: the rule flags about a third of the top 100 and half of the top 20.
- **CUPID explains most of the gap** (added afterwards). Without it live ends at ₹2,51,020 and the rule at ₹2,44,678, ahead on 10 dates. The rule in turn owes much to MCX, which has no P/E in NSE's files; without both ₹2,41,382 and ₹2,21,030, 8 dates.
- **A high P/E did not predict a worse month.** Top-100 stocks in the highest fifth gained 0.15 points more until the next check than the average top-100 stock (median of the dates, t 0.36). No group has a t above 1.7 either way.
- **Limits:** about 31 checks per run and one market cycle, so neither result is certain. There is no separate unseen period: the rule was fixed first, but live itself was chosen on data that includes these years. Only P/E against the rest of the list was tested, not against a company's own history or sector, growth (PEG), P/B or cash flow. 5 to 10% of the stocks that may be bought have no P/E, some of them profitable (ABBOTINDIA). NSE's P/E is too high by the split factor for one or two days after a split or bonus; the median removes that.
- **Decision (user, 2026-12-30): live stays as it is.** The test is kept as evidence.

### The breakout strategy's exits added to the live rules

`scripts/test_breakout_exits.py`, run 2026-12-31, from the user's question. Live rules (version X, 650 stocks, sell below rank 100), 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage. **Exits,** checked on every close and sold at the next open: 8% below the purchase price; below the 50-day EMA (such a stock is not bought either); at a loss after 20 trading days; or all three. The cash waits for the next monthly check. Settings are those of `config/settings.yaml`, not tuned. Rules and marks were fixed before running.

| Median of dates 1 to 28 | Live | −8% stop | 50 EMA | 20-day loss | All three |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹35,29,866 | ₹27,10,231 | ₹12,66,773 | ₹23,67,678 | ₹10,90,063 |
| CAGR | 33.9% | 30.3% | 20.6% | 28.6% | 18.8% |
| Worst fall | −47.9% | −45.8% | −40.4% | −49.1% | −39.4% |
| Sharpe | 1.07 | 1.03 | 0.78 | 0.97 | 0.73 |
| t of the result (bar 3.66) | 3.38 | 3.27 | 2.48 | 3.07 | 2.30 |
| t of the gap to live | - | −1.08 | −2.27 | −1.63 | −2.40 |
| Purchases in ten years | 328 | 566 | 1,113 | 676 | 1,269 |
| Win rate | 50.9% | 29.0% | 33.2% | 23.3% | 28.8% |
| Average trade | 28.8% | 14.9% | 4.8% | 10.9% | 3.5% |
| Average holding, days | 224 | 114 | 48 | 94 | 40 |
| Average cash | 1.5% | 7.4% | 24.2% | 9.1% | 28.5% |
| Live with the same average cash: ending value | - | ₹29,34,622 | ₹19,39,698 | ₹28,29,095 | ₹17,45,330 |
| Live with the same average cash: worst fall | - | −45.6% | −39.1% | −45.0% | −37.4% |
| Dates above live / with a smaller fall | - | 3 / 21 | 0 / 28 | 0 / 11 | 0 / 26 |
| **Pass marks met, of 9** | - | 0 | 1 | 0 | 1 |

By year, live / −8% stop / 50 EMA / 20-day loss / all three, in %: 2017 97 / 97 / 70 / 98 / 66; 2018 −23 / −23 / −20 / −24 / −18; 2019 2 / 2 / −1 / −2 / −2; 2020 87 / 84 / 70 / 85 / 69; 2021 132 / 123 / 120 / 123 / 100; 2022 −17 / −14 / −22 / −15 / −22; 2023 86 / 79 / 68 / 74 / 60; 2024 40 / 28 / 8 / 27 / 5; 2025 −19 / −22 / −19 / −25 / −17; 2026 49 / 47 / 19 / 38 / 16. Nifty 500 index: ₹6,84,086, 13.3% a year, worst fall −38.3%.

- **The one mark met** (50 EMA, all three): a smaller worst fall on at least 22 of 28 dates.
- **Marks missed by all four:** a smaller fall than live with the same average cash (14, 10, 5 and 11 of 28 dates, 22 needed); 95% of live's ending value (77%, 36%, 67%, 31%); higher in 7 of 7 runs on the 21st (0 each); on 22 dates (3, 0, 0, 0); in 70 of 90 draws with missing stocks (8, 0, 0, 0); without the 5 best stocks (₹17,81,859, ₹6,99,661, ₹12,61,702 and ₹6,76,529 against ₹23,17,821); on 22 dates with 0.5% slippage (3, 0, 0, 0); t of the gap.
- **For them:** the 50 EMA cuts the median worst fall by about 7 points and all three by 8. The stop cuts it by 2, on 21 of 28 dates, one short of the mark.
- **Against them:** holding the same cash without any exit falls about as little and ends higher. A momentum stock often dips and goes on: the 50 EMA shortens the average holding from 224 to 48 days and the average trade from 28.8% to 4.8%. About a quarter of the stocks sold between checks by the stop or the EMA were bought back at the next check.
- **2017 to 2019,** the only years that chose neither these exits nor the live rules: live 60%, stop 57% (ahead on 14 of 28 dates), 50 EMA 33% (1), 20-day loss 46% (7), all three 31% (1).
- **Information:** the 50 EMA looked at only at the monthly check ends at ₹25,58,987, worst fall −46.7%, ahead on 4 dates.
- **Limits:** those of the ten-year section above. Only "exit, then wait for the next check" was tested, not replacing the stock at once, and no other stop distance, EMA or number of days. The breakout strategy's profit lock and 20-day low were not asked for and not tested.
- **Verdict: none yet, the user decides.** Nothing changes live.

### Tentarelli's 200-day average and 52-week-high programs

Script: `../Research/tentarelli_check.py` (this project's charges and tax, own account engine), run 2026-12-31. Idea from a Better System Trader interview; full review, choices and top 10 shares in `../Research/notes/2017-tentarelli-entries-exits.md`. Nifty 500 lists as they stood, 12 December 2016 to 11 December 2026, ₹2,00,000, after charges, tax and 0.1% slippage. **Buy** at the open after the first close above the 200-day average, or after a close above the highest price of the last 252 days. **Size:** 0.50% of the account at risk, at most 20 stocks, no margin. **Stop:** 2 ATR below the purchase, not trailed. **Exit:** half after a close below the 50-day average, the rest below the 200-day. He keeps his exit details private and gives none for the 52-week program, so those are ours. Too many signals: 100 random orders, the median is the result. Rules and marks were fixed before running.

| Median | 200-day | 52-week | Live rule on this list, dates 1 to 28 | Nifty 500 index |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹3,50,894 | ₹5,02,636 | ₹19,29,370 | ₹6,89,921 |
| Lowest to highest | ₹1,55,563 to ₹6,15,350 | ₹3,00,152 to ₹6,81,396 | ₹14,24,716 to ₹25,05,142 | - |
| CAGR | 5.8% | 9.7% | 25.5% | - |
| Worst fall | −46.4% | −41.2% | −43.4% | −38.3% |
| Trades | 1,676 | 622 | 311 | - |
| Win rate | 21% | 26% | 52% | - |
| Average trade | 1.2% | 3.6% | 23.0% | - |
| 2025-2026 | −18.8% | −14.9% | 4.2% | 8.3% |
| t of the result / above the index (bar 3.66) | 1.34 / −1.77 | 2.05 / −0.73 | 3.58 / 2.51 | - |
| **Pass marks met, of 6** | 0 | 1 | - | - |

By year, 200-day / 52-week / live / index, in %: 2017 54 / 55 / 84 / 36; 2018 −28 / −28 / −27 / −3; 2019 0 / 2 / 14 / 8; 2020 22 / 33 / 69 / 17; 2021 30 / 43 / 86 / 30; 2022 −14 / −13 / 0 / 3; 2023 32 / 42 / 48 / 26; 2024 6 / 12 / 28 / 15; 2025 −16 / −18 / −16 / 7; 2026 −3 / 5 / 27 / 1.

- **The one mark met** (52-week): a smaller worst fall than live.
- **Marks missed by both:** higher than live; higher than the index; above 95 of 100 random draws of stocks above their 200-day average with the same exits (1 and 28); 2025-2026 above the index and live; t above the index. The 200-day program also fell deeper than live.
- **Selling half at the 50-day average** against one exit at the 200-day (₹6,08,079 and ₹5,55,853): lower in 100 and 69 of 100 orders; smaller worst fall in 18 and 76 (70 needed).
- **Selling half when ATR doubles within 30 days** fired on 1.2% and 3.1% of trades, too few to say much.
- **For them:** both made money after costs and tax. Every 52-week signal traded with ₹25,000 averaged +4.40% after costs, +2.08% without the best 1% of trades. Without the stop, 52-week ended at ₹5,67,178, worst fall −33.5%.
- **Against them:** every 200-day signal averaged +1.65%, but −0.04% without the best 1% of trades. With 0.25% at risk the falls were −32.5% and −27.9%, the ending values ₹2,86,743 and ₹3,61,100.
- **Limits:** his real exit may differ. His pullback program and sector filter were not tested. 2025-2026 was held back but is new to these rules only. The live rule trades the 650 list, not this one.
- **Verdict: none yet, the user decides.** Nothing changes live.

### Selling a stock once it has doubled

`scripts/test_double_exit.py`, run 2026-12-31, from the user's idea. Live rules (version X, 650 stocks, sell below rank 100), 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage. **Rule:** a close at least 100% above the purchase price sells the stock at the next open. The cash waits for the next monthly check, which buys the next stock in the ranking, not the one just sold; from the check after that it can be bought again. Rule and marks were fixed before running. The last four columns are information only, so five settings were tried.

| Median of dates 1 to 28 | Live | **+100%** | +100%, may be bought back at once | +100%, monthly check only | +50% | +200% |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹35,29,866 | ₹27,68,034 | ₹28,18,368 | ₹33,50,435 | ₹20,50,152 | ₹32,60,492 |
| CAGR | 33.9% | 30.6% | 30.8% | 33.2% | 26.7% | 32.8% |
| Worst fall | −47.9% | −45.8% | −47.2% | −45.8% | −37.7% | −43.8% |
| Sharpe | 1.07 | 1.02 | 1.03 | 1.09 | 0.91 | 1.08 |
| t of the result (bar 3.66) | 3.38 | 3.22 | 3.25 | 3.44 | 2.88 | 3.40 |
| t of the gap to live | - | −1.09 | −1.24 | −0.24 | −1.84 | −0.41 |
| Purchases in ten years | 328 | 394 | 392 | 388 | 477 | 351 |
| Sold on the target | - | 76 | 74 | 66 | 163 | 26 |
| Win rate | 50.9% | 52.4% | 53.1% | 51.8% | 56.0% | 52.3% |
| Average trade | 28.8% | 19.3% | 19.4% | 21.3% | 13.3% | 24.7% |
| Average cash | 1.5% | 4.8% | 4.9% | 2.6% | 7.9% | 2.9% |
| Tax | ₹2,14,302 | ₹3,97,327 | ₹4,14,153 | ₹4,76,234 | ₹3,60,357 | ₹3,61,108 |
| Dates above live / with a smaller fall | - | 1 / 21 | 1 / 15 | 12 / 21 | 0 / 27 | 10 / 26 |

By year, live / +100% / +100% monthly, in %: 2017 97 / 88 / 93; 2018 −23 / −26 / −24; 2019 2 / 7 / 6; 2020 87 / 75 / 79; 2021 132 / 117 / 136; 2022 −17 / −14 / −16; 2023 86 / 88 / 95; 2024 40 / 37 / 40; 2025 −19 / −15 / −18; 2026 49 / 33 / 35. Nifty 500 index: ₹6,84,086, 13.3% a year, worst fall −38.3%.

- **Marks met by +100%: 0 of 9.** Smaller worst fall on 21 of 28 dates (22 needed); smaller than live with the same average cash on 17 (22); 78% of live's ending value (95%); higher in 0 of 7 runs on the 21st (₹26,80,265 against ₹33,57,864); on 1 of 28 dates (22); in 3 of 90 draws with missing stocks (70); ₹20,12,817 against ₹23,17,821 without the 5 best stocks; on 2 dates with 0.5% slippage (22); t of the gap −1.09 (3.66), so the shortfall could also be luck.
- **What a doubled stock did next** (live, median of the dates): 60 of 328 purchases doubled at some time, and they made more than live's whole net profit (109%). Until live sold them, 209 days later on average, they gained another 28.3% on average against 26.8% for the portfolio over the same days: no clear edge from keeping them. The stock figure is before sale costs and tax, the portfolio figure after them. The typical one did worse (6.3% against 16.7%), 37% beat the portfolio, 14% doubled again. Without the 3 best of each run the average is 19.0%.
- **For the idea:** higher in 2019 on 25 dates and in 2025 on 26; median worst fall about 2 points smaller; the typical doubled stock did lag afterwards.
- **Against it:** the rare stock that keeps going is cut (CGPOWER made 508% in live on the 21st), tax is higher although the profit is lower, and the cash is idle until the next check. Live with the same average cash ends at ₹31,98,366, so roughly ₹3.3 lakh of the ₹7.6 lakh gap goes with the cash. Looking only on the monthly check holds less cash and comes closest to live. A lower target ended lower.
- **2026 matters a lot:** +100% and its monthly version are above live on 0 of 28 dates that year. At the end of 2025 the medians were live ₹22.92 lakh, +100% ₹20.52 lakh (ahead on 8 dates), monthly ₹25.12 lakh (16).
- **Tax on open positions (added after the run).** Ending values leave it out, which favours live. With it: live ₹32,78,694, +100% ₹26,68,955 (ahead on 2 dates), monthly ₹32,70,857 (13), so the monthly version is level with live.
- **2017 to 2019,** the only years that did not choose the live rules: live 60%, +100% 50% (ahead on 5 of 28 dates), monthly 55% (13).
- **Limits:** those of the ten-year section. Dates 1 to 28 share most of their data, so they are not 28 separate tests. The information columns were not judged on the nine marks, and picking one of them now would be hindsight. Selling only half was not tested.
- **Decision (user, 2026-12-31): live stays as it is**, without a profit target. The test is kept as evidence.

### The best profit target on the monthly check

`scripts/test_profit_target.py`, run 2026-12-31, after the user asked to optimise the +100% above. Same data, costs and period. **Rule:** on the monthly check, a stock whose previous close is at least the target above its purchase price is sold and replaced by another stock the same day. 20 targets. **Fixed before running:** the target is chosen on 2017-2021 (highest median growth, averaged with its neighbours) and tested on 2022-2026; the nine marks of the sections above, and a tenth: ahead of live in 2022-2026 on at least 22 of 28 dates.

| Median of dates 1 to 28 (dates ahead of live) | Ending value | After tax on open positions | Worst fall | 2017-2021 | 2022-2026 | Sold on the target | t of the gap |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Live | ₹35,29,866 | ₹32,78,694 | −47.9% | 578% | 157% | - | - |
| +20% | ₹21,48,394 (0) | ₹21,26,246 (0) | −40.2% (28) | 409% (2) | 106% (2) | 320 | −1.53 |
| +50% | ₹26,08,588 (1) | ₹25,67,157 (2) | −42.5% (27) | 474% (6) | 133% (6) | 138 | −0.98 |
| +100% | ₹33,50,435 (12) | ₹32,70,857 (13) | −45.8% (21) | 574% (11) | 151% (15) | 66 | −0.24 |
| +150% | ₹34,39,733 (14) | ₹32,89,415 (15) | −42.1% (26) | 565% (14) | 154% (12) | 32 | −0.02 |
| +200% | ₹35,17,507 (11) | ₹33,21,960 (13) | −43.0% (27) | 559% (12) | 171% (18) | 22 | −0.25 |
| +300% | ₹37,19,277 (23) | ₹35,20,689 (23) | −45.0% (26) | 589% (20) | 171% (22) | 13 | 0.52 |
| +400% | ₹41,36,330 (27) | ₹38,54,122 (27) | −43.6% (25) | 656% (22) | 177% (20) | 9 | 1.21 |
| **+500% (chosen)** | ₹41,01,259 (24) | ₹38,20,490 (24) | −46.1% (10) | 604% (19) | 173% (19) | 5 | 0.79 |

By year, live / +400% / +500%, in %: 2017 97 / 97 / 97; 2018 −23 / −18 / −21; 2019 2 / 5 / 4; 2020 87 / 85 / 87; 2021 132 / 138 / 135; 2022 −17 / −12 / −12; 2023 86 / 89 / 89; 2024 40 / 40 / 40; 2025 −19 / −19 / −21; 2026 49 / 51 / 50.

- **+500%, chosen on 2017-2021: 6 of 10 marks.** Met: 116% of live's value; 7 of 7 runs; 24 of 28 dates; 78 of 90 draws; ₹29,46,224 against ₹23,17,821 without the 5 best stocks; 25 dates with 0.5% slippage. Missed: smaller worst fall (10 dates) and the same against equal cash (10), t of the gap 0.79 (3.66), 2022-2026 (19 dates, 22 needed). It is the last of the 20 targets, so it was averaged with one neighbour only; without averaging the choice is +400%.
- **+400%, highest over all ten years, so hindsight: 8 of 10.** Missed: t of the gap 1.21, and 2022-2026 (20 dates).
- **For a high target:** the order of the targets in 2017-2021 carried over to 2022-2026 (rank correlation 0.80). That is mostly low targets doing badly in both halves. Added afterwards: +350% ₹38,80,952 (24 dates) and +450% ₹41,74,788 (25), so +400% is not a lone spike; and +400% is ahead on 25 to 28 dates without any one of the 10 stocks it sells most often, and on 25 without TTML, CGPOWER and ALKYLAMINE together.
- **Against it:** about 9 sales in ten years, many from 2020 to 2022. Added afterwards: +600% ₹36,63,722 (19 dates), +800% ₹35,45,544 (17) and +1000% ₹35,75,072 (12), so the lead is gone just above the range. Including those five, 25 targets were tried on the monthly check.
- **2017 to 2019,** the only years that did not choose the live rules: live 60%, +400% 71% (ahead on 25 dates), +500% 62% (10).
- **Limits:** those of the sections above. 2022-2026 is unseen only for the choice of the target; the live rules were chosen on it.
- **Decision (user, 2026-12-31): live stays as it is**, without a profit target. The test is kept as evidence.

### Selling a stock that is 45% down

`scripts/test_wide_stop.py`, run 2027-01-01, from the user's idea. Live rules (version X, 650 stocks, sell below rank 100), 12 December 2016 to 11 December 2026, lists as they stood, ₹2,00,000, after charges, tax and 0.1% slippage, long only. **Rule:** a close more than 45% below the purchase price sells the stock at the next open; the cash waits for the next monthly check. Rule and marks were fixed before running. The last three columns are information only, so four settings were tried (and an -8% stop on 2026-12-31).

| Median of dates 1 to 28 | Live | **-45%** | -25% | -35% | -55% |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹35,29,866 | ₹33,11,667 | ₹31,09,462 | ₹33,54,815 | ₹33,71,594 |
| After tax on open positions | ₹32,78,694 | ₹31,05,092 | ₹28,72,602 | ₹31,50,331 | ₹31,53,489 |
| CAGR | 33.9% | 33.0% | 32.2% | 33.2% | 33.3% |
| Worst fall | −47.9% | −48.2% | −48.9% | −48.3% | −48.2% |
| Sharpe | 1.07 | 1.05 | 1.05 | 1.07 | 1.06 |
| t of the result (bar 3.66) | 3.38 | 3.32 | 3.32 | 3.37 | 3.35 |
| t of the gap to live | - | −0.36 | −1.01 | −0.12 | −0.15 |
| Purchases / sold on the stop | 328 / - | 329 / 10 | 356 / 78 | 333 / 31 | 329 / 4 |
| Win rate | 50.9% | 51.0% | 48.2% | 50.7% | 50.8% |
| Average trade | 28.8% | 28.2% | 25.5% | 28.2% | 28.2% |
| Average cash | 1.5% | 1.7% | 2.3% | 1.8% | 1.7% |
| Dates above live / with a smaller fall | - | 12 / 13 | 5 / 12 | 12 / 14 | 12 / 15 |

By year, live / -45%, in %: 2017 97 / 99; 2018 −23 / −23; 2019 2 / 3; 2020 87 / 86; 2021 132 / 137; 2022 −17 / −18; 2023 86 / 83; 2024 40 / 38; 2025 −19 / −20; 2026 49 / 49. Nifty 500 index: ₹6,84,086, 13.3% a year, worst fall −38.3%.

- **Marks met by -45%: 0 of 9.** Smaller worst fall on 13 of 28 dates (22 needed); smaller than live with the same average cash on 13 (22); 94% of live's ending value (95%); higher in 2 of 7 runs on the 21st (₹27,86,679 against ₹33,57,864); on 12 of 28 dates (22); in 40 of 90 draws with missing stocks (70); ₹18,57,666 against ₹23,17,821 without the 5 best stocks; on 14 dates with 0.5% slippage (22); t of the gap −0.36 (3.66), so the gap to live can also be luck.
- **What the stop did to each stock:** in live, 282 purchases over the 28 dates (about 10 a run, 35 different stocks) closed that far down. Live sold 9 at the same open. In the other 273 the stop got a better price in 103; the average result was −49.9% with the stop and −46.1% by waiting. In the corona crash (51 of them) −47.8% against −35.8%.
- **For the idea:** it cuts the rare collapse. SHILPI: −52.8% instead of −83.4% on average. That explains 2017, ahead on 24 of 28 dates.
- **Against it:** without SHILPI, −49.6% with the stop against −42.0%. BCG, AAVAS, FACT and GRWRHITECH recovered part of the fall before live sold them. An overnight collapse is not stopped: CCAVENUE was still sold at −72.7%. One stock is about 1/20 of the money, so the portfolio's worst fall hardly changes.
- **2017 to 2019,** the only years that did not choose the live rules: live 60%, -45% 58% (ahead on 19 of 28 dates).
- **Limits:** those of the ten-year section. The 28 dates share most of their data, so the 282 cases are far fewer separate events. SHILPI comes from the rebuilt Microcap list. The drops were not checked for demergers (STAR in December 2024 looks like one), which would trigger a stop for no real loss. Replacing the stock on the same day was not tested.
- **No decision yet, the user decides.** Nothing changes live.

### The best minimum purchase size

`scripts/test_min_purchase.py`, run 2027-01-01, after the user saw losses beyond -100% in the report. Live spends the last rupees on a 20th stock: JPASSOCIAT rose 50%, but one share for ₹7.90 cannot pay the fee of about ₹15 per sale. **Rule:** a purchase smaller than the minimum is not made, the next rank is tried, and the money left waits for the next check. 17 settings: ₹500 to ₹8,000, or 10% to 80% of a normal purchase (1/20 of the portfolio). Same data, costs and period as the section above. **Fixed before running:** one of each kind is chosen on 2017-2021 (as for the profit target) and tested on 2022-2026; the nine marks, ahead in 2022-2026 on 22 dates, and no purchase that loses more than it cost. ₹1,000, ₹5,000 and "half a normal purchase" had already been looked at in a quick check before this, so it was not fully blind.

| Median of dates 1 to 28 (dates ahead of live) | Ending value | After tax on open positions | Worst fall | 2017-2021 | 2022-2026 | Of 90 draws | Purchases | Stocks held | t of the gap |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Live | ₹35,29,866 | ₹32,78,694 | −47.8% | 578% | 157% | - | 328 | 20.0 | - |
| ₹500 | ₹35,04,390 (13) | ₹32,94,601 (13) | −47.6% (14) | 572% (14) | 156% (12) | 52 | 320 | 19.7 | −0.05 |
| ₹1,000 | ₹32,48,097 (12) | ₹30,58,696 (11) | −48.6% (10) | 591% (15) | 153% (9) | 55 | 318 | 19.6 | −0.28 |
| ₹2,000 | ₹33,86,270 (13) | ₹31,61,582 (13) | −48.0% (9) | 579% (14) | 152% (12) | 57 | 315 | 19.5 | −0.02 |
| ₹3,000 | ₹33,56,131 (10) | ₹31,18,366 (10) | −48.1% (11) | 577% (13) | 151% (11) | 60 | 313 | 19.4 | −0.15 |
| ₹4,000 | ₹33,36,250 (13) | ₹31,20,752 (13) | −47.6% (12) | 578% (12) | 153% (11) | 64 | 310 | 19.3 | −0.01 |
| ₹5,000 | ₹34,21,503 (13) | ₹31,95,067 (13) | −47.4% (13) | 586% (17) | 150% (11) | 58 | 309 | 19.3 | −0.01 |
| ₹6,000 | ₹34,80,480 (17) | ₹32,34,537 (16) | −48.4% (16) | 578% (17) | 156% (13) | 58 | 309 | 19.1 | 0.18 |
| ₹7,000 | ₹34,78,131 (13) | ₹32,47,595 (12) | −47.8% (14) | 585% (15) | 154% (15) | 61 | 308 | 19.1 | −0.07 |
| **₹8,000 (chosen)** | ₹34,67,382 (14) | ₹32,20,444 (13) | −48.4% (10) | 591% (15) | 153% (12) | 65 | 306 | 18.9 | 0.02 |
| 10% | ₹33,31,124 (12) | ₹31,19,081 (12) | −48.3% (10) | 569% (17) | 153% (13) | 57 | 311 | 19.4 | −0.14 |
| 20% | ₹34,12,586 (12) | ₹31,75,628 (12) | −47.6% (12) | 581% (15) | 147% (9) | 58 | 307 | 19.1 | −0.10 |
| 30% | ₹34,41,914 (16) | ₹32,26,155 (17) | −47.7% (15) | 595% (17) | 155% (14) | 58 | 300 | 18.8 | 0.16 |
| 40% | ₹34,59,259 (16) | ₹32,23,930 (16) | −48.3% (14) | 595% (15) | 153% (14) | 60 | 295 | 18.4 | 0.32 |
| 50% | ₹35,08,430 (18) | ₹32,73,213 (18) | −47.1% (14) | 603% (18) | 156% (10) | 63 | 290 | 18.2 | 0.46 |
| 60% | ₹34,56,274 (16) | ₹32,35,637 (17) | −47.2% (14) | 611% (19) | 149% (8) | 62 | 285 | 17.8 | 0.24 |
| 70% | ₹35,01,811 (16) | ₹32,72,836 (16) | −47.5% (16) | 630% (19) | 151% (8) | 63 | 278 | 17.5 | 0.30 |
| **80% (chosen)** | ₹35,12,964 (19) | ₹32,73,947 (19) | −47.9% (13) | 617% (14) | 152% (10) | 56 | 275 | 17.2 | 0.15 |

- **The aim is met by every setting:** 0 purchases lost more than they cost in any run, against 132 in all of live's runs together.
- **Profit marks:** ₹8,000 meets 3 of 11, ₹5,000 (named by the user) 3, 80% meets 2. Met: at least 95% of live's ending value, no loss beyond the cost, and for the two rupee settings a higher result without the 5 best stocks. Against live on the 21st: 4, 4 and 0 of 7 runs.
- **No best value can be told apart.** The order of the settings in 2017-2021 did not carry over to 2022-2026 (rank correlation −0.30 in rupees, −0.12 for parts), every t of the gap is between −0.28 and 0.46, and ₹1,000 ending ₹2.6 lakh below ₹500 shows how large the luck is. By date, the best rupee setting was ₹500 on 7, ₹6,000 and ₹8,000 on 4 each.
- **For a minimum:** fewer orders; ahead of live in 52 to 65 of 90 draws with missing stocks for every setting (70 needed), so if anything it helps slightly.
- **Against it:** no proven profit; the higher it is, the fewer stocks are held.
- **Rupees or a part:** ₹5,000 is half a normal purchase at ₹2,00,000, but only 5% of one at ₹20,00,000. A part keeps its meaning while the portfolio grows.
- **Decision (user, 2027-01-01): ₹5,000 added live** (`momentum.min_purchase`), to avoid the tiny purchases, not for profit. Live it is never more than half of a normal purchase, so that a portfolio below ₹2,00,000 can still buy; with that cap all 28 dates ended exactly as in the ₹5,000 row. The other studies and reports still run live without a minimum, except the two ten-year reports, rebuilt the same day with it on the live list: without additions (`scripts/live_650_report.py --from-2016`) ₹34,61,636 on 24 December 2026, worst fall −46.0%; dates 1 to 28 ₹33,91,517 and −47.4%. With ₹5,000 added every month (`scripts/sip_report.py --from-2016`) ₹69,82,096 from ₹8,00,000 put in, 33.1% a year on the money put in, worst fall with additions taken out −46.8%; dates 1 to 28 ₹69,86,810 and −45.6%; above live plus the additions as cash on 28 of 28 dates, above 100 of 100 random portfolios. With ₹10,000 a month (`--monthly 10000`) ₹99,64,454 from ₹14,00,000, 32.3% a year on the money put in, −45.5%; dates 1 to 28 ₹1,01,76,430 and −45.2%; 28 of 28 and 100 of 100 again.

---

### Breakout strategy removed (2027-01-01, user's decision)

The Donchian breakout strategy ("production" in the studies above), its backtester and the benchmarks built on it were deleted, because monthly momentum has been the live strategy since 2026-12-22. Nothing was tested for this. Scripts and files named above that are missing are in git up to commit `d90da34`. `scripts/test_monthly_momentum.py` no longer compares with that strategy: its pass marks are now the Nifty 500 and the random portfolios, and `--split` is gone. The momentum results were the same before and after the removal.
