# Monthly momentum, version L: rules

> **Status: live since 2026-12-22, by the user's decision.** It replaced the breakout strategy in [STRATEGY.md](STRATEGY.md), called "the live strategy" in section 5 and "Breakout" in section 7.
> **Version L since 2026-12-22, also the user's decision:** version A, but selling below rank 100 instead of 50.
> Both failed the original pass mark on the worst fall; read section 8.
> Live code: `src/momentum.py`. Backtest: `scripts/test_monthly_momentum.py --version L`. All results: [RESEARCH_LOG.md](research/RESEARCH_LOG.md).

**The idea:** own the 20 strongest stocks of the Nifty 500, check them once a month, and sell the ones that have become weak.

## Settings

| Setting | Value |
| :--- | :--- |
| Stocks to choose from | Nifty 500 (`data/nifty500.csv`) |
| Stocks held | 20 |
| Check | Once a month |
| Ranking periods | 1, 3, 6 and 12 months, equal weight |
| Sell when | Ranked 101 or worse |
| Amount per new stock | Portfolio value / 20 |
| Product | Delivery (CNC), long only, no borrowing to buy |

## Live use

The daily scan (Mon–Fri 16:05) makes the list. **You place every order yourself.**

1. **Thursday and Friday before the last Monday:** Discord sends the sell list, the buy list and the stocks to keep. The newest list counts. Thursday's is there in case Friday is a market holiday.
2. **Last Monday, after the open** (next trading day if closed): sell first, then buy.
3. **Every evening:** a portfolio summary. There are no daily sell signals and no stop-loss.

- Share counts use the last closing price, so Monday's cost will differ a little. If money runs short, buy fewer of the lowest-ranked stock.
- To make a list on any day: `venv/bin/python scripts/run_daily_scan.py --rebalance`. It shows what is still left to do. Do not use it to trade more often.
- **First list:** it sells all breakout stocks (bought before `momentum.start_date`). One that is also in the new top 20 is only brought to the normal size.
- A stock with an opening gap above 20% in the last 12 months is not bought. One already held is ranked as usual.
- The message also names stocks skipped because one share costs more than the amount per stock, and stocks left out for such a gap. There is nothing to do for them.
- A holding without a fresh price is left alone and named in the message. If more than 5% of all stocks lack one, no list is made and an error is sent.
- Every stock in the Zerodha account counts as part of the portfolio, up to 20. Keep other investments in another account.
- Cash is worked out from the ₹2,00,000 budget and trade profits. It does not know about charges or tax, so check your real balance.
- `data/nifty500.csv` must be updated by hand when the index changes (usually end of March and September).
- To go back: `momentum.enabled: false` in `config/settings.yaml`.

## 1. When

Check on the **last Monday of each month**. If the market is closed that day, use the next trading day. Do nothing on other days.

## 2. Rank the stocks

Use closing prices **up to the previous trading day only**.

1. Skip any stock with less than 12 months of prices.
2. Work out each stock's return over the last 1, 3, 6 and 12 calendar months. The starting price is the last close on or before that date.
3. For each period, give every stock a percentile rank against all the others.
4. Average the four percentiles. The highest average is rank 1. Ties go in alphabetical order.

## 3. Sell first

At that day's open, sell all shares of every holding ranked **101 or worse**, or no longer in the ranking. Keep everything ranked 1 to 100. If a stock does not trade that day, keep it until the next check.

## 4. Then buy

1. Portfolio value = cash + value of all holdings at that day's open.
2. Amount per new stock = portfolio value / 20, or the cash left if that is less.
3. Go down the ranking from rank 1. Buy stocks not already held until 20 are held.
4. Buy whole shares only, with buying charges included in the amount.
5. If one share costs more than the amount, or the stock does not trade that day, skip to the next rank.
6. Never buy a stock ranked 101 or worse. In practice purchases are almost always from the top 20 or just below. Leave the money in cash instead.

**Example:** with a portfolio of ₹5,00,000, each new stock gets ₹25,000. A share at ₹1,200 means 20 shares, about ₹24,000 plus charges.

## 5. What it does not do

Unless noted, these tests were run on version A (sell below rank 50), not repeated for version L.

- No stop-loss, profit target or market filter. A filter that stops buying when the Nifty 500 is below its 200-day average was tested and rejected: same worst fall, much lower ending value
- No limit per sector. At most 5 stocks per sector was tested and rejected: same worst fall, no extra profit
- No 52-week high rule. Buying only within 10% of the 52-week high was tested and rejected: about the same profit, worst fall about 1 point smaller
- Not fewer or more than 20 stocks. Sizes from 5 to 50 were tested. 10 stocks made more (47.7% a year against 44.7%), but only because of a few big winners, and its worst fall reached −50%. More than about 24 made less
- No trimming or topping up: winners are left to grow
- No trades between monthly checks
- No selling below the 200-day EMA. Tested with rank 50 and with the live rank 100, checked daily and monthly: less profit than the live rule every time. The daily check made the worst fall about 5 points smaller on the last Monday, but under 1 point smaller on other days with rank 100
- No selling below the Supertrend (10, 3). Tested on version L itself: ₹18,11,643 checked daily and ₹18,43,282 checked monthly, against ₹43,86,921. The daily check cut the worst fall to −24.2%, but keeping about 35% in cash gave much the same result
- Not on the first trading day of the month. Tested on version L itself: ₹37,61,908 against ₹43,86,921, and about a coin toss when some stocks are left out
- No ranking on the 6-month return alone. Tested on version L itself: less profit on the last Monday, more on 13 of 18 other days, so no clear winner
- No dividing by volatility. Ranking on (3 + 6 + 9-month return) / 3-month volatility was tested on version L itself: ₹32,75,798 against ₹43,86,921, and ahead on only 6 of 18 other days. The median worst fall was 2 to 4 points smaller, but on the unluckiest day it was deeper (−42.8% against −41.5%)
- No (3 + 6 + 9 + 12-month return) / 4-month volatility either. Tested on version L itself: ₹41,53,408 against ₹43,86,921, and ahead on 9 of 18 other days, so no clear winner. It did have a smaller worst fall (−36.3% against −40.0%) and half the trades. Checked on the 21st instead, it made ₹43,60,646 against ₹34,38,084, but it was ahead on only 13 of the dates 1 to 28. From a fresh start in January 2024 it lost on the last Monday (₹4,77,457 against ₹5,19,793) but won on 26 of 28 dates, with a worst fall about 3 points deeper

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

One run, 2020-01-01 to 2026-12-11, starting with ₹2,00,000. Medians after charges, tax and slippage. "Breakout" is the strategy that was live before:

| | Version L (live) | Version A (sell below 50) | Breakout | Nifty 500 |
| :--- | :--- | :--- | :--- | :--- |
| Ending value | ₹43,86,921 | ₹23,78,083 | ₹10,87,283 | ₹4,89,541 |
| Growth per year (CAGR) | 57.0% | 43.5% | 28.0% | 14.0% |
| Max drawdown | −40.0% | −40.6% | −29.2% | −38.3% |
| t score (3.29 needed) | 4.14 | 3.26 | 2.50 | 1.26 |
| Sales per year | 50 | 96 | 70 | - |
| Average holding | 137 days | 73 days | 46 days | - |
| Trades that make money | 49.1% | 46.3% | 38.7% | - |

The last Monday is a lucky day for version L. Over 18 other days of the month the median was 52.9% a year against 44.7% for version A, ahead on 15 of 18.

## 8. Read before using

- **The results look better than reality.** The test uses today's Nifty 500 list, so stocks that dropped out are missing. Holding longer gains most from this.
- **One stock, CUPID, made 37% of the profit** and was 40% of the portfolio at the end. Without it, version L ended at ₹26,87,638 and version A at ₹20,05,877. Over 18 other days version L then led on 13, with a median of ₹22,56,485 against ₹19,83,253.
- **One stock can grow very large,** because winners are never trimmed.
- **Expect falls deeper than 40%.** With sell cutoffs of 75 and 125 the worst fall was −50% and −57% on the unluckiest day of the month.
- **It fell too far for the original pass mark** (at most 5 points worse than the breakout strategy). The user dropped that limit on 2026-12-22, after seeing the results.
- **The cutoff was chosen after seeing the results** of 62 combinations on the same data, so its high t score is not a fair test. Twenty ideas were tried in all.
- **The breakout strategy did better in 2025.**
- **Check prices for splits, bonuses and demergers** before ranking. The test left out 20 stocks with an opening gap above 20%, which live use cannot do in advance. Live use skips stocks with such a gap in the last 12 months.
