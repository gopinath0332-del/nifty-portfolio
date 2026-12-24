"""
scripts/universe_html.py
========================
HTML report comparing the live strategy on different stock lists.

  venv/bin/python scripts/universe_html.py    # run scripts/test_universe.py with and without --follow-up first

Writes reports/universe.html. Numbers come from the two CSV files of scripts/test_universe.py; only the charts and the most
profitable stocks are simulated again, from the run on the 21st with the middle ending value.
"""

from __future__ import annotations

import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.live_strategy_report import CHART_JS
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, ORANGE, long_date, pct, signed, table
from src.formatting import rs

OUT = uni.CSV.with_suffix(".html")
COLORS = {uni.LIVE: BLUE, "Smallcap 500": ORANGE, uni.IDEA: AQUA}  # the lists in the charts
LABEL = {uni.LIVE: "Nifty 500 (live)", uni.IDEA: "Mid + Micro 650"}
ABOUT = {uni.LIVE: "The live list.", "MidSmallcap 400": "The Nifty 500 without its 100 largest companies.",
         "Microcap 250": "The 250 companies after the Nifty 500.", uni.IDEA: "MidSmallcap 400 and Microcap 250 together.",
         "Smallcap 500": "NSE's Nifty Smallcap 500: mostly Smallcap 250 and Microcap 250."}
JS = CHART_JS + """
  draw('value', 'line', DATA.days, DATA.value, rupee, {type: 'logarithmic',
    afterBuildTicks: a => { a.ticks = [1, 2, 5, 10, 20, 50, 100].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }});
  draw('fall', 'line', DATA.days, DATA.fall, percent);
  draw('years', 'bar', DATA.years, DATA.yearly, percent);
} else document.querySelector('.offline').style.display = 'block';
"""


def label(name: str) -> str:
    return LABEL.get(name, name)


def middle_run(df: pd.DataFrame, name: str) -> dict:
    """The run on the 21st whose ending value is the median of the 7, simulated again."""
    g = df[(df["kind"] == "main") & (df["day"] == uni.DATE) & (df["slip"] == 0.1) & (df["name"] == name)].sort_values("end")
    chosen = g.iloc[len(g) // 2]
    orders = {d: [s for s in order if s in uni.LISTS[name]] for d, order in uni.ranking(uni.DATE).items()}
    r = mm.simulate(mm.OPENS, mm.CLOSES, orders, mm.CFG.capital.total_capital, mm.costs(True, chosen["dp"]), mm.CFG.tax, slots=20,
                    sell_below=mm.SELL_BELOW["X"])
    assert abs(r["curve"]["equity"].iloc[-1] - chosen["end"]) < 1, f"{uni.CSV} is out of date, run scripts/test_universe.py again"
    return r


def best_stocks(run: dict, count: int = 5) -> str:
    trades = pd.DataFrame(run["closed"] + run["still_held"])
    profit = trades.groupby("symbol")["pnl"].sum().sort_values(ascending=False)
    return ", ".join(f"{escape(s)} {rs(v)}" for s, v in profit.head(count).items()) + f" ({profit.head(count).sum() / profit.sum():.0%} of the profit)"


def main() -> None:
    df, limits = pd.read_csv(uni.CSV), pd.read_csv(uni.CSV.with_name("universe_follow_up.csv"))
    uni.init()
    base = df[df["slip"] == 0.1]
    part = {k: g[g["day"] == uni.DATE] for k, g in base.groupby("kind")}
    dates = base[(base["kind"] == "main") & (base["dp"] == ex.DP)]
    main_med, date_med = part["main"].groupby("name").median(numeric_only=True), dates.groupby("name").median(numeric_only=True)
    index = mm.index_curve(mm.CFG.capital.total_capital)["equity"].reindex(mm.CLOSES.index).ffill().bfill()
    market = mm.index_row(mm.CFG.capital.total_capital)
    checks = {n: uni.checks(df, n) for n in uni.NAMES[1:]}
    ends = dates.pivot(index="day", columns="name", values="end")
    years = [str(y) for y in range(2020, 2027)]
    heads = ["", *map(label, uni.NAMES)]

    rows = [[text, *(show(med.loc[n, k]) for n in uni.NAMES)] for text, med, k, show in (
        ("Ending value on the 21st, middle of 7 runs", main_med, "end", lambda v: f"<strong>{rs(v)}</strong>"),
        ("Return per year", main_med, "cagr", pct), ("Worst fall", main_med, "dd", pct), ("Sharpe", main_med, "sharpe", "{:.2f}".format),
        ("Winning trades", main_med, "win", "{:.0f}%".format), ("Trades a year", main_med, "per_year", "{:.0f}".format),
        ("Average holding, days", main_med, "hold", "{:.0f}".format), ("Tax paid", main_med, "tax", rs),
        ("Ending value, middle of dates 1 to 28", date_med, "end", lambda v: f"<strong>{rs(v)}</strong>"),
        ("Worst fall, middle of dates 1 to 28", date_med, "dd", pct), ("Sharpe, middle of dates 1 to 28", date_med, "sharpe", "{:.2f}".format))]
    rows += [["Lowest of the 28 dates", *(rs(ends[n].min()) for n in uni.NAMES)], ["Highest of the 28 dates", *(rs(ends[n].max()) for n in uni.NAMES)],
             ["Without its 5 best stocks", *(rs(part["without"].groupby("name")["end"].median()[n]) for n in uni.NAMES)],
             ["Middle of 100 random portfolios", *(rs(part["random"].groupby("name")["end"].median()[n]) for n in uni.NAMES)]]
    yearly = [[y, *(signed(v, pct(v)) for v in (date_med.loc[n, y] for n in uni.NAMES)), pct(market[y])] for y in years]
    by_date = [[f"<strong>{d}</strong>" if d == uni.DATE else str(d),
                *(f'<span class="{"" if n == uni.LIVE else "up" if ends.loc[d, n] > ends.loc[d, uni.LIVE] else "down"}">{rs(ends.loc[d, n])}</span>'
                  for n in uni.NAMES)] for d in vr.DATES]

    limit_names, limit_rows = (uni.LIVE, uni.IDEA, "Smallcap 500"), []
    for floor, g in limits.groupby("floor"):
        one, thin = g[g["kind"] == "main"], g[g["kind"] == "thinned"]
        med = one.groupby("name")[["end", "allowed_2020"]].median()
        limit_rows.append([f"{floor} crore" if floor else "No limit", *(f"{rs(med.loc[n, 'end'])} <span class=\"sub\">({med.loc[n, 'allowed_2020']:.0f} stocks)</span>" for n in limit_names),
                           *(f"{ex.ahead(one, n, uni.LIVE)} of 28, {ex.ahead(thin, n, uni.LIVE)} of {vr.DRAWS}" for n in limit_names[1:])])

    def verdict(name: str) -> str:
        items = "".join(f'<li><span class="tag {"pass" if ok else "fail"}">{"PASS" if ok else "FAIL"}</span>{k}</li>' for k, ok in checks[name].items())
        return f"<section><h3>{label(name)}: passes {sum(checks[name].values())} of {len(checks[name])}</h3><ul class=\"checks\">{items}</ul></section>"

    runs = {n: middle_run(df, n) for n in uni.NAMES}
    curves = {n: runs[n]["curve"]["equity"] for n in COLORS}
    weekly = lambda s: s.iloc[sorted({*range(0, len(s), 5), len(s) - 1})]
    lines = lambda f: [{"name": label(n), "color": c, "value": weekly(f(curves[n])).round(2).tolist()} for n, c in COLORS.items()] + [
        {"name": "Nifty 500 index, no costs", "color": LIGHT, "dash": True, "value": weekly(f(index)).round(2).tolist()}]
    data = {"days": [f"{d:%b %Y}" for d in weekly(index).index], "value": lines(lambda s: s), "fall": lines(lambda s: (s / s.cummax() - 1) * 100),
            "years": years, "yearly": [{"name": label(n), "color": c, "value": date_med.loc[n, years].round(1).tolist()} for n, c in COLORS.items()]}
    tiles = "".join(f'<div class="tile"><div class="label">{label(n)}</div><div class="value">{rs(date_med.loc[n, "end"])}</div>'
                    f'<div class="sub">middle of 28 dates; {rs(main_med.loc[n, "end"])} on the 21st</div></div>' for n in uni.NAMES)
    lists = "".join(f"<li><strong>{label(n)}:</strong> {ABOUT[n]} {len(set(mm.DFS) & uni.LISTS[n])} stocks used.</li>" for n in uni.NAMES)
    best = "".join(f"<li><strong>{label(n)}:</strong> {best_stocks(runs[n])}</li>" for n in uni.NAMES)
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Live strategy on five stock lists</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Live strategy on five stock lists</h1><p class="note">{long_date(mm.START)} to {long_date(mm.END)}, {rs(mm.CFG.capital.total_capital)} at the start, after charges,
tax and 0.1% slippage. Version X: 20 stocks, checked on the 21st, sell below rank 100. Only the stock list changes.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<div class="tiles">{tiles}</div>
<section class="warn"><h3>Small-company results look better than reality</h3><p>All lists are today's. They include companies that were tiny in 2020 and are listed
now because they grew, and leave out companies that shrank or were delisted. The table "Only stocks that traded enough" shows how much depends on such stocks.</p></section>
<section><h3>Side by side</h3>{table(heads, rows)}</section>
<section><h3>Portfolio value</h3><p class="note">The middle of the 7 runs on the 21st. Each step up the scale is a multiple, not an amount.</p><div class="chart tall"><canvas id="value"></canvas></div></section>
<section><h3>Fall from the last peak</h3><p class="note">Every fifth trading day, so the lowest point can be missed. The table above has the true worst falls.</p><div class="chart"><canvas id="fall"></canvas></div></section>
<section><h3>Return by year</h3><p class="note">Middle of dates 1 to 28. 2026 runs to {long_date(mm.END)}.</p><div class="chart"><canvas id="years"></canvas></div>
{table(["Year", *heads[1:], "Nifty 500 index"], yearly)}</section>
<section><h3>Only stocks that traded enough</h3><p class="note">Added after the first results, to try to break them. A stock can be bought only if it typically traded at least this much
a day in the 126 trading days before the check. Middle of dates 1 to 28, with the number of stocks allowed in January 2020. The last two columns count how often the list ends above
the live list under the same limit: by date, then with a random 20% of the stocks missing. With fewer than 100 stocks allowed, the strategy has little left to choose from.</p>
{table(["Traded a day", *map(label, limit_names), *(f"{label(n)} ahead" for n in limit_names[1:])], limit_rows)}</section>
<h2>Pass mark against the live list</h2><p class="note">Fixed before the first run. Smallcap 500 was added later with the same checks.</p><div class="pair">{"".join(verdict(n) for n in uni.NAMES[1:])}</div>
<section><h3>Ending value by date of the month</h3><p class="note">Green ends above the live list on the same date, red below. The live strategy uses the 21st.</p>{table(["Date", *heads[1:]], by_date)}</section>
<section><h3>Where the profit came from</h3><p class="note">The five most profitable stocks in the middle run on the 21st.</p><ul class="checks">{best}</ul></section>
<section><h3>The lists</h3><ul class="checks">{lists}<li>Stocks with an opening gap above {mm.JUMP:.0%} or without prices are left out everywhere.</li></ul></section>
</main><script>const DATA = {json.dumps(data, ensure_ascii=False)};{JS}</script></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    print(OUT)
    for n in uni.NAMES:
        print(n, best_stocks(runs[n]))


if __name__ == "__main__":
    main()
