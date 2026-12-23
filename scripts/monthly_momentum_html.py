"""
scripts/monthly_momentum_html.py
================================
Standalone HTML reports for the monthly momentum versions.

  venv/bin/python scripts/monthly_momentum_html.py            # every version
  venv/bin/python scripts/monthly_momentum_html.py --version B

Tables come from reports/monthly_momentum_<version>.csv, so run test_monthly_momentum.py --version X
first. Curves and trades come from the one run whose ending value is the median, after all costs.
"""

from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from scripts import test_monthly_momentum as mm
from src.formatting import inr, rs

# Colour follows the strategy in every chart. Blue, orange and aqua pass the colour-blind check on this background.
BLUE, ORANGE, AQUA, LIGHT, GREY = "#338ced", "#e76624", "#00a888", "#cbd5e1", "#64748b"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
RULES = {
    "A": "Holds 20 stocks. Sells below rank 50.",
    "B": "Same as version A, but sells below rank 20.",
    "C": "Same as version A, but holds 50 stocks with 1/50 of the portfolio in each.",
    "L": "The live rule on 22 and 23 December 2026. Same as version A, but sells below rank 100.",
}


def median_dp(df: pd.DataFrame, how: str) -> float:
    """DP charge of the run whose ending value is the median (7 runs, so it is a real run)."""
    g = df[df["how"] == how]
    return float(g.loc[g["end"].sort_values().index[len(g) // 2], "dp"])


@lru_cache(None)
def momentum_run(version: str, capital: float, dp: float) -> dict:
    return mm.simulate(mm.OPENS, mm.CLOSES, mm.ORDERS[version], capital, mm.costs(True, dp), mm.CFG.tax,
                       slots=mm.SLOTS[version], sell_below=mm.SELL_BELOW[version])


@lru_cache(None)
def production_curve(capital: float, dp: float) -> pd.DataFrame:
    return mm.run_production(capital, mm.costs(True, dp))["equity_df"]


def random_curves(version: str, capital: float) -> pd.DataFrame:
    """Daily value of the same random portfolios as the benchmark."""
    out = {}
    for seed in range(mm.SEEDS):
        dp = float(mm.DP[seed % len(mm.DP)])
        plan = momentum_run(version, capital, dp)["plan"]
        out[seed] = mm.simulate(mm.OPENS, mm.CLOSES, mm.ORDERS[version], capital, mm.costs(True, dp), mm.CFG.tax, plan, seed,
                                mm.SLOTS[version], mm.SELL_BELOW[version])["curve"]["equity"]
    return pd.DataFrame(out)


def monthly_returns(equity: pd.Series, capital: float) -> pd.Series:
    end = equity.groupby(equity.index.to_period("M")).last()
    return (end / end.shift(1, fill_value=capital) - 1) * 100


def histogram(groups: Dict[str, pd.Series], bins: int = 24) -> dict:
    """Counts per ending-value bin, one series per strategy, on shared bins."""
    edges = np.histogram_bin_edges(pd.concat(list(groups.values())), bins)
    lakh = [f"₹{inr(a / 1e5, 1)}–{inr(b / 1e5, 1)} lakh" for a, b in zip(edges, edges[1:])]
    return {"labels": lakh, "series": {k: np.histogram(v, edges)[0].tolist() for k, v in groups.items()}}


def pct(v: float, decimals: int = 1) -> str:
    return f"{v:+.{decimals}f}%".replace("-", "−")


def long_date(day) -> str:
    day = pd.Timestamp(day)
    return f"{day.day} {day:%B %Y}"


def signed(v: float, text: str) -> str:
    return f'<span class="{"up" if v >= 0 else "down"}">{text}</span>'


def table(headers: List[str], rows: List[List[str]], cls: str = "") -> str:
    """Cells are ready-made HTML: escape symbols before passing them in."""
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll {cls}"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def cell(value, text: str) -> str:
    """Text with the raw value attached, so sorting does not depend on the format."""
    return f'<span data-v="{value}">{text}</span>'


def heatmap(months: pd.Series, years: Dict[str, float]) -> str:
    rows = []
    for year, total in years.items():
        row = [f"<strong>{year}</strong>"]
        for m in range(1, 13):
            v = months.get(pd.Period(f"{year}-{m:02d}", "M"))
            rgb = "0,168,136" if v is not None and v >= 0 else "239,68,68"
            row.append("" if v is None else
                       f'<span class="heat" style="background:rgba({rgb},{min(abs(v) / 20, 1) * 0.75:.2f})">{pct(v)}</span>')
        rows.append(row + [f"<strong>{signed(total, pct(total))}</strong>"])
    return table(["Year", *MONTHS, "Year"], rows, "heatmap")


def money_section(version: str, df: pd.DataFrame, capital: float, n: int) -> tuple:
    """HTML and chart data for one starting amount."""
    name = f"Version {version}"
    costed, free = df[df["slippage"]], df[~df["slippage"]]
    index_row, index = mm.index_row(capital), mm.index_curve(capital)["equity"]
    dp = median_dp(costed, name)
    run = momentum_run(version, capital, dp)
    curve = run["curve"]
    own = costed[(costed["how"] == name) & (costed["dp"] == dp)].iloc[0]
    assert np.isclose(curve["equity"].iloc[-1], own["end"]), "CSV is out of date: rerun test_monthly_momentum.py"

    lines = {name: curve["equity"]}
    if version != "A":
        lines["Version A"] = momentum_run("A", capital, median_dp(costed, "Version A"))["curve"]["equity"]
    lines["Production"] = production_curve(capital, median_dp(costed, "Production"))["equity"]
    lines["Nifty 500"] = index.reindex(curve.index).ffill()
    colours = {name: ORANGE if version != "A" else BLUE, "Version A": BLUE, "Production": AQUA, "Nifty 500": LIGHT}
    rand = random_curves(version, capital)
    assert np.isclose(rand.iloc[-1].median(), costed.loc[costed["how"] == "Random", "end"].median())
    med = costed.groupby("how").median(numeric_only=True)
    years = [str(y) for y in range(int(mm.START[:4]), int(mm.END[:4]) + 1)]
    fall = curve["equity"] / curve["equity"].cummax() - 1

    gains = pd.concat([pd.DataFrame(run["closed"]).set_index("symbol")["pnl"],
                       pd.Series({h["symbol"]: h["value"] - h["cost"] - h["fees"] for h in run["still_held"]}, dtype=float)])
    gains = gains.groupby(level=0).sum().sort_values(ascending=False)
    star = gains.index[0]
    without = {v: mm.simulate(mm.OPENS, mm.CLOSES, {d: [s for s in o if s != star] for d, o in mm.ORDERS[v].items()}, capital,
                              mm.costs(True, dp), mm.CFG.tax, **mm.rules(v))["curve"]["equity"].iloc[-1] for v in sorted({"A", version})}
    weight = sum(h["value"] for h in run["still_held"] if h["symbol"] == star) / curve["equity"].iloc[-1]
    shown = pd.concat([gains.head(12), gains.tail(8)])
    held = {d: h for d, (_, h) in run["plan"].items()}

    r1 = lambda s: [round(float(v), 2) for v in s]  # noqa: E731
    data = {
        "id": n, "dates": [d.strftime("%Y-%m-%d") for d in curve.index],
        "lines": [{"name": k, "color": colours[k], "value": [round(float(v)) for v in s], "fall": r1((s / s.cummax() - 1) * 100)}
                  for k, s in lines.items()],
        "random": {k: [round(float(v)) for v in rand.quantile(q, axis=1)] for k, q in (("low", .05), ("mid", .5), ("high", .95))},
        "years": years,
        "yearly": [{"name": k, "color": colours[k], "value": r1(med.loc[k, years])} for k in lines if k != "Nifty 500"]
        + [{"name": "Random (median)", "color": GREY, "value": r1(med.loc["Random", years])},
           {"name": "Nifty 500", "color": LIGHT, "value": r1([index_row[y] for y in years])}],
        "hist": histogram({k: costed.loc[costed["how"] == k, "end"] for k in ("Random", "Production", name)}),
        "histColors": [GREY, AQUA, colours[name]],
        "cash": r1(curve["cash"] / curve["equity"] * 100),
        "refresh": [d.strftime("%Y-%m-%d") for d in held], "held": list(held.values()),
        "stocks": list(shown.index), "gains": [round(float(v)) for v in shown], "color": colours[name],
    }

    tiles = [("Ending value", "end", rs), ("Growth per year", "cagr", pct), ("Worst fall", "dd", pct),
             ("Sharpe", "sharpe", "{:.2f}".format), ("t score", "t", "{:.2f}".format), ("Winning trades", "win", "{:.1f}%".format),
             ("Sales per year", "per_year", "{:.0f}".format), ("Average holding", "hold", "{:.0f} days".format),
             ("Charges", "charges", rs), ("Slippage", "slip_paid", rs), ("Tax", "tax", rs), ("Average cash", "cash", "{:.1f}%".format)]
    g = costed[costed["how"] == name]
    tile_html = "".join(
        f'<div class="tile"><div class="label">{label}</div><div class="value">{f(g[k].median())}</div>'
        f'<div class="sub">{f(g[k].min())} to {f(g[k].max())}</div></div>' for label, k, f in tiles)

    counts = ["held", "buys", "small_buys", "past_top", "too_dear", "cash_short"]
    labels = ["Stocks held after a refresh (average)", "Buys", "Buys under half the target amount",
              f"Buys past rank {mm.SLOTS[version]}", "Not bought: one share cost more than the amount per stock",
              "Not bought: cash had run out"]
    vs = [k for k in lines if k.startswith("Version")]
    count_rows = [[lab] + [f"{med.loc[v, c]:.1f}" if c == "held" else inr(med.loc[v, c]) for v in vs] for lab, c in zip(labels, counts)]

    trades = sorted(run["closed"], key=lambda t: -t["pnl"])
    trade_rows = [[
        f'<strong>{escape(t["symbol"])}</strong>', f'{t["bought"]:%Y-%m-%d}', f'{t["sold"]:%Y-%m-%d}',
        cell(t["buy_price"], rs(t["buy_price"], 2)), cell(t["sell_price"], rs(t["sell_price"], 2)), cell(t["qty"], inr(t["qty"])),
        cell(t["cost"], rs(t["cost"])), cell(t["fees"], rs(t["fees"])),
        cell(t["pnl"], signed(t["pnl"], rs(t["pnl"], sign=True))),
        cell(t["pnl"] / t["cost"], signed(t["pnl"], pct(t["pnl"] / t["cost"] * 100))),
        cell(t["days"], str(t["days"])), cell(t["buy_rank"], str(t["buy_rank"])), cell(t["sell_rank"], str(t["sell_rank"]))] for t in trades]
    open_rows = [[
        f'<strong>{escape(h["symbol"])}</strong>', f'{h["bought"]:%Y-%m-%d}', cell(h["buy_price"], rs(h["buy_price"], 2)),
        cell(h["last_price"], rs(h["last_price"], 2)), cell(h["qty"], inr(h["qty"])), cell(h["cost"], rs(h["cost"])),
        cell(h["value"], rs(h["value"])), cell(h["value"] / h["cost"], signed(h["value"] - h["cost"], pct((h["value"] / h["cost"] - 1) * 100))),
        cell(h["value"], f'{h["value"] / curve["equity"].iloc[-1]:.1%}')]
        for h in sorted(run["still_held"], key=lambda h: -h["value"])]
    left = curve["cash"].iloc[-1]
    random_beaten = int((costed.loc[costed["how"] == "Random", "end"] < g["end"].median()).sum())
    refreshes = [[f"{d:%Y-%m-%d}", cell(s, str(s)), cell(h, str(h)),
                  escape(", ".join(t["symbol"] for t in run["closed"] if t["sold"] == d)) or "-",
                  escape(", ".join(sorted([t["symbol"] for t in run["closed"] if t["bought"] == d]
                                          + [h["symbol"] for h in run["still_held"] if h["bought"] == d]))) or "-"]
                 for d, (s, h) in run["plan"].items()]

    html = f"""
<h2 id="m{n}">Starting with {rs(capital)}</h2>
<p class="note">Big numbers are medians of 7 runs with slightly different DP charges; the small line is the range. After charges, tax and
{mm.SLIPPAGE_PCT}% slippage per side. Charts and trade lists show the one run that ended at the median (DP charge {rs(dp, 2)}).</p>
<div class="tiles">{tile_html}</div>
<section><h3>Portfolio value</h3><p class="note">Log scale: equal steps up mean equal percentage gains. The grey band holds the middle 90% of
the 100 random portfolios. {name} beat {random_beaten} of 100 at the end.</p><div class="chart tall"><canvas id="value-{n}"></canvas></div></section>
<section><h3>Fall from the last peak</h3><p class="note">{name}'s deepest fall was {pct(fall.min() * 100)}, reached on
{long_date(fall.idxmin())}.</p><div class="chart"><canvas id="fall-{n}"></canvas></div></section>
<section><h3>Return by calendar year</h3><p class="note">Medians. {years[-1]} runs to {pd.Timestamp(mm.END):%d %B}.</p>
<div class="chart"><canvas id="years-{n}"></canvas></div></section>
<section><h3>{name}: return by month</h3><p class="note">The last month includes that year's tax bill. January 2020 is mostly cash:
the first refresh is on 27 January.</p>{heatmap(monthly_returns(curve["equity"], capital), {y: own[y] for y in years})}</section>
<section><h3>Where the runs ended</h3><p class="note">Number of runs by ending value: 100 random, 7 production, 7 {name}.</p>
<div class="chart"><canvas id="hist-{n}"></canvas></div></section>
<section><h3>Which stocks made the money</h3><p class="note">Best 12 and worst 8 of {len(gains)} stocks, after charges and slippage, before
tax. Includes stocks still held. The top 10 made {gains.head(10).sum() / gains.sum():.0%} of the total gain; {escape(gains.index[0])} alone
made {gains.iloc[0] / gains.sum():.0%} and was {weight:.0%} of the portfolio at the end.
<strong>If {escape(star)} could never be bought: {", ".join(f"version {v} ends at {rs(e)}" for v, e in without.items())}.</strong></p><div class="chart tall"><canvas id="stocks-{n}"></canvas></div></section>
<div class="pair"><section><h3>Cash, % of portfolio</h3><p class="note">Drops below zero in April when tax
is due before the next sales, and on the last day for the current year's tax. January 2020 (all cash) is cut off.</p>
<div class="chart short"><canvas id="cash-{n}"></canvas></div></section>
<section><h3>Stocks held after each refresh</h3><p class="note">The most it can hold is {mm.SLOTS[version]}.</p>
<div class="chart short"><canvas id="held-{n}"></canvas></div></section></div>
<section><h3>Full results, after all costs</h3>{table(*mm.summary(costed, index_row))}</section>
<section><h3>Full results without slippage</h3><p class="note">Charges and tax are still included.</p>
{table(*mm.summary(free, index_row))}</section>
<section><h3>Buying and unaffordable stocks</h3><p class="note">Medians over {len(mm.ORDERS[version])} refreshes. Once cash runs out, every
lower-ranked stock tried that day also counts.</p>{table(["", *vs], count_rows)}</section>
<section><h3>Holdings on {long_date(mm.END)}</h3><p class="note">{len(open_rows)} stocks. Cash is {rs(left)} after setting
aside tax for the current year. Selling everything would add about {rs(run["tax_if_sold"])} of tax.</p>
{table(["Stock", "Bought", "Buy price", "Last price", "Shares", "Cost", "Value", "Gain", "Weight"], open_rows, "sortable long")}</section>
<section><h3>Monthly refreshes</h3>{table(["Date", "Sales", "Held after", "Sold", "Bought"], refreshes, "sortable long names")}</section>
<section><h3>All {inr(len(trades))} closed trades</h3><p class="note">Click a heading to sort. Costs are charges and slippage for both sides;
profit is after them and before tax.</p><input class="filter" type="search" placeholder="Filter by stock" aria-label="Filter trades by stock">
{table(["Stock", "Bought", "Sold", "Buy price", "Sell price", "Shares", "Invested", "Costs", "Profit", "Return", "Days", "Rank bought", "Rank sold"],
       trade_rows, "sortable long trades")}</section>"""
    return html, data


CSS = """
:root{color-scheme:dark;--bg:#0f172a;--card:#1e293b;--line:#334155;--text:#f8fafc;--soft:#94a3b8}
*{box-sizing:border-box;margin:0}
body{background:var(--bg);color:var(--text);padding:24px 16px;line-height:1.5;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
main{max-width:1300px;margin:0 auto}
h1{font-size:26px}h2{font-size:22px;margin:36px 0 6px}h3{font-size:17px;margin-bottom:4px}
section,header,.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:20px;min-width:0}
a{color:#7cb8f7}.note{color:var(--soft);font-size:13px;margin-bottom:12px;max-width:90ch}
nav{font-size:14px;margin-top:10px;display:flex;gap:16px;flex-wrap:wrap}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin-bottom:20px}
.tile{margin:0;padding:16px}.label{font-size:13px;color:var(--soft)}.value{font-size:23px;font-weight:700;margin-top:4px}
.sub{font-size:12px;color:var(--soft)}
.chart{position:relative;height:340px}.chart.tall{height:460px}.chart.short{height:240px}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:20px}
.up{color:#34d399}.down{color:#f87171}
.scroll{overflow-x:auto}.long{max-height:560px;overflow-y:auto}
table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
th{position:sticky;top:0;background:var(--bg);color:var(--soft);text-align:left;padding:10px 12px;white-space:nowrap}
td{padding:9px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
.names td:nth-child(n+4){white-space:normal;min-width:280px}
.sortable th button{all:unset;cursor:pointer}.sortable th button:focus-visible{outline:2px solid #7cb8f7;outline-offset:3px}
.heatmap td{padding:3px}.heat{display:block;padding:7px 4px;border-radius:4px;text-align:center;min-width:58px}
.checks{list-style:none;padding:0;margin-top:8px}.checks li{padding:5px 0}
.tag{display:inline-block;min-width:52px;text-align:center;border-radius:5px;padding:1px 8px;margin-right:10px;font-size:12px;font-weight:700;color:#0f172a}
.tag.pass{background:#34d399}.tag.fail{background:#f87171}.tag.skip{background:#94a3b8}
.warn{border-left:4px solid #fbbf24}.warn ul{padding-left:20px;margin-top:6px}
.filter{background:var(--bg);color:var(--text);border:1px solid var(--line);border-radius:6px;padding:8px 12px;margin-bottom:12px;font-size:14px}
.offline{display:none;color:#fbbf24}
"""

JS = """
const rupee = v => (v < 0 ? '-₹' : '₹') + Math.abs(Math.round(v)).toLocaleString('en-IN');
const percent = v => v.toFixed(1) + '%';
if (window.Chart) {
  Chart.defaults.color = '#94a3b8'; Chart.defaults.borderColor = '#334155'; Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.locale = 'en-IN'; Chart.defaults.animation = false;
  const yearStarts = days => days.flatMap((d, i) => !i || d.slice(0, 4) !== days[i - 1].slice(0, 4) ? [{value: i}] : []);
  const draw = (id, type, labels, datasets, fmt, extra = {}) => new Chart(document.getElementById(id), {
    type, data: {labels, datasets},
    options: {
      indexAxis: extra.flat ? 'y' : 'x', interaction: {mode: 'index', intersect: false, axis: extra.flat ? 'y' : 'x'},
      scales: {
        [extra.flat ? 'y' : 'x']: {stacked: !!extra.stacked, grid: {display: false},
          ...(type === 'line' ? {afterBuildTicks: a => { a.ticks = yearStarts(labels); }} : {}),
          ticks: {autoSkip: !extra.flat && type !== 'line', maxRotation: extra.stacked ? 60 : 0, ...(type === 'line' ? {callback: v => labels[v].slice(0, 4)} : {})}},
        [extra.flat ? 'x' : 'y']: {stacked: !!extra.stacked, type: extra.log ? 'logarithmic' : 'linear', ticks: {callback: v => fmt(v), ...(extra.ticks || {})},
          ...(extra.log ? {afterBuildTicks: a => { a.ticks = extra.steps.filter(v => v >= a.min && v <= a.max).map(value => ({value})); }} : {}), ...(extra.axis || {})}
      },
      plugins: {
        legend: {display: !extra.single, labels: {color: '#e2e8f0', usePointStyle: true, pointStyle: type === 'line' ? 'line' : 'rectRounded', filter: i => !i.text.endsWith('of 100')}},
        tooltip: {filter: i => !extra.stacked || i.raw > 0, callbacks: {label: c => `${c.dataset.label}: ${fmt(c.raw)}`}}
      }
    }
  });
  const line = (label, color, data, more = {}) => ({label, data, borderColor: color, backgroundColor: color, borderWidth: 2, pointRadius: 0, ...more});
  const bar = (label, color, data) => ({label, data, backgroundColor: color, borderRadius: 4, maxBarThickness: 22});
  const steps = [1, 10, 100].flatMap(m => [1, 2, 5].map(s => s * m * 1e5));
  for (const d of DATA) {
    const own = d.lines.map(l => line(l.name, l.color, l.value, l.name === 'Nifty 500' ? {borderDash: [5, 4]} : {}));
    draw('value-' + d.id, 'line', d.dates, [...own,
      line('Random, middle one', '#64748b', d.random.mid, {borderDash: [2, 3]}),
      line('Random, 95th of 100', 'rgba(148,163,184,.18)', d.random.high, {fill: '+1', borderWidth: 0}),
      line('Random, 5th of 100', 'rgba(148,163,184,.18)', d.random.low, {borderWidth: 0})], rupee, {log: true, steps});
    draw('fall-' + d.id, 'line', d.dates, d.lines.map(l => line(l.name, l.color, l.fall, {borderWidth: 1.5, ...(l.name === 'Nifty 500' ? {borderDash: [5, 4]} : {})})), percent);
    draw('years-' + d.id, 'bar', d.years, d.yearly.map(y => bar(y.name, y.color, y.value)), percent);
    draw('hist-' + d.id, 'bar', d.hist.labels, Object.entries(d.hist.series).map(([k, v], i) => bar(k, d.histColors[i], v)), v => v + ' runs', {stacked: true, axis: {ticks: {precision: 0}}});
    draw('stocks-' + d.id, 'bar', d.stocks, [bar('Profit', d.gains.map(v => v >= 0 ? '#00a888' : '#eb6263'), d.gains)], rupee, {flat: true, single: true, ticks: {maxTicksLimit: 6}});
    draw('cash-' + d.id, 'line', d.dates, [line('Cash', d.color, d.cash)], percent, {single: true, axis: {max: 20}});
    draw('held-' + d.id, 'line', d.refresh, [line('Stocks held', d.color, d.held, {stepped: true})], v => String(v), {single: true, axis: {beginAtZero: true}});
  }
} else document.querySelector('.offline').style.display = 'block';

"""

TABLE_JS = """
document.querySelectorAll('.sortable table').forEach(t => t.querySelectorAll('th').forEach((th, i) => {
  const button = document.createElement('button'); button.textContent = th.textContent; th.replaceChildren(button);
  let up = false;
  button.addEventListener('click', () => {
    up = !up;
    const key = r => { const c = r.cells[i], n = c.querySelector('[data-v]'); return n ? Number(n.dataset.v) : c.textContent; };
    const rows = [...t.tBodies[0].rows].sort((a, b) => { const x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * (up ? 1 : -1); });
    t.tBodies[0].append(...rows);
    t.querySelectorAll('th').forEach(o => o.removeAttribute('aria-sort')); th.setAttribute('aria-sort', up ? 'ascending' : 'descending');
  });
}));
document.querySelectorAll('.filter').forEach(f => f.addEventListener('input', () =>
  f.parentElement.querySelectorAll('tbody tr').forEach(r => { r.hidden = !r.cells[0].textContent.toLowerCase().includes(f.value.trim().toLowerCase()); })));
"""


def build(version: str, left_out: List[str]) -> Path:
    csv = Path(f"reports/monthly_momentum_{version}.csv")
    if not csv.exists():
        sys.exit(f"Missing {csv}: run scripts/test_monthly_momentum.py --version {version} first.")
    df, name = pd.read_csv(csv), f"Version {version}"
    capitals = sorted(df["capital"].unique())
    parts = [money_section(version, df[df["capital"] == c], c, n) for n, c in enumerate(capitals)]
    judged = df[(df["capital"] == capitals[0]) & df["slippage"]]
    index_end = mm.index_row(capitals[0])["end"]
    checks = mm.verdict(judged, index_end, name)
    checks = {k: ok for k, ok in checks.items() if not k.startswith("worst fall")}  # the user dropped this limit on 2026-12-22
    years = [str(y) for y in range(int(mm.START[:4]), int(mm.END[:4]) + 1)]
    med = judged.groupby("how")[["end", "dd", "t", *years]].median()
    passed, t = all(checks.values()), med.loc[name, "t"]
    behind = [y for y in years if med.loc["Production", y] > med.loc[name, y]]
    items = "".join(f'<li><span class="tag {"pass" if ok else "fail"}">{"PASS" if ok else "FAIL"}</span>{escape(k[0].upper() + k[1:])}</li>'
                    for k, ok in checks.items()) + '<li><span class="tag skip">NOT JUDGED</span>Worst fall compared with production</li>'
    links = "".join(f"<span>Version {v}</span>" if v == version else f'<a href="monthly_momentum_{v}.html">Version {v}</a>' for v in RULES)
    jumps = "".join(f'<a href="#m{n}">Starting with {rs(c)}</a>' for n, c in enumerate(capitals)) if len(capitals) > 1 else ""
    gap = med.loc["Production", "dd"] - med.loc[name, "dd"]
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Monthly momentum, version {version}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script><style>{CSS}</style></head><body><main>
<header><h1>Monthly momentum, version {version}</h1><p>{RULES[version]}</p>
<p class="note">{long_date(mm.START)} to {long_date(mm.END)} in one run. {len(mm.DFS)} Nifty 500 stocks,
{len(mm.ORDERS[version])} monthly refreshes.</p><nav>{links}</nav><nav>{jumps}</nav>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<section><h3>{"Passes" if passed else "Fails"} the pass mark, with the worst fall not judged</h3>
<p>Ended at {rs(med.loc[name, "end"])} from {rs(capitals[0])}, against {rs(med.loc["Production", "end"])} for production and {rs(index_end)}
for the Nifty 500. Its worst fall was {pct(med.loc[name, "dd"])} against {pct(med.loc["Production", "dd"])} for production:
{gap:.1f} points deeper.</p><ul class="checks">{items}</ul>
<p>Production did better in {" and ".join(filter(None, [", ".join(behind[:-1]), *behind[-1:]])) or "no year"}.</p>
<p class="note">The first pass mark also allowed a worst fall at most {mm.MAX_DD_EXTRA:g} points deeper than production. That limit was dropped after the
results were seen; {"this version fails with it" if gap > mm.MAX_DD_EXTRA else "this version meets it too"}.</p>
<p class="note">Judged on medians with {rs(capitals[0])}, after all costs. The t score is {t:.2f} against {mm.T_NEEDED}, a high bar because dozens of
ideas were tried on this data: {"it clears the bar" + (", but only just" if t < mm.T_NEEDED + 0.1 else "") if t >= mm.T_NEEDED else "could be luck"}.</p></section>
<section class="warn"><h3>These results look better than reality</h3><ul>
<li>The test uses today's Nifty 500 list. Stocks that dropped out are missing, and stocks that joined after rising are included.</li>
<li>Fourteen ideas were tried on the same history, so none of these results is fresh evidence.</li>
<li>Old prices are adjusted for later splits and bonuses, so shares look cheaper than they were at the time.</li>
<li>Dividends are not counted for anything. The Nifty 500 line has no costs or tax.</li></ul></section>
{"".join(p[0] for p in parts)}
<section><h3>How the test works</h3><ul class="checks">
<li><strong>Refresh:</strong> last Monday of each month, or the next trading day.</li>
<li><strong>Ranking:</strong> average percentile of the 1, 3, 6 and 12-month returns, using closes up to the previous trading day. Stocks need 12 months of prices.</li>
<li><strong>Selling:</strong> at that day's open, holdings ranked below {mm.SELL_BELOW[version]}.</li>
<li><strong>Buying:</strong> then best rank first until {mm.SLOTS[version]} are held, never below rank {mm.SELL_BELOW[version]}. Each gets 1/{mm.SLOTS[version]} of the portfolio, or the cash left. Whole shares only.</li>
<li><strong>Not used:</strong> resizing, stop-loss, market filter, sector cap.</li>
<li><strong>Costs:</strong> Zerodha delivery charges, capital-gains tax paid each April, {mm.SLIPPAGE_PCT}% slippage per side.</li>
<li><strong>Random picks:</strong> 100 portfolios with version {version}'s own number of sales and holdings each month.</li>
<li><strong>Left out everywhere</strong> (opening gap above {mm.JUMP:.0%}): {escape(", ".join(left_out))}.</li></ul></section>
</main><script>const DATA = {json.dumps([p[1] for p in parts], ensure_ascii=False)};{JS}{TABLE_JS}</script></body></html>"""
    out = csv.with_suffix(".html")
    out.write_text(html, encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=tuple(RULES), help="default: every version")
    chosen = ap.parse_args().version
    left_out = mm.init()
    for version in (chosen,) if chosen else RULES:
        print(f"Wrote {build(version, left_out)}")


if __name__ == "__main__":
    main()
