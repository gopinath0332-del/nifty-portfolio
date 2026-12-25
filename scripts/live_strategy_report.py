"""
scripts/live_strategy_report.py
===============================
HTML report of the live strategy (monthly momentum, version X, checked on the 21st) from January 2019, against the Nifty 50, before, during
and after the corona crash.

  venv/bin/python scripts/extend_daily_history.py    # once, for the 2017-2018 prices
  venv/bin/python scripts/live_strategy_report.py    # writes reports/live_strategy_2019_present.html

Rules, costs and tax are those of scripts/test_monthly_momentum.py. The headline is the run whose ending value is the
median of 7 runs with slightly different DP charges.
"""

from __future__ import annotations

import json
import sys
from html import escape
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_monthly_momentum as mm
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, TABLE_JS, cell, heatmap, long_date, monthly_returns, pct, signed, table
from scripts.test_volatility_rank import orders_on
from src.formatting import inr, rs
from src.momentum import rank_per_volatility

LIVE = "X"  # the version in scripts/test_monthly_momentum.py that matches config/settings.yaml
START = "2019-01-01"
OUT = Path("reports/live_strategy_2019_present.html")
NIFTY_CSV = "../backtest-data/index-india/nse_index_daily.csv"
RISK_FREE = 0.065
PHASES = [("Before corona", START, "2020-02-19"), ("Crash", "2020-02-20", "2020-03-23"),
          ("Recovery", "2020-03-24", "2020-12-31"), ("After corona", "2021-01-01", None)]
RATINGS = ["Low", "Moderate", "Moderately high", "High", "Very high"]
VOLATILITY_STEPS, FALL_STEPS = (10, 15, 20, 25), (10, 20, 30, 40)  # upper limits (%) of the first four ratings


def risk_rating(volatility: float, worst_fall: float) -> str:
    """The worse of two scores: yearly volatility (%) and worst fall (%, negative)."""
    return RATINGS[max(int(np.searchsorted(VOLATILITY_STEPS, volatility)), int(np.searchsorted(FALL_STEPS, -worst_fall)))]


def stats(value: pd.Series, market: pd.Series) -> dict:
    """Both series start with the value just before the period."""
    r, m = value.pct_change().dropna(), market.pct_change().dropna()
    excess = r - ((1 + RISK_FREE) ** (1 / 252) - 1)
    years = (value.index[-1] - value.index[0]).days / 365.25
    total, vol, fall = value.iloc[-1] / value.iloc[0] - 1, r.std() * 252 ** 0.5 * 100, (value / value.cummax() - 1).min() * 100
    return {"total": total * 100, "cagr": ((1 + total) ** (1 / years) - 1) * 100, "vol": vol, "fall": fall,
            "sharpe": excess.mean() / excess.std() * 252 ** 0.5, "beta": r.cov(m) / m.var(), "risk": risk_rating(vol, fall)}


def period(series: pd.Series, start: str, end: str | None) -> pd.Series:
    """Values from the last one before `start` up to `end`."""
    first = max(series.index.searchsorted(pd.Timestamp(start)) - 1, 0)
    return series.iloc[first:].loc[:end]


def with_base(series: pd.Series, base: float) -> pd.Series:
    return pd.concat([pd.Series([base], index=[pd.Timestamp(START) - pd.Timedelta(days=1)]), series])


def nifty(calendar: pd.DatetimeIndex, capital: float) -> pd.Series:
    """Nifty 50 bought at the first open and held: no dividends, costs or tax."""
    d = pd.read_csv(NIFTY_CSV, parse_dates=["date"])
    d = (d[d["index"] == "NIFTY"] if "index" in d else d).set_index("date").sort_index()
    days = d["close"].reindex(calendar)
    assert days.isna().sum() <= 3, f"Nifty 50 prices missing on {days.index[days.isna()].tolist()}"
    return with_base(days.ffill() / d["open"].loc[START:].iloc[0] * capital, capital)


def deepest_falls(value: pd.Series, count: int = 6) -> list:
    """(peak day, lowest day, day it was regained or None, fall %) of the deepest separate falls."""
    peak = value.cummax()
    out = []
    for _, group in value.groupby(peak):  # one group per peak value, until a higher one
        if len(group) > 1:
            low = group.idxmin()
            after = value.loc[value.index > group.index[-1]]
            out.append((group.index[0], low, after.index[0] if len(after) else None, (group[low] / group.iloc[0] - 1) * 100))
    return sorted(out, key=lambda x: x[3])[:count]


def fall_table(value: pd.Series, market: pd.Series) -> list:
    """Table rows of the deepest falls, beside the market over the same days."""
    return [[long_date(p), long_date(low), long_date(back) if back is not None else "Not yet", f"{((back or value.index[-1]) - p).days} days",
                  signed(f, pct(f)), pct((market.asof(low) / market.asof(p) - 1) * 100)] for p, low, back, f in deepest_falls(value)]


def stock_rows(run: dict) -> tuple:
    """Table rows of the 10 stocks that made the most and the 10 that lost the most."""
    everything = pd.DataFrame([(t["symbol"], t["pnl"]) for t in run["closed"] + run["still_held"]], columns=["s", "p"]).groupby("s")["p"].sum()
    everything = everything.sort_values(ascending=False)
    best = [[escape(k), signed(v, rs(v, sign=True)), f"{v / everything.sum():.1%}"] for k, v in everything.head(10).items()]
    worst = [[escape(k), signed(v, rs(v, sign=True)), f"{v / everything.sum():.1%}"] for k, v in everything.tail(10)[::-1].items()]
    return best, worst


def trade_rows(run: dict) -> tuple:
    """Table rows of the closed trades and of the holdings on the last day."""
    end = run["curve"]["equity"].iloc[-1]
    trades = [[f"<strong>{escape(t['symbol'])}</strong>", f"{t['bought']:%Y-%m-%d}", f"{t['sold']:%Y-%m-%d}", cell(t["buy_price"], rs(t["buy_price"], 2)),
               cell(t["sell_price"], rs(t["sell_price"], 2)), cell(t["qty"], inr(t["qty"])), cell(t["cost"], rs(t["cost"])),
               cell(t["pnl"], signed(t["pnl"], rs(t["pnl"], sign=True))),
               cell(t["pnl"] / t["cost"], signed(t["pnl"], pct(t["pnl"] / t["cost"] * 100))), cell(t["days"], str(t["days"]))]
              for t in sorted(run["closed"], key=lambda t: t["bought"])]
    held = [[f"<strong>{escape(h['symbol'])}</strong>", f"{h['bought']:%Y-%m-%d}", cell(h["buy_price"], rs(h["buy_price"], 2)),
             cell(h["last_price"], rs(h["last_price"], 2)), cell(h["value"], rs(h["value"])),
             cell(h["value"] / h["cost"], signed(h["value"] - h["cost"], pct((h["value"] / h["cost"] - 1) * 100))), f"{h['value'] / end:.1%}"]
            for h in sorted(run["still_held"], key=lambda h: -h["value"])]
    return trades, held


def trade_sections(trades: list, held: list) -> str:
    return f"""<section><h3>Holdings on {long_date(mm.END)}</h3>{table(["Stock", "Bought", "Buy price", "Last price", "Value", "Gain", "Weight"], held, "sortable long")}</section>
<section><h3>All {inr(len(trades))} closed trades</h3><p class="note">Click a heading to sort. Invested is shares × buy price, before charges. Profit is after charges and slippage, before tax.</p>
<input class="filter" type="search" placeholder="Filter by stock" aria-label="Filter trades by stock">
{table(["Stock", "Bought", "Sold", "Buy price", "Sell price", "Shares", "Invested", "Profit", "Return", "Days"], trades, "sortable long trades")}</section>"""


CHART_JS = """
const rupee = v => (v < 0 ? '-₹' : '₹') + Math.abs(Math.round(v)).toLocaleString('en-IN');
const percent = v => v.toFixed(1) + '%';
if (window.Chart) {
  Object.assign(Chart.defaults, {color: '#94a3b8', borderColor: '#334155', maintainAspectRatio: false, locale: 'en-IN', animation: false});
  const draw = (id, type, labels, sets, fmt, y = {}) => new Chart(document.getElementById(id), {type, data: {labels, datasets: sets.map(s => ({
      label: s.name, data: s.value, borderColor: s.color, backgroundColor: s.color, borderWidth: type === 'line' ? 2 : 0, pointRadius: 0,
      borderDash: s.dash ? [5, 4] : [], borderRadius: type === 'bar' ? 4 : 0, maxBarThickness: 26}))},
    options: {interaction: {mode: 'index', intersect: false}, scales: {
        x: {grid: {display: false}, ticks: {maxTicksLimit: 10, maxRotation: 0}}, y: {ticks: {callback: v => fmt(v)}, ...y}},
      plugins: {legend: {labels: {color: '#e2e8f0', usePointStyle: true}}, tooltip: {callbacks: {label: c => `${c.dataset.label}: ${fmt(c.raw)}`}}}}});
"""
JS = CHART_JS + """
  draw('value', 'line', DATA.days, DATA.value, rupee, {type: 'logarithmic',
    afterBuildTicks: a => { a.ticks = [1, 2, 5, 10, 20, 50, 100].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }});
  draw('corona', 'line', DATA.coronaDays, DATA.corona, v => v.toFixed(0));
  draw('fall', 'line', DATA.days, DATA.fall, percent);
  draw('years', 'bar', DATA.years, DATA.yearly, percent);
} else document.querySelector('.offline').style.display = 'block';
"""


def init(*args) -> list:
    """Load prices, and check on the live day of the month instead of the last Monday."""
    left_out = mm.init(*args)
    mm.ORDERS[LIVE] = orders_on(mm.CFG.momentum.rebalance_day, rank_per_volatility)
    return left_out


def main() -> None:
    args = (mm.END, START, True)
    left_out = init(*args)
    capital = mm.CFG.capital.total_capital
    jobs = [(f"Version {LIVE}", LIVE, capital, True, dp, 0) for dp in mm.DP]
    jobs += [("Random", LIVE, capital, True, mm.DP[i % len(mm.DP)], i) for i in range(mm.SEEDS)]
    with get_context("spawn").Pool(8, initializer=init, initargs=args) as pool:
        df = pd.DataFrame(pool.map(mm.job, jobs, chunksize=4))
    runs, rand = df[df["how"] == f"Version {LIVE}"], df[df["how"] == "Random"]
    middle = runs.sort_values("end").iloc[len(runs) // 2]
    run = mm.simulate(mm.OPENS, mm.CLOSES, mm.ORDERS[LIVE], capital, mm.costs(True, middle["dp"]), mm.CFG.tax, **mm.rules(LIVE))
    value = with_base(run["curve"]["equity"], capital)
    assert np.isclose(value.iloc[-1], middle["end"])
    market = nifty(run["curve"].index, capital)
    wide = with_base(mm.index_curve(capital)["equity"].reindex(run["curve"].index).ffill(), capital)

    s, n, w = stats(value, market), stats(market, market), stats(wide, market)
    curves = {"Live strategy": value, "Nifty 50": market, "Nifty 500": wide}
    all_stats = {"Live strategy": s, "Nifty 50": n, "Nifty 500": w}
    fields = [("Total return", "total", pct), ("Annualized return", "cagr", pct), ("Sharpe ratio", "sharpe", "{:.2f}".format),
              ("Beta (against Nifty 50)", "beta", "{:.2f}".format), ("Max drawdown", "fall", pct), ("Volatility per year", "vol", "{:.1f}%".format),
              ("Risk rating", "risk", str)]
    head = [[f"Ending value of {rs(capital)}"] + [rs(c.iloc[-1]) for c in curves.values()]]
    head += [[label] + [f(x[k]) for x in all_stats.values()] for label, k, f in fields]

    phase_rows, plain = [], []
    for name, start, end in PHASES:
        a, b = period(value, start, end), period(market, start, end)
        x, y = stats(a, b), stats(b, b)
        long = (a.index[-1] - a.index[0]).days >= 365
        row = [name, f"{long_date(start)} to {long_date(a.index[-1])}", pct(x["total"]), pct(y["total"]), pct(x["total"] - y["total"]),
               pct(x["cagr"]) if long else "-", pct(y["cagr"]) if long else "-", f"{x['sharpe']:.2f}" if len(a) > 120 else "-",
               f"{x['beta']:.2f}", pct(x["fall"]), pct(y["fall"])]
        plain.append(row)
        phase_rows.append([f"<strong>{name}</strong>", *row[1:]])
    phase_head = ["Period", "Dates", "Strategy", "Nifty 50", "Difference (points)", "Strategy a year", "Nifty 50 a year", "Sharpe", "Beta",
                  "Worst fall", "Nifty 50 worst fall"]

    yearly = {k: (c.groupby(c.index.year).last().pct_change().dropna() * 100) for k, c in curves.items()}
    years = [int(y) for y in yearly["Live strategy"].index]
    year_rows = [[f"<strong>{y}</strong>" + (" (to 11 Dec)" if y == years[-1] else ""), *[signed(v[y], pct(v[y])) for v in yearly.values()],
                  signed(yearly["Live strategy"][y] - yearly["Nifty 50"][y], pct(yearly["Live strategy"][y] - yearly["Nifty 50"][y]))] for y in years]
    fall_rows = fall_table(value, market)
    best, worst = stock_rows(run)
    trades, held = trade_rows(run)

    r2 = lambda c: [round(float(v), 2) for v in c]  # noqa: E731
    look = {"Live strategy": {"color": BLUE}, "Nifty 50": {"color": AQUA}, "Nifty 500": {"color": LIGHT, "dash": True}}
    near = {k: c.loc[:"2020-12-31"] for k, c in curves.items()}
    data = {"days": [f"{d:%Y-%m-%d}" for d in value.index], "coronaDays": [f"{d:%Y-%m-%d}" for d in near["Nifty 50"].index], "years": years,
            "value": [{"name": k, "value": [round(float(v)) for v in c], **look[k]} for k, c in curves.items()],
            "corona": [{"name": k, "value": r2(c / c.asof(pd.Timestamp("2020-02-19")) * 100), **look[k]} for k, c in near.items()],
            "fall": [{"name": k, "value": r2((c / c.cummax() - 1) * 100), **look[k]} for k, c in curves.items()],
            "yearly": [{"name": k, "value": r2(v), **look[k]} for k, v in yearly.items()]}

    tiles = [("Total return since Jan 2019", pct(s["total"]), f"{rs(capital)} became {rs(value.iloc[-1])}"),
             ("Against the Nifty 50", pct(s["total"] - n["total"])[:-1] + " points", f"Nifty 50: {pct(n['total'])}"),
             ("Annualized return", pct(s["cagr"]), f"Nifty 50: {pct(n['cagr'])}"), ("Sharpe ratio", f"{s['sharpe']:.2f}", f"Nifty 50: {n['sharpe']:.2f}"),
             ("Beta", f"{s['beta']:.2f}", "Nifty 50 is 1.00"), ("Max drawdown", pct(s["fall"]), f"Nifty 50: {pct(n['fall'])}"),
             ("Risk rating", s["risk"], f"Nifty 50: {n['risk']}"), ("Volatility per year", f"{s['vol']:.1f}%", f"Nifty 50: {n['vol']:.1f}%")]
    tile_html = "".join(f'<div class="tile"><div class="label">{a}</div><div class="value">{b}</div><div class="sub">{c}</div></div>' for a, b, c in tiles)
    other = [("Ending value", "end", rs), ("Winning trades", "win", "{:.1f}%".format), ("Sales per year", "per_year", "{:.0f}".format),
             ("Average holding (days)", "hold", "{:.0f}".format), ("Charges", "charges", rs), ("Slippage", "slip_paid", rs), ("Tax paid", "tax", rs),
             ("Extra tax if all sold at the end", "tax_if_sold", rs), ("Lowest cash", "min_cash", rs), ("Max drawdown", "dd", pct)]
    cost_rows = [[a, f(runs[k].median()), f"{f(runs[k].min())} to {f(runs[k].max())}", f(rand[k].median()), f"{f(rand[k].min())} to {f(rand[k].max())}"]
                 for a, k, f in other]
    beaten = int((rand["end"] < runs["end"].median()).sum())
    first = min(mm.ORDERS[LIVE])
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Live strategy since January 2019</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Live strategy since January 2019</h1><p>Monthly momentum, version {LIVE}: buys the {mm.SLOTS[LIVE]} Nifty 500 stocks with the strongest and smoothest rise, checks them on day {mm.CFG.momentum.rebalance_day} of each month and sells those ranked below {mm.SELL_BELOW[LIVE]}.</p>
<p class="note">Backtest, {long_date(START)} to {long_date(mm.END)}, starting with {rs(capital)}. After charges, tax and {mm.SLIPPAGE_PCT}% slippage per side.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<div class="tiles">{tile_html}</div>
<section class="warn"><h3>These results look better than reality</h3><ul>
<li>The test uses today's Nifty 500 list for every past year. Stocks that dropped out are missing, and stocks that joined after rising are included.
Random picks from the same list ended at {rs(rand["end"].median())} (middle of 100), against {rs(market.iloc[-1])} for the Nifty 50. The strategy beat {beaten} of 100.</li>
<li>The longer the test, the bigger this effect: the list is almost 8 years newer than the first purchase.</li>
<li>The index lines have no dividends, costs or tax. Dividends are not counted for the strategy either.</li>
<li>The rules were chosen after looking at 2020 to 2026. The sell cutoff of rank 100 was chosen with June 2018 to December 2019 in view too. The ranking and the 21st were chosen last.</li></ul></section>
<section><h3>Strategy against the market</h3>{table(["", *curves], head)}</section>
<section><h3>Before, during and after corona</h3><p class="note">The phases were fixed before running. A yearly rate is shown only for periods of a year or more, and
Sharpe only for periods over about six months. The strategy held cash until its first check on {long_date(first)}.</p>{table(phase_head, phase_rows)}</section>
<section><h3>Around the crash</h3><p class="note">19 February 2020 = 100.</p><div class="chart"><canvas id="corona"></canvas></div></section>
<section><h3>Portfolio value</h3><p class="note">Log scale: equal steps up mean equal percentage gains.</p><div class="chart tall"><canvas id="value"></canvas></div></section>
<section><h3>Fall from the last peak</h3><div class="chart"><canvas id="fall"></canvas></div></section>
<section><h3>Deepest falls</h3>{table(["Peak", "Lowest day", "Peak regained", "Time below peak", "Strategy", "Nifty 50, peak to same low day"], fall_rows)}</section>
<section><h3>Return by calendar year</h3><div class="chart"><canvas id="years"></canvas></div>
{table(["Year", *curves, "Strategy minus Nifty 50 (points)"], year_rows)}</section>
<section><h3>Return by month</h3><p class="note">April includes the tax bill for the previous year.</p>
{heatmap(monthly_returns(run["curve"]["equity"], capital), dict(yearly["Live strategy"]))}</section>
<section><h3>Costs, trades and random picks</h3><p class="note">7 runs with slightly different DP charges show how much one run depends on small changes. The 100 random
portfolios buy and sell as often as the strategy.</p>{table(["", "Strategy, middle run", "Range of 7", "Random picks, middle", "Range of 100"], cost_rows)}</section>
<div class="pair"><section><h3>Best 10 stocks</h3><p class="note">After charges and slippage, before tax.</p>{table(["Stock", "Profit", "Share of total"], best)}</section>
<section><h3>Worst 10 stocks</h3><p class="note">After charges and slippage, before tax.</p>{table(["Stock", "Profit", "Share of total"], worst)}</section></div>
{trade_sections(trades, held)}
<section><h3>How the numbers are worked out</h3><ul class="note">
<li><strong>Annualized return:</strong> the steady yearly growth that gives the same total, over calendar time.</li>
<li><strong>Sharpe ratio:</strong> return above {RISK_FREE:.1%} a year for each unit of volatility, from daily returns. Higher is better.</li>
<li><strong>Beta:</strong> how much the strategy moved on average when the Nifty 50 moved 1%, from daily returns.</li>
<li><strong>Max drawdown:</strong> the biggest fall from a peak, using closing prices.</li>
<li><strong>Risk rating:</strong> this report's own scale, not an official one. It is the worse of two scores. Yearly volatility: up to 10% low, 15% moderate, 20% moderately
high, 25% high, above that very high. Worst fall: up to 10% low, 20% moderate, 30% moderately high, 40% high, above that very high.</li>
<li><strong>Left out</strong> because of an opening gap above 20%, mostly demergers or bad data: {escape(", ".join(left_out))}. {len(mm.DFS)} stocks remain; at the first check
{len(mm.ORDERS[LIVE][first])} had a full year of prices.</li></ul></section>
</main><script>const DATA = {json.dumps(data)};{JS}{TABLE_JS}</script></body></html>"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")

    print(tabulate(head, headers=["", *curves], tablefmt="github", disable_numparse=True))
    print("\n" + tabulate(plain, headers=phase_head, tablefmt="github", disable_numparse=True))
    print("\n" + tabulate([[y, *[pct(v[y]) for v in yearly.values()]] for y in years], headers=["Year", *curves], tablefmt="github", disable_numparse=True))
    print("\n" + tabulate([[c.split(">")[1].split("<")[0] if "<" in c else c for c in r] for r in fall_rows],
                          headers=["Peak", "Low", "Regained", "Days", "Strategy", "Nifty 50"], tablefmt="github", disable_numparse=True))
    print("\n" + tabulate(cost_rows, headers=["", "Middle", "Range", "Random", "Range"], tablefmt="github", disable_numparse=True))
    print(f"\nFirst check {first.date()}, {len(mm.ORDERS[LIVE][first])} stocks ranked. Left out: {', '.join(left_out)}\nBeat {beaten} of 100 random. Wrote {OUT}")


if __name__ == "__main__":
    main()
