"""
scripts/test_monthly_momentum.py
================================
Research benchmark: a monthly momentum portfolio, separate from the live breakout strategy.

  venv/bin/python scripts/test_monthly_momentum.py --version A
  venv/bin/python scripts/test_monthly_momentum.py --version B   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version D   # shown beside A
  venv/bin/python scripts/test_monthly_momentum.py --version C   # shown beside A, at two starting amounts

Version A, rules and pass mark fixed before any run:
  - Refresh on the last Monday of each month, or the next trading day if that is a holiday.
  - Rank on closes up to the previous trading day: percentile of the 1, 3, 6 and 12-calendar-month
    returns, averaged equally. Stocks with under 12 months of prices are skipped.
  - At that day's open, sell holdings ranked 51st or worse. Then buy best rank first until 20 are
    held. Unheld top-20 names always cover the free slots, so a buy goes past rank 20 only when a
    better one could not be bought (one share too dear, or no candle that day), never past rank 50.
  - Amount per new stock: portfolio value at that open / 20, limited by cash. No resizing, stop,
    market filter or sector cap.
Version B, the only change: sell holdings ranked 21st or worse. Buys also stop at the sell cutoff, so when
a top-20 stock cannot be bought the cash is kept.

Version C, the only change: 50 holdings, bought from the top 50 with portfolio value / 50 each. It is also
run with Rs 10,00,000, because many shares cost more than Rs 4,000; the pass mark uses Rs 2,00,000 only.

Version D, the only change: rank on the 12-month return alone, latest month included. A related idea, ranking
the live strategy's breakouts by 12-month momentum without the latest month, is already Rejected in AGENTS.md.

Compared with the Nifty 500, 100 random portfolios with the tested version's own monthly sales and holding
counts, and the production strategy. One unbroken run over all the data; 2020-2024 was run first.

Same conventions as scripts/backtest.py: tax is paid from cash in April (cash may go below zero until
the next sales), the last year's tax is accrued, and slippage goes in as brokerage.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
from multiprocessing import get_context
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts.test_turtle_classic import make_prod_bt
from src.charges import buy_cost_multiplier, delivery_charges
from src.config import load_config
from src.formatting import rs
from src.tax import CapitalGainsTaxBook, fy_of, is_long_term

START, END = "2020-01-01", "2026-12-11"  # all shared data; the first year of candles is ranking history
YEARS = (pd.Timestamp(END) - pd.Timestamp(START)).days / 365.25
INDEX_CSV = "../backtest-data/index-india/NIFTY500_INDEX.csv"
SLOTS = {"A": 20, "B": 20, "C": 50, "D": 20}  # version -> stocks held
SELL_BELOW = {"A": 50, "B": 20, "C": 50, "D": 50}  # version -> worst rank that is kept
LOOKBACKS = {"A": (1, 3, 6, 12), "B": (1, 3, 6, 12), "C": (1, 3, 6, 12), "D": (12,)}  # months; 12 sets eligibility
DP = np.linspace(15.00, 15.75, 7)  # tiny cost changes, to show how much one run depends on trade order
SEEDS = 100
LARGE_CAPITAL = 1_000_000.0  # version C only
JUMP = 0.20  # leave out stocks with a larger opening gap: mostly demergers and bad data
SLIPPAGE_PCT = 0.1
MAX_DD_EXTRA = 5.0
T_NEEDED = 3.29

CFG = DFS = OPENS = CLOSES = ORDERS = None


def refresh_dates(calendar: pd.DatetimeIndex) -> List[pd.Timestamp]:
    """Last Monday of each month, or the next trading day."""
    out = []
    for month_end in pd.date_range(calendar[0], calendar[-1] + pd.offsets.MonthEnd(0), freq="ME"):
        monday = month_end.normalize() - pd.Timedelta(days=month_end.weekday())
        i = calendar.searchsorted(monday)
        if monday >= calendar[0] and i < len(calendar):
            out.append(calendar[i])
    return out


def rank_stocks(closes: pd.DataFrame, refresh: pd.Timestamp, months: Tuple[int, ...] = LOOKBACKS["A"]) -> List[str]:
    """Eligible symbols, best first, from closes before `refresh` only."""
    past = closes.loc[closes.index < refresh].ffill()
    asof = past.index[-1]
    returns = pd.DataFrame({m: past.iloc[-1] / past.loc[:asof - pd.DateOffset(months=m)].iloc[-1] - 1
                            for m in months})
    score = returns.dropna(subset=[12]).rank(pct=True).mean(axis=1).round(12)  # so float noise cannot order ties
    return list(score.sort_index().sort_values(ascending=False, kind="stable").index)


def to_sell(held: List[str], order: List[str], sell_below: int) -> List[str]:
    """Holdings ranked worse than `sell_below`."""
    keep = set(order[:sell_below])
    return [s for s in held if s not in keep]


def share_count(target: float, cash: float, price: float, buy_mult: float) -> int:
    """Whole shares that fit in the amount per stock, charges included."""
    return max(int(min(target, cash) // (price * buy_mult)), 0)


def simulate(opens: pd.DataFrame, closes: pd.DataFrame, orders: Dict[pd.Timestamp, List[str]], capital: float,
             charges, tax_cfg, plan: Optional[Dict[pd.Timestamp, Tuple[int, int]]] = None, seed: int = 0,
             slots: int = SLOTS["A"], sell_below: int = SELL_BELOW["A"]) -> dict:
    """The momentum rules, or random picks when `plan` gives (sales, holdings afterwards) for each refresh."""
    col = {s: i for i, s in enumerate(closes.columns)}
    dates, op, cl = closes.index, opens.to_numpy(), closes.ffill().to_numpy()
    rng, mult = np.random.default_rng(seed), buy_cost_multiplier(charges)
    book = CapitalGainsTaxBook(tax_cfg)
    cash, held, trades, closed, curve = capital, {}, [], [], []
    out = {"charges": 0.0, "tax": 0.0, "turnover": 0.0, "plan": {}, "buys": 0, "small_buys": 0, "past_top": 0, "off_plan": 0,
           "too_dear": 0, "cash_short": 0, "held": 0.0, "holdings": {}}

    def gain(p: dict, value: float, fee) -> float:
        return value - p["cost"] - p["deductible"] - (fee.total - fee.stt)  # STT is not deductible

    def kind(p: dict, day: pd.Timestamp) -> str:
        return "LT" if is_long_term(p["day"], day, tax_cfg.ltcg_holding_months) else "ST"

    for i, day in enumerate(dates):
        if i and fy_of(day) > fy_of(dates[i - 1]):
            due = book.settle_fy(fy_of(dates[i - 1])).tax
            cash -= due
            out["tax"] += due

        if day in orders:
            order = orders[day]
            price = {s: op[i, col[s]] for s in set(order) | set(held)}
            can_trade = [s for s in held if price[s] > 0]
            if plan is None:
                sells, buys, want = to_sell(can_trade, order, sell_below), order[:sell_below], slots
            else:
                n_sell, want = plan[day]
                sells = list(rng.permutation(sorted(can_trade))[:n_sell])
                buys = [s for s in rng.permutation(order) if s not in held]  # held now, so sold names stay out too
            for s in sells:
                p = held.pop(s)
                value = p["qty"] * price[s]
                fee = delivery_charges(value, "sell", charges)
                cash += value - fee.total
                out["charges"] += fee.total
                out["turnover"] += value
                book.record(day, kind(p, day), gain(p, value, fee))
                pnl = value - p["cost"] - fee.total - p["fee"]
                trades.append((pnl, (day - p["day"]).days))
                closed.append({"symbol": s, "bought": p["day"], "sold": day, "buy_price": p["cost"] / p["qty"],
                               "sell_price": price[s], "qty": p["qty"], "cost": p["cost"], "fees": fee.total + p["fee"],
                               "pnl": pnl, "days": (day - p["day"]).days, "buy_rank": p["rank"], "sell_rank": order.index(s) + 1})
            target = (cash + sum(p["qty"] * (price[s] if price[s] > 0 else cl[i - 1, col[s]])
                                 for s, p in held.items())) / slots
            for s in buys:
                if len(held) >= want:
                    break
                if s in held or not price[s] > 0:
                    continue
                qty = share_count(target, cash, price[s], mult)
                if not qty:
                    out["cash_short" if share_count(target, target, price[s], mult) else "too_dear"] += 1
                    continue
                cost = qty * price[s]
                fee = delivery_charges(cost, "buy", charges)
                cash -= cost + fee.total
                out["charges"] += fee.total
                out["turnover"] += cost
                out["buys"] += 1
                out["small_buys"] += cost < target / 2
                out["past_top"] += plan is None and order.index(s) >= slots
                held[s] = {"qty": qty, "cost": cost, "fee": fee.total, "deductible": fee.total - fee.stt, "day": day,
                           "rank": order.index(s) + 1}
            out["plan"][day] = (len(sells), len(held))
            out["holdings"][day] = set(held)
            out["held"] += len(held) / len(orders)
            out["off_plan"] += plan is not None and out["plan"][day] != plan[day]

        curve.append((cash + sum(p["qty"] * cl[i, col[s]] for s, p in held.items()), cash))

    last = dates[-1]
    still_held = [{"symbol": s, "bought": p["day"], "buy_price": p["cost"] / p["qty"], "last_price": cl[-1, col[s]],
                   "qty": p["qty"], "cost": p["cost"], "value": p["qty"] * cl[-1, col[s]], "fees": p["fee"]}
                  for s, p in held.items()]
    unsold = []
    for s, p in held.items():
        value = p["qty"] * cl[-1, col[s]]
        unsold.append((last, kind(p, last), gain(p, value, delivery_charges(value, "sell", charges))))
    if_sold = book.preview_fy(fy_of(last), unsold).tax
    due = book.settle_fy(fy_of(last)).tax
    curve[-1] = (curve[-1][0] - due, curve[-1][1] - due)
    out["tax"] += due
    out["tax_if_sold"] = max(if_sold - due, 0.0)
    return out | {"trades": trades, "closed": closed, "still_held": still_held, "curve": pd.DataFrame(curve, index=dates, columns=["equity", "cash"])}


def metrics(curve: pd.DataFrame, capital: float, trades: List[Tuple[float, int]]) -> dict:
    """Same formulas as PortfolioBacktester (6.5% risk-free, 252 days a year)."""
    eq = curve["equity"]
    excess = eq.pct_change().dropna() - (1.065 ** (1 / 252) - 1)
    sharpe = excess.mean() / excess.std() * 252 ** 0.5
    year_end = eq.groupby(eq.index.year).last()
    n = len(trades)
    return {"end": eq.iloc[-1], "cagr": ((eq.iloc[-1] / capital) ** (252 / len(eq)) - 1) * 100,
            "dd": (eq / eq.cummax() - 1).min() * 100, "sharpe": sharpe, "t": sharpe * YEARS ** 0.5,
            "win": sum(p > 0 for p, _ in trades) / n * 100 if n else np.nan, "per_year": n / YEARS,
            "hold": np.mean([d for _, d in trades]) if n else np.nan,
            "cash": (curve["cash"] / eq).mean() * 100, "min_cash": curve["cash"].min(),
            **{str(y): r * 100 for y, r in (year_end / year_end.shift(1, fill_value=capital) - 1).items()}}


def init() -> List[str]:
    global CFG, DFS, OPENS, CLOSES, ORDERS
    CFG = load_config(env_path=Path("no-such.env"))  # never read .env
    dfs = make_prod_bt(CFG, START, CFG.charges).load_universe_data()
    dfs = {s: d[d["dt"] <= END] for s, d in sorted(dfs.items())}
    dfs = {s: d for s, d in dfs.items() if len(d)}
    gap = {s: (d["open"] / d["close"].shift(1) - 1).abs().max() for s, d in dfs.items()}
    left_out = [s for s in dfs if gap[s] > JUMP]
    DFS = {s: d for s, d in dfs.items() if s not in left_out}
    closes, opens = (pd.DataFrame({s: d.set_index("dt")[c] for s, d in DFS.items()}).sort_index() for c in ("close", "open"))
    CLOSES, OPENS = closes.loc[START:].copy(), opens.loc[START:]
    CLOSES.iloc[0] = closes.ffill().loc[START:].iloc[0]  # keep the last known price at the start
    by_months = {months: {day: rank_stocks(closes, day, months) for day in refresh_dates(CLOSES.index)}
                 for months in set(LOOKBACKS.values())}
    ORDERS = {v: by_months[months] for v, months in LOOKBACKS.items()}
    return left_out


def costs(slippage: bool, dp: float):
    """Charges config. Slippage goes in as brokerage, less the GST added to brokerage: exactly 0.1% of each side."""
    slip = SLIPPAGE_PCT / (1 + CFG.charges.gst_pct / 100) if slippage else 0.0
    return dataclasses.replace(CFG.charges, dp_charge_per_sell=dp, brokerage_pct=CFG.charges.brokerage_pct + slip)


def run_production(capital: float, charges) -> dict:
    bt = make_prod_bt(CFG, START, charges)
    bt.end_date, bt.tax_cfg, bt.initial_capital = pd.Timestamp(END), CFG.tax, capital
    return bt.run(DFS)


def job(a: Tuple[str, str, float, bool, float, int]) -> dict:
    how, version, capital, slippage, dp, seed = a
    charges = costs(slippage, dp)
    if how == "Production":
        r = run_production(capital, charges)
        m = metrics(r["equity_df"], capital, [(t.pnl, t.holding_days) for t in r["closed_trades"]])
        assert np.allclose([m["end"], m["cagr"], m["dd"], m["sharpe"]],
                           [r["ending_equity"], r["cagr_pct"], r["max_drawdown_pct"], r["sharpe_ratio"]])
        extra = {"charges": r["total_charges"], "tax": r["total_tax"], "tax_if_sold": r["liquidation_tax_estimate"],
                 "turnover": r["buy_turnover"] + r["sell_turnover"]}
    else:
        rules = {"slots": SLOTS[version], "sell_below": SELL_BELOW[version]}
        r = simulate(OPENS, CLOSES, ORDERS[version], capital, charges, CFG.tax, **rules)
        if how == "Random":
            r = simulate(OPENS, CLOSES, ORDERS[version], capital, charges, CFG.tax, r["plan"], seed, **rules)
        m = metrics(r["curve"], capital, r["trades"])
        extra = {k: r[k] for k in ("charges", "tax", "tax_if_sold", "turnover", "buys", "small_buys", "past_top", "off_plan",
                                   "too_dear", "cash_short", "held")}
    slip_paid = extra.pop("turnover") * SLIPPAGE_PCT / 100 if slippage else 0.0
    extra["charges"] -= slip_paid
    return {"how": how, "capital": capital, "slippage": slippage, "dp": dp, "seed": seed, **m, **extra, "slip_paid": slip_paid}


def index_curve(capital: float) -> pd.DataFrame:
    """Nifty 500 bought at the first open and held: no costs, tax or dividends."""
    d = pd.read_csv(INDEX_CSV)
    d.index = pd.to_datetime(d["date"]).dt.tz_localize(None)
    d = d.loc[START:END]
    return pd.DataFrame({"equity": capital * d["close"] / d["open"].iloc[0], "cash": 0.0})


def index_row(capital: float) -> dict:
    return {"how": "Nifty 500", **metrics(index_curve(capital), capital, [])}


def average_shared(a: Dict[pd.Timestamp, set], b: Dict[pd.Timestamp, set]) -> float:
    """Average number of stocks both hold after a refresh."""
    return float(np.mean([len(a[day] & b[day]) for day in a]))


def print_shared(letter: str, capital: float) -> None:
    runs = [[simulate(OPENS, CLOSES, ORDERS[v], capital, costs(True, dp), CFG.tax, slots=SLOTS[v],
                      sell_below=SELL_BELOW[v])["holdings"] for v in ("A", letter)] for dp in DP]
    shared = [average_shared(a, b) for a, b in runs]
    a, b = runs[len(runs) // 2]
    years = pd.Series({day: len(a[day] & b[day]) for day in a}).groupby(lambda d: d.year).mean()
    print(f"Holdings shared by version A and version {letter} after each refresh, with slippage: {np.median(shared):.1f} on average "
          f"({min(shared):.1f} to {max(shared):.1f} across runs). Middle run by year: "
          + ", ".join(f"{y} {v:.1f}" for y, v in years.items()))


def verdict(df: pd.DataFrame, index_end: float, version: str) -> Dict[str, bool]:
    a, prod, rand = (df[df["how"] == h] for h in (version, "Production", "Random"))
    end = a["end"].median()
    beaten = (rand["end"] < end).mean()
    return {
        "ends above the Nifty 500": bool(end > index_end),
        "ends above production": bool(end > prod["end"].median()),
        f"beats at least 95% of random runs (beat {beaten:.0%})": bool(beaten >= 0.95),
        f"worst fall at most {MAX_DD_EXTRA:g} points deeper than production":
            bool(a["dd"].median() >= prod["dd"].median() - MAX_DD_EXTRA),
    }


def summary(df: pd.DataFrame, index: dict) -> Tuple[List[str], List[List[str]]]:
    """Headers and rows of the median (range) table."""
    pct, num = (lambda v: f"{v:.1f}%"), (lambda v: f"{v:.2f}")
    fields = [("Ending value", "end", rs), ("CAGR", "cagr", pct), ("Max drawdown", "dd", pct), ("Sharpe", "sharpe", num),
              ("t score", "t", num), ("Win rate", "win", pct), ("Trades per year", "per_year", "{:.0f}".format),
              ("Average holding (days)", "hold", "{:.0f}".format), ("Charges", "charges", rs), ("Slippage", "slip_paid", rs),
              ("Tax", "tax", rs), ("Average cash", "cash", pct), ("Lowest cash", "min_cash", rs),
              ("Extra tax if all sold at the end", "tax_if_sold", rs)]
    fields += [(str(y), str(y), pct) for y in range(int(START[:4]), int(END[:4]) + 1)]
    groups = dict(list(df.groupby("how", sort=False)))
    rows = [[label] + [f"{f(g[k].median())} ({f(g[k].min())} to {f(g[k].max())})" for g in groups.values()]
            + [f(index[k]) if pd.notna(index.get(k, np.nan)) else "-"] for label, k, f in fields]
    return ["Median (range)", *groups, "Nifty 500"], rows


def print_results(df: pd.DataFrame, index: dict, version: str) -> None:
    headers, rows = summary(df, index)
    print(tabulate(rows, headers=headers, tablefmt="github", disable_numparse=True))
    groups = dict(list(df.groupby("how", sort=False)))
    for name, g in groups.items():
        if "Version" in name:
            m = g[["buys", "small_buys", "past_top", "too_dear", "cash_short", "held"]].median()
            print(f"{name} (medians): {m['held']:.1f} stocks held after a refresh, {m['buys']:.0f} buys, "
                  f"{m['small_buys']:.0f} under half the target amount, {m['past_top']:.0f} past rank {SLOTS[name[-1]]}. "
                  f"Not bought: {m['too_dear']:.0f} times one share cost more than the amount per stock "
                  f"({m['too_dear'] / (m['buys'] + m['too_dear'] + m['cash_short']):.0%} of tries), "
                  f"{m['cash_short']:.0f} times cash had run out")
    if version != "Version A":
        a, b = groups["Version A"], groups[version]
        print(f"{version} minus version A (medians): " + ", ".join(
            f"{label} {rs(b[k].median() - a[k].median(), sign=True)}"
            for label, k in (("ending value", "end"), ("charges", "charges"), ("slippage", "slip_paid"), ("tax", "tax"))))
    rand = groups["Random"]
    print(f"Random refreshes that missed {version}'s counts: {rand['off_plan'].sum():.0f} of {len(rand) * len(ORDERS['A'])}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=tuple(SELL_BELOW), default="A")
    letter = ap.parse_args().version
    version = f"Version {letter}"
    left_out = init()
    print(f"{version}, {START} to {END}. Stocks used: {len(DFS)}. Left out of every version: {', '.join(left_out)}")
    print("Today's stock list is used, so every stock result looks better than reality (survivorship bias).")
    shown = [(f"Version {v}", v) for v in sorted({"A", letter})] + [("Production", letter)]
    capital = CFG.capital.total_capital
    capitals = (capital, LARGE_CAPITAL) if letter == "C" else (capital,)
    jobs = [(h, v, c, slip, dp, 0) for c in capitals for slip in (True, False) for h, v in shown for dp in DP]
    jobs += [("Random", letter, c, slip, DP[i % len(DP)], i) for c in capitals for slip in (True, False) for i in range(SEEDS)]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=1))
    Path("reports").mkdir(exist_ok=True)
    df.to_csv(f"reports/monthly_momentum_{letter}.csv", index=False)
    for c in capitals:
        for slip, label in ((True, f"After charges, tax and {SLIPPAGE_PCT}% slippage per side"), (False, "Without slippage")):
            print(f"\nStarting with {rs(c)}. {label}")
            print_results(df[(df["capital"] == c) & (df["slippage"] == slip)], index_row(c), version)
        if letter != "A":
            print_shared(letter, c)
    main_runs, index = df[(df["capital"] == capital) & df["slippage"]], index_row(capital)
    res = verdict(main_runs, index["end"], version)
    print("\n" + "\n".join(f"{'PASS' if ok else 'FAIL'}: {name}" for name, ok in res.items()))
    print(f"{version.upper()}: {'PASS' if all(res.values()) else 'FAIL'}")
    t = main_runs.loc[main_runs["how"] == version, "t"].median()
    print(f"t score {t:.2f} against {T_NEEDED}: {'clears it' if t >= T_NEEDED else 'could be luck'}")


if __name__ == "__main__":
    main()
