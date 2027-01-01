# Monthly momentum, version X: rules

> **Status: live since 2026-12-22, by the user's decision.** It replaced the breakout strategy in [STRATEGY.md](STRATEGY.md), called "the live strategy" in section 5 and "Breakout" in section 7.
> **Version X on the 21st since 2026-12-23, also the user's decision.** It replaced version L (average rank of the 1, 3, 6 and 12-month returns, checked on the last Monday), which had replaced version A (the same, but selling below rank 50) on 2026-12-22.
> **650 stocks instead of the Nifty 500 since 2026-12-24, also the user's decision:** MidSmallcap 400 + Microcap 250, with a trading limit of ₹1 crore a day. The first list from them is for 21 January 2027.
> **No purchase below ₹5,000 since 2027-01-01, also the user's decision** (section 4, step 6).
> All three versions failed the original pass mark on the worst fall; read section 8.
> Live code: `src/momentum.py`. Backtest: `scripts/test_volatility_rank.py --date 21`. All results: [RESEARCH_LOG.md](research/RESEARCH_LOG.md).

**The idea:** own the 20 stocks out of about 650 mid, small and micro caps with the strongest and smoothest rise, check them once a month, and sell the ones that have become weak.

## Settings

| Setting | Value |
| :--- | :--- |
| Stocks to choose from | Nifty MidSmallcap 400 and Nifty Microcap 250 (`momentum.universe_csvs`), without property trusts. The 100 largest companies are not included |
| Trading limit | At least ₹1 crore traded a day, median of the last 126 trading days (`momentum.min_turnover_crore`) |
| Stocks held | 20 |
| Check | The 21st of each month (`momentum.rebalance_day`) |
| Ranking | (3 + 6 + 9 + 12-month return) / 4-month volatility |
| Sell when | Ranked 101 or worse |
| Amount per new stock | Portfolio value / 20 |
| Smallest purchase | ₹5,000 (`momentum.min_purchase`), but never more than half of the amount per new stock |
| Product | Delivery (CNC), long only, no borrowing to buy |

## Live use

The daily scan (Mon–Fri 16:05) makes the list. **You place every order yourself.**

1. **The two weekdays before the 21st:** Discord sends the sell list, the buy list and the stocks to keep. The newest list counts. The first is there in case the second day is a market holiday. When the 21st is a weekend, count back from the Monday after it.
2. **The 21st, after the open** (next trading day if closed): sell first, then buy.
3. **Every evening:** a portfolio summary. There are no daily sell signals and no stop-loss.

- Share counts use the last closing price, so the real cost will differ a little. If money runs short, buy fewer of the lowest-ranked stock.
- To make a list on any day: `venv/bin/python scripts/run_daily_scan.py --rebalance`. It shows what is still left to do. Do not use it to trade more often.
- **First list:** it sells all breakout stocks (bought before `momentum.start_date`). One that is also in the new top 20 is only brought to the normal size.
- A stock with an opening gap above 20% in the last 12 months is not bought. One already held is ranked as usual.
- The message also names stocks skipped because one share costs more than the amount per stock or the purchase would be too small, places left empty until the next check, and stocks left out for such a gap. There is nothing to do for them.
- A holding without a fresh price is left alone and named in the message. If more than 5% of all stocks lack one, no list is made and an error is sent.
- Every stock in the Zerodha account counts as part of the portfolio, up to 20. Keep other investments in another account.
- Cash is worked out from the ₹2,00,000 budget and trade profits. It does not know about charges or tax, so check your real balance.
- **The stock lists refresh themselves** from NSE each time a monthly list is made, so you never update them by hand. A new list is refused if it has the wrong size or layout, or if more than half of the stocks changed. Then the last good copy is used and the message starts with a ⚠️. If that warning comes two months in a row, NSE has probably moved or changed the files: the addresses are at the top of `src/universe.py`. The refreshed copies are in `data/cache/lists/`; `data/*.csv` is only the starting copy.
- A stock that trades below the limit is not bought, and one already held is sold. The message names those that would have ranked in the top 100.
- A few small stocks are delivery-only: Zerodha shows them with "-BE" after the name (SIGMAADV-BE). The list uses the name without it.
- Small stocks can hit their daily price limit, and then an order may not fill. The test did not trade on days with one price all day. Skip such a buy and take the next rank; try a sale again the next day.
- To go back to the Nifty 500: remove `universe_csvs` and set `min_turnover_crore: 0`. To go back to the breakout strategy: `momentum.enabled: false`. Both are in `config/settings.yaml`.

## 1. When

Check on the **21st of each month**. If the market is closed that day, use the next trading day. Do nothing on other days.

## 2. Rank the stocks

Use closing prices **up to the previous trading day only**.

**Score = (3-month + 6-month + 9-month + 12-month return) / 4-month volatility**

1. Skip any stock with less than 12 months of prices, or that traded less than ₹1 crore a day (median of the last 126 trading days).
2. Work out each stock's return over the last 3, 6, 9 and 12 calendar months, and add the four together. The starting price is the last close on or before that date.
3. Volatility is the standard deviation of daily returns over the last 4 calendar months.
4. Divide. The highest score is rank 1. Ties go in alphabetical order.

**Example:** returns that add up to 170% with a daily volatility of 1.5% score 113. A sum of 240% with 3.0% scores only 80, so the smoother rise ranks higher.

## 3. Sell first

At that day's open, sell all shares of every holding ranked **101 or worse**, or no longer in the ranking. Keep everything ranked 1 to 100. If a stock does not trade that day, keep it until the next check.

## 4. Then buy

1. Portfolio value = cash + value of all holdings at that day's open.
2. Amount per new stock = portfolio value / 20, or the cash left if that is less.
3. Go down the ranking from rank 1. Buy stocks not already held until 20 are held.
4. Buy whole shares only, with buying charges included in the amount.
5. If one share costs more than the amount, or the stock does not trade that day, skip to the next rank.
6. Do not buy a new stock for less than ₹5,000 (or half of the amount per new stock, if that is less). Try the next rank; if nothing fits, keep the cash and leave the place empty until the next check. On a purchase of a few rupees the fixed fee of about ₹15 per sale is a loss of more than 100%.
7. Never buy a stock ranked 101 or worse. In practice purchases are almost always from the top 20 or just below. Leave the money in cash instead.

**Example:** with a portfolio of ₹5,00,000, each new stock gets ₹25,000. A share at ₹1,200 means 20 shares, about ₹24,000 plus charges.

## 5. What it does not do

Unless noted, these tests were run on version A (sell below rank 50), not repeated for versions L and X. "The live rule" below means version L, which was live when they were run.

- No stop-loss, profit target or market filter. A filter that stops buying when the Nifty 500 is below its 200-day average was tested and rejected: same worst fall, much lower ending value
- No Supertrend market filter and no gold. Selling everything while the Nifty 500 is below its weekly Supertrend (1, 2.5), and waiting half in gold and half in cash, was tested on the live rules and dropped by the user on 2026-12-24. From July 2021: ₹6,69,756 against ₹7,66,102, worst fall −18.2% against −34.0%. One exit of six made the difference; without it ₹5.28 lakh
- No limit per sector. At most 5 stocks per sector was tested and rejected: same worst fall, no extra profit
- No sizes based on risk. Risking 2% of the portfolio per purchase, with a stop 2 × ATR below the price, was tested on the live rules over ten years and rejected: ₹25,60,526 against ₹35,29,866, worst fall −58.0% against −47.8%. Only about 4 stocks fit, which makes the falls deeper, and the calmest stocks get the most money, which probably costs profit. The same stop with 1/20 per stock also made less: ₹27,97,434
- No 52-week high rule. Buying only within 10% of the 52-week high was tested and rejected: about the same profit, worst fall about 1 point smaller
- Not fewer or more than 20 stocks. Sizes from 5 to 50 were tested. 10 stocks made more (47.7% a year against 44.7%), but only because of a few big winners, and its worst fall reached −50%. More than about 24 made less
- No trimming or topping up: winners are left to grow
- No trades between monthly checks
- No selling below the 200-day EMA. Tested with rank 50 and with the live rank 100, checked daily and monthly: less profit than the live rule every time. The daily check made the worst fall about 5 points smaller on the last Monday, but under 1 point smaller on other days with rank 100
- No selling below the Supertrend (10, 3). Tested on version L itself: ₹18,11,643 checked daily and ₹18,43,282 checked monthly, against ₹43,86,921. The daily check cut the worst fall to −24.2%, but keeping about 35% in cash gave much the same result
- No exits from the breakout strategy. Tested on the live rules over ten years, checked daily, ending value and worst fall against live's ₹35,29,866 and −47.9%: −8% stop ₹27,10,231 and −45.8%; 50 EMA ₹12,66,773 and −40.4%; loss after 20 trading days ₹23,67,678 and −49.1%; all three ₹10,90,063 and −39.4%. Keeping the same share in cash gave about the same fall and a higher ending value
- No selling at +100%. Tested on the live rules over ten years: selling a stock once it has doubled and buying the next one at the next check ended at ₹27,68,034 against ₹35,29,866, worst fall −45.8% against −47.9%. Looked at only on the monthly check: ₹33,50,435 and −45.8%
- No other profit target. 20 targets were tested on the monthly check over ten years: +20% to +200% end below live except +140%, which is about level; +400% (₹41,36,330, worst fall −43.6%) and +500% (₹41,01,259, −46.1%) above it, but they sell only about 9 and 5 stocks in ten years, so the lead could be luck
- The ₹5,000 minimum is not there for profit. 17 sizes were tested over ten years and none was clearly better than no minimum: ₹34,21,503 with ₹5,000 against ₹35,29,866, ahead on 13 of 28 dates, worst fall −47.4% against −47.8%. All other figures in this file are without it, and so are the reports of the live strategy, except the two ten-year ones (`live_650_report.py --from-2016` and `sip_report.py --from-2016`)
- Not on the first trading day of the month. Tested on version L itself: ₹37,61,908 against ₹43,86,921, and about a coin toss when some stocks are left out
- No ranking on the 6-month return alone. Tested on version L itself: less profit on the last Monday, more on 13 of 18 other days, so no clear winner
- No dividing by volatility. Ranking on (3 + 6 + 9-month return) / 3-month volatility was tested on version L itself: ₹32,75,798 against ₹43,86,921, and ahead on only 6 of 18 other days. The median worst fall was 2 to 4 points smaller, but on the unluckiest day it was deeper (−42.8% against −41.5%)
- **Version X against version L** (the ranking used now). On the last Monday: ₹41,53,408 against ₹43,86,921, and ahead on 9 of 18 other days, so no clear winner on profit. It did have a smaller worst fall (−36.3% against −40.0%) and half the trades. Checked on the 21st instead, it made ₹43,60,646 against ₹34,38,084, but it was ahead on only 13 of the dates 1 to 28. From a fresh start in January 2024 it lost on the last Monday (₹4,77,457 against ₹5,19,793) but won on 26 of 28 dates, with a worst fall about 3 points deeper

### Option: keep 25% in cash (version G, tested with version A)

This makes the falls smaller and keeps money ready for tax. Only the buying step changes:

- Cash that must stay = 25% of the portfolio value. Buy only with cash above that.
- Amount per new stock = 75% of the portfolio value / 20.
- Do not sell a stock just to refill the cash. Normal sales refill it.

In the test the worst fall was −30.3% instead of −40.6%, and growth was 31.2% a year instead of 43.5%.

### Option: half in version A, half in the live strategy

Keep two separate pots of equal size and follow each strategy's own rules in its own pot. In the test the worst fall was −28.6% instead of −40.6%, and growth was 37.1% a year instead of 43.5%. Version A's pot grew to about two thirds of the money, so consider making them equal again each January.

**No shared stocks.** In one account a stock must be in only one pot:

- The pot that owns a stock first keeps it. The other pot cannot buy it until it is sold.
- The blocked pot takes its next choice: version A the next rank (never below its sell cutoff), the live strategy its next breakout.
- If both want the same stock on the same morning, the live strategy gets it.

With this rule the test gave 35.9% a year and a worst fall of −30.3%. Making the pots equal each January then cost more growth (32.5% a year, estimated) for a smaller fall (−26.4%).

> **Do not run both in one Zerodha account yet.** The live code adds any stock it does not know to the live portfolio, and would then give sell signals for version A's stocks.

## 6. Costs and tax in the test

- Zerodha delivery charges, plus 0.1% slippage on each buy and sell.
- Capital-gains tax is paid from the portfolio each April. No cash is set aside for it, so the test's cash goes below zero for a few weeks. **In real use, keep money ready for this tax.**
- Profits are reinvested. Dividends are not counted.

## 7. Results

**The 650 stocks used now, against the Nifty 500, both with the lists as they stood at each check** (`scripts/test_dated_650.py`). ₹2,00,000 from July 2021 to 2026-12-11, version X on the 21st, after charges, tax and slippage:

| | 650 stocks (live) | Nifty 500 |
| :--- | :--- | :--- |
| Ending value | ₹8,40,569 | ₹6,25,342 |
| Growth per year (CAGR) | 30.7% | 23.7% |
| Max drawdown | −33.1% | −34.4% |
| Median of the dates 1 to 28 | ₹7,66,102 | ₹5,78,975 |
| 2022, median of the dates | −12.2% | −0.1% |

It passed all six checks, but the lead over the Nifty 500 could be luck (about 1 chance in 9 that there is none), and there is no test of a crash like 2020 because the Microcap 250 started in May 2021.

**Older tests, all on the Nifty 500**

**The strategy figures below are far too high** (the Nifty 500 column is not affected). They use today's Nifty 500 list for all years. With the list as it stood at each check, version X on the 21st ended at ₹14,67,604 (33.8% a year, worst fall −37.1%) instead of about ₹43.7 lakh, and lost 11.6% in 2025 (`scripts/test_dated_lists.py`). The other versions and the breakout strategy were not tested that way.

One run, 2020-01-01 to 2026-12-11, starting with ₹2,00,000. Medians after charges, tax and slippage. "Breakout" is the strategy that was live before:

| | Version X, 21st (live) | Version L, last Monday | Version A (sell below 50) | Breakout | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹43,60,646 | ₹43,86,921 | ₹23,78,083 | ₹10,87,283 | ₹4,89,541 |
| Growth per year (CAGR) | 56.8% | 57.0% | 43.5% | 28.0% | 14.0% |
| Max drawdown | −35.5% | −40.0% | −40.6% | −29.2% | −38.3% |
| t score (3.29 needed) | 4.48 | 4.14 | 3.26 | 2.50 | 1.26 |
| Sales per year | 23 | 50 | 96 | 70 | - |
| Average holding | 283 days | 137 days | 73 days | 46 days | - |
| Trades that make money | 54.9% | 49.1% | 46.3% | 38.7% | - |

The 21st is a good day for version X. Over the dates 1 to 28 its median was ₹37,61,915 (53.5% a year), level with version L's ₹37,04,804.

From January 2019: ₹47,03,608, 48.8% a year, worst fall −38.8% (`scripts/live_strategy_report.py`). From June 2018, the earliest start the data allows: ₹44,70,053, 43.9% a year, −38.6% (`scripts/sip_report.py --start 2018-06-01`).

## 8. Read before using

- **The results look better than reality.** The older tests use today's Nifty 500 list, so stocks that dropped out are missing. Holding longer gains most from this.
- **One stock, CUPID, makes a large part of the profit.** Without it, version X on the 21st ended at ₹29,35,275 instead of ₹43,60,646. Version L ended at ₹26,87,638 on the last Monday.
- **One stock can grow very large,** because winners are never trimmed.
- **Expect falls of 35% to 40% or more.** From January 2024 version X fell further than version L (−35.1% against −31.6% on the 21st). For version L, with sell cutoffs of 75 and 125 the worst fall was −50% and −57% on the unluckiest day of the month.
- **It fell too far for the original pass mark** (at most 5 points worse than the breakout strategy). The user dropped that limit on 2026-12-22, after seeing the results.
- **The cutoff was chosen after seeing the results** of 62 combinations on the same data, so its high t score is not a fair test. More than twenty ideas were tried in all. The ranking and the 21st were chosen the same way.
- **With version X, cutoffs between 50 and 100 end about level,** though single dates differ a lot. Selling below rank 50, 75 or 100 ended at ₹38,14,496, ₹35,63,005 and ₹37,61,915 (median over the dates 1 to 28). Neither 50 nor 75 passed the checks against 100, which also trades least (`scripts/test_exit_rank.py`).
- **Switching from L to X gained no profit in the test.** On most dates X trades half as often, but its smaller worst fall did not hold from 2024 on.
- **The breakout strategy did better in 2025.**
- **Check prices for splits, bonuses and demergers** before ranking. The test left out 20 stocks with an opening gap above 20%, which live use cannot do in advance. Live use skips stocks with such a gap in the last 12 months.
