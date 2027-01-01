"""
scripts/sip_report.py
=====================
The live strategy (version X on the 21st) with a fixed amount added every month, against the same strategy without additions.

  venv/bin/python scripts/sip_report.py --live-650          # the rules live since 2026-12-24, from July 2021, writes reports/live_650_sip.html
  venv/bin/python scripts/sip_report.py --from-2016         # the same rules over ten years, ~1 min, writes reports/live_650_sip_from_2016.html
  venv/bin/python scripts/sip_report.py [--monthly 5000]    # on today's Nifty 500 list, writes reports/live_strategy_sip.html
  venv/bin/python scripts/sip_report.py --start 2018-06-01  # all the data: the ranking needs 12 months of prices, which begin in June 2017
  venv/bin/python scripts/sip_report.py --start 2024-01-01  # fresh start on that day, writes reports/live_strategy_sip_from_2024-01-01.html

--live-650 chooses from MidSmallcap 400 + Microcap 250 as those lists stood, with the trading limit (scripts/test_dated_650.py).
--from-2016 uses the prices and lists of `scripts/live_650_report.py --from-2016`, to the last day in them, and its smallest purchase.
The money arrives before the open of the first trading day of each month, from the month after the start. As in the live
strategy, it waits for the next check on the 21st and only buys new stocks: holdings are never topped up.
Ending values cannot be compared directly, because the SIP puts in more money. So returns, Sharpe and falls are worked out
with the additions taken out (`unit_value`), and the ending value is set against the live one plus the additions kept as cash.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from functools import partial
from html import escape
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import live_strategy_report as rep
from scripts import test_10yr as ten
from scripts import test_dated_650 as d650
from scripts import test_monthly_momentum as mm
from scripts.monthly_momentum_html import AQUA, BLUE, CSS, LIGHT, ORANGE, TABLE_JS, heatmap, long_date, monthly_returns, pct, signed, table
from src.charges import delivery_charges
from src.formatting import inr, rs
from src.momentum import rank_per_volatility

OUT = Path("reports/live_strategy_sip.html")
FIRST = "2018-06-01"  # earliest start: 12 months after the first prices
STARTS = {"2026 so far": "2026-01-01", "Last 12 months": "2025-12-12", "Last 2 years": "2024-12-12", "Last 5 years": "2021-12-12",
          "Since January 2019": rep.START}
DATES = range(1, 29)
LIVE_650 = False  # set by init()


def compute_xirr(cash_flows: List[Tuple[pd.Timestamp, float]]) -> float:
    """
    Calculate annualized internal rate of return (XIRR).
    cash_flows: list of (timestamp, amount) where outflows/deposits are negative and final value is positive.
    """
    if len(cash_flows) < 2:
        return 0.0

    d0 = cash_flows[0][0]

    def npv(rate: float) -> float:
        if rate <= -1.0:
            return float("inf")
        val = 0.0
        for dt, cf in cash_flows:
            years = (dt - d0).total_seconds() / (365.25 * 86400.0)
            val += cf / ((1.0 + rate) ** years)
        return val

    # Binary search / Bisection solver
    low, high = -0.999, 10.0
    # Check if bounds bracket zero
    val_low = npv(low)
    val_high = npv(high)
    if val_low * val_high > 0:
        # Fallback expansion
        for high_candidate in [50.0, 100.0, 500.0]:
            if npv(high_candidate) < 0:
                high = high_candidate
                break
        else:
            return 0.0

    for _ in range(120):
        mid = (low + high) / 2.0
        val = npv(mid)
        if abs(val) < 1e-3:
            return mid * 100.0
        if val > 0:
            low = mid
        else:
            high = mid
    return mid * 100.0


def month_starts(calendar: pd.DatetimeIndex, amount: float) -> Dict[pd.Timestamp, float]:
    """The amount on the first trading day of every month after the first one."""
    return {day: amount for before, day in zip(calendar, calendar[1:]) if before.month != day.month} if amount else {}


def unit_value(equity: pd.Series, deposits: Dict[pd.Timestamp, float], capital: float) -> pd.Series:
    """Value of the starting amount had nothing been added: daily returns with the additions taken out."""
    added = pd.Series(deposits, dtype=float).reindex(equity.index, fill_value=0.0)
    growth = equity / (equity.shift(1, fill_value=capital) + added)
    start = pd.Series([capital], index=[equity.index[0] - pd.Timedelta(days=1)])
    return pd.concat([start, growth.cumprod() * capital])


def year_returns(value: pd.Series) -> pd.Series:
    """Return in % for each calendar year; the first may be a part of one. `value` starts with the value before the first day."""
    end = value.iloc[1:].groupby(value.index[1:].year).last()
    return (end / end.shift(1, fill_value=value.iloc[0]) - 1) * 100


def with_deposits(price: pd.Series, deposits: Dict[pd.Timestamp, float], capital: float) -> pd.Series:
    """An index bought with the same money at the previous close. `price` starts with the value before the first day."""
    out, value = [], capital
    for day, r in price.pct_change().iloc[1:].items():
        value = (value + deposits.get(day, 0.0)) * (1 + r)
        out.append(value)
    return pd.Series(out, index=price.index[1:])


def own_return(equity: pd.Series, deposits: Dict[pd.Timestamp, float], capital: float) -> float:
    """Yearly return on the money actually put in, in % (XIRR)."""
    return compute_xirr([(equity.index[0], -capital), *[(d, -a) for d, a in deposits.items()], (equity.index[-1], equity.iloc[-1])])


def measure(equity: pd.Series, deposits: Dict[pd.Timestamp, float], capital: float, market: pd.Series) -> dict:
    s = rep.stats(unit_value(equity, deposits, capital), market)
    paid = capital + sum(deposits.values())
    return {"paid": paid, "end": equity.iloc[-1], "profit": equity.iloc[-1] - paid, "xirr": own_return(equity, deposits, capital), **s}


def daily_account(run: dict, deposits: Dict[pd.Timestamp, float], capital: float, charges) -> pd.DataFrame:
    """Where the money is and where the profit comes from, at every close. Needs positions that are never resized.

    invested: buy price x shares of the stocks held. Tax is what is left over, so it must end at run["tax"].
    """
    d = run["curve"].copy()
    d["paid"] = capital + pd.Series(deposits, dtype=float).reindex(d.index, fill_value=0.0).cumsum()
    for c in ("invested", "realised", "open_fees", "held"):
        d[c] = 0.0
    for t in run["closed"] + run["still_held"]:
        sold = t.get("sold")
        open_days = (d.index >= t["bought"]) & (True if sold is None else d.index < sold)
        d.loc[open_days, "invested"] += t["cost"]
        d.loc[open_days, "held"] += 1
        d.loc[open_days, "open_fees"] += delivery_charges(t["cost"], "buy", charges).total
        if sold is not None:
            d.loc[d.index >= sold, "realised"] += t["pnl"]
    d["market"] = d["equity"] - d["cash"]
    d["unrealised"] = d["market"] - d["invested"] - d["open_fees"]
    d["pnl"] = d["equity"] - d["paid"]
    d["tax"] = d["realised"] + d["unrealised"] - d["pnl"]
    return d


def init(start: str, live_650: bool = False, from_2016: bool = False) -> list:
    global LIVE_650
    LIVE_650 = live_650
    rep.START = start  # the index lines of the live strategy report begin here too
    if from_2016:
        from scripts.live_650_report import NIFTY50, init_report  # that module imports this one
        rep.NIFTY_CSV = NIFTY50
        init_report()
        return []
    if live_650:
        d650.init()
        return []
    return rep.init(mm.END, start, True)


def simulate(start: str, date: int, dp: float, amount: float, seed: int = 0) -> Tuple[dict, Dict[pd.Timestamp, float]]:
    if LIVE_650:
        deposits = month_starts(mm.CLOSES.loc[start:].index, amount)
        run = partial(d650.simulate, "650", date, d650.LIMIT, dp, start=start, deposits=deposits)
        r = run()
        return (run(plan=r["plan"], seed=seed) if seed else r), deposits
    opens, closes = mm.OPENS.loc[start:], mm.CLOSES.ffill().loc[start:]
    ranked = mm.ORDERS[rep.LIVE] if date == mm.CFG.momentum.rebalance_day else rep.orders_on(date, rank_per_volatility)
    deposits = month_starts(closes.index, amount)
    run = partial(mm.simulate, opens, closes, {d: o for d, o in ranked.items() if d >= closes.index[0]}, mm.CFG.capital.total_capital,
                  mm.costs(True, dp), mm.CFG.tax, **mm.rules(rep.LIVE), deposits=deposits)
    r = run()
    return (run(plan=r["plan"], seed=seed) if seed else r), deposits  # seed: random picks that buy and sell as often


def job(a: Tuple[str, int, float, float, int]) -> dict:
    start, date, dp, amount, seed = a
    r, deposits = simulate(*a)
    capital, curve = mm.CFG.capital.total_capital, r["curve"]
    market = rep.period(rep.nifty(mm.CLOSES.index, capital), start, None)
    slip = r["turnover"] * mm.SLIPPAGE_PCT / 100
    return {"start": start, "date": date, "dp": dp, "seed": seed, "sip": amount > 0, **measure(curve["equity"], deposits, capital, market),
            "cash": (curve["cash"] / curve["equity"]).mean() * 100, "charges": r["charges"] - slip, "slip": slip, "tax": r["tax"],
            "sales": len(r["trades"]), "win": np.mean([p > 0 for p, _ in r["trades"]]) * 100 if r["trades"] else np.nan}


JS = rep.CHART_JS + """
  draw('value', 'line', DATA.days, DATA.value, rupee);
  draw('money', 'line', DATA.days, DATA.money, rupee);
  draw('pnl', 'line', DATA.days, DATA.pnl, rupee);
  draw('fall', 'line', DATA.days, DATA.fall, percent);
} else document.querySelector('.offline').style.display = 'block';
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--monthly", type=float, default=5000.0, help="amount added every month (default 5000)")
    parser.add_argument("--start", help=f"fresh start with the capital in cash on this day, YYYY-MM-DD, {FIRST} or later ({d650.START} with --live-650)")
    parser.add_argument("--live-650", action="store_true", help="MidSmallcap 400 + Microcap 250 as the lists stood, instead of today's Nifty 500")
    parser.add_argument("--from-2016", action="store_true", help=f"as --live-650, but from {ten.START} to the newest day")
    options = parser.parse_args()
    from_2016, live_650 = options.from_2016, options.live_650 or options.from_2016
    first = ten.START if from_2016 else d650.START if live_650 else FIRST
    full = first if live_650 else rep.START  # the report's usual start
    monthly, start_day = options.monthly, options.start or full
    if not pd.Timestamp(first) <= pd.Timestamp(start_day) < pd.Timestamp(mm.END) - pd.DateOffset(months=2):
        parser.error(f"--start must be from {first} to two months before {mm.END}")
    start_day = f"{pd.Timestamp(start_day):%Y-%m-%d}"
    recent = {k: v for k, v in STARTS.items() if v != rep.START}
    if from_2016:
        from scripts.live_650_report import spans
        recent = spans(pd.read_csv(ten.INDEX)["date"].iloc[-1][:10])
    usual = {**recent, f"Since {long_date(full)}": full} if live_650 else STARTS
    starts = usual if start_day == full else {f"Since {long_date(start_day)}": start_day}
    if start_day < full:
        starts = usual | starts
    base = OUT.with_name(f"live_650_sip{'_from_2016' if from_2016 else ''}.html") if live_650 else OUT
    out = base if start_day == full else base.with_name(f"{base.stem}_from_{start_day}.html")
    if not monthly > 0:
        parser.error("--monthly must be above 0")

    load_from = min(start_day, full)
    left_out = init(load_from, live_650, from_2016)
    capital, live_day = mm.CFG.capital.total_capital, mm.CFG.momentum.rebalance_day
    jobs = [(start, live_day, dp, a, 0) for start in starts.values() for dp in mm.DP for a in (0.0, monthly)]
    jobs += [(start_day, date, float(np.median(mm.DP)), a, 0) for date in DATES if date != live_day for a in (0.0, monthly)]
    jobs += [(start_day, live_day, float(mm.DP[i % len(mm.DP)]), monthly, i) for i in range(1, mm.SEEDS + 1)]
    with get_context("spawn").Pool(8, initializer=init, initargs=(load_from, live_650, from_2016)) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=2))
    df, rand = df[df["seed"] == 0], df[df["seed"] > 0]

    def middle(start: str, sip: bool) -> pd.Series:
        g = df[(df["start"] == start) & (df["sip"] == sip) & (df["date"] == live_day)].sort_values("end")
        return g.iloc[len(g) // 2]

    live, sip = middle(start_day, False), middle(start_day, True)
    (live_run, _), (sip_run, deposits) = (simulate(start_day, live_day, x["dp"], a) for x, a in ((live, 0.0), (sip, monthly)))
    a, b = live_run["curve"]["equity"], sip_run["curve"]["equity"]
    assert np.isclose(a.iloc[-1], live["end"]) and np.isclose(b.iloc[-1], sip["end"])
    nifty50 = rep.period(rep.nifty(mm.CLOSES.index, capital), start_day, None)
    nifty500 = rep.period(rep.with_base(mm.index_curve(capital)["equity"].reindex(mm.CLOSES.index).ffill(), capital), start_day, None)
    n50, n500 = (with_deposits(i, deposits, capital) for i in (nifty50, nifty500))
    m50, m500 = (measure(v, deposits, capital, nifty50) for v in (n50, n500))
    added = sum(deposits.values())
    account, alone = (daily_account(r, x, capital, mm.costs(True, m["dp"])) for r, x, m in ((sip_run, deposits, sip), (live_run, {}, live)))
    for d, r in ((account, sip_run), (alone, live_run)):
        assert np.isclose(d["tax"].iloc[-1], r["tax"], atol=1) and np.allclose(d["held"].iloc[-1], len(r["still_held"])), "the account does not add up"
    paid = account["paid"]
    gain = sip["end"] - live["end"]  # what the additions had become
    extra = compute_xirr([*[(d, -x) for d, x in deposits.items()], (b.index[-1], gain)])

    columns = {"SIP": sip, "Live, nothing added": live, "Same SIP in Nifty 50": m50, "Same SIP in Nifty 500": m500}
    percent = "{:.1f}%".format
    fields = [("Money put in", "paid", rs), ("Ending value", "end", rs), ("Profit", "profit", rs), ("Yearly return on your money (XIRR)", "xirr", pct),
              ("Strategy return per year, additions taken out", "cagr", pct), ("Max drawdown, additions taken out", "fall", pct),
              ("Sharpe ratio", "sharpe", "{:.2f}".format), ("Volatility per year", "vol", percent), ("Average cash", "cash", percent),
              ("Winning trades", "win", percent), ("Sales", "sales", inr), ("Charges", "charges", rs), ("Slippage", "slip", rs), ("Tax", "tax", rs)]
    rows = [[label, *[f(x[k]) if k in x else "-" for x in columns.values()]] for label, k, f in fields]

    span = []
    for name, start in starts.items():
        g = df[(df["start"] == start) & (df["date"] == live_day)]
        x, y = middle(start, False), middle(start, True)
        pair = g.pivot(index="dp", columns="sip", values="cagr")
        span.append([name, rs(y["paid"]), rs(y["end"]), rs(x["end"]), rs(x["end"] + y["paid"] - capital), rs(y["profit"]), rs(x["profit"]),
                     pct(y["total"]), pct(x["total"]), pct(y["fall"]), pct(x["fall"]), f"{(pair[True] > pair[False]).sum()} of {len(pair)}"])
    span_head = ["Period", "Put in, SIP", "End, SIP", "End, live", "End, live + additions as cash", "Profit, SIP", "Profit, live", "Return, SIP*", "Return, live",
                 "Worst fall, SIP*", "Worst fall, live", "Runs with the higher return: SIP*"]

    typical = df["dp"] == float(np.median(mm.DP))
    by_date = df[(df["start"] == start_day) & typical].pivot(index="date", columns="sip")
    ahead = {k: int((by_date[k][True] > by_date[k][False]).sum()) for k in ("cagr", "sharpe", "fall")}
    beats_cash = int((by_date["end"][True] > by_date["end"][False] + added).sum())
    date_rows = [[label, f(by_date[k][True].median()), f(by_date[k][False].median()), f"{ahead[k]} of {len(by_date)}" if k in ahead else "-"]
                 for label, k, f in (("Ending value", "end", rs), ("Strategy return per year*", "cagr", pct), ("Worst fall*", "fall", pct),
                                     ("Sharpe*", "sharpe", "{:.2f}".format), ("Average cash", "cash", percent))]

    units = {"SIP": unit_value(b, deposits, capital), "Live, nothing added": unit_value(a, {}, capital), "Nifty 50": nifty50}
    yearly = {k: year_returns(v) for k, v in units.items()}
    year_name = {y: str(y) for y in b.index.year.unique()}
    year_name[b.index[-1].year] += f" (to {b.index[-1]:%-d %b})"
    if b.index[0].month > 1:
        year_name[b.index[0].year] += f" (from {b.index[0]:%b})"
    last = lambda s: s.groupby(s.index.year).last()  # noqa: E731
    year_rows = [[year_name[y], rs(last(paid)[y]), rs(last(b)[y]), rs(last(a)[y]), rs(last(n50)[y]),
                  *[pct(v[y]) for v in yearly.values()]] for y in last(b).index]
    year_head = ["Year end", "Put in so far, SIP", "Value, SIP", "Value, live", "Value, SIP in Nifty 50", "Return, SIP*", "Return, live", "Return, Nifty 50"]

    checks = [d for d in sip_run["plan"]]
    after = account["cash"].loc[checks]
    bought = pd.DataFrame([(t["bought"], t["cost"]) for t in sip_run["closed"] + sip_run["still_held"]], columns=["day", "cost"]).set_index("day")["cost"]
    idle = {d: c for d, c in after.items() if c >= monthly}
    no_buy = [d for d in checks if d not in bought.index]
    month_rows, before = [], 0.0
    for month, d in account.groupby(account.index.to_period("M")):
        e, buys = d.iloc[-1], bought[bought.index.to_period("M") == month]
        sold = sum(t["sold"].to_period("M") == month for t in sip_run["closed"])
        booked, before = e["realised"] - before, e["realised"]
        month_rows.append([f"<strong>{month:%b %Y}</strong>", rs(sum(x for k, x in deposits.items() if k.to_period("M") == month)), rs(e["paid"]),
                           signed(booked, rs(booked, sign=True)) if sold else "-", signed(e["realised"], rs(e["realised"], sign=True)),
                           signed(e["unrealised"], rs(e["unrealised"], sign=True)), signed(e["pnl"], rs(e["pnl"], sign=True)), signed(e["pnl"], pct(e["pnl"] / e["paid"] * 100)),
                           rs(e["equity"]), rs(e["invested"]), rs(e["market"]), rs(e["cash"]), inr(e["held"]), str(sold), str(len(buys)), rs(buys.sum())])
    month_head = ["Month end", "Added", "Total put in", "Realised P&amp;L, this month", "Realised P&amp;L, so far", "Unrealised P&amp;L", "Total P&amp;L", "Total P&amp;L on money put in", "Account value", "Margin invested", "Value of stocks",
                  "Cash", "Stocks held", "Stocks sold", "Stocks bought", "Spent on new stocks"]
    parts = [("Money put in", "paid"), ("Realised P&amp;L (closed trades, after charges)", "realised"), ("Unrealised P&amp;L (open trades, after buying charges)", "unrealised"), ("Tax paid", "tax"), ("Account value", "equity")]
    year_ends = account.groupby(account.index.year).last()
    part_rows = [[label, *[rs(-v if k == "tax" else v) for v in year_ends[k]]] for label, k in parts]
    part_rows.append(["Live, nothing added: account value", *[rs(v) for v in alone.groupby(alone.index.year).last()["equity"]]])
    used = (f"In {len(checks) - len(idle)} of {len(checks)} checks, less than one month's {rs(monthly)} was left in cash afterwards. Most cash left after a check: "
            f"{rs(after.max())} on {long_date(after.idxmax())}. Checks without a purchase: {len(no_buy)}.")

    ends = {k: df[(df["start"] == start_day) & (df["date"] == live_day) & (df["sip"] == k)]["end"] for k in (True, False)}
    ranges = {k: f"{rs(v.min())} to {rs(v.max())}" for k, v in ends.items()}
    line = lambda name, v, colour, **k: {"name": name, "value": [round(float(x), 2) for x in v], "color": colour, **k}  # noqa: E731
    since = long_date(start_day)
    falls = {k: ((v / v.cummax() - 1) * 100).iloc[1:] for k, v in units.items()}
    data = {"days": [f"{d:%Y-%m-%d}" for d in b.index],
            "value": [line("SIP", b, ORANGE), line("Live, nothing added", a, BLUE), line("Same SIP in Nifty 50", n50, AQUA),
                      line("Money put in, SIP", paid, LIGHT, dash=True)],
            "money": [line("Value of stocks", account["market"], BLUE), line("Margin invested", account["invested"], ORANGE), line("Cash", account["cash"], AQUA),
                      line("Money put in", paid, LIGHT, dash=True)],
            "pnl": [line("SIP, total", account["pnl"], ORANGE), line("SIP, realised", account["realised"], AQUA), line("Live, total", alone["pnl"], BLUE)],
            "fall": [line(k, v, c) for (k, v), c in zip(falls.items(), (ORANGE, BLUE, AQUA))]}
    tiles = [("Money put in", rs(sip["paid"]), f"{rs(capital)} + {len(deposits)} × {rs(monthly)}"), ("SIP ending value", rs(sip["end"]), f"Live: {rs(live['end'])}"),
             ("SIP profit", rs(sip["profit"]), f"Live: {rs(live['profit'])}"), (f"The {rs(added)} added became", rs(gain), f"{pct(extra)} a year (XIRR)"),
             ("Strategy return per year*", pct(sip["cagr"]), f"Live: {pct(live['cagr'])}"), ("Max drawdown*", pct(sip["fall"]), f"Live: {pct(live['fall'])}")]
    now = account.iloc[-1]
    tiles += [("Margin invested at the end", rs(now["invested"]), f"Now worth {rs(now['market'])}"), ("Cash at the end", rs(now["cash"]), f"{inr(now['held'])} stocks held")]
    less = lambda v: rs(-v)  # noqa: E731
    tax_row = [["Tax paid", less(now["tax"])]] if round(now["tax"]) else []
    cash_rows = [["Money put in", rs(now["paid"])], ["Realised P&amp;L from sold stocks", rs(now["realised"], sign=True)], *tax_row,
                 [f"Paid for the {inr(now['held'])} stocks held (<strong>margin invested</strong>)", less(now["invested"])], ["Charges for buying them", less(now["open_fees"])],
                 ["<strong>Cash left</strong>", f"<strong>{rs(now['cash'])}</strong>"]]
    open_rows = [["Value of the stocks", rs(now["market"])], ["Margin invested", less(now["invested"])], ["Charges for buying them", less(now["open_fees"])],
                 ["<strong>Unrealised P&amp;L</strong>", f"<strong>{rs(now['unrealised'], sign=True)}</strong>"]]
    value_rows = [["Value of the stocks", rs(now["market"])], ["Cash left", rs(now["cash"])], ["<strong>Account value</strong>", f"<strong>{rs(now['equity'])}</strong>"]]
    assert np.isclose(now["paid"] + now["realised"] - now["tax"] - now["invested"] - now["open_fees"], now["cash"]), "the example does not add up"
    open_note = (f"The SIP profit of {rs(now['pnl'])} is {rs(now['realised'], sign=True)} from closed trades, {rs(now['unrealised'], sign=True)} from stocks not sold yet and "
                 f"{rs(-now['tax'])} tax. The unsold part changes every day, and selling everything on "
                 f"{long_date(b.index[-1])} would add about {rs(sip_run['tax_if_sold'])} of tax. Biggest holdings: "
                 + ", ".join(f"{escape(h['symbol'])} ({h['value'] / now['equity']:.0%} of the account, {rs(h['pnl'], sign=True)})" for h in sorted(sip_run["still_held"], key=lambda h: -h["value"])[:3]) + ".")
    tile_html = "".join(f'<div class="tile"><div class="label">{x}</div><div class="value">{y}</div><div class="sub">{z}</div></div>' for x, y, z in tiles)
    others = f"""<section><h3>Other starting dates</h3><p class="note">Each starts fresh with {rs(capital)} in cash and waits for its first check. Returns are for the whole period, not per year.</p>{table(span_head, span)}</section>
""" if len(starts) > 1 else ""
    trades, held = rep.trade_rows(sip_run)
    best, worst = rep.stock_rows(sip_run)
    falls_table = rep.fall_table(units["SIP"], nifty50)
    beaten = int((rand["end"] < ends[True].median()).sum())
    if live_650:
        universe = f"MidSmallcap 400 + Microcap 250, at least ₹{d650.LIMIT} crore traded a day"
        hindsight = ("The stock lists are used as they stood on each check day. "
                     + ("NSE had no Microcap 250 before mid-2021, so until June 2021 a rebuilt list is used. " if from_2016 else
                        "There is no Microcap 250 list before mid-2021, so the 2020 crash is not in this test. ") +
                     "The rules were chosen after seeing most of this period.")
        tested = f"First check: {long_date(checks[0])}. A stock is not bought in the 12 months after an opening gap above 20%, as in the live app."
    else:
        universe = "today's Nifty 500 list"
        hindsight = ("The test uses today's Nifty 500 list for every past year, which makes both results look better than reality. The rules were also chosen after seeing "
                     "most of this period.")
        tested = (f"{len(mm.DFS)} stocks are tested; {len(mm.ORDERS[rep.LIVE][checks[0]])} had a full year of prices at the first check on {long_date(checks[0])}. "
                  f"Left out because of an opening gap above 20%, mostly demergers or bad data: {escape(', '.join(left_out))}.")
    if least := d650.MIN_BUY.get("650", 0):
        tested += f" No purchase is smaller than {rs(least)}, the rule live since 1 January 2027, applied here to all years."
    luck = f"100 random portfolios with the same money, which buy and sell as often, ended between {rs(rand['end'].min())} and {rs(rand['end'].max())} (middle {rs(rand['end'].median())}). The SIP beat {beaten} of 100."
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Live strategy with {rs(monthly)} added every month</title><style>{CSS}</style><script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script></head><body><main>
<header><h1>Live strategy with {rs(monthly)} added every month</h1><p>Monthly momentum, version {rep.LIVE}, checked on the {live_day}st, on {universe}. Same rules in both; only the added money differs.</p>
<p class="note">Backtest, {since} to {long_date(mm.END)}, starting with {rs(capital)}. After charges, tax and {mm.SLIPPAGE_PCT}% slippage per side.
* = additions taken out, so new money does not count as profit.</p>
<p class="offline">The charts need an internet connection to load Chart.js. The tables work without it.</p></header>
<div class="tiles">{tile_html}</div>
<section class="warn"><h3>Read this first</h3><ul>
<li>The SIP ends higher mainly because more money went in. Compare it with the live result plus the same money kept as cash: {rs(live["end"] + added)}.</li>
<li>{open_note}</li>
<li>The two yearly returns answer different questions. XIRR depends on when your money went in. Use the row with additions taken out to compare the strategies.</li>
<li>{hindsight}</li>
<li>{luck}</li></ul></section>
<section><h3>SIP against the live strategy</h3>{table(["", *columns], rows)}
<p class="note">Middle of 7 runs with slightly different DP charges. Range of ending values: SIP {ranges[True]}; live {ranges[False]}. The index columns have no costs, tax or dividends.</p></section>
<section><h3>Is the added money used?</h3><p>Yes. {used}</p><p class="note">New money first waits as cash. At the check it is spent on new stocks together with the money from sales.
If no stock is sold and all {mm.SLOTS[rep.LIVE]} places are full, it waits for a later check.</p></section>
<section><h3>Portfolio value</h3><div class="chart tall"><canvas id="value"></canvas></div></section>
<section><h3>Where the money is</h3><p class="note">Margin invested = shares × buy price of the stocks held. These are delivery purchases, so the full price is paid and nothing is borrowed.
It can be above the money put in, because profits from sold stocks are invested again.</p><div class="chart"><canvas id="money"></canvas></div></section>
<section><h3>Cumulative P&amp;L</h3><p class="note">Total = account value − money put in, after charges and tax paid. It includes open trades, so it can fall again.</p><div class="chart"><canvas id="pnl"></canvas></div></section>
<section><h3>What the account is made of</h3><p class="note">At the end of each year, all counted from the start. The first four rows add up to the account value.</p>{table(["", *[year_name[y] for y in year_ends.index]], part_rows)}</section>
<section><h3>How the numbers fit together</h3><p class="note">The last row of the monthly table, {long_date(b.index[-1])}. Amounts are rounded, so a sum can be ₹1 off.</p>
<h4>1. Cash: where the money went</h4>{table(["", "Amount"], cash_rows)}
<h4>2. Unrealised P&amp;L: what the stocks held have gained</h4>{table(["", "Amount"], open_rows)}
<h4>3. Account value</h4>{table(["", "Amount"], value_rows)}
<ul class="note"><li>Stocks are bought with available cash only, never with unrealised P&amp;L. Unrealised P&amp;L cannot be spent until the stock is sold, and it changes with prices every day.</li>
<li>It does affect the size of new purchases: the aim is account value ÷ {mm.SLOTS[rep.LIVE]} per stock, or the cash left if that is less.</li></ul></section>
<section><h3>Month by month, SIP</h3><p class="note">Realised = stocks sold, after charges and slippage, before tax; "-" means nothing was sold. Unrealised = stocks still held at the month end, after buying charges. Total = realised so far + unrealised − tax paid. The {rs(monthly)} added is never counted as profit.</p>{table(month_head, month_rows, "long")}</section>
<section><h3>Fall from the last peak, additions taken out</h3><div class="chart"><canvas id="fall"></canvas></div></section>
<section><h3>Deepest falls, additions taken out</h3>{table(["Peak", "Lowest day", "Peak regained", "Time below peak", "SIP*", "Nifty 50, peak to same low day"], falls_table)}</section>
<section><h3>Return by month, additions taken out</h3><p class="note">Includes stocks not sold yet. April includes the tax bill for the previous year.</p>
{heatmap(monthly_returns(units["SIP"].iloc[1:], capital), dict(yearly["SIP"]))}</section>
<section><h3>Year by year</h3>{table(year_head, year_rows)}</section>
{others}<section><h3>Checked on other days of the month</h3><p class="note">Middle of days 1 to {DATES[-1]}, since {since}, one run per day. The last column counts the days on which the SIP was better.
The SIP ended above live plus additions as cash on {beats_cash} of {len(by_date)} days.</p>{table(["", "SIP", "Live", "SIP better"], date_rows)}</section>
<div class="pair"><section><h3>Best 10 stocks</h3><p class="note">After charges and slippage, before tax. Includes stocks still held.</p>{table(["Stock", "Profit", "Share of total"], best)}</section>
<section><h3>Worst 10 stocks</h3><p class="note">After charges and slippage, before tax. Includes stocks still held.</p>{table(["Stock", "Profit", "Share of total"], worst)}</section></div>
{rep.trade_sections(trades, held)}
<section><h3>How the additions work</h3><ul class="note">
<li>{rs(monthly)} arrives before the open of the first trading day of each month, from {long_date(min(deposits))} to {long_date(max(deposits))}.</li>
<li>It waits as cash until the next check on the {live_day}st. It makes new purchases bigger; stocks already held are not topped up.</li>
<li>Tax is paid from the portfolio each April in both versions. Tax on unsold gains is not included.</li>
<li>{tested}</li></ul></section>
</main><script>const DATA = {json.dumps(data)};{JS}{TABLE_JS}</script></body></html>"""
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")

    show = lambda r, h: print("\n" + tabulate(r, headers=h, tablefmt="github", disable_numparse=True))  # noqa: E731
    show(rows, ["", *columns])
    show(year_rows, year_head)
    if others:
        show(span, span_head)
    show([[c.replace("&amp;", "&") for c in r] for r in part_rows], ["", *year_ends.index])
    show([[re.sub("<.*?>", "", c) for c in r] for r in month_rows], [h.replace("&amp;", "&") for h in month_head])
    show(date_rows, ["Days 1 to 28", "SIP", "Live", "SIP better"])
    print(f"\n{len(deposits)} additions, {rs(added)}, became {rs(gain)} ({pct(extra)} a year). Live + additions as cash {rs(live['end'] + added)}; SIP above it on {beats_cash} days."
          f"\nRange of 7 runs: SIP {ranges[True]}; live {ranges[False]}\n{used}\n{open_note}\n{luck}\n{tested}\nWrote {out}")


if __name__ == "__main__":
    main()
