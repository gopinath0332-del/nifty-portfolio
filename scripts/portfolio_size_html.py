"""
scripts/portfolio_size_html.py
==============================
HTML report on how many stocks the monthly momentum strategy should hold.

  venv/bin/python scripts/portfolio_size_html.py    # run scripts/test_portfolio_size.py first

Sizes come from reports/portfolio_size.csv. The grid of sizes and sell cutoffs is added when both files of
scripts/test_size_and_cutoff.py exist.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from scripts import test_portfolio_size as ps
from scripts import test_size_and_cutoff as grid
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, ORANGE, long_date, pct, signed, table
from src.formatting import rs

SHOWN = [5, 7, 10, 12, 15, 20, 25, 30, 40, 50]  # sizes in the shorter tables

JS = """
if (window.Chart) {
  Chart.defaults.color = '#94a3b8'; Chart.defaults.borderColor = '#334155'; Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.locale = 'en-IN'; Chart.defaults.animation = false;
  const formats = {
    rupee: v => '₹' + (v / 1e5).toLocaleString('en-IN', {maximumFractionDigits: 1}) + ' lakh',
    percent: v => v.toLocaleString('en-IN', {maximumFractionDigits: 1}) + '%',
    change: v => (v > 0 ? '+' : '') + v.toLocaleString('en-IN', {maximumFractionDigits: 0}) + '%'};
  const live = {id: 'live', beforeDatasetsDraw(c) {
    const x = c.scales.x.getPixelForValue(20), {top, bottom} = c.chartArea, g = c.ctx;
    g.save(); g.strokeStyle = '#64748b'; g.setLineDash([4, 4]); g.beginPath(); g.moveTo(x, top); g.lineTo(x, bottom); g.stroke();
    g.fillStyle = '#cbd5e1'; g.fillText('20 stocks', x + 6, top + 12); g.restore(); }};
  for (const c of DATA) {
    const fmt = formats[c.format];
    new Chart(document.getElementById(c.id), {type: 'line', plugins: [live],
      data: {datasets: c.lines.map(l => ({label: l.name, data: l.y.map((y, i) => ({x: SIZES[i], y})), borderColor: l.color,
        backgroundColor: l.color, borderWidth: l.band ? 0 : 2, pointRadius: 0, pointHitRadius: 12, fill: l.band === 'top' ? '+1' : false}))},
      options: {interaction: {mode: 'index', intersect: false},
        scales: {x: {type: 'linear', min: 5, max: 50, grid: {display: false}, ticks: {stepSize: 5}, title: {display: true, text: 'Stocks held'}},
          y: {ticks: {callback: fmt}}},
        plugins: {legend: {display: c.lines.length > 1, labels: {color: '#e2e8f0', usePointStyle: true, pointStyle: 'line',
            filter: i => !c.lines[i.datasetIndex].band}},
          tooltip: {callbacks: {title: t => t[0].parsed.x + ' stocks', label: t => t.dataset.label + ': ' + fmt(t.parsed.y)}}}}});
  }
} else document.querySelector('.offline').style.display = 'block';
"""


def heat(values: pd.Series, text, low: float, high: float) -> str:
    """Sizes down, cutoffs across. Brighter blue is better; 20 / 50 is outlined."""
    rows = []
    for n in grid.SIZES:
        row = [f"<strong>{n}</strong>"]
        for c in grid.CUTOFFS:
            if (n, c) not in grid.PAIRS:
                row.append("")
                continue
            v = values[(n, c)]
            shade = min(max((v - low) / (high - low), 0), 1) * 0.7
            edge = ";outline:2px solid #f8fafc" if (n, c) == grid.LIVE else ""
            row.append(f'<span class="heat" style="background:rgba(51,140,237,{shade:.2f}){edge}">{text(v)}</span>')
        rows.append(row)
    return table(["Stocks", *(f"below {c}" for c in grid.CUTOFFS)], rows, "heatmap")


def grid_section() -> str:
    """How many stocks and when to sell, tested together."""
    if not (grid.CSV.exists() and grid.FOLLOW_CSV.exists()):
        return ""
    df, more = pd.read_csv(grid.CSV), pd.read_csv(grid.FOLLOW_CSV)
    med, less, days = grid.medians(df, "main"), grid.medians(df, "without")["end"], grid.ahead(df, "main") * len(ps.DAYS)
    deepest = df[df["kind"] == "main"].groupby(["size", "cutoff"])["dd"].min()
    best = tuple(map(int, med["end"].idxmax()))
    result = grid.checks(df, best)
    passed = [p for p in grid.PAIRS if p != grid.LIVE and all(grid.checks(df, p).values())]
    items = "".join(f'<li><span class="tag {"pass" if ok else "fail"}">{"PASS" if ok else "FAIL"}</span>{k}</li>' for k, ok in result.items())
    pairs = [grid.LIVE, (20, 75), (20, 100), (20, 150), (30, 100), (15, 100), best]
    fields = [("Ending value", med["end"], rs), ("Ending value if all sold and taxed", med["after_exit"], rs), ("Growth per year", med["cagr"], pct),
              ("Worst fall", med["dd"], pct), ("Worst fall, unluckiest day", deepest, pct), ("Sharpe", med["sharpe"], "{:.2f}".format),
              ("Sales per year", med["per_year"], "{:.0f}".format), ("Profit from 5 stocks", med["top5_share"], "{:.0f}%".format),
              ("Without the 5 best stocks", less, rs), *((y, med[y], pct) for y in map(str, range(2020, 2027)))]
    m = more[more["day"] > 0].groupby(["kind", "size", "cutoff"]).median(numeric_only=True)
    cutoffs = sorted({c for _, c in grid.FOLLOW_PAIRS})
    monday = more[(more["kind"] == "main") & (more["day"] == 0)].set_index(["size", "cutoff"])["end"]
    follow = [[label, *(f(v[(20, c)]) for c in cutoffs)] for label, v, f in (
        ("Your ranking, growth per year", m.loc["main", "cagr"], pct), ("Random stocks, same trades", m.loc["random", "cagr"], pct),
        ("Your ranking, no costs or tax", m.loc["free", "cagr"], pct), ("June 2018 to December 2019", m.loc["early", "cagr"], pct),
        ("Ending value on the last Monday (one run)", monday, rs))]
    return f"""<h2>How many stocks and when to sell, tested together</h2>
<section><h3>Selling later matters more than the number of stocks</h3>
<p>Selling below rank 100 or later beat 20 stocks / rank 50, the live rule until 22 December 2026, at every size. {len(passed)} of {len(grid.PAIRS) - 1} pairs pass all four checks.
The highest is {best[0]} / {best[1]}, but on its unluckiest day it fell {pct(deepest[best])}. The smallest change that passes is 20 / 100, which fell about as far as 20 / 50. The cutoffs next to it (75 and 125) fell {pct(deepest[(20, 75)])} and {pct(deepest[(20, 125)])} on their unluckiest day, so expect deeper falls than with 20 / 50.</p>
<ul class="checks">{items}</ul><p class="note">These checks are for {best[0]} / {best[1]} and were fixed before the run. Preferring 20 / 100 is a judgement made after seeing the results.</p></section>
<section><h3>Ending value</h3><p class="note">Medians of 18 refresh days from ₹2,00,000. Brighter blue is higher. 20 / 50 is outlined.</p>{heat(med["end"], rs, 20e5, 45e5)}</section>
<section><h3>Days on which it ends above 20 / 50</h3><p class="note">Out of 18. At least {ps.DAYS_NEEDED} needed.</p>{heat(days, "{:.0f}".format, 0, 18)}</section>
<section><h3>Worst fall on the unluckiest day</h3><p class="note">Brighter blue is a smaller fall.</p>{heat(deepest, pct, -65, -38)}</section>
<section><h3>The main choices side by side</h3>{table(["Stocks / sell below rank", *("%d / %d" % p for p in pairs)], [[label, *(f(v[p]) for p in pairs)] for label, v, f in fields])}</section>
<section class="warn"><h3>Is the gain real? 20 stocks with different sell cutoffs</h3>{table(["", *(f"below {c}" for c in cutoffs)], follow)}
<ul style="margin-top:12px"><li><strong>Part of the gain is not skill.</strong> Random stocks also do better when held longer, because of lower costs and because stocks that collapsed are missing from the test.
Your ranking gains more than they do.</li>
<li><strong>Selling later was worse in some years.</strong> 20 / 100 did worse than 20 / 50 in 2022, 2024 and 2025, and much better in 2026.</li>
<li><strong>It also worked in June 2018 to December 2019</strong>, a period the grid did not use.</li>
<li>This table was added after seeing the grid. "Below 500" means almost never selling.</li></ul></section>
<h2>Only the number of stocks changed</h2>"""


def main() -> None:
    if not ps.CSV.exists():
        sys.exit(f"Missing {ps.CSV}: run scripts/test_portfolio_size.py first.")
    df = pd.read_csv(ps.CSV)
    kinds = {k: ps.by_size(df, k) for k in ("main", "scaled", "large", "without", "thinned")}
    med, live = kinds["main"], ps.LIVE
    runs = df[(df["kind"] == "main") & (df["day"] > 0)]
    monday = df[(df["kind"] == "main") & (df["day"] == 0)].groupby("size")["end"].median()
    spread = runs.groupby("size")["end"].quantile([0.1, 0.9]).unstack()
    deepest = runs.groupby("size")["dd"].min()
    ahead, wins = ps.days_ahead(df, "main"), ps.thinned_wins(df)
    best, checks = ps.judge(df)
    answer = best if all(checks.values()) else live
    change = lambda k: ((kinds[k]["end"] / kinds[k].loc[live, "end"] - 1) * 100).round(1).tolist()  # noqa: E731
    band = "rgba(51,140,237,.18)"
    charts = [
        {"id": "value", "format": "rupee", "lines": [
            {"name": "Median", "color": BLUE, "y": med["end"].round().tolist()},
            {"name": "9 of 10 days end below", "color": band, "band": "top", "y": spread[0.9].round().tolist()},
            {"name": "1 of 10 days ends below", "color": band, "band": "low", "y": spread[0.1].round().tolist()}]},
        {"id": "why", "format": "change", "lines": [
            {"name": "Sell below rank 50", "color": BLUE, "y": change("main")},
            {"name": "Sell rule scaled with size", "color": ORANGE, "y": change("scaled")},
            {"name": "Without the 5 best stocks", "color": AQUA, "y": change("without")}]},
        {"id": "fall", "format": "percent", "lines": [
            {"name": "Median of 18 days", "color": BLUE, "y": med["dd"].round(1).tolist()},
            {"name": "Worst of 18 days", "color": ORANGE, "y": deepest.round(1).tolist()}]},
        {"id": "share", "format": "percent", "lines": [{"name": "Share of profit from 5 stocks", "color": BLUE, "y": med["top5_share"].round(1).tolist()}]},
    ]
    bold = lambda n, text: f"<strong>{text}</strong>" if n in (live, best) else text  # noqa: E731
    main_rows = [[bold(n, n), bold(n, rs(r["end"])), f"{r['cagr']:.1f}%", pct(r["dd"]), pct(deepest[n]), f"{r['sharpe']:.2f}",
                  "-" if n == live else f"{ahead[n]} of 18", *(pct(r[p], 0) for p in ps.PERIODS), f"{r['held']:.1f}", f"{r['top5_share']:.0f}%"]
                 for n, r in med.iterrows()]
    other_rows = [[bold(n, n), rs(monday[n]), rs(kinds["scaled"].loc[n, "end"]), rs(kinds["large"].loc[n, "end"]), rs(kinds["without"].loc[n, "end"]),
                   rs(kinds["thinned"].loc[n, "end"]), "-" if n == live else f"{wins[n]:.0%}"] for n in med.index]
    years = [str(y) for p in ps.PERIODS.values() for y in p]
    year_rows = [[bold(n, n), *(signed(med.loc[n, y], pct(med.loc[n, y])) for y in years)] for n in SHOWN]
    ends = runs.pivot(index="day", columns="size", values="end")
    day_rows = [[f"Trading day {d}", *(rs(v) for v in row)] for d, row in ends[SHOWN].iterrows()]
    items = "".join(f'<li><span class="tag {"pass" if ok else "fail"}">{"PASS" if ok else "FAIL"}</span>{k}</li>' for k, ok in checks.items())
    a, b = med.loc[10], med.loc[live]
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>How many stocks to hold</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script><style>{CSS}</style></head><body><main>
<header><h1>How many stocks should the monthly momentum strategy hold?</h1>
<p>{"Keep" if answer == live else "Change to"} {answer} if you still sell below rank 50. Fewer stocks made more in this test, but the extra profit came from a few big winners.{" Selling later helped more than changing the number of stocks." if grid.FOLLOW_CSV.exists() else ""}</p>
<p class="note">Every size from 5 to 30, then 35, 40, 45 and 50. {long_date(ps.mm.START)} to {long_date(ps.mm.END)}, starting with
{rs(ps.mm.load_config(env_path=Path("no-such.env")).capital.total_capital)}, after charges, tax and {ps.mm.SLIPPAGE_PCT}% slippage per side.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
{grid_section()}
<section><h3>10 stocks or 20?</h3>{table(["Median of 18 refresh days", "10 stocks", "20 stocks"], [
    ["Ending value", rs(a["end"]), rs(b["end"])], ["Growth per year", f"{a['cagr']:.1f}%", f"{b['cagr']:.1f}%"],
    ["Worst fall", pct(a["dd"]), pct(b["dd"])], ["Worst fall on the unluckiest day", pct(deepest[10]), pct(deepest[live])],
    ["Return for the risk taken (Sharpe)", f"{a['sharpe']:.2f}", f"{b['sharpe']:.2f}"],
    ["Profit that came from 5 stocks", f"{a['top5_share']:.0f}%", f"{b['top5_share']:.0f}%"],
    ["Ending value without the 5 best stocks", rs(kinds["without"].loc[10, "end"]), rs(kinds["without"].loc[live, "end"])]])}
<p style="margin-top:12px">10 stocks ended higher on {ahead[10]} of 18 refresh days. When a random 20% of stocks was removed, it ended higher in {wins[10]:.0%} of 90 pairs.</p></section>
<section><h3>The decision rule, written before the test</h3><p>The highest median was at {best} stocks. It replaces {live} only if it passes all four checks.</p>
<ul class="checks">{items}</ul><p class="note">The last check is hard on small portfolios, because they own more of each winner. The random-removal test was added after
seeing the results to give a fairer picture. It is not part of the rule. Worst fall is shown but not judged, as you decided on 22 December 2026.</p></section>
<section class="warn"><h3>Read before using</h3><ul>
<li><strong>Real results would be lower, most of all for small portfolios.</strong> The test uses today's Nifty 500 list, so stocks that collapsed and dropped out are
missing. One of them is about 10% of a 10-stock portfolio, but 5% of a 20-stock one.</li>
<li><strong>The 18 refresh days are not 18 separate proofs.</strong> They trade mostly the same stocks over the same years.</li>
<li><strong>This is one more idea tried on the same history</strong>, so the best number here is partly luck.</li></ul></section>
<section><h3>Ending value by number of stocks</h3><p class="note">Median of 18 refresh days (the 1st to 18th trading day of the month). The band holds the middle 80%.
It is much wider for small portfolios.</p><div class="chart"><canvas id="value"></canvas></div></section>
<section><h3>Where the extra profit comes from</h3><p class="note">Ending value compared with 20 stocks under the same conditions. This rule sells below rank 50 at every size.
The scaled rule sells below 2.5 times the number of stocks, so 10 stocks sell below rank 25. Small portfolios lose their lead when they sell sooner, or when
the 5 best stocks are removed.</p><div class="chart"><canvas id="why"></canvas></div></section>
<div class="pair"><section><h3>Worst fall</h3><p class="note">Lower is worse.</p><div class="chart"><canvas id="fall"></canvas></div></section>
<section><h3>Share of profit from the 5 best stocks</h3><p class="note">Each size's own 5 best stocks, median of 18 days.</p><div class="chart"><canvas id="share"></canvas></div></section></div>
<section><h3>Every size</h3><p class="note">Medians of 18 refresh days.</p>{table(["Stocks", "Ending value", "Growth per year", "Worst fall", "Worst fall, unluckiest day",
    "Sharpe", f"Ends above {live}", *ps.PERIODS, "Stocks really held", "Profit from 5 stocks"], main_rows, "long")}</section>
<section><h3>The same test under other conditions</h3><p class="note">Ending values. The first column is the live refresh day, the last Monday, as the median of 7 runs with slightly
different DP charges. The others are medians over 18 refresh days, or 90 runs for "20% missing".</p>{table(["Stocks", "Last Monday", "Scaled sell rule", "Starting with ₹10,00,000",
    "Without the 5 best stocks", "Random 20% missing", f"Ends above {live} then"], other_rows, "long")}</section>
<section><h3>Return by calendar year</h3><p class="note">Medians of 18 refresh days. 2026 runs to 11 December.</p>{table(["Stocks", *years], year_rows)}</section>
<section><h3>Ending value on each refresh day</h3>{table(["Refresh on", *(f"{n} stocks" for n in SHOWN)], day_rows, "long")}</section>
</main><script>const SIZES = {json.dumps(list(map(int, med.index)))}, DATA = {json.dumps(charts, ensure_ascii=False)};{JS}</script></body></html>"""
    out = ps.CSV.with_suffix(".html")
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
