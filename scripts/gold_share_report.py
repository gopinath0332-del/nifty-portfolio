"""
scripts/gold_share_report.py
============================
HTML report of scripts/test_gold_share.py: the live strategy with a fixed 20 to 50% in gold, against the weekly Supertrend filter, judged on
the worst fall.

  venv/bin/python scripts/test_gold_share.py      # first, ~1 min: writes reports/gold_share.csv
  venv/bin/python scripts/gold_share_report.py    # writes reports/gold_share.html
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import live_strategy_report as rep
from scripts import test_dated_650 as d650
from scripts import test_ema_exit as ex
from scripts import test_gold_share as gs
from scripts import test_monthly_momentum as mm
from scripts import test_regime_filter as rf
from scripts import test_universe as uni
from scripts.live_650_report import per_year
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, ORANGE, TABLE_JS, long_date, pct, signed, table
from src.formatting import inr, rs

OUT = Path("reports/gold_share.html")
SHOWN = "40% gold"  # the share drawn in the charts
TITLES = {gs.LIVE: "Live (no gold)", "cash": "Filter, cash", gs.FILTER: "Filter, gold", **{n: f"Always {n}" for n in gs.SHARES}}
JS = rep.CHART_JS + """
  draw('value', 'line', DATA.days, DATA.value, rupee, {type: 'logarithmic',
    afterBuildTicks: a => { a.ticks = [1.5, 2, 3, 4, 6, 8, 10].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }});
  draw('fall', 'line', DATA.days, DATA.fall, percent);
} else document.querySelector('.offline').style.display = 'block';
"""


def main() -> None:
    d650.init()
    rep.START = d650.START
    capital, csv = mm.CFG.capital.total_capital, pd.read_csv(gs.CSV)
    base = csv[csv["slip"] == 0.1]
    kind = {k: g for k, g in base.groupby("kind")}
    dates, on_day = kind["main"][kind["main"]["dp"] == ex.DP], kind["main"][kind["main"]["day"] == uni.DATE]
    runs, curves = {}, {}
    for n in (gs.LIVE, gs.FILTER, SHOWN):
        g = on_day[on_day["name"] == n].sort_values("end")
        row = g.iloc[len(g) // 2]
        runs[n] = gs.simulate(n, uni.DATE, row["dp"])
        assert np.isclose(runs[n]["curve"]["equity"].iloc[-1], row["end"]), "reports/gold_share.csv is out of date: rerun scripts/test_gold_share.py"
        curves[TITLES[n]] = rep.with_base(runs[n]["curve"]["equity"], capital)
    calendar = mm.CLOSES.index
    curves["Nifty 500 index"] = rep.with_base(mm.index_curve(capital)["equity"].reindex(calendar).ffill(), capital)

    days = (calendar[-1] - calendar[0]).days + 1
    ratio, percent = "{:.2f}".format, "{:.0f}%".format
    yearly = lambda start: lambda m: per_year(m["end"], capital, (pd.Timestamp(mm.END) - pd.Timestamp(start)).days + 1)  # noqa: E731
    years = [str(y) for y in range(2021, 2027)]

    def compare(g: pd.DataFrame, start: str, names=gs.NAMES, more=()) -> list:
        """Rows are the versions: medians, then how often each beats live and the filter."""
        med = g.groupby("name").median(numeric_only=True)
        med["cagr"] = yearly(start)(med)
        return [[f"<strong>{TITLES[n]}</strong>", pct(med.loc[n, "dd"]), pct(med.loc[n, "avg_fall"]), percent(med.loc[n, "over_20"]), rs(med.loc[n, "end"]), rs(med.loc[n, "sold"]),
                 pct(med.loc[n, "cagr"]), ratio(med.loc[n, "sharpe"]), *("-" if n == b else f"{gs.smaller(g, n, b)} of {(g['name'] == n).sum()}" for b in (gs.LIVE, gs.FILTER))]
                for n in names]
    head = ["", "Worst fall", "Average fall", "Days over 20% down", "Ending value", "If all sold, after tax", "Per year", "Sharpe", "Smaller fall than live", "Smaller fall than filter + gold"]
    sections = [(title, note, compare(g, start)) for title, note, g, start in (
        ("Main result: check days 1 to 28", "Middle of 28 runs, one for each check day of the month.", dates, d650.START),
        ("Including the 2020 crash", f"The Nifty 500 list as it stood, from {long_date(rf.CRASH_START)}, because there is no Microcap 250 list before 2021. Middle of 28 check days.", kind["crash"], rf.CRASH_START),
        ("If gold had been weaker", f"Same daily gold moves, but growing {gs.WEAK_GROWTH:.0%} a year, about its pace from 2015 to mid-2021. In this period it really grew "
         f"{((rf.gold_prices()['close'].iloc[-1] / rf.gold_prices()['close'].iloc[0]) ** (365.25 / days) - 1):.0%} a year.", kind["weak"], d650.START),
        ("Checked on the 21st, the live day", "Middle of 7 runs with slightly different DP charges.", on_day, d650.START),
        ("With 20% of the stocks missing", "Middle of 90 random draws, checked on the 21st.", kind["thinned"], d650.START),
        ("With 0.5% slippage a side", "Middle of 28 check days.", csv[csv["slip"] == uni.HIGH_SLIPPAGE], d650.START))]
    med = {k: g.groupby("name").median(numeric_only=True) for k, g in {**kind, "dates": dates}.items()}
    year_rows = [[f"<strong>{TITLES[n]}</strong>", *[signed(med["dates"].loc[n, y], pct(med["dates"].loc[n, y])) for y in years]] for n in gs.NAMES]
    reset_rows = [[f"<strong>{TITLES[n]}</strong>", *[f(med[k].loc[n, c]) for k in ("dates", "July", "never") for c, f in (("dd", pct), ("sold", rs))]] for n in gs.SHARES]

    checks = {(n, b): gs.judge(csv, n, b) for b in (gs.FILTER, gs.LIVE) for n in gs.SHARES}
    checks[(gs.FILTER, gs.LIVE)] = gs.judge(csv, gs.FILTER, gs.LIVE)
    checks[("cash", gs.LIVE)] = gs.judge(csv, "cash", gs.LIVE)
    plain = ("Smaller worst fall in all 7 runs on the 21st", "Smaller on at least 22 of 28 check days", "Smaller in at least 70 of 90 draws with missing stocks",
             "Smaller in 2021-2024 and also in 2025-2026", "Smaller on at least 22 of 28 check days with the 2020 crash", "Keeps at least 95% of the ending value, all sold")
    def check_rows(names, b) -> list:
        rows = [[text, *[signed(1 if ok else -1, "pass" if ok else "fail") for ok in (list(checks[(n, b)].values())[i] for n in names)]] for i, text in enumerate(plain)]
        keeps = [re.search(r"[\d.]+%", list(checks[(n, b)])[-1])[0] for n in names]
        return [*rows, ["Share of the ending value kept", *keeps], ["<strong>Better?</strong>", *["<strong>yes</strong>" if all(checks[(n, b)].values()) else "no" for n in names]]]

    trades = [[f"<strong>{t['day']:%Y-%m-%d}</strong>", "Buy" if t["qty"] > 0 else "Sell", inr(abs(t["qty"])), rs(t["price"], 2), rs(abs(t["qty"]) * t["price"]),
               "-" if t["gain"] is None else signed(t["gain"], rs(t["gain"], sign=True))] for t in runs[SHOWN]["park_trades"]]
    r2 = lambda c: [round(float(v), 2) for v in c]  # noqa: E731
    look = dict(zip(curves, ({"color": BLUE}, {"color": ORANGE}, {"color": AQUA}, {"color": LIGHT, "dash": True})))
    data = {"days": [f"{d:%Y-%m-%d}" for d in curves[TITLES[gs.LIVE]].index], "value": [{"name": k, "value": r2(c), **look[k]} for k, c in curves.items()],
            "fall": [{"name": k, "value": r2((c / c.cummax() - 1) * 100), **look[k]} for k, c in curves.items()]}
    m, cr, wk, ju = med["dates"], med["crash"], med["weak"], med["July"]
    tiles = "".join(f'<div class="tile"><div class="label">{TITLES[n]}</div><div class="value">{pct(m.loc[n, "dd"])}</div><div class="sub">worst fall; ending value {rs(m.loc[n, "end"])}</div></div>'
                    for n in (gs.LIVE, gs.FILTER, "30% gold", SHOWN))
    beats_live = [TITLES[n] for n in (gs.FILTER, *gs.SHARES) if all(checks[(n, gs.LIVE)].values())]
    beats_filter = [TITLES[n] for n in gs.SHARES if all(checks[(n, gs.FILTER)].values())]
    kept = lambda t, n: f"{t.loc[n, 'sold'] / t.loc[gs.LIVE, 'sold']:.0%}"  # noqa: E731
    other = pd.read_csv(rf.CSV)
    other = other[(other["kind"] == "main") & (other["slip"] == 0.1)].groupby("name")["dd"].median()
    other = other[[n for n in other.index if n.startswith("gold (")]]
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fixed gold share or market filter</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Smaller falls: a fixed gold share or the market filter?</h1><p>Two ways to make the live strategy fall less. A fixed share of 20% to 50% in GOLDBEES, reset once a year. Or the weekly Supertrend (1, 2.5) filter, which moves everything to cash or gold on a sell signal.</p>
<p class="note">Backtest, {long_date(d650.START)} to {long_date(mm.END)}, starting with {rs(capital)}. The live 650 stocks, with the lists as they stood at the time. After charges, tax and {mm.SLIPPAGE_PCT}% slippage a side.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<h3>Worst fall, middle of 28 check days</h3><div class="tiles">{tiles}</div>
<section class="warn"><h3>Result</h3><ul>
<li><strong>Better than the live strategy on all six checks:</strong> {", ".join(beats_live)}. All fall less and keep at least 95% of the ending value.</li>
<li><strong>Better than the filter with gold on all six checks:</strong> {", ".join(beats_filter) or "none of the fixed shares"}. Always 40% gold falls less on {gs.smaller(dates, SHOWN, gs.FILTER)} of 28 check days, but keeps {m.loc[SHOWN, "sold"] / m.loc[gs.FILTER, "sold"]:.0%} of the filter's ending value, and the limit was 95%.</li>
<li><strong>With the 2020 crash the filter earned more.</strong> There, always 40% gold kept only {kept(cr, SHOWN)} of the live ending value and the filter with gold made {kept(cr, gs.FILTER)}.</li>
<li><strong>The filter depends on its exact setting.</strong> With gold, three other Supertrend settings had worst falls of {pct(other.max())} to {pct(other.min())}, against {pct(m.loc[gs.FILTER, "dd"])}. Changing when the fixed 40% is reset moves its worst fall only between {pct(m.loc[SHOWN, "dd"])} and {pct(med["never"].loc[SHOWN, "dd"])}.</li>
<li><strong>Part of the profit is luck with gold.</strong> With gold growing {gs.WEAK_GROWTH:.0%} a year, always 40% gold keeps {kept(wk, SHOWN)} of the live ending value and the filter with gold {kept(wk, gs.FILTER)}. The smaller falls remain. Resetting in July instead of January also lowers 40% gold to {ju.loc[SHOWN, "sold"] / m.loc[gs.LIVE, "sold"]:.0%}.</li>
<li>The checks were fixed before this run, but after a rough version had shown the likely order.</li></ul></section>
<section><h3>Portfolio value</h3><p class="note">Checked on the 21st, the live day. Log scale: equal steps up mean equal percentage gains.</p><div class="chart tall"><canvas id="value"></canvas></div></section>
<section><h3>Fall from the last peak</h3><div class="chart tall"><canvas id="fall"></canvas></div></section>
{"".join(f'<section><h3>{t}</h3><p class="note">{note}</p>{table(head, rows)}</section>' for t, note, rows in sections)}
<section><h3>The test against the filter with gold</h3>{table(["Check", *[TITLES[n] for n in gs.SHARES]], check_rows(gs.SHARES, gs.FILTER))}</section>
<section><h3>The same test against the live strategy</h3>{table(["Check", *[TITLES[n] for n in ("cash", gs.FILTER, *gs.SHARES)]], check_rows(("cash", gs.FILTER, *gs.SHARES), gs.LIVE))}</section>
<section><h3>Return in each year</h3><p class="note">Middle of 28 check days. 2021 starts in July, 2026 ends on 11 December.</p>{table(["", *years], year_rows)}</section>
<section><h3>When the gold share is reset</h3><p class="note">Middle of 28 check days. Ending value is after tax with everything sold.</p>
{table(["", "January: worst fall", "Ending value", "July: worst fall", "Ending value", "Never: worst fall", "Ending value"], reset_rows)}</section>
<section><h3>Gold trades, always 40% gold</h3><p class="note">Checked on the 21st. January trades bring gold back to 40%. Small sales at the start of April pay the tax bill.</p>{table(["Day", "", "Units", "Price", "Value", "Profit"], trades)}</section>
<section><h3>How it was tested</h3><ul class="note"><li>At the first check of each year every stock and the gold are resized to the fixed share. New stocks in between get 1/20 of the stock part.</li>
<li>Gold pays the same charges and slippage as stocks but no STT. Short-term gold gains are taxed at {rf.SLAB:.0f}% plus cess, the highest slab. Long-term gains, usually after 12 months, are taxed at 12.5% without the ₹1,25,000 exemption. Older sales follow the rules of their day.</li>
<li>"If all sold" takes off the tax due if everything were sold on the last day. A fixed share has more untaxed profit than the filter, so this is the fair comparison.</li>
<li>"Average fall" is the average distance below the last peak over all days.</li>
<li>The 28 check days share the same stocks and gold prices, so they are not 28 separate proofs. The filter left the market only 6 times.</li><li>Dividends are not counted.</li></ul></section>
</main><script>const DATA = {json.dumps(data)};{JS}{TABLE_JS}</script></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    clean = lambda rows: [[re.sub(r"<[^>]+>", "", c) for c in r] for r in rows]  # noqa: E731
    for title, _, rows in sections[:3]:
        print(f"\n{title}\n" + tabulate(clean(rows), headers=head, tablefmt="github", disable_numparse=True))
    print("\n" + tabulate(clean(trades), tablefmt="github", disable_numparse=True))
    print("\n".join(re.sub(r"<[^>]+>", "", x) for x in re.findall(r'<section class="warn">.*?</section>', html, re.S)))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
