"""
scripts/test_weekly_cci.py
==========================
Research benchmark: buy stocks whose weekly Commodity Channel Index (length 50) falls below -150, over ten years (December 2016 to
December 2026), on the lists as they stood, against the live monthly momentum strategy.

  venv/bin/python scripts/test_weekly_cci.py    # writes reports/weekly_cci.csv; run scripts/test_10yr.py first
Needs what scripts/test_10yr.py needs. Prices, costs, tax, 20 stocks and the Rs 1 crore limit are those of that script.

The user's rule, on weekly candles (Monday to Sunday), CCI of (high + low + close) / 3. A signal is traded at the first open of the next week.
  buy    CCI crosses below -150
  sell   "as written": CCI crosses below -100. It is already below -100 at the purchase, so it must first recover above it
         "sell above -100": CCI crosses above -100, the usual form of this idea (information only)
A new buy signal in the same week as a sell signal keeps the holding. Not in the user's rule, so chosen here: 1/20 of the portfolio per
stock; when there are more signals than free places the lowest CCI goes first, and a signal without a place is lost; a stock must be in
the list when it is bought, not later; no stock with an opening gap above 20% in the last 12 months (live rule; demergers look like falls).
A stock that stopped trading is sold at its last close.

Fixed before running. "As written" on the 650 stocks is better than the live rule (650, checked on the 21st, runs of reports/ten_years.csv)
only if it passes all of these:
  1. it ends higher in 7 of 7 runs with other DP charges, and above the median of live's dates 1 to 28
  2. it ends higher in at least 70 of 90 draws with 20% of the stocks missing     3. and without each run's own 5 best stocks
  4. it earns more in 2017-2021 and also in 2022-2026                             5. its worst fall is no deeper than the median of live's dates
For information: the Nifty 500 list, 0.5% slippage, 100 random orders of the same signals, and every signal as a trade of its own.
"""

from __future__ import annotations

import sys
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts import test_10yr as ten
from scripts import test_dated_lists as dated
from scripts import test_ema_exit as ex
from scripts import test_monthly_momentum as mm
from scripts import test_universe as uni
from scripts import test_volatility_rank as vr
from src.formatting import rs

LENGTH, BUY_BELOW, SELL_AT = 50, -150, -100
IDEA, USUAL, LIVE = "as written", "sell above -100", "live"
HALVES = {"2017-2021": range(2017, 2022), "2022-2026": range(2022, 2027)}
CSV = Path("reports/weekly_cci.csv")


def weekly_cci(d: pd.DataFrame, length: int = LENGTH) -> pd.Series:
    """CCI of each finished week, labelled with its Sunday. d: daily candles with a date index."""
    week = d.resample("W-SUN").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    price = week.mean(axis=1)
    deviation = price.rolling(length).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
    return (price - price.rolling(length).mean()) / (0.015 * deviation)


def buy_signals(cci: pd.Series) -> pd.Series:
    return (cci < BUY_BELOW) & (cci.shift(1) >= BUY_BELOW)


def holding(cci: pd.Series, rule: str) -> pd.Series:
    """True from a buy signal until the next sell signal."""
    now, before = cci, cci.shift(1)
    sell = (now < SELL_AT) & (before >= SELL_AT) if rule == IDEA else (now > SELL_AT) & (before <= SELL_AT)
    state = pd.Series(np.nan, index=cci.index).mask(sell, 0.0).mask(buy_signals(cci), 1.0)
    return state.ffill().eq(1)


def on_days(weekly: pd.Series, days: pd.DatetimeIndex, last: pd.Timestamp) -> np.ndarray:
    """The state after the last finished week, for each trading day; False once the stock has stopped trading."""
    return (weekly.astype(float).reindex(days - pd.Timedelta(days=1), method="ffill").to_numpy() == 1) & (days <= last)


@lru_cache(maxsize=None)
def signals() -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame], Dict[pd.Timestamp, pd.Timestamp]]:
    """CCI on the weeks of a buy signal (week x stock), each rule's day x stock holding state, and first trading day -> last finished week."""
    days, bought, state = mm.CLOSES.index, {}, {IDEA: {}, USUAL: {}}
    for s, d in mm.DFS.items():
        cci = weekly_cci(d.set_index("dt"))
        bought[s] = cci[buy_signals(cci)]
        for rule in state:
            state[rule][s] = on_days(holding(cci, rule), days, d["dt"].iloc[-1])
    sunday = days.to_period("W-SUN").start_time - pd.Timedelta(days=1)
    first = pd.Series(days, index=days).groupby(sunday).first()
    return pd.DataFrame(bought), {r: pd.DataFrame(v, index=days)[mm.CLOSES.columns] for r, v in state.items()}, {d: w for w, d in first.items()}


@lru_cache(maxsize=None)
def candidates(name: str) -> Dict[pd.Timestamp, pd.Series]:
    """The stocks that may be bought on each first trading day of a week, lowest CCI first."""
    bought, _, weeks = signals()
    turnover, out = uni.tradable()[1], {}
    for day, week in weeks.items():
        cci = bought.loc[week].dropna() if week in bought.index else pd.Series(dtype=float)
        ok = dated.members(dated.SPELLS[name], day) - set(dated.GAPPED.columns[dated.GAPPED.loc[day]])
        out[day] = cci[[s in ok and turnover.at[day, s] >= ten.LISTS[name] for s in cci.index]].sort_values()
    return out


def simulate(rule: str, name: str, dp: float, gone: set = frozenset(), seed: int = -1) -> dict:
    """One run without the stocks in `gone`. seed: random order of each week's signals."""
    rng, orders, blocked, stocks = np.random.default_rng(max(seed, 0)), {}, {}, sorted(mm.DFS)
    for day, cci in candidates(name).items():
        good = [s for s in cci.index if s not in gone]
        if seed >= 0:
            good = list(rng.permutation(good))
        rest = sorted(set(stocks) - set(good))
        orders[day], blocked[day] = good + rest, set(rest)
    return mm.simulate(uni.tradable()[0], mm.CLOSES.ffill(), orders, mm.CFG.capital.total_capital, mm.costs(True, dp), mm.CFG.tax, slots=20,
                       sell_below=len(stocks), far=blocked, weak=~signals()[1][rule], weak_daily=True)


def job(a: Tuple[str, str, str, float, float, int]) -> dict:
    """One run. kind: main, without (that run's 5 best stocks), thinned (20% of the stocks missing) or shuffled."""
    kind, rule, name, slip, dp, draw = a
    mm.SLIPPAGE_PCT = slip
    gone = set()
    if kind == "thinned":  # the same stocks as in scripts/test_10yr.py
        stocks = sorted(mm.DFS)
        gone = set(np.random.default_rng([uni.DATE, draw]).choice(stocks, int(len(stocks) * ex.MISSING), replace=False))
    r = simulate(rule, name, dp, gone, draw if kind == "shuffled" else -1)
    if kind == "without":
        r = simulate(rule, name, dp, set(mm.top_five([(t["symbol"], t["pnl"]) for t in r["closed"] + r["still_held"]])[0]))
    best = pd.DataFrame(r["closed"] + r["still_held"]).groupby("symbol")["pnl"].sum()
    return {**ex.row(kind, uni.DATE, rule, r, dp, draw), "list": name, "slip": slip, "buys": r["buys"], "best": best.idxmax(), "best_pnl": best.max()}


def every_signal(rule: str, name: str) -> pd.DataFrame:
    """Each signal as a trade of its own, before costs, beside the Nifty 500 over the same days. Open ones end at the last close."""
    opens, hold, closes, out = uni.tradable()[0], signals()[1][rule], mm.CLOSES.ffill(), []
    index = mm.index_prices()["close"].reindex(closes.index).ffill()
    busy = {}
    for day, cci in candidates(name).items():
        for s in cci.index:
            if day <= busy.get(s, pd.Timestamp.min) or not opens.at[day, s] > 0:
                continue
            later = opens.index[(opens.index > day) & ~hold[s].to_numpy() & (opens[s] > 0).to_numpy()]
            end = later[0] if len(later) else closes.index[-1]
            busy[s] = end if len(later) else pd.Timestamp.max
            price = opens.at[end, s] if len(later) else closes.at[end, s]
            before = lambda d: index.iloc[max(index.index.get_loc(d) - 1, 0)]  # the close before the open
            out.append({"symbol": s, "bought": day, "sold": end, "open": not len(later), "return": (price / opens.at[day, s] - 1) * 100,
                        "index": (before(end) / before(day) - 1) * 100, "days": (end - day).days})
    return pd.DataFrame(out)


def halves(df: pd.DataFrame) -> pd.DataFrame:
    """Return in % of each half of the ten years."""
    return df.assign(**{h: (np.prod([1 + df[str(y)] / 100 for y in years], axis=0) - 1) * 100 for h, years in HALVES.items()})


def live_runs() -> pd.DataFrame:
    df = pd.read_csv(ten.CSV)
    return halves(df[(df["span"] == "ten years") & (df["name"] == "650") & (df["slip"] == 0.1)].assign(name=LIVE))


def checks(idea: pd.DataFrame, live: pd.DataFrame) -> Dict[str, bool]:
    """The pass mark from the top of this file."""
    dates = live[(live["kind"] == "main") & (live["dp"] == ex.DP)]
    both = pd.concat([idea, live[live["day"] == uni.DATE]])
    part = {k: g for k, g in both.groupby("kind")}
    runs, draws = ex.ahead(part["main"], IDEA, LIVE), ex.ahead(part["thinned"], IDEA, LIVE)
    med, less = part["main"].groupby("name")[["end", "dd", *HALVES]].median(), part["without"].groupby("name")["end"].median()
    middle, fall = dates["end"].median(), dates["dd"].median()
    return {f"higher in 7 of 7 runs ({runs}) and above live's middle date ({rs(med.loc[IDEA, 'end'])} against {rs(middle)})":
            runs == 7 and bool(med.loc[IDEA, "end"] > middle),
            f"higher in at least {ex.DRAWS_NEEDED} of {vr.DRAWS} draws with missing stocks ({draws})": draws >= ex.DRAWS_NEEDED,
            f"higher without its 5 best stocks ({rs(less[IDEA])} against {rs(less[LIVE])})": bool(less[IDEA] > less[LIVE]),
            "earns more in both halves (" + ", ".join(f"{h}: {med.loc[IDEA, h]:.0f}% against {med.loc[LIVE, h]:.0f}%" for h in HALVES) + ")":
            all(med.loc[IDEA, h] > med.loc[LIVE, h] for h in HALVES),
            f"worst fall no deeper ({med.loc[IDEA, 'dd']:.1f}% against {fall:.1f}%)": bool(med.loc[IDEA, "dd"] >= fall)}


def report(df: pd.DataFrame) -> None:
    df, live = halves(df), live_runs()
    main, dates = df[(df["kind"] == "main") & (df["slip"] == 0.1)], live[(live["kind"] == "main") & (live["dp"] == ex.DP)]
    columns = {f"{r}, {n}": main[(main["name"] == r) & (main["list"] == n)] for n in ("650", "Nifty 500") for r in (IDEA, USUAL)}
    columns["live 650, 21st"] = live[(live["kind"] == "main") & (live["day"] == uni.DATE)]
    columns["live 650, dates 1-28"] = dates
    fields = ["end", "cagr", "dd", "sharpe", "win", "per_year", "hold", "held", "cash", "charges", "tax", "buys", "best_pnl", *map(str, range(2017, 2027)), *HALVES]
    show = lambda k, v: "" if pd.isna(v) else rs(v) if k in ("end", "charges", "tax", "best_pnl") else f"{v:.2f}"
    print(f"\n{mm.START} to {mm.END}, {rs(mm.CFG.capital.total_capital)} at the start, medians of 7 runs (last column: 28 dates)")
    print(tabulate([[k, *(show(k, g[k].median()) if k in g else "" for g in columns.values())] for k in fields]
                   + [["best stock", *(g["best"].mode()[0] for g in columns.values())]], headers=["", *columns], tablefmt="github", disable_numparse=True))
    i = mm.index_row(mm.CFG.capital.total_capital)
    print(f"Nifty 500 index, no costs or dividends: {rs(i['end'])}, {i['cagr']:.1f}% a year, worst fall {i['dd']:.1f}%")
    for rule in (IDEA, USUAL):
        g = df[(df["name"] == rule) & (df["list"] == "650")]
        luck, thin, dear = g[g["kind"] == "shuffled"], g[g["kind"] == "thinned"], g[g["slip"] != 0.1]["end"].median()
        print(f"\n{rule}, 650. Random order of the signals: {rs(luck['end'].min())} to {rs(luck['end'].max())}, median {rs(luck['end'].median())}, "
              f"worst fall {luck['dd'].median():.1f}%. Missing stocks: median {rs(thin['end'].median())}. {uni.HIGH_SLIPPAGE}% slippage: {rs(dear)}")
        for name in ("650", "Nifty 500"):
            t = every_signal(rule, name)
            more = t["return"] - t["index"]
            print(f"  every signal on its own, {name}: {len(t)} trades ({t['open'].sum()} still open), return mean {t['return'].mean():.1f}%, median "
                  f"{t['return'].median():.1f}%, {(t['return'] > 0).mean():.0%} win, {t['days'].mean():.0f} days. Against the index: mean {more.mean():+.1f} "
                  f"points, median {more.median():+.1f}, ahead in {(more > 0).mean():.0%}")
        print("  signals by year, 650: ", every_signal(rule, "650")["bought"].dt.year.value_counts().sort_index().to_dict())
    res = checks(df[(df["name"] == IDEA) & (df["list"] == "650") & (df["slip"] == 0.1)], live)
    print(f"\n{IDEA} against the live 650: {'BETTER' if all(res.values()) else 'NOT BETTER'}")
    for text, ok in res.items():
        print(f"  {'pass' if ok else 'FAIL'}: {text}")


def init() -> None:
    ten.init(ten.END)


def main() -> None:
    init()  # fails here if prices are missing; a pool would restart its workers forever
    old = live_runs().query("kind == 'main' and day == @uni.DATE and dp == @ex.DP")["end"].iloc[0]
    now = ten.job(("ten years", "main", uni.DATE, "650", 0.1, ex.DP, -1))["end"]
    assert abs(old - now) < 1, f"{ten.CSV} is out of date: {old} against {now}"
    dps, jobs = [float(dp) for dp in mm.DP], []
    for rule in (IDEA, USUAL):
        jobs += [("main", rule, n, 0.1, dp, -1) for dp in dps for n in ("650", "Nifty 500")]
        jobs += [("main", rule, "650", uni.HIGH_SLIPPAGE, ex.DP, -1)]
        jobs += [("without", rule, "650", 0.1, dp, -1) for dp in dps]
        jobs += [("thinned", rule, "650", 0.1, ex.DP, i) for i in range(vr.DRAWS)]
        jobs += [("shuffled", rule, "650", 0.1, ex.DP, i) for i in range(mm.SEEDS)]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=4))
    df.to_csv(CSV, index=False)
    report(df)


if __name__ == "__main__":
    main()
