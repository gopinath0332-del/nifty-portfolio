"""
scripts/half_gold_report.py
===========================
Research report, not live (the user dropped the idea on 2026-12-24): the live monthly momentum stocks, but half the money in gold (GOLDBEES)
and half in cash while the Nifty 500 is below its weekly Supertrend (1, 2.5). Over all the data there is, in three separate backtests:

  2021   the live 650 stocks, lists as they stood, from July 2021 (the Microcap 250 list does not go further back)
  2020   the Nifty 500 as it stood, from January 2020, which includes the corona crash
  2018   today's Nifty 500 list, from June 2018, the earliest start the prices allow; it knows the later winners, so it is far too good

  venv/bin/python scripts/test_regime_filter.py     # first: writes reports/regime_filter.csv
  venv/bin/python scripts/test_gold_share.py        # then, ~1 min: writes reports/gold_share.csv, used for stocks only and for 100% gold
  venv/bin/python scripts/half_gold_report.py       # writes reports/half_gold.csv and reports/half_gold.html

On the 21st, the 2021 test shows the run whose ending value is the median of 7 with slightly different DP charges; the other two are single runs.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import live_strategy_report as rep
from scripts import sip_report as sip
from scripts import test_dated_650 as d650
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_gold_share as gs
from scripts import test_monthly_momentum as mm
from scripts import test_regime_filter as rf
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from scripts.live_650_report import per_year, trade_stats
from scripts.monthly_momentum_html import BLUE, CSS, LIGHT, ORANGE, TABLE_JS, heatmap, long_date, monthly_returns, pct, signed, table
from src.formatting import inr, rs
from src.momentum import rank_per_volatility

OUT, CSV = Path("reports/half_gold.html"), Path("reports/half_gold.csv")
NOW, FULL_NAME, BEFORE, INDEX = "50% gold + 50% cash", "100% gold", "Stocks only (live)", "Nifty 500 index"
GOLD, FULL, LIVE = "half gold", gs.FILTER, gs.LIVE  # names in the two csv files
SETTINGS = tuple(n for n in rf.HALF if n != GOLD)
PERIODS = {"2021": "Live 650 stocks, from July 2021", "2020": "Nifty 500 as it stood, from January 2020", "2018": "Today's Nifty 500 list, from June 2018"}


def init(period: str) -> None:
    if period == "2018":
        sip.init(sip.FIRST)
    else:
        rf.init_2020() if period == "2020" else d650.init()
        rep.START = mm.START  # the index lines begin here too


def simulate(period: str, name: str, date: int = uni.DATE, dp: float = ex.DP) -> dict:
    if period == "2021":
        return gs.simulate(name, date, dp)
    if period == "2020":
        return gs.simulate(name, date, dp, universe=uni.LIVE, limit=0)
    orders, more = rep.orders_on(date, rank_per_volatility), {}
    if name != LIVE:
        off, gold = rf.signal(rf.SETTING), rf.gold_prices()
        orders = dict(sorted((orders | {d: rf.rank_on(d) for d in rf.buy_back_days(off, list(orders))}).items()))
        more = {"weak": pd.DataFrame(np.repeat(off.to_numpy()[:, None], mm.CLOSES.shape[1], axis=1), index=off.index, columns=mm.CLOSES.columns), "weak_daily": True,
                "park": pd.DataFrame({"on": off, "fill": gold["fill"], "close": gold["close"]}), "park_charges": dataclasses.replace(mm.costs(True, dp), stt_pct=0.0), "park_tax": rf.SLAB, "park_part": rf.HALF[GOLD].part if name == GOLD else 1.0}
    return mm.simulate(mm.OPENS, mm.CLOSES.ffill(), orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, **mm.rules(rep.LIVE), **more)


def late_job(date: int) -> dict:
    """The live 650 with every switch made one trading day late."""
    r = rf.simulate(GOLD, date, ex.DP, shift=1)
    return ex.row("late", date, GOLD, r)


def date_job(a: Tuple[int, str]) -> dict:
    """The 2018 test on another day of the month. The other two are in the csv files."""
    r = simulate("2018", a[1], a[0])
    e = r["curve"]["equity"]
    s = rep.stats(rep.with_base(e, mm.CFG.capital.total_capital), rep.nifty(e.index, mm.CFG.capital.total_capital))
    return {"day": a[0], "name": a[1], "dp": ex.DP, "draw": -1, "end": e.iloc[-1], "sold": e.iloc[-1] - r["tax_if_sold"], "cagr": s["cagr"], "dd": s["fall"], "sharpe": s["sharpe"]}


def load(period: str) -> dict:
    """Both runs on the 21st and the index, in a process of its own because the prices are kept in module globals."""
    init(period)
    dps = {n: ex.DP for n in (GOLD, LIVE)}
    if period == "2021":
        csv = pd.concat([pd.read_csv(gs.CSV), pd.read_csv(CSV)])
        for n in dps:
            g = csv[(csv["kind"] == "main") & (csv["slip"] == 0.1) & (csv["day"] == uni.DATE) & (csv["name"] == n)].sort_values("end")
            assert len(g) == len(mm.DP)
            dps[n], end = g.iloc[len(g) // 2][["dp", "end"]]
            assert np.isclose(simulate(period, n, dp=dps[n])["curve"]["equity"].iloc[-1], end), f"{gs.CSV} is out of date: rerun scripts/test_gold_share.py"
    capital = mm.CFG.capital.total_capital
    runs = {title: simulate(period, n, dp=dps[n]) for title, n in ((NOW, GOLD), (BEFORE, LIVE))}
    calendar = mm.CLOSES.index
    curves = {k: rep.with_base(r["curve"]["equity"], capital) for k, r in runs.items()}
    curves[INDEX] = rep.with_base(mm.index_curve(capital)["equity"].reindex(calendar).ffill(), capital)
    market = rep.nifty(calendar, capital)
    gold = rf.gold_prices()["close"]
    return {"runs": runs, "curves": curves, "stats": {k: rep.stats(c, market) for k, c in curves.items()}, "gold": gold, "start": mm.START}


def account(run: dict, capital: float) -> pd.DataFrame:
    """Where the money is and where the profit comes from, at every close. Tax is what is left over, so it must end at run["tax"].

    Unlike sip_report.daily_account, it follows each purchase, so stocks may be resized.
    """
    d = run["curve"].copy()
    d["gold"], d["gold_cost"] = zip(*run["park"]) if run["park"] else (0.0, 0.0)
    by_day = lambda rows: pd.Series([v for _, v in rows], index=[day for day, _ in rows], dtype=float).groupby(level=0).sum().reindex(d.index, fill_value=0.0).cumsum()  # noqa: E731
    d["realised"] = by_day([(t["day"], t["gain"]) for t in run["stock_trades"] if t["gain"] is not None])
    d["gold_realised"] = by_day([(t["day"], t["gain"]) for t in run["park_trades"] if t["gain"] is not None])
    d["cost"] = by_day([(t["day"], t["qty"] * t["price"] + t["fee"] + (t["gain"] or 0.0)) for t in run["stock_trades"]])  # sold: minus what those shares cost
    d["stocks"] = d["equity"] - d["cash"] - d["gold"]
    d["unrealised"], d["gold_unrealised"] = d["stocks"] - d["cost"], d["gold"] - d["gold_cost"]
    d["tax"] = d["realised"] + d["unrealised"] + d["gold_realised"] + d["gold_unrealised"] - (d["equity"] - capital)
    return d


def switch_rows(run: dict, a: pd.DataFrame, gold: pd.Series, others: Dict[str, pd.Series]) -> list:
    """One row per stay in gold: gold and the other curves over the same days."""
    held, out = a["gold"] > 0, []
    trades = pd.DataFrame(run["park_trades"])
    for _, g in a.groupby((held != held.shift()).cumsum()):
        if not (g["gold"] > 0).any():
            continue
        first, last = g.index[0], g.index[-1]
        at = a.index.get_loc(last) + 1
        back = a.index[at] if at < len(a) else None
        t = trades[(trades["day"] >= first) & (trades["day"] <= (back or last))]
        profit = t["gain"].astype(float).sum()
        end = back or last
        before = lambda c: c.loc[:first].iloc[-2] if len(c.loc[:first]) > 1 else c.iloc[0]  # noqa: E731
        change = lambda c: (c.loc[:end].iloc[-2 if back is not None else -1] / before(c) - 1) * 100  # noqa: E731
        moves = [change(c) for c in (a["equity"], *others.values(), gold)]
        out.append([f"<strong>{first:%Y-%m-%d}</strong>", f"{back:%Y-%m-%d}" if back is not None else "still in gold", rs(t[t["qty"] > 0]["qty"].mul(t["price"]).sum()),
                    signed(profit, rs(profit, sign=True)), *[signed(x, pct(x)) for x in moves]])
    return out


JS = rep.CHART_JS + """
  const log = {type: 'logarithmic', afterBuildTicks: a => { a.ticks = [1, 1.5, 2, 3, 4, 6, 8, 10, 15, 20, 30, 50, 80].map(l => ({value: l * 1e5})).filter(t => t.value >= a.min && t.value <= a.max); }};
  for (const [k, d] of Object.entries(DATA)) {
    draw('value' + k, 'line', d.days, d.value, rupee, log);
    draw('fall' + k, 'line', d.days, d.fall, percent);
    draw('years' + k, 'bar', d.years, d.yearly, percent);
  }
} else document.querySelector('.offline').style.display = 'block';
"""


def main() -> None:
    dps = [float(dp) for dp in mm.DP]
    jobs = [(k, d, n, s, ex.DP, -1) for d in vr.DATES for k, n, s in (
        ("main", GOLD, 0.1), ("main", GOLD, uni.HIGH_SLIPPAGE), ("weak", GOLD, 0.1), *(("main", n, 0.1) for n in SETTINGS))]
    jobs += [("main", uni.DATE, GOLD, 0.1, dp, -1) for dp in dps if dp != ex.DP] + [("without", uni.DATE, GOLD, 0.1, dp, -1) for dp in dps]
    jobs += [("thinned", uni.DATE, GOLD, 0.1, ex.DP, i) for i in range(vr.DRAWS)]
    with get_context("spawn").Pool(6, initializer=d650.init) as pool, get_context("spawn").Pool(2, initializer=rf.init_2020) as pool_2020:
        parts = [pool.map_async(gs.job, jobs, chunksize=8), pool_2020.map_async(gs.job, [("crash", d, GOLD, 0.1, ex.DP, -1) for d in vr.DATES], chunksize=7)]
        late = pool.map_async(late_job, vr.DATES, chunksize=5)
        pd.DataFrame([r for p in parts for r in p.get()]).to_csv(CSV, index=False)
        late = late.get()
    with get_context("spawn").Pool(3) as pool, get_context("spawn").Pool(5, initializer=init, initargs=("2018",)) as pool_2018:
        wait = pool_2018.map_async(date_job, [(d, n) for d in vr.DATES for n in (GOLD, FULL, LIVE)], chunksize=6)
        data = dict(zip(PERIODS, pool.map(load, PERIODS, chunksize=1)))
        dates_2018, late = pd.DataFrame(wait.get()), pd.DataFrame(late)
    cfg = mm.load_config(env_path=Path("no-such.env"))
    m, capital = cfg.momentum, cfg.capital.total_capital
    assert (m.slots, m.sell_below_rank, m.rebalance_day, m.min_turnover_crore) == (20, mm.SELL_BELOW["X"], uni.DATE, d650.LIMIT), \
        "config/settings.yaml no longer matches the tested rules"
    accounts = {k: {n: account(r, capital) for n, r in d["runs"].items()} for k, d in data.items()}
    for k, d in data.items():
        for n, r in d["runs"].items():
            tax = accounts[k][n]["tax"]
            assert np.isclose(tax.iloc[-1], r["tax"], atol=1) and tax.diff().min() > -1, "the account does not add up"

    csv = pd.concat([pd.read_csv(gs.CSV), pd.read_csv(CSV)])
    base = csv[(csv["slip"] == 0.1) & csv["name"].isin([GOLD, FULL, LIVE])]
    of = lambda g, n: g[g["name"] == n]  # noqa: E731
    dates = {"2021": base[(base["kind"] == "main") & (base["dp"] == ex.DP)], "2020": base[base["kind"] == "crash"], "2018": dates_2018}
    for k in ("2021", "2020"):
        c = data[k]["curves"][NOW]
        dates[k] = dates[k].assign(cagr=per_year(dates[k]["end"], capital, (c.index[-1] - c.index[0]).days))
    assert np.isclose(of(dates["2020"], GOLD).set_index("day")["end"][uni.DATE], data["2020"]["curves"][NOW].iloc[-1])
    assert np.isclose(of(dates["2018"], GOLD).set_index("day")["end"][uni.DATE], data["2018"]["curves"][NOW].iloc[-1])

    ratio, percent = "{:.2f}".format, "{:.1f}%".format
    fields = (("Return per year (CAGR)", "cagr", pct), ("Worst fall", "fall", pct), ("Sharpe ratio", "sharpe", ratio), ("Volatility per year", "vol", percent), ("Risk rating", "risk", str))
    heads = {k: [[f"Ending value of {rs(capital)}", *[rs(c.iloc[-1]) for c in d["curves"].values()]], *[[text, *[f(x[f_]) for x in d["stats"].values()]] for text, f_, f in fields]]
             for k, d in data.items()}
    mid = {k: g.groupby("name")[["end", "sold", "cagr", "dd", "sharpe"]].median() for k, g in dates.items()}
    smaller = {k: gs.smaller(g, GOLD, LIVE) for k, g in dates.items()}
    higher = {k: ex.ahead(g, GOLD, LIVE) for k, g in dates.items()}
    all_rows = []
    for k, title in PERIODS.items():
        for n, name in ((GOLD, NOW), (FULL, FULL_NAME), (LIVE, BEFORE)):
            x = mid[k].loc[n]
            if n == FULL:
                g = of(base[(base["kind"] == "main") & (base["day"] == uni.DATE)], FULL).sort_values("end").iloc[len(mm.DP) // 2] if k == "2021" else of(dates[k], FULL).set_index("day").loc[uni.DATE]
                years = (data[k]["curves"][NOW].index[-1] - data[k]["curves"][NOW].index[0]).days
                all_rows.append(["", name, rs(g["end"]), pct(per_year(pd.Series([g["end"]]), capital, years)[0]), pct(g["dd"]), ratio(g["sharpe"]), rs(x["end"]), pct(x["cagr"]), pct(x["dd"]),
                                 f"{gs.smaller(dates[k], FULL, LIVE)} of 28", f"{ex.ahead(dates[k], FULL, LIVE)} of 28"])
                continue
            s = data[k]["stats"][name]
            all_rows.append([f"<strong>{title}</strong>" if n == GOLD else "", name, rs(data[k]["curves"][name].iloc[-1]), pct(s["cagr"]), pct(s["fall"]), ratio(s["sharpe"]),
                             rs(x["end"]), pct(x["cagr"]), pct(x["dd"]), f"{smaller[k]} of 28" if n == GOLD else "", f"{higher[k]} of 28" if n == GOLD else ""])

    yearly = {k: {n: sip.year_returns(c) for n, c in d["curves"].items()} for k, d in data.items()}
    year_rows, names = {}, {}
    for k, y in yearly.items():
        gold = data[k]["gold"]
        gold = sip.year_returns(pd.concat([gold.iloc[:1], gold]))
        years = list(y[NOW].index)
        begin = pd.Timestamp(data[k]["start"]) + pd.Timedelta(days=1)
        names[k] = {v: str(v) for v in years} | {years[-1]: f"{years[-1]} (to {long_date(mm.END)[:-5]})"} | ({years[0]: f"{years[0]} (from {begin:%B})"} if begin.month > 1 else {})
        lows = {n: [((c := v[v.index.year == x]) / c.cummax() - 1).min() * 100 for x in years] for n, v in data[k]["curves"].items() if n != INDEX}
        year_rows[k] = [[f"<strong>{names[k][x]}</strong>", *[signed(v[x], pct(v[x])) for v in y.values()], signed(gold[x], pct(gold[x])), pct(lows[NOW][i]), pct(lows[BEFORE][i])] for i, x in enumerate(years)]
    year_head = ["Year", NOW, BEFORE, INDEX, "Gold (GOLDBEES)", "Worst fall in the year, with the filter", "Stocks only"]

    fall_head = ["Peak", "Lowest day", "Peak regained", "Time below peak", NOW, "Stocks only, same days"]
    falls = {k: rep.fall_table(d["curves"][NOW], d["curves"][BEFORE]) for k, d in data.items()}

    d, a = data["2021"], accounts["2021"]
    run, value = d["runs"][NOW], d["curves"][NOW]
    slip = {n: r["turnover"] * mm.SLIPPAGE_PCT / 100 for n, r in d["runs"].items()}  # part of the charges, because it goes in as brokerage
    closed = {n: trade_stats(pd.DataFrame(r["closed"])["pnl"]) for n, r in d["runs"].items()}
    last = {n: x.iloc[-1] for n, x in a.items()}
    money = [[text, *[rs(x[k], sign=True) if k in ("realised", "unrealised") or n == NOW else "-" for n, x in last.items()]] for text, k in (
        ("Realised P&amp;L, stocks sold", "realised"), ("Unrealised P&amp;L, stocks held", "unrealised"), ("Realised P&amp;L, gold sold", "gold_realised"), ("Unrealised P&amp;L, gold held", "gold_unrealised"))]
    money += [["Tax", *[rs(-r["tax"]) for r in d["runs"].values()]], ["<strong>Total profit</strong>", *[f"<strong>{rs(x['equity'] - capital, sign=True)}</strong>" for x in last.values()]],
              ["Charges (already in the P&amp;L)", *[rs(r["charges"] - slip[n]) for n, r in d["runs"].items()]], ["Slippage (already in the P&amp;L)", *[rs(v) for v in slip.values()]],
              ["Extra tax if all sold on the last day", *[rs(r["tax_if_sold"]) for r in d["runs"].values()]], ["Stocks sold completely", *[inr(t["count"]) for t in closed.values()]],
              ["Winning trades", *[percent(t["win"]) for t in closed.values()]]]
    month_rows, before = [], {"realised": 0.0, "gold_realised": 0.0}
    sold, bought = pd.DataFrame(run["closed"])["sold"].dt.to_period("M"), pd.DataFrame(run["closed"] + run["still_held"])["bought"].dt.to_period("M")
    for month, g in a[NOW].groupby(a[NOW].index.to_period("M")):
        e = g.iloc[-1]
        step = [e[k] - v for k, v in before.items()]
        before = {k: e[k] for k in before}
        month_rows.append([f"<strong>{month:%b %Y}</strong>", *[signed(x, rs(x, sign=True)) if abs(x) > 0.5 else "-" for x in step], signed(e["unrealised"], rs(e["unrealised"], sign=True)),
                           signed(e["gold_unrealised"], rs(e["gold_unrealised"], sign=True)), rs(e["stocks"]), rs(e["gold"]), rs(e["cash"]), rs(e["tax"]), rs(e["equity"]),
                           str(int((sold == month).sum())), str(int((bought == month).sum()))])

    on_day = lambda kind: base[(base["kind"] == kind) & (base["day"] == uni.DATE)]  # noqa: E731
    dear = csv[(csv["kind"] == "main") & (csv["slip"] == uni.HIGH_SLIPPAGE)]
    weak = base[base["kind"] == "weak"]
    other = csv[csv["name"].isin(SETTINGS)]
    stocks = of(dates["2021"], LIVE)
    against = lambda g: pd.concat([g.assign(name=GOLD), stocks])  # noqa: E731
    sure_rows = [[text, *[rs(of(g, n)["end"].median()) for n in (GOLD, LIVE)], *[pct(of(g, n)["dd"].median()) for n in (GOLD, LIVE)],
                  f"{gs.smaller(g, GOLD, LIVE)} of {len(of(g, GOLD))}", f"{ex.ahead(g, GOLD, LIVE)} of {len(of(g, GOLD))}"] for text, g in (
        ("The 21st, 7 runs with slightly different DP charges", on_day("main")), ("Checked on each day from 1 to 28", dates["2021"]), ("The same, every switch one day late", against(late)),
        (f"The same with {uni.HIGH_SLIPPAGE}% slippage a side", dear), *((f"Supertrend {n[len(GOLD) + 1:]} instead of (1, 2.5)", against(other[other["name"] == n])) for n in SETTINGS),
        ("90 draws with 20% of the stocks missing", on_day("thinned")), ("Without its own 5 best stocks (7 runs)", on_day("without")), ("If gold had grown only 8% a year (28 days)", weak))]
    switches = {k: switch_rows(v["runs"][NOW], accounts[k][NOW], v["gold"], {n: v["curves"][n] for n in (BEFORE, INDEX)}) for k, v in data.items()}
    run_rows = dict(run, closed=[{**t, "sell_price": (t["pnl"] + t["cost"] + t["fees"]) / t["qty"]} for t in run["closed"]])
    all_trades, held = rep.trade_rows(run_rows)
    best, worst = rep.stock_rows(run)

    look = {NOW: {"color": ORANGE}, BEFORE: {"color": BLUE}, INDEX: {"color": LIGHT, "dash": True}}
    r2 = lambda c: [round(float(v), 2) for v in c]  # noqa: E731
    charts = {k: {"days": [f"{x:%Y-%m-%d}" for x in v["curves"][NOW].index], "years": list(names[k].values()),
                  "value": [{"name": n, "value": r2(c), **look[n]} for n, c in v["curves"].items()], "fall": [{"name": n, "value": r2((c / c.cummax() - 1) * 100), **look[n]} for n, c in v["curves"].items()],
                  "yearly": [{"name": n, "value": r2(c), **look[n]} for n, c in yearly[k].items()]} for k, v in data.items()}
    s, b = d["stats"][NOW], d["stats"][BEFORE]
    tiles = [("Ending value", rs(value.iloc[-1]), f"from {rs(capital)}. Stocks only: {rs(d['curves'][BEFORE].iloc[-1])}"), ("Return per year", pct(s["cagr"]), f"Stocks only: {pct(b['cagr'])}"),
             ("Worst fall", pct(s["fall"]), f"Stocks only: {pct(b['fall'])}"), ("Sharpe ratio", ratio(s["sharpe"]), f"Stocks only: {ratio(b['sharpe'])}")]
    x = mid["2021"].loc[GOLD]
    tiles.append(("Middle of 28 check days", rs(x["end"]), f"{pct(x['cagr'])} a year, worst fall {pct(x['dd'])}"))
    tile_html = "".join(f'<div class="tile"><div class="label">{p}</div><div class="value">{q}</div><div class="sub">{r}</div></div>' for p, q, r in tiles)
    in_gold = {k: (x[NOW]["gold"] > 0).mean() * 100 for k, x in accounts.items()}
    late_mid, set_mid = late[["end", "dd"]].median(), other.groupby("name")[["end", "dd"]].median()
    crash = {n: rep.period(c, "2020-01-01", "2020-12-31") for n, c in data["2020"]["curves"].items()}
    crash = {n: (c / c.cummax() - 1).min() * 100 for n, c in crash.items()}
    keeps = {k: g.loc[GOLD, "sold"] / g.loc[LIVE, "sold"] for k, g in mid.items()}
    g21 = data["2021"]["gold"]
    gold_growth = per_year(pd.Series([g21.iloc[-1]]), g21.iloc[0], (g21.index[-1] - g21.index[0]).days)[0]
    weak_keep = weak.groupby("name")["sold"].median()

    taxes = {n: r["tax"] for n, r in d["runs"].items()}
    switch_head = ["Into gold", "Back in stocks", "Gold bought", "Gold profit", NOW, BEFORE, INDEX, "Gold (GOLDBEES)"]

    def section(k: str, title: str, note: str) -> str:
        return f"""<section><h3>{title}</h3><p class="note">{note}</p>{table(["", *data[k]["curves"]], heads[k])}
<div class="chart tall"><canvas id="value{k}"></canvas></div><p class="note">Fall from the last peak</p><div class="chart"><canvas id="fall{k}"></canvas></div></section>
<section><h3>{title}: year by year</h3><p class="note">Returns include stocks and gold not sold yet.</p><div class="chart"><canvas id="years{k}"></canvas></div>{table(year_head, year_rows[k])}
<p class="note">Deepest falls</p>{table(fall_head, falls[k])}
<p class="note">Every stay in gold, {in_gold[k]:.0f}% of the days. The last four columns compare the same days, from the close before the switch to the close before the switch back. Gold profit is after charges and slippage, before tax.</p>{table(switch_head, switches[k])}</section>"""

    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Supertrend filter with 50% gold (not live)</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Supertrend filter with 50% gold (not live)</h1><p>All money is in the {m.slots} strongest stocks of the live 650, checked on day {m.rebalance_day} of each month. When the Nifty 500 closes a week below its Supertrend {rf.SETTING}, all stocks are sold; 50% of the money goes into GOLDBEES and 50% stays cash, until a weekly close above it.</p>
<p class="note">Backtest to {long_date(mm.END)}, starting with {rs(capital)}. After charges, tax and {mm.SLIPPAGE_PCT}% slippage a side. The boxes show the live 650 stocks from July 2021, checked on the 21st.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<div class="tiles">{tile_html}</div>
<section class="warn"><h3>Result</h3><ul>
<li><strong>Falls are smaller.</strong> The worst fall was smaller than with stocks only on {smaller["2021"]}, {smaller["2020"]} and {smaller["2018"]} of 28 check days in the three tests below.</li>
<li><strong>Against 100% gold,</strong> the worst fall was smaller on {gs.smaller(dates["2021"], GOLD, FULL)}, {gs.smaller(dates["2020"], GOLD, FULL)} and {gs.smaller(dates["2018"], GOLD, FULL)} of 28 check days, and the ending value higher on {ex.ahead(dates["2021"], GOLD, FULL)}, {ex.ahead(dates["2020"], GOLD, FULL)} and {ex.ahead(dates["2018"], GOLD, FULL)}.</li>
<li><strong>Against stocks only, on profit:</strong> the ending value was higher on {higher["2021"]}, {higher["2020"]} and {higher["2018"]} of 28 check days. After selling everything and paying tax, the middle result is {keeps["2021"]:.0%} of the stocks-only value from 2021, {keeps["2020"]:.0%} from 2020 and {keeps["2018"]:.0%} from 2018.</li>
<li><strong>In the 2020 crash year</strong> it fell {-crash[NOW]:.1f}%, stocks only {-crash[BEFORE]:.1f}% and the Nifty 500 {-crash[INDEX]:.1f}% (Nifty 500 list, checked on the 21st).</li>
<li><strong>It depends on the exact Supertrend setting.</strong> With three other settings the middle result ends between {rs(set_mid["end"].min())} and {rs(set_mid["end"].max())} instead of {rs(x["end"])}, with worst falls of {-set_mid["dd"].max():.1f}% to {-set_mid["dd"].min():.1f}%. (1, 2.5) may partly be luck.</li>
<li><strong>There are few switches.</strong> The live 650 test has only {len(switches["2021"])} stays in gold, so one or two of them decide the result.</li>
<li><strong>Gold was unusually strong.</strong> GOLDBEES grew {gold_growth:.1f}% a year in the 2021 test. With gold at 8% a year, the middle result would be {weak_keep[GOLD] / weak_keep[LIVE]:.0%} of the stocks-only value.</li>
<li><strong>Acting one day late</strong> changes the middle result to {rs(late_mid["end"])}, with a worst fall of {-late_mid["dd"]:.1f}%.</li>
<li><strong>Every switch sells everything</strong>, so gains are taxed earlier: {rs(taxes[NOW])} of tax against {rs(taxes[BEFORE])} with stocks only.</li></ul></section>
<section><h3>All three tests</h3><p class="note">They are separate tests, each starting with {rs(capital)}. The last test uses today's list for all past years. It knows which companies did well later, so its profits are far too high. Use it only to compare the rows. On the 21st, the first test shows the middle of 7 runs with slightly different charges; the other two are single runs.</p>
{table(["Test", "", "Ending value, 21st", "Per year", "Worst fall", "Sharpe", "Middle of 28 days", "Per year", "Worst fall", "Smaller fall", "Higher value"], all_rows)}</section>
{section("2021", "Live 650 stocks, from July 2021", "The live stock lists as they stood at the time. Checked on the 21st. Log scale: equal steps up mean equal percentage gains.")}
{section("2020", "With the 2020 crash", "The Microcap 250 list starts in 2021, so this uses the Nifty 500 list as it stood, without a trading limit. Checked on the 21st.")}
{section("2018", "Longest test, from June 2018", "Today's Nifty 500 list for every year, so the profits are far too high. Prices start in June 2017 and the ranking needs 12 months. Checked on the 21st.")}
<section><h3>Where the profit came from</h3><p class="note">Live 650 stocks. P&amp;L is after charges and slippage, before tax.</p>{table(["", NOW, BEFORE], money)}</section>
<section><h3>How reliable is it?</h3><p class="note">Live 650 stocks, middle values. The last two columns count the runs that beat stocks only.</p>
{table(["Test", "Value, filter", "Value, stocks only", "Worst fall, filter", "Worst fall, stocks only", "Smaller fall", "Higher value"], sure_rows)}</section>
<section><h3>Return by month</h3><p class="note">Live 650 stocks with the filter, including what is not sold yet. April includes the tax bill for the previous year.</p>{heatmap(monthly_returns(run["curve"]["equity"], capital), dict(yearly["2021"][NOW]))}</section>
<section><h3>Month by month</h3><p class="note">Realised is booked that month, after charges and slippage, before tax. Unrealised is the open profit at month end.</p>
{table(["Month end", "Realised, stocks", "Realised, gold", "Unrealised, stocks", "Unrealised, gold", "Stocks", "Gold", "Cash", "Tax so far", "Account value", "Stocks sold", "Bought"], month_rows, "long")}</section>
<div class="pair"><section><h3>Best 10 stocks</h3><p class="note">After charges and slippage, before tax. Share of the stock profit.</p>{table(["Stock", "Profit", "Share"], best)}</section>
<section><h3>Worst 10 stocks</h3><p class="note">After charges and slippage, before tax.</p>{table(["Stock", "Profit", "Share"], worst)}</section></div>
{rep.trade_sections(all_trades, held)}
<section><h3>How it was tested</h3><ul class="note"><li>The signal uses finished weeks only and is traded at the next open.</li>
<li>A stock that cannot trade on the switch day is tried again on the next days. The test assumes that the money from the sales can be used the same morning.</li>
<li><strong>April tax:</strong> the test pays it from cash, and sells gold units only if cash runs out. Cash earns nothing in the test.</li>
<li>Gold pays the same charges and slippage as stocks, but no STT. Its gains are taxed at {rf.SLAB:.0f}% plus cess (the highest slab), or 12.5% once held for more than 12 months, by the rules at the time of sale.</li>
<li>Dividends are not counted. The index has no costs or tax. Sharpe uses {rep.RISK_FREE:.1%} a year as the risk-free return.</li></ul></section>
</main><script>const DATA = {json.dumps(charts)};{JS}{TABLE_JS}</script></body></html>"""
    OUT.write_text(html, encoding="utf-8")
    plain = lambda rows: [[pd.Series([c]).str.replace(r"<[^>]+>", "", regex=True)[0] for c in r] for r in rows]  # noqa: E731
    shown = [("All", all_rows), *((f"{k}: {t}", r[k]) for k in PERIODS for t, r in (("summary", heads), ("years", year_rows), ("falls", falls))), *((f"{k}: switches", v) for k, v in switches.items()), ("Money", money), ("Reliability", sure_rows)]
    for title, rows in shown:
        print(f"\n{title}\n" + tabulate(plain(rows), tablefmt="github", disable_numparse=True))
    print(f"\nKeeps {keeps}; crash {crash}; gold {gold_growth:.1f}% a year; in gold {in_gold}; tax {taxes}; late {late_mid.to_dict()}\nWrote {OUT}")


if __name__ == "__main__":
    main()
