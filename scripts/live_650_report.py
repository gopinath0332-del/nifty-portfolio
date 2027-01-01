"""
scripts/live_650_report.py
==========================
HTML report of the strategy as it runs live since 2026-12-24: version X, 20 stocks, sell below rank 100, checked on the 21st, choosing
from MidSmallcap 400 + Microcap 250 with at least Rs 1 crore traded a day. The lists are used as they stood on each check day.

  venv/bin/python scripts/test_dated_650.py     # first, ~2 min: writes reports/dated_650.csv, used for the reliability checks
  venv/bin/python scripts/live_650_report.py    # writes reports/live_650_2021_present.html
  venv/bin/python scripts/live_650_report.py --from-2016    # ten years, ~2 min: writes reports/live_650_2016_present.html and .csv

The headline is the run whose ending value is the median of 7 runs with slightly different DP charges. It is shown beside the live list
before 2026-12-24 (Nifty 500, no trading limit) under the same rules, the Nifty 50 and the Nifty 500 index.

--from-2016 uses the prices and lists of scripts/test_10yr.py, brought up to date by `scripts/build_10yr_data.py update`, to the last day
in them. It starts on 12 December 2016 because the prices leave out companies that left the lists before that month. Before July 2021
the Microcap 250 is the rebuilt list of that script. This version also follows the smallest purchase that is live since 2027-01-01
(momentum.min_purchase) on the live list, and so does `scripts/sip_report.py --from-2016`; the reports from July 2021 do not.
"""

from __future__ import annotations

import argparse
import json
import sys
from html import escape
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import live_strategy_report as rep
from scripts import test_10yr as ten
from scripts import test_dated_650 as d650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.build_10yr_data import NIFTY50
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, ORANGE, TABLE_JS, heatmap, long_date, monthly_returns, pct, signed, table
from scripts.sip_report import daily_account, year_returns
from src.formatting import inr, rs

OUT, OUT_10 = Path("reports/live_650_2021_present.html"), Path("reports/live_650_2016_present.html")
NOW, OLD = d650.label("650", d650.LIMIT), uni.LIVE  # names in reports/dated_650.csv
LISTS = {"MidSmallcap 400 + Microcap 250 (live)": ("650", d650.LIMIT, NOW), "Nifty 500 (live before)": (OLD, 0, OLD)}
LIVE, BEFORE = LISTS
PHASES = [("Rising market", ten.START, "2018-01-14"), ("Small-company decline", "2018-01-15", "2020-02-19"), ("Corona crash", "2020-02-20", "2020-03-23"),
          ("Recovery", "2020-03-24", "2020-12-31"), ("2021 to 2024", "2021-01-01", "2024-12-31"), ("Since 2025", "2025-01-01", None)]  # --from-2016


def init_10yr() -> None:
    ten.init(pd.read_csv(ten.INDEX)["date"].iloc[-1][:10])


def init_report() -> None:
    """Live also caps the minimum at half a normal purchase, which changed no run on dates 1 to 28."""
    init_10yr()
    d650.MIN_BUY = {"650": mm.CFG.momentum.min_purchase}


def run_10yr() -> pd.DataFrame:
    """The reliability runs of scripts/test_dated_650.py for the two lists, over the ten years."""
    dps, both = [float(dp) for dp in mm.DP], [(u, limit) for u, limit, _ in LISTS.values()]
    jobs = [("main", d, *x, slip, ex.DP, -1) for d in vr.DATES for slip in (0.1, uni.HIGH_SLIPPAGE) for x in both]
    jobs += [("main", uni.DATE, *x, 0.1, dp, -1) for dp in dps if dp != ex.DP for x in both]
    jobs += [("without", uni.DATE, *x, 0.1, dp, -1) for dp in dps for x in both]
    jobs += [("thinned", uni.DATE, *x, 0.1, ex.DP, i) for i in range(vr.DRAWS) for x in both]
    jobs += [("random", uni.DATE, *x, 0.1, dps[i % 7], i) for i in range(mm.SEEDS) for x in both]
    with get_context("spawn").Pool(8, initializer=init_report) as pool:
        df = pd.DataFrame(pool.map(d650.job, jobs, chunksize=6))
    df.to_csv(OUT_10.with_suffix(".csv"), index=False)
    return df


def spans(end: str) -> dict:
    """Periods that end on `end`, title -> first day."""
    after = pd.Timestamp(end) + pd.Timedelta(days=1)
    return {f"{end[:4]} so far": f"{end[:4]}-01-01", "Last 12 months": f"{after - pd.DateOffset(years=1):%Y-%m-%d}",
            **{f"Last {n} years": f"{after - pd.DateOffset(years=n):%Y-%m-%d}" for n in (2, 3, 5)}}


def held_for(value: pd.Series, years: int) -> pd.Series:
    """Return per year in % of every period of that many years that begins at a month end."""
    month = value.groupby(value.index.to_period("M")).last()
    return ((month / month.shift(12 * years)) ** (1 / years) - 1).dropna() * 100


def trade_stats(pnl: pd.Series) -> dict:
    """pnl: profit of each closed trade."""
    won, lost = pnl[pnl > 0], pnl[pnl <= 0]
    return {"count": len(pnl), "win": len(won) / len(pnl) * 100 if len(pnl) else np.nan, "avg_won": won.mean(), "avg_lost": lost.mean(),
            "factor": won.sum() / -lost.sum() if lost.sum() < 0 else np.nan}


def per_year(end: pd.Series, capital: float, days: int) -> pd.Series:
    """Yearly return in % over calendar time, as in rep.stats (the CSV counts 252 trading days a year)."""
    return ((end / capital) ** (365.25 / days) - 1) * 100


def middle_run(csv: pd.DataFrame, universe: str, limit: int, name: str) -> tuple:
    """(run, its row in the CSV) of the median of the 7 runs on the live day."""
    g = csv[(csv["kind"] == "main") & (csv["name"] == name) & (csv["day"] == uni.DATE) & (csv["slip"] == 0.1)].sort_values("end")
    assert len(g) == len(mm.DP)
    row = g.iloc[len(g) // 2]
    run = d650.simulate(universe, uni.DATE, limit, row["dp"], start=mm.START)
    assert np.isclose(run["curve"]["equity"].iloc[-1], row["end"]), "reports/dated_650.csv is out of date: rerun scripts/test_dated_650.py"
    return run, row


JS = rep.CHART_JS + """
  draw('value', 'line', DATA.days, DATA.value, rupee, {type: 'logarithmic',
    afterBuildTicks: a => { a.ticks = [1, 1.5, 2, 3, 4, 6, 8, 10, 15, 20, 30, 40, 60, 100].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }});
  draw('fall', 'line', DATA.days, DATA.fall, percent);
  draw('years', 'bar', DATA.years, DATA.yearly, percent);
  draw('pnl', 'line', DATA.pnlDays, DATA.pnl, rupee);
} else document.querySelector('.offline').style.display = 'block';
"""


def main(ten_years: bool = False) -> None:
    (init_report if ten_years else d650.init)()  # fails here if prices are missing; a pool would restart its workers forever
    m = mm.CFG.momentum
    assert (m.slots, m.sell_below_rank, m.rebalance_day, m.min_turnover_crore) == (20, mm.SELL_BELOW["X"], uni.DATE, d650.LIMIT), \
        "config/settings.yaml no longer matches the tested rules"
    assert {Path(f).stem for f in m.universe_csvs} == {"niftymidsmallcap400", "niftymicrocap250"}, "the live stock lists have changed"
    rep.START = mm.START  # rep.with_base and rep.nifty begin here
    if ten_years:
        rep.NIFTY_CSV = NIFTY50
    capital, csv = mm.CFG.capital.total_capital, run_10yr() if ten_years else pd.read_csv(d650.CSV)
    out = OUT_10 if ten_years else OUT
    runs, rows = {}, {}
    for title, (universe, limit, name) in LISTS.items():
        runs[title], rows[title] = middle_run(csv, universe, limit, name)
    run, calendar = runs[LIVE], runs[LIVE]["curve"].index
    market = rep.nifty(calendar, capital)
    curves = {k: rep.with_base(r["curve"]["equity"], capital) for k, r in runs.items()}
    curves |= {"Nifty 50": market, "Nifty 500 index": rep.with_base(mm.index_curve(capital)["equity"].reindex(calendar).ffill(), capital)}
    all_stats = {k: rep.stats(c, market) for k, c in curves.items()}
    s, old, n50 = all_stats[LIVE], all_stats[BEFORE], all_stats["Nifty 50"]
    value = curves[LIVE]
    assert np.isclose(s["fall"], rows[LIVE]["dd"])

    closed = {k: pd.DataFrame(r["closed"]) for k, r in runs.items()}
    trades = {k: trade_stats(c["pnl"]) for k, c in closed.items()}
    ratio = "{:.2f}".format
    percent = "{:.1f}%".format
    head = [[f"Ending value of {rs(capital)}", *[rs(c.iloc[-1]) for c in curves.values()]]]
    head += [[label, *[f(x[k]) for x in all_stats.values()]] for label, k, f in (
        ("Total return", "total", pct), ("Return per year (CAGR)", "cagr", pct), ("Worst fall", "fall", pct), ("Sharpe ratio", "sharpe", ratio),
        ("Volatility per year", "vol", percent), ("Beta (against Nifty 50)", "beta", ratio), ("Risk rating", "risk", str))]
    cost = {}
    for k, r in runs.items():
        slip = r["turnover"] * mm.SLIPPAGE_PCT / 100  # part of r["charges"], because it goes in as brokerage
        eq = r["curve"]
        cost[k] = {**trades[k], "days": closed[k]["days"].mean(), "charges": r["charges"] - slip, "slip": slip, "tax": r["tax"], "if_sold": r["tax_if_sold"],
                   "cash": (eq["cash"] / eq["equity"]).mean() * 100, "best": closed[k]["pnl"].max(), "worst": closed[k]["pnl"].min()}
    trade_rows = [[label, *[f(c[k]) for c in cost.values()]] for label, k, f in (
        ("Closed trades", "count", inr), ("Winning trades", "win", percent), ("Average winner", "avg_won", rs), ("Average loser", "avg_lost", rs),
        ("Best trade", "best", rs), ("Worst trade", "worst", rs), ("Profit factor (won ÷ lost)", "factor", ratio), ("Average holding (days)", "days", "{:.0f}".format),
        ("Charges", "charges", rs), ("Slippage", "slip", rs), ("Tax", "tax", rs), ("Extra tax if all sold on the last day", "if_sold", rs),
        ("Average cash", "cash", percent))]

    span_rows = []
    for title, start in spans(mm.END).items():
        x = {k: rep.stats(rep.period(c, start, None), rep.period(market, start, None)) for k, c in curves.items()}
        span_rows.append([title, *[pct(v["total"]) for v in x.values()], pct(x[LIVE]["cagr"]), *[pct(x[k]["fall"]) for k in LISTS], ratio(x[LIVE]["sharpe"])])
    span_head = ["Period", *curves, "Live, per year", "Worst fall, live", "Worst fall, before", "Sharpe, live"]

    yearly = {k: year_returns(c) for k, c in curves.items()}
    years = list(yearly[LIVE].index)
    name_of = {y: str(y) for y in years} | {years[0]: f"{years[0]} (from {min(run['holdings']):%B})", years[-1]: f"{years[-1]} (to {long_date(mm.END)[:-5]})"}
    year_rows = []
    for y in years:
        t = trade_stats(closed[LIVE].loc[closed[LIVE]["sold"].dt.year == y, "pnl"])
        booked = closed[LIVE].loc[closed[LIVE]["sold"].dt.year == y, "pnl"].sum()
        year_rows.append([f"<strong>{name_of[y]}</strong>", *[signed(v[y], pct(v[y])) for v in yearly.values()], inr(t["count"]),
                          percent(t["win"]) if t["count"] else "-", signed(booked, rs(booked, sign=True)), rs(value[value.index.year == y].iloc[-1])])
    year_head = ["Year", *curves, "Stocks sold, live", "Winners", "Realised P&amp;L", "Value at year end"]

    account = daily_account(run, {}, capital, mm.costs(True, rows[LIVE]["dp"]))
    assert np.isclose(account["tax"].iloc[-1], run["tax"], atol=1), "the account does not add up"
    everything = pd.DataFrame(run["closed"] + run["still_held"])
    month_rows, before = [], 0.0
    for month, d in account.groupby(account.index.to_period("M")):
        e = d.iloc[-1]
        booked, before = e["realised"] - before, e["realised"]
        sold = int((closed[LIVE]["sold"].dt.to_period("M") == month).sum())
        month_rows.append([f"<strong>{month:%b %Y}</strong>", signed(booked, rs(booked, sign=True)) if sold else "-", signed(e["realised"], rs(e["realised"], sign=True)),
                           signed(e["unrealised"], rs(e["unrealised"], sign=True)), rs(e["tax"]), rs(e["equity"]), rs(e["invested"]), rs(e["cash"]), inr(e["held"]),
                           str(sold), str(int((everything["bought"].dt.to_period("M") == month).sum()))])
    month_head = ["Month end", "Realised P&amp;L, this month", "Realised P&amp;L, so far", "Unrealised P&amp;L", "Tax so far", "Account value", "Invested", "Cash",
                  "Stocks held", "Sold", "Bought"]
    checks = [[f"<strong>{day:%Y-%m-%d}</strong>", str(len(run["holdings"][day])),
               ", ".join(escape(x) for x in closed[LIVE].loc[closed[LIVE]["sold"] == day, "symbol"]) or "-",
               ", ".join(escape(x) for x in everything.loc[everything["bought"] == day, "symbol"]) or "-"] for day in run["holdings"]]

    parts = {"Midcap 150": d650.MID, "Smallcap 250": d650.SMALL, "Microcap 250": d650.MICRO}
    spells = {k: pd.read_csv(f"{dated.MEMBERS}{f}.csv").fillna({"end": "9999"}) for k, f in parts.items()} | {"Microcap 250": dated.SPELLS["Microcap 250"]}
    everything["part"] = [next(k for k, v in spells.items() if x in dated.members(v, day)) for x, day in zip(everything["symbol"], everything["bought"])]
    total = everything["pnl"].sum()
    part_rows = [[k, inr(len(g)), percent((g["pnl"] > 0).mean() * 100), signed(g["pnl"].sum(), rs(g["pnl"].sum(), sign=True)), f"{g['pnl'].sum() / total:.0%}"]
                 for k, g in ((k, everything[everything["part"] == k]) for k in parts)]

    base = csv[csv["slip"] == 0.1]
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    dear = csv[(csv["kind"] == "main") & (csv["slip"] == uni.HIGH_SLIPPAGE)]
    on_day = base[base["day"] == uni.DATE]
    of = lambda g, name: g[g["name"] == name]  # noqa: E731
    main_runs = on_day[on_day["kind"] == "main"]
    middle = {name: of(main_runs, name)["end"].median() for name in (NOW, OLD)}
    luck = {name: of(on_day[on_day["kind"] == "random"], name)["end"] for name in (NOW, OLD)}
    spread = lambda v: f"{rs(v.median())} ({rs(v.min())} to {rs(v.max())})"  # noqa: E731
    sure_rows = [[text, *[spread(of(g, name)["end"]) for name in (NOW, OLD)], ahead] for text, g, ahead in (
        ("7 runs with slightly different DP charges", main_runs, f"{ex.ahead(main_runs, NOW, OLD)} of 7"),
        ("Checked on each day from 1 to 28", dates, f"{ex.ahead(dates, NOW, OLD)} of 28"),
        (f"The same with {uni.HIGH_SLIPPAGE}% slippage a side", dear, f"{ex.ahead(dear, NOW, OLD)} of 28"),
        ("90 draws with 20% of the stocks missing", on_day[on_day["kind"] == "thinned"], f"{ex.ahead(on_day[on_day['kind'] == 'thinned'], NOW, OLD)} of 90"),
        ("Without its own 5 best stocks (7 runs)", on_day[on_day["kind"] == "without"], "-"),
        ("100 random portfolios from the same list", on_day[on_day["kind"] == "random"], "-"))]
    beaten = {name: int((luck[name] < middle[name]).sum()) for name in luck}
    dates = dates.assign(cagr=per_year(dates["end"], capital, (value.index[-1] - value.index[0]).days))
    ends = dates.pivot(index="day", columns="name", values=["end", "cagr", "dd"])
    date_rows = [[f"<strong>{d}</strong>" + (" (live)" if d == uni.DATE else ""), *[f(ends.loc[d, (k, name)]) for name in (NOW, OLD)
                  for k, f in (("end", rs), ("cagr", pct), ("dd", pct))]] for d in ends.index]
    assert np.isclose(ends.loc[uni.DATE, ("dd", NOW)], s["fall"], atol=1)
    date_mid = {k: ends[(k, NOW)].median() for k in ("end", "cagr", "dd")}
    place = int((ends[("end", NOW)] > ends.loc[uni.DATE, ("end", NOW)]).sum()) + 1

    phase_rows, hold_rows = [], []
    for title, start, end in PHASES if ten_years else ():
        x = [rep.stats(rep.period(c, start, end), rep.period(market, start, end)) for c in curves.values()]
        phase_rows.append([f"<strong>{title}</strong>", f"{long_date(start)} to {long_date(end or mm.END)}", *[signed(v["total"], pct(v["total"])) for v in x], *[pct(v["fall"]) for v in x]])
    for n in (1, 3, 5) if ten_years else ():
        for k in (LIVE, "Nifty 500 index"):
            h = held_for(curves[k], n)
            hold_rows.append([f"<strong>{n} year{'s' if n > 1 else ''}</strong>", k, inr(len(h)), *[signed(v, pct(v)) for v in (h.min(), h.median(), h.max())], f"{(h < 0).mean():.0%}"])
    phase_head = ["Period", "Dates", *curves, *[f"Worst fall: {k}" for k in curves]]
    hold_head = ["Held for", "", "Periods", "Worst, per year", "Middle, per year", "Best, per year", "Ended with a loss"]
    more = f"""<section><h3>Market phases</h3><p class="note">The phases were chosen looking back at the market. Returns are for the whole phase.</p>{table(phase_head, phase_rows)}</section>
<section><h3>If you had held it for 1, 3 or 5 years</h3><p class="note">Every period inside this run that begins and ends at a month end. The periods overlap.</p>{table(hold_head, hold_rows)}</section>""" if ten_years else ""
    fall_rows = rep.fall_table(value, market)
    best, worst = rep.stock_rows(run)
    all_trades, held = rep.trade_rows(run)
    look = dict(zip(curves, ({"color": BLUE}, {"color": ORANGE}, {"color": AQUA}, {"color": LIGHT, "dash": True})))
    r2 = lambda c: [round(float(v), 2) for v in c]  # noqa: E731
    data = {"days": [f"{d:%Y-%m-%d}" for d in value.index], "years": [name_of[y] for y in years], "pnlDays": [f"{d:%Y-%m-%d}" for d in account.index],
            "value": [{"name": k, "value": r2(c), **look[k]} for k, c in curves.items()],
            "fall": [{"name": k, "value": r2((c / c.cummax() - 1) * 100), **look[k]} for k, c in curves.items() if k != "Nifty 500 index"],
            "yearly": [{"name": k, "value": r2(v), **look[k]} for k, v in yearly.items() if k != "Nifty 500 index"],
            "pnl": [{"name": "Realised", "value": r2(account["realised"]), "color": AQUA}, {"name": "Unrealised", "value": r2(account["unrealised"]), "color": ORANGE}]}
    tiles = [("Ending value", rs(value.iloc[-1]), f"from {rs(capital)}"), ("Return per year", pct(s["cagr"]), f"Before: {pct(old['cagr'])}, Nifty 50: {pct(n50['cagr'])}"),
             ("Worst fall", pct(s["fall"]), f"Before: {pct(old['fall'])}, Nifty 50: {pct(n50['fall'])}"),
             ("Sharpe ratio", ratio(s["sharpe"]), f"Before: {ratio(old['sharpe'])}, Nifty 50: {ratio(n50['sharpe'])}"),
             ("Winning trades", percent(trades[LIVE]["win"]), f"{inr(trades[LIVE]['count'])} closed trades"), ("Profit factor", ratio(trades[LIVE]["factor"]), f"Before: {ratio(trades[BEFORE]['factor'])}"),
             ("Charges + slippage", rs(cost[LIVE]["charges"] + cost[LIVE]["slip"]), f"Tax: {rs(cost[LIVE]['tax'])}"),
             ("Middle of 28 check days", rs(date_mid["end"]), f"{pct(date_mid['cagr'])} a year; the 21st ranks {place} of 28")]
    tile_html = "".join(f'<div class="tile"><div class="label">{a}</div><div class="value">{b}</div><div class="sub">{c}</div></div>' for a, b, c in tiles)
    top = everything.groupby("symbol")["pnl"].sum().nlargest(5)
    warnings = ["The stock lists are used as they stood on each check day, so later winners are not known in advance."]
    warnings += ["NSE had no Microcap 250 before mid-2021. Until June 2021 a rebuilt list is used: the 250 largest companies outside the Nifty 500 among the most traded ones. That part is less certain.",
                 "The rules were chosen after seeing 2020 to 2026, so the real return is probably lower than shown."] if ten_years else [
                 "There is no Microcap 250 list before mid-2021. The 2020 crash is not in this test, and a fall like that could be deeper than the worst fall shown.",
                 "The lead over the Nifty 500 list could be luck (research log: t about 1). The rules were also chosen after seeing most of this period."]
    warnings += [f"The 21st ranks {place} of the 28 possible check days. The middle day ended at {rs(date_mid['end'])}, {pct(date_mid['cagr'])} a year.",
                 f"The 5 best stocks ({', '.join(escape(x) for x in top.index)}) made {top.sum() / total:.0%} of the profit before tax.",
                 "Dividends are not counted, for the strategy or the indexes. The index columns also have no costs or tax."]
    least = m.min_purchase if ten_years else 0
    if least:
        warnings.append(f"The {rs(least)} minimum purchase is live since 1 January 2027 and is applied here to all years. It avoids tiny purchases; it was not found to add profit.")
    first = min(run["holdings"])
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Live strategy on 650 stocks</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Live strategy on 650 stocks</h1><p>Holds the {m.slots} strongest stocks of MidSmallcap 400 + Microcap 250. Checked on day {m.rebalance_day} of each month (or the next trading day). A stock ranked below {m.sell_below_rank} is sold. Only stocks with at least ₹{m.min_turnover_crore:g} crore traded a day are bought.{f' No purchase is smaller than {rs(least)}.' if least else ''}</p>
<p class="note">Backtest, {long_date(mm.START)} to {long_date(mm.END)}, starting with {rs(capital)}. After charges, tax and {mm.SLIPPAGE_PCT}% slippage a side. First check: {long_date(first)}. "Live before" is the Nifty 500 without a trading limit{' or a minimum purchase' if least else ''}, same rules.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<div class="tiles">{tile_html}</div>
<section class="warn"><h3>Read this first</h3><ul>
{"".join(f"<li>{w}</li>" for w in warnings)}</ul></section>
<section><h3>Summary</h3>{table(["", *curves], head)}</section>
<section><h3>Portfolio value</h3><p class="note">Log scale: equal steps up mean equal percentage gains.</p><div class="chart tall"><canvas id="value"></canvas></div></section>
<section><h3>Fall from the last peak</h3><div class="chart"><canvas id="fall"></canvas></div></section>
<section><h3>Deepest falls</h3>{table(["Peak", "Lowest day", "Peak regained", "Time below peak", "Strategy", "Nifty 50, peak to same low day"], fall_rows)}</section>
<section><h3>Year by year</h3><p class="note">Returns include stocks not sold yet. Realised P&amp;L is from stocks sold that year, after charges and slippage, before tax.</p><div class="chart"><canvas id="years"></canvas></div>{table(year_head, year_rows)}</section>
<section><h3>Recent periods</h3><p class="note">Parts of the same run, not fresh starts. Returns are for the whole period except "per year".</p>{table(span_head, span_rows)}</section>
{more}
<section><h3>Return by month</h3><p class="note">Includes stocks not sold yet. April includes the tax bill for the previous year.</p>{heatmap(monthly_returns(run["curve"]["equity"], capital), dict(yearly[LIVE]))}</section>
<section><h3>Trades and costs</h3>{table(["", *LISTS], trade_rows)}</section>
<section><h3>How reliable is it?</h3><p class="note">Ending value: middle, then lowest to highest. The strategy's middle run on the 21st beat {beaten[NOW]} of 100 random portfolios that trade as often ({beaten[OLD]} of 100 on the Nifty 500).</p>
{table(["Test", *LISTS, "Live list ahead"], sure_rows)}</section>
<section><h3>If checked on another day of the month</h3>{table(["Day", "Live: end", "Per year", "Worst fall", "Before: end", "Per year", "Worst fall"], date_rows, "long")}</section>
<section><h3>Where the profit came from</h3><p class="note">By the list a stock was in when bought. Includes stocks still held. Before tax.</p>{table(["List", "Purchases", "Winners", "Profit", "Share"], part_rows)}</section>
<div class="pair"><section><h3>Best 10 stocks</h3><p class="note">After charges and slippage, before tax.</p>{table(["Stock", "Profit", "Share of total"], best)}</section>
<section><h3>Worst 10 stocks</h3><p class="note">After charges and slippage, before tax.</p>{table(["Stock", "Profit", "Share of total"], worst)}</section></div>
<section><h3>Realised and unrealised P&amp;L</h3><p class="note">Realised = stocks sold, after charges and slippage, before tax. Unrealised = stocks still held at the close.</p><div class="chart"><canvas id="pnl"></canvas></div>
{table(month_head, month_rows, "long")}</section>
<section><h3>Every monthly check</h3>{table(["Check", "Stocks held after", "Sold", "Bought"], checks, "long names")}</section>
{rep.trade_sections(all_trades, held)}
<section><h3>Differences from live trading</h3><ul class="note"><li>The test buys at the opening price of the check day, using closes up to the day before. Live, the list comes one or two trading days earlier and you place the orders by hand.</li>
<li>No trade is made on a day with one price all day (probably at the circuit limit). A stock that stopped trading is sold at its last close.</li>
<li>Sharpe uses {rep.RISK_FREE:.1%} a year as the risk-free return. The risk rating is this report's own scale: the worse of volatility and worst fall.</li></ul></section>
</main><script>const DATA = {json.dumps(data)};{JS}{TABLE_JS}</script></body></html>"""
    out.write_text(html, encoding="utf-8")

    plain = lambda rows: [[pd.Series([c]).str.replace(r"<[^>]+>", "", regex=True)[0] for c in r] for r in rows]  # noqa: E731
    for title, headers, body in (("Summary", ["", *curves], head), ("Year by year", year_head, year_rows), ("Recent periods", span_head, span_rows),
                                 ("Deepest falls", ["Peak", "Low", "Regained", "Days", "Strategy", "Nifty 50"], fall_rows), ("Trades and costs", ["", *LISTS], trade_rows), ("Phases", phase_head, phase_rows), ("Held for", hold_head, hold_rows),
                                 ("Reliability", ["Test", *LISTS, "Ahead"], sure_rows), ("By list", ["List", "Purchases", "Winners", "Profit", "Share"], part_rows),
                                 ("Best", ["Stock", "Profit", "Share"], best), ("Worst", ["Stock", "Profit", "Share"], worst)):
        print(f"\n{title}\n" + tabulate(plain(body), headers=headers, tablefmt="github", disable_numparse=True))
    print(f"\nThe 21st ranks {place} of 28 days, middle {rs(date_mid['end'])}, {pct(date_mid['cagr'])} a year, worst fall {pct(date_mid['dd'])}. "
          f"Beat {beaten} of 100 random. 5 best stocks {top.sum() / total:.0%} of profit.\nWrote {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="See the top of this file.")
    parser.add_argument("--from-2016", action="store_true", help="ten years instead of from July 2021")
    main(parser.parse_args().from_2016)
