"""
scripts/regime_filter_report.py
===============================
HTML report of scripts/test_regime_filter.py: the live strategy against the same strategy that leaves the market on a weekly Nifty 500
Supertrend (1, 2.5) sell signal and waits in cash or in gold (GOLDBEES).

  venv/bin/python scripts/test_regime_filter.py      # first, ~2 min: writes reports/regime_filter.csv
  venv/bin/python scripts/regime_filter_report.py    # writes reports/regime_filter.html

The headline of each strategy is the run whose ending value is the median of 7 runs with slightly different DP charges, on the 21st.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import live_strategy_report as rep
from scripts import test_dated_650 as d650
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_regime_filter as rf
from scripts import test_universe as uni
from scripts.live_650_report import per_year, trade_stats
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, ORANGE, TABLE_JS, long_date, pct, signed, table
from scripts.sip_report import daily_account, year_returns
from src.formatting import inr, rs

OUT = Path("reports/regime_filter.html")
TITLES = {rf.LIVE: "Live (no filter)", "cash": "Filter, wait in cash", "gold": "Filter, wait in gold"}
INDEX = "Nifty 500 index"


def account_with_gold(run: dict, capital: float, charges) -> pd.DataFrame:
    """daily_account() with the gold profit split off from the tax, which it derives from what is left over."""
    d = daily_account(run, {}, capital, charges)
    d["gold"], d["gold_cost"] = zip(*run["park"]) if run["park"] else (0.0, 0.0)
    gains = pd.Series({t["day"]: t["gain"] for t in run["park_trades"] if t["gain"] is not None}, dtype=float)
    d["gold_realised"], d["gold_unrealised"] = gains.reindex(d.index, fill_value=0.0).cumsum(), d["gold"] - d["gold_cost"]
    d["market"], d["unrealised"] = d["market"] - d["gold"], d["unrealised"] - d["gold"]
    d["tax"] = d["realised"] + d["unrealised"] + d["gold_realised"] + d["gold_unrealised"] - d["pnl"]
    return d


JS = rep.CHART_JS + """
  draw('value', 'line', DATA.days, DATA.value, rupee, {type: 'logarithmic',
    afterBuildTicks: a => { a.ticks = [1.5, 2, 3, 4, 6, 8, 10].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }});
  draw('fall', 'line', DATA.days, DATA.fall, percent);
  draw('years', 'bar', DATA.years, DATA.yearly, percent);
  draw('spells', 'bar', DATA.spells, DATA.spellBars, percent);
} else document.querySelector('.offline').style.display = 'block';
"""


def main() -> None:
    d650.init()
    rep.START = d650.START
    capital, csv = mm.CFG.capital.total_capital, pd.read_csv(rf.CSV)
    base = csv[csv["slip"] == 0.1]
    main_runs = base[(base["kind"] == "main") & (base["day"] == uni.DATE)]
    runs, dps = {}, {}
    for name in rf.NAMES:
        g = main_runs[main_runs["name"] == name].sort_values("end")
        assert len(g) == len(mm.DP)
        row = g.iloc[len(g) // 2]
        runs[name], dps[name] = rf.simulate(name, uni.DATE, row["dp"]), row["dp"]
        assert np.isclose(runs[name]["curve"]["equity"].iloc[-1], row["end"]), "reports/regime_filter.csv is out of date: rerun scripts/test_regime_filter.py"
    calendar, off = mm.CLOSES.index, rf.signal(rf.SETTING)
    market = rep.nifty(calendar, capital)
    curves = {TITLES[k]: rep.with_base(r["curve"]["equity"], capital) for k, r in runs.items()}
    curves[INDEX] = rep.with_base(mm.index_curve(capital)["equity"].reindex(calendar).ffill(), capital)
    stats = {k: rep.stats(c, market) for k, c in curves.items()}
    accounts = {k: account_with_gold(r, capital, mm.costs(True, dps[k])) for k, r in runs.items()}
    for k, a in accounts.items():
        assert np.isclose(a["tax"].iloc[-1], runs[k]["tax"], atol=1), "the account does not add up"

    ratio, percent = "{:.2f}".format, "{:.1f}%".format
    head = [[f"Ending value of {rs(capital)}", *[rs(c.iloc[-1]) for c in curves.values()]]]
    head += [[text, *[f(x[k]) for x in stats.values()]] for text, k, f in (
        ("Return per year (CAGR)", "cagr", pct), ("Worst fall", "fall", pct), ("Sharpe ratio", "sharpe", ratio), ("Volatility per year", "vol", percent),
        ("Risk rating", "risk", str))]
    closed = {k: trade_stats(pd.DataFrame(r["closed"])["pnl"]) for k, r in runs.items()}
    last = {k: a.iloc[-1] for k, a in accounts.items()}
    slip = {k: r["turnover"] * mm.SLIPPAGE_PCT / 100 for k, r in runs.items()}  # part of the charges, because it goes in as brokerage
    money = [["Realised P&amp;L, stocks", *[rs(x["realised"], sign=True) for x in last.values()]], ["Unrealised P&amp;L, stocks still held", *[rs(x["unrealised"], sign=True) for x in last.values()]],
             ["Realised P&amp;L, gold", *[rs(x["gold_realised"], sign=True) if k == "gold" else "-" for k, x in last.items()]], ["Tax", *[rs(-r["tax"]) for r in runs.values()]],
             ["<strong>Total profit</strong>", *[f"<strong>{rs(x['pnl'], sign=True)}</strong>" for x in last.values()]],
             ["Charges (already in the P&amp;L)", *[rs(r["charges"] - slip[k]) for k, r in runs.items()]], ["Slippage (already in the P&amp;L)", *[rs(v) for v in slip.values()]],
             ["Extra tax if all sold on the last day", *[rs(r["tax_if_sold"]) for r in runs.values()]],
             ["Closed stock trades", *[inr(t["count"]) for t in closed.values()]], ["Winning trades", *[percent(t["win"]) for t in closed.values()]]]

    spells, spell_rows, bars = off.groupby((off != off.shift()).cumsum()), [], []
    gold, index = rf.gold_prices()["close"], mm.index_prices()["close"]
    lines = {"Live (no filter)": curves[TITLES[rf.LIVE]], INDEX: index, "Gold (GOLDBEES)": gold, TITLES["gold"]: curves[TITLES["gold"]]}
    total = {k: 1.0 for k in lines}
    for _, s in spells:
        if not s.iloc[0]:
            continue
        out, back = s.index[0], calendar[calendar.searchsorted(s.index[-1]) + 1]
        change = {k: (v.loc[:back].iloc[-2] / v.loc[:out].iloc[-2] - 1) * 100 for k, v in lines.items()}
        total = {k: total[k] * (1 + change[k] / 100) for k in total}
        saved = change[TITLES[rf.LIVE]] < change[TITLES["gold"]]
        spell_rows.append([f"<strong>{long_date(out)}</strong>", long_date(back), f"{(back - out).days / 7:.0f}", *[signed(v, pct(v)) for v in change.values()],
                           "Gold" if saved else "Staying in stocks"])
        bars.append((f"{out:%b %Y} to {back:%b %Y}", change))
    spell_rows.append(["<strong>All together</strong>", "", "", *[signed(v - 1, pct((v - 1) * 100)) for v in total.values()], ""])

    yearly = {k: year_returns(c) for k, c in curves.items()}
    years = list(yearly[INDEX].index)
    name_of = {y: str(y) for y in years} | {years[0]: f"{years[0]} (from July)", years[-1]: f"{years[-1]} (to {long_date(mm.END)[:-5]})"}
    year_rows = [[f"<strong>{name_of[y]}</strong>", *[signed(v[y], pct(v[y])) for v in yearly.values()]] for y in years]

    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    dates = dates.assign(cagr=per_year(dates["end"], capital, (calendar[-1] - calendar[0]).days + 1))
    crash = base[base["kind"] == "2020"]
    crash = crash.assign(cagr=per_year(crash["end"], capital, (pd.Timestamp(mm.END) - pd.Timestamp(rf.CRASH_START)).days))
    dear = csv[(csv["kind"] == "main") & (csv["slip"] == uni.HIGH_SLIPPAGE)]
    of = lambda g, n: g[g["name"] == n]  # noqa: E731
    spread = lambda v: f"{rs(v.median())} ({rs(v.min())} to {rs(v.max())})"  # noqa: E731
    on_day = lambda kind: base[(base["kind"] == kind) & (base["day"] == uni.DATE)]  # noqa: E731
    sure_rows = [[text, *[spread(of(g, n)["end"]) for n in rf.NAMES], *[f"{ex.ahead(g, n, rf.LIVE)} of {len(of(g, n))}" if text[0] != "W" else "-" for n in rf.JUDGED]] for text, g in (
        ("7 runs with slightly different DP charges", main_runs), ("Checked on each day from 1 to 28", dates), (f"The same with {uni.HIGH_SLIPPAGE}% slippage a side", dear),
        ("90 draws with 20% of the stocks missing", on_day("thinned")), ("Without its own 5 best stocks (7 runs)", on_day("without")))]
    fall_rows = [[text, *[pct(of(g, n)["dd"].median()) for n in rf.NAMES], *[f"{ex.ahead(g.assign(end=g['dd']), n, rf.LIVE)} of {len(of(g, n))}" for n in rf.JUDGED]] for text, g in (
        ("Checked on each day from 1 to 28", dates), ("90 draws with 20% of the stocks missing", on_day("thinned")))]
    crash_rows = [[text, *[f(of(crash, n)[k].median()) for n in rf.NAMES], *[f"{ex.ahead(crash.assign(end=crash[k]), n, rf.LIVE)} of 28" for n in rf.JUDGED]] for text, k, f in (
        ("Ending value", "end", rs), ("Return per year", "cagr", pct), ("Worst fall", "dd", pct), ("Sharpe ratio", "sharpe", ratio), *((f"Return in {y}", str(y), pct) for y in range(2020, 2027)))]
    rule_rows = [[f"<strong>{TITLES.get(n, n[0].upper() + n[1:])}</strong>", rs(g["end"].median()), pct(g["cagr"].median()), pct(g["dd"].median()), ratio(g["sharpe"].median()),
                  "-" if n == rf.LIVE else f"{ex.ahead(dates, n, rf.LIVE)} of 28", "-" if n == rf.LIVE else f"{ex.ahead(dates.assign(end=dates['dd']), n, rf.LIVE)} of 28"]
                 for n, g in ((n, of(dates, n)) for n in (rf.LIVE, *rf.RULES))]
    checks = {n: uni.checks(csv[csv["kind"].isin(["main", "without", "thinned"])], n, rf.LIVE, uni.HIGH_SLIPPAGE) for n in rf.JUDGED}
    plain_check = ("Ends higher in all 7 runs", "Higher in 2021-2024 and also in 2025-2026", "Higher without its own 5 best stocks", "Higher in at least 70 of 90 draws with missing stocks",
                   "Higher on at least 22 of 28 check days", "The same with 0.5% slippage a side")
    mark = lambda ok: signed(1 if ok else -1, "pass" if ok else "fail")  # noqa: E731
    check_rows = [[text, *[mark(list(checks[n].values())[i]) for n in rf.JUDGED]] for i, text in enumerate(plain_check)]
    moved = {n: of(on_day("moved"), n) for n in rf.JUDGED}
    real = {n: of(main_runs, n).median(numeric_only=True) for n in rf.JUDGED}
    beat = {n: (int((moved[n]["end"] < real[n]["end"]).sum()), int((moved[n]["dd"] < real[n]["dd"]).sum())) for n in rf.JUDGED}

    account = accounts["gold"]
    month_rows, before = [], (0.0, 0.0)
    trades = pd.DataFrame(runs["gold"]["closed"])
    for month, d in account.groupby(account.index.to_period("M")):
        e = d.iloc[-1]
        now = (e["realised"], e["gold_realised"])
        step, before = [a - b for a, b in zip(now, before)], now
        month_rows.append([f"<strong>{month:%b %Y}</strong>", "Gold" if off[d.index[-1]] else "Stocks", *[signed(x, rs(x, sign=True)) if abs(x) > 0.5 else "-" for x in step],
                           signed(e["unrealised"], rs(e["unrealised"], sign=True)), signed(e["gold_unrealised"], rs(e["gold_unrealised"], sign=True)), rs(e["market"]), rs(e["gold"]), rs(e["cash"]),
                           rs(e["tax"]), rs(e["equity"]), str(int((trades["sold"].dt.to_period("M") == month).sum()))])
    gold_rows = [[f"<strong>{t['day']:%Y-%m-%d}</strong>", "Buy" if t["qty"] > 0 else "Sell", inr(abs(t["qty"])), rs(t["price"], 2), rs(abs(t["qty"]) * t["price"]),
                  "-" if t["gain"] is None else signed(t["gain"], rs(t["gain"], sign=True))] for t in runs["gold"]["park_trades"]]
    all_trades, held = rep.trade_rows(runs["gold"])

    colour = dict(zip(curves, ({"color": BLUE}, {"color": AQUA}, {"color": ORANGE}, {"color": LIGHT, "dash": True})))
    r2 = lambda c: [round(float(v), 2) for v in c]  # noqa: E731
    data = {"days": [f"{d:%Y-%m-%d}" for d in curves[INDEX].index], "years": [name_of[y] for y in years], "spells": [b[0] for b in bars],
            "value": [{"name": k, "value": r2(c), **colour[k]} for k, c in curves.items()], "fall": [{"name": k, "value": r2((c / c.cummax() - 1) * 100), **colour[k]} for k, c in curves.items()],
            "yearly": [{"name": k, "value": r2(v), **colour[k]} for k, v in yearly.items()],
            "spellBars": [{"name": k, "value": r2([b[1][k] for b in bars]), "color": c} for k, c in (("Live (no filter)", BLUE), ("Gold (GOLDBEES)", ORANGE))]}
    med = dates.groupby("name").median(numeric_only=True)
    tiles = [(TITLES[n], rs(med.loc[n, "end"]), f"{pct(med.loc[n, 'cagr'])} a year, worst fall {pct(med.loc[n, 'dd'])}") for n in rf.NAMES]
    tile_html = "".join(f'<div class="tile"><div class="label">{a}</div><div class="value">{b}</div><div class="sub">{c}</div></div>' for a, b, c in tiles)
    g = curves[TITLES["gold"]]
    low = (g / g.cummax()).idxmin()
    top = g[:low].idxmax()
    big = max(range(len(bars)), key=lambda i: bars[i][1]["Gold (GOLDBEES)"] - bars[i][1]["Live (no filter)"])
    ahead = {n: (ex.ahead(dates, n, rf.LIVE), ex.ahead(dates.assign(end=dates["dd"]), n, rf.LIVE)) for n in rf.JUDGED}
    other = [n for n in rf.RULES if n.startswith("gold (")]
    names = [TITLES[n] for n in rf.NAMES]
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly Supertrend filter</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Live strategy with a weekly Supertrend filter</h1><p>When the Nifty 500 closes a week below its Supertrend (1, 2.5), all stocks are sold at the next open. The money waits in cash or in GOLDBEES. After a weekly close above it, the best 20 stocks are bought again at the next open.</p>
<p class="note">Backtest, {long_date(d650.START)} to {long_date(mm.END)}, starting with {rs(capital)}. The live 650 stocks, with the lists as they stood at the time. After charges, tax and {mm.SLIPPAGE_PCT}% slippage a side.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<h3>Middle result of 28 check days (1st to 28th of the month)</h3><div class="tiles">{tile_html}</div>
<section class="warn"><h3>Result</h3><ul>
<li><strong>Waiting in cash costs profit.</strong> It ended below the live strategy on {28 - ahead["cash"][0]} of 28 check days.</li>
<li><strong>Waiting in gold ends about level with the live strategy</strong> (ahead on {ahead["gold"][0]} of 28 check days), with a smaller worst fall on {ahead["gold"][1]} of 28. On the 21st, the live day, it ended lower in {len(mm.DP) - ex.ahead(main_runs, "gold", rf.LIVE)} of {len(mm.DP)} runs ({rs(real["gold"]["end"])} against {rs(of(main_runs, rf.LIVE)["end"].median())}).</li>
<li>The filter was out of stocks {off.mean():.0%} of the time.</li>
<li>Neither passes the test fixed before running: cash passes {sum(checks["cash"].values())} of 6 checks and gold {sum(checks["gold"].values())} of 6. Those checks judge profit, not the worst fall.</li>
<li><strong>The setting matters a lot.</strong> With gold, the three other Supertrend settings tried ended between {rs(min(med.loc[n, "end"] for n in other))} and {rs(max(med.loc[n, "end"] for n in other))}, against {rs(med.loc["gold", "end"])} for (1, 2.5). That suggests part of the good result is luck.</li>
<li><strong>Gold did much of the work.</strong> GOLDBEES rose from {rs(gold.iloc[0], 2)} to {rs(gold.iloc[-1], 2)} in this period. Weaker gold would bring the result closer to the cash one.</li>
<li><strong>One exit decides it.</strong> From {bars[big][0]}, staying in stocks returned {pct(bars[big][1]["Live (no filter)"])} and gold {pct(bars[big][1]["Gold (GOLDBEES)"])}. After costs and April tax, the gold version did better in {sum(r[-1] == "Gold" for r in spell_rows)} of the {len(bars)} exits.</li>
<li><strong>Gold can fall too.</strong> The worst fall of the gold version on the 21st, {pct(stats[TITLES["gold"]]["fall"])}, ran from {long_date(top)} to {long_date(low)}, while it held {"gold" if off[low] else "stocks"}.</li>
<li>There were only {len(bars)} exits, on the same days in every run. The 28 check days are therefore not 28 separate proofs.</li></ul></section>
<section><h3>Summary, checked on the 21st as live</h3>{table(["", *curves], head)}</section>
<section><h3>Portfolio value</h3><p class="note">Checked on the 21st. Log scale: equal steps up mean equal percentage gains.</p><div class="chart tall"><canvas id="value"></canvas></div></section>
<section><h3>Fall from the last peak</h3><div class="chart"><canvas id="fall"></canvas></div></section>
<section><h3>What happened while out of the market</h3><p class="note">Change from the close before the exit to the close before buying back, checked on the 21st. Live is what staying in stocks gave. The filter column includes its costs and April tax.</p>
<div class="chart"><canvas id="spells"></canvas></div>{table(["Stocks sold", "Bought back", "Weeks out", *lines, "Better"], spell_rows)}</section>
<section><h3>Year by year</h3><p class="note">Returns include stocks and gold not sold yet.</p><div class="chart"><canvas id="years"></canvas></div>{table(["Year", *curves], year_rows)}</section>
<section><h3>Where the profit came from</h3><p class="note">Selling everything on each signal turns gains into tax sooner, and gold gains are taxed higher.</p>{table(["", *names], money)}</section>
<section><h3>The test fixed before running</h3><p class="note">All six are needed to call a filter better than the live strategy. They judge profit.</p>{table(["Check", *names[1:]], check_rows)}</section>
<section><h3>How reliable is it?</h3><p class="note">Ending value: middle, then lowest to highest.</p>{table(["Test", *names, "Cash ahead", "Gold ahead"], sure_rows)}
<p class="note">Worst fall: middle value. The last two columns count the runs with a smaller worst fall than live.</p>{table(["Test", *names, "Cash smaller", "Gold smaller"], fall_rows)}
<p class="note">Moving the signal to {len(moved["gold"])} random other times shows whether its timing helps. With gold, the real signal ended higher than {beat["gold"][0]} of them and had a smaller worst fall than {beat["gold"][1]}. With cash: {beat["cash"][0]} and {beat["cash"][1]}. A clear result would be 95 or more.</p></section>
<section><h3>Other settings</h3><p class="note">Middle of the 28 check days. For information only. "Buy back at the check" waits for the next monthly check instead of buying at once.</p>{table(["Rule", "Ending value", "Per year", "Worst fall", "Sharpe", "Ends above live", "Smaller worst fall"], rule_rows)}</section>
<section><h3>Including the 2020 crash</h3><p class="note">The Microcap 250 list starts in 2021, so this uses the Nifty 500 list as it stood, from {long_date(rf.CRASH_START)}. Same rules, no trading limit. Middle of 28 check days.</p>{table(["", *names, "Cash better", "Gold better"], crash_rows)}</section>
<section><h3>Month by month, waiting in gold</h3><p class="note">Checked on the 21st. Realised is booked that month, after charges and slippage, before tax. Unrealised is the open profit at month end.</p>
{table(["Month end", "Holding", "Realised, stocks", "Realised, gold", "Unrealised, stocks", "Unrealised, gold", "Stocks", "Gold", "Cash", "Tax so far", "Account value", "Stocks sold"], month_rows, "long")}</section>
<section><h3>Gold trades</h3><p class="note">Small sales at the start of April pay the tax bill.</p>{table(["Day", "", "Units", "Price", "Value", "Profit"], gold_rows)}</section>
{rep.trade_sections(all_trades, held)}
<section><h3>How it was tested</h3><ul class="note"><li>The weekly signal is used only after the week has closed. Weekend special sessions belong to that week.</li>
<li>Gold is sold and stocks are bought at the same open. In practice check that the sale money can be used the same morning.</li>
<li>Gold pays the same charges and slippage as stocks but no STT. Its gains are taxed at {rf.SLAB:.0f}% plus cess, the highest slab. At 20% the result is almost the same.</li>
<li>Cash earns nothing here. Dividends are not counted.</li><li>A stock locked at its price limit is tried again the next day.</li>
<li>Sharpe uses {rep.RISK_FREE:.1%} a year as the risk-free return.</li></ul></section>
</main><script>const DATA = {json.dumps(data)};{JS}{TABLE_JS}</script></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    clean = lambda rows: [[pd.Series([c]).str.replace(r"<[^>]+>", "", regex=True)[0] for c in r] for r in rows]  # noqa: E731
    for title, rows in (("Summary", head), ("Money", money), ("Out of the market", spell_rows), ("Years", year_rows), ("Rules", rule_rows), ("Gold trades", gold_rows), ("2020", crash_rows)):
        print(f"\n{title}\n" + tabulate(clean(rows), tablefmt="github", disable_numparse=True))
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
