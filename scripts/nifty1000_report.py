"""
scripts/nifty1000_report.py
===========================
HTML report of scripts/test_nifty1000.py: the live strategy on all 1,000 stocks of the Nifty 1000 beside the live 650.

  venv/bin/python scripts/nifty1000_report.py    # after scripts/test_nifty1000.py; writes reports/nifty1000_vs_live.html and
                                                     # reports/nifty1000_stocks.csv, one row for each of the 1,000 stocks

Each column is the run whose ending value is the median of 7 runs with slightly different DP charges, checked on the 21st.
"""

from __future__ import annotations

import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import live_strategy_report as rep
from scripts import test_dated_650 as d650
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_nifty1000 as n1000
from scripts import test_universe as uni
from scripts.live_650_report import trade_stats
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, ORANGE, TABLE_JS, long_date, pct, signed, table
from scripts.sip_report import year_returns
from src.formatting import inr, rs

OUT = Path("reports/nifty1000_vs_live.html")
TITLES = {n1000.LIVE: "Live 650", n1000.WIDE: "Nifty 1000"}
WAYS = {n1000.OFFICIAL: "Today's official lists", n1000.AS_IT_WAS: "Lists as they were at the time"}
GROUPS = ("Live 650", "100 largest", "250 smaller", "Property trusts")
JS = rep.CHART_JS + """
  for (const [id, d] of Object.entries(DATA)) {
    draw(id + 'value', 'line', d.days, d.value, rupee, {type: 'logarithmic',
      afterBuildTicks: a => { a.ticks = [1, 1.5, 2, 3, 4, 6, 8, 10, 15, 20, 30, 40].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }});
    draw(id + 'fall', 'line', d.days, d.fall, percent);
  }
} else document.querySelector('.offline').style.display = 'block';
"""


def section(way: str, csv: pd.DataFrame) -> tuple:
    """(HTML, chart data, plain tables, checks) of one way to choose the stocks."""
    n1000.init(way)
    rep.START, capital = mm.START, mm.CFG.capital.total_capital
    df = csv[csv["way"] == way]
    base = df[df["slip"] == 0.1]
    runs = {}
    for name, title in TITLES.items():
        g = base[(base["kind"] == "main") & (base["name"] == name) & (base["day"] == uni.DATE)].sort_values("end")
        assert len(g) == len(mm.DP)
        row = g.iloc[len(g) // 2]
        runs[title] = d650.simulate(*n1000.LISTS[name][:1], uni.DATE, n1000.LISTS[name][1], row["dp"], start=mm.START)
        assert np.isclose(runs[title]["curve"]["equity"].iloc[-1], row["end"]), "reports/nifty1000.csv is out of date"
    calendar = runs["Live 650"]["curve"].index
    index = rep.with_base(mm.index_curve(capital)["equity"].set_axis(mm.index_curve(capital).index.normalize()).reindex(calendar).ffill(), capital)
    curves = {t: rep.with_base(r["curve"]["equity"], capital) for t, r in runs.items()} | {"Nifty 500 index": index}
    stats = {k: rep.stats(c, index) for k, c in curves.items()}
    closed = {t: pd.DataFrame(r["closed"]) for t, r in runs.items()}
    trades = {t: trade_stats(c["pnl"]) for t, c in closed.items()}
    ratio, dash = "{:.2f}".format, ["-"]
    rows = [[f"Ending value of {rs(capital)}", *(rs(c.iloc[-1]) for c in curves.values())]]
    rows += [[label, *(f(s[k]) for s in stats.values())] for label, k, f in (("Total return", "total", pct), ("Return per year (CAGR)", "cagr", pct),
             ("Worst fall", "fall", pct), ("Sharpe ratio", "sharpe", ratio), ("Volatility per year", "vol", "{:.1f}%".format))]
    rows += [[label, *(f(t[k]) for t in trades.values()), *dash] for label, k, f in (("Closed trades", "count", inr), ("Winning trades", "win", "{:.1f}%".format),
             ("Average winner", "avg_won", rs), ("Average loser", "avg_lost", rs), ("Profit factor (won ÷ lost)", "factor", ratio))]
    rows += [["Average holding (days)", *(f"{c['days'].mean():.0f}" for c in closed.values()), *dash],
             ["Charges and slippage", *(rs(r["charges"]) for r in runs.values()), *dash], ["Tax", *(rs(r["tax"]) for r in runs.values()), *dash]]
    yearly = {k: year_returns(c) for k, c in curves.items()}
    year_rows = [[str(y) if y > 2021 else "2021 (last week)", *(signed(v[y], pct(v[y])) for v in yearly.values())] for y in yearly["Live 650"].index]

    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    dear = df[df["slip"] == uni.HIGH_SLIPPAGE]
    sure = [[text, *(f"{rs(v.median())} ({rs(v.min())} to {rs(v.max())})" for v in (g.loc[g["name"] == n, "end"] for n in TITLES)),
             f"{ex.ahead(g, n1000.WIDE, n1000.LIVE)} of {len(g[g['name'] == n1000.LIVE])}" if pair else "-"] for text, g, pair in (
        ("7 runs with slightly different charges", part["main"], True), ("Checked on each day from 1 to 28", dates, True),
        ("The same with 0.5% slippage a side", dear, True), ("Each day, without that run's best stock", base[base["kind"] == "no best"], True),
        ("Without that run's 5 best stocks", part["without"], True), ("90 draws with 20% of the stocks missing", part["thinned"], True),
        ("100 random portfolios from the same list", part["random"], False))]
    free = [dates.loc[dates["name"] == n, "end"] for n in (n1000.LIVE_NO_LIMIT, n1000.WIDE_NO_LIMIT)]
    sure.append(["Each day, both without the ₹1 crore trading rule", *(f"{rs(v.median())} ({rs(v.min())} to {rs(v.max())})" for v in free),
                 f"{ex.ahead(dates, n1000.WIDE_NO_LIMIT, n1000.LIVE_NO_LIMIT)} of 28"])
    ends = dates.pivot(index="day", columns="name", values=["end", "dd"])
    date_rows = [[f"{d}{' (live)' if d == uni.DATE else ''}", *(f(ends.loc[d, (k, n)]) for n in TITLES for k, f in (("end", rs), ("dd", pct)))] for d in ends.index]
    checks = uni.checks(df, n1000.WIDE, n1000.LIVE)
    check_rows = [[escape(k[0].upper() + k[1:]), signed(1 if ok else -1, "Pass" if ok else "Fail")] for k, ok in checks.items()]

    wide = pd.DataFrame(runs["Nifty 1000"]["closed"] + runs["Nifty 1000"]["still_held"])
    wide["part"] = [n1000.group(s, d) for s, d in zip(wide["symbol"], wide["bought"])]
    total = wide["pnl"].sum()
    part_rows = [[k, inr(len(g)), f"{(g['pnl'] > 0).mean() * 100:.0f}%" if len(g) else "-", signed(g["pnl"].sum(), rs(g["pnl"].sum(), sign=True)),
                  f"{g['pnl'].sum() / total:.0%}"] for k, g in ((k, wide[wide["part"] == k]) for k in GROUPS)]
    best = {t: rep.stock_rows(r)[0] for t, r in runs.items()}
    cover = [[str(c) for c in r] for r in n1000.coverage()]
    ways = list(WAYS).index(way)
    html = f"""<section><h2>{ways + 1}. {WAYS[way]}</h2><p class="note">{long_date(mm.START)} to {long_date(mm.END)}, checked on the 21st, middle of 7 runs. {
    "Fresh Zerodha prices of all 1,000 stocks. Uses hindsight: companies are on today's lists partly because they grew." if way == n1000.OFFICIAL else
    "No hindsight: only companies that were members on the day, including ones that later left or were delisted. The 250 smallest are a stand-in, the most traded companies below the other 750."}</p>
{table(["", *curves], rows)}</section>
<section><h3>Portfolio value</h3><p class="note">Log scale: equal steps up mean equal percentage gains.</p><div class="chart tall"><canvas id="w{ways}value"></canvas></div></section>
<section><h3>Fall from the last peak</h3><div class="chart"><canvas id="w{ways}fall"></canvas></div></section>
<section><h3>Year by year</h3>{table(["Year", *curves], year_rows)}</section>
<section><h3>The six checks, fixed before running</h3>{table(["Nifty 1000 against the live 650", "Result"], check_rows)}</section>
<section><h3>How reliable is it?</h3><p class="note">Ending value: middle, then lowest to highest.</p>{table(["Test", *TITLES.values(), "Nifty 1000 ahead"], sure)}</section>
<section><h3>Where the Nifty 1000's profit came from</h3><p class="note">By the part of the 1,000 a stock belonged to when bought. Before tax.</p>{table(["Part", "Purchases", "Winners", "Profit", "Share"], part_rows)}</section>
<div class="pair">{"".join(f'<section><h3>Best 10 stocks, {t}</h3>{table(["Stock", "Profit", "Share of total"], b)}</section>' for t, b in best.items())}</div>
<section><h3>If checked on another day of the month</h3>{table(["Day", "Live 650: end", "Worst fall", "Nifty 1000: end", "Worst fall"], date_rows, "long")}</section>
<section><h3>How many stocks could be chosen</h3><p class="note">Ranked needs 12 months of prices. A stock is bought only above ₹1 crore a day.</p>{table(["First check", "List", "Members", "Listed", "Ranked", "Above ₹1 crore"], cover)}</section>
<details><summary>Every trade of the Nifty 1000 run</summary>{rep.trade_sections(*rep.trade_rows(runs["Nifty 1000"]))}</details>"""
    if way == n1000.OFFICIAL:
        stocks_csv(wide)
    r2 = lambda c: [round(float(v), 2) for v in c]  # noqa: E731
    look = dict(zip(curves, ({"color": BLUE}, {"color": ORANGE}, {"color": LIGHT, "dash": True})))
    data = {"days": [f"{d:%Y-%m-%d}" for d in index.index], "value": [{"name": k, "value": r2(c), **look[k]} for k, c in curves.items()],
            "fall": [{"name": k, "value": r2((c / c.cummax() - 1) * 100), **look[k]} for k, c in curves.items()]}
    plain = {"Summary": (["", *curves], rows), "Years": (["Year", *curves], year_rows), "Checks": (["Check", ""], check_rows), "Reliability": (["Test", *TITLES.values(), "Ahead"], sure),
             "Parts": (["Part", "Purchases", "Winners", "Profit", "Share"], part_rows), "Best, Nifty 1000": (["Stock", "Profit", "Share"], best["Nifty 1000"])}
    return html, data, plain, checks, {t: c.iloc[-1] for t, c in curves.items()}


def stocks_csv(trades: pd.DataFrame) -> None:
    """What happened to each of the 1,000 stocks in the run on official lists."""
    rank, turnover = n1000.dated.ranking(uni.DATE), uni.tradable()[1]
    ranked = pd.Series([s for order in rank.values() for s in order]).value_counts()
    top = pd.Series([s for order in rank.values() for s in order[:mm.SELL_BELOW["X"]]]).value_counts()
    liquid = sum((turnover.loc[day, order] >= d650.LIMIT).astype(int).reindex(mm.CLOSES.columns, fill_value=0) for day, order in rank.items())
    d = pd.read_csv(n1000.fetch.LIST)[["Symbol", "Company Name", "Industry"]].set_index("Symbol")
    d["part"] = [n1000.group(s, pd.Timestamp(mm.END)) for s in d.index]
    files = {f.stem.rsplit("_", 1)[0]: pd.read_csv(f, usecols=["date"])["date"].astype(str).str[:10] for f in n1000.fetch.OUT.glob("*.csv")}
    d["first_price"], d["days"] = [files[s].iloc[0] for s in d.index], [len(files[s]) for s in d.index]
    d["checks_ranked"], d["checks_above_1_crore"], d["checks_in_top_100"] = (x.reindex(d.index).fillna(0).astype(int) for x in (ranked, liquid, top))
    d["times_bought"] = trades["symbol"].value_counts().reindex(d.index).fillna(0).astype(int)
    d["profit"] = trades.groupby("symbol")["pnl"].sum().reindex(d.index).fillna(0).round()
    d["note"] = np.where(d["checks_ranked"] == 0, "listed under 12 months before the last check", "")
    d.to_csv(OUT.with_name("nifty1000_stocks.csv"))
    print(f"{len(d)} stocks: {(d['checks_ranked'] > 0).sum()} ranked at least once, {(d['checks_in_top_100'] > 0).sum()} in the top 100 at some check, {(d['times_bought'] > 0).sum()} bought")


def main() -> None:
    csv, parts, data, tiles, passed = pd.read_csv(n1000.CSV), [], {}, [], {}
    for i, way in enumerate(WAYS):
        html, data[f"w{i}"], plain, checks, ends = section(way, csv)
        parts.append(html)
        passed[way] = sum(checks.values())
        tiles.append((WAYS[way], f"{rs(ends['Nifty 1000'])} vs {rs(ends['Live 650'])}", f"Nifty 1000 vs live 650. Passes {passed[way]} of {len(checks)} checks"))
        for title, (headers, body) in plain.items():
            body = [[pd.Series([c]).str.replace(r"<[^>]+>", "", regex=True)[0] for c in r] for r in body]
            print(f"\n{way}: {title}\n" + tabulate(body, headers=headers, tablefmt="github", disable_numparse=True))
    verdict = "".join(f"<li><strong>{WAYS[w]}:</strong> passes {v} of 6 checks, so the Nifty 1000 is {'better' if v == 6 else 'not better'} than the live 650 there.</li>" for w, v in passed.items())
    tile_html = "".join(f'<div class="tile"><div class="label">{a}</div><div class="value">{b}</div><div class="sub">{c}</div></div>' for a, b, c in tiles)
    OUT.write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nifty 1000 against the live 650</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Nifty 1000 against the live 650</h1><p>The live strategy (20 strongest stocks, checked monthly, sold below rank 100) on all 1,000 stocks and on the 650 used now. After charges, tax and slippage.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<div class="tiles">{tile_html}</div>
<section class="warn"><h3>Result</h3><ul>{verdict}
<li>Part 1 uses today's lists for all five years. Hindsight raises both columns, and not by the same amount, so neither the amounts nor the gap can be expected in future.</li>
<li>Part 2 uses the companies that were members at the time. Its amounts and its gap are the more realistic ones.</li>
<li>Five years, mostly good for smaller companies. Dividends are not counted.</li></ul></section>
{"".join(parts)}</main><script>const DATA = {json.dumps(data)};{JS}{TABLE_JS}</script></body></html>""", encoding="utf-8")
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
