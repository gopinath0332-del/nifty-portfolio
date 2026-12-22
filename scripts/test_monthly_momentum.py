"""
scripts/test_monthly_momentum.py
================================
Research benchmark: a monthly momentum portfolio, separate from the live breakout strategy.

  venv/bin/python scripts/test_monthly_momentum.py --version A

Version A, rules and pass mark fixed before any run:
  - Refresh on the last Monday of each month, or the next trading day if that is a holiday.
  - Rank on closes up to the previous trading day: percentile of the 1, 3, 6 and 12-calendar-month
    returns, averaged equally. Stocks with under 12 months of prices are skipped.
  - At that day's open, sell holdings ranked 51st or worse. Then buy best rank first until 20 are
    held. Unheld top-20 names always cover the free slots, so a buy goes past rank 20 only when a
    better one could not be bought (one share too dear, or no candle that day), never past rank 50.
  - Amount per new stock: portfolio value at that open / 20, limited by cash. No resizing, stop,
    market filter or sector cap.
Compared with the Nifty 500, 100 random portfolios with version A's own monthly sales and holding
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
SLOTS, SELL_BELOW = 20, 50
LOOKBACK_MONTHS = (1, 3, 6, 12)
DP = np.linspace(15.00, 15.75, 7)  # tiny cost changes, to show how much one run depends on trade order
SEEDS = 100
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


def rank_stocks(closes: pd.DataFrame, refresh: pd.Timestamp) -> List[str]:
    """Eligible symbols, best first, from closes before `refresh` only."""
    past = closes.loc[closes.index < refresh].ffill()
    asof = past.index[-1]
    returns = pd.DataFrame({m: past.iloc[-1] / past.loc[:asof - pd.DateOffset(months=m)].iloc[-1] - 1
                            for m in LOOKBACK_MONTHS})
    score = returns.dropna(subset=[12]).rank(pct=True).mean(axis=1).round(12)  # so float noise cannot order ties
    return list(score.sort_index().sort_values(ascending=False, kind="stable").index)


def to_sell(held: List[str], order: List[str]) -> List[str]:
    """Holdings ranked worse than SELL_BELOW."""
    keep = set(order[:SELL_BELOW])
    return [s for s in held if s not in keep]


def share_count(target: float, cash: float, price: float, buy_mult: float) -> int:
    """Whole shares that fit in the amount per stock, charges included."""
    return max(int(min(target, cash) // (price * buy_mult)), 0)


def simulate(opens: pd.DataFrame, closes: pd.DataFrame, orders: Dict[pd.Timestamp, List[str]], capital: float,
             charges, tax_cfg, plan: Optional[Dict[pd.Timestamp, Tuple[int, int]]] = None, seed: int = 0) -> dict:
    """Version A, or random picks when `plan` gives (sales, holdings afterwards) for each refresh."""
    col = {s: i for i, s in enumerate(closes.columns)}
    dates, op, cl = closes.index, opens.to_numpy(), closes.ffill().to_numpy()
    rng, mult = np.random.default_rng(seed), buy_cost_multiplier(charges)
    book = CapitalGainsTaxBook(tax_cfg)
    cash, held, trades, curve = capital, {}, [], []
    out = {"charges": 0.0, "tax": 0.0, "turnover": 0.0, "plan": {}, "buys": 0, "small_buys": 0, "past_top": 0, "off_plan": 0}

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
                sells, buys, want = to_sell(can_trade, order), order[:SELL_BELOW], SLOTS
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
                trades.append((value - p["cost"] - fee.total - p["fee"], (day - p["day"]).days))
            target = (cash + sum(p["qty"] * (price[s] if price[s] > 0 else cl[i - 1, col[s]])
                                 for s, p in held.items())) / SLOTS
            for s in buys:
                if len(held) >= want:
                    break
                qty = share_count(target, cash, price[s], mult) if s not in held and price[s] > 0 else 0
                if not qty:
                    continue
                cost = qty * price[s]
                fee = delivery_charges(cost, "buy", charges)
                cash -= cost + fee.total
                out["charges"] += fee.total
                out["turnover"] += cost
                out["buys"] += 1
                out["small_buys"] += cost < target / 2
                out["past_top"] += plan is None and order.index(s) >= SLOTS
                held[s] = {"qty": qty, "cost": cost, "fee": fee.total, "deductible": fee.total - fee.stt, "day": day}
            out["plan"][day] = (len(sells), len(held))
            out["off_plan"] += plan is not None and out["plan"][day] != plan[day]

        curve.append((cash + sum(p["qty"] * cl[i, col[s]] for s, p in held.items()), cash))

    last = dates[-1]
    unsold = []
    for s, p in held.items():
        value = p["qty"] * cl[-1, col[s]]
        unsold.append((last, kind(p, last), gain(p, value, delivery_charges(value, "sell", charges))))
    if_sold = book.preview_fy(fy_of(last), unsold).tax
    due = book.settle_fy(fy_of(last)).tax
    curve[-1] = (curve[-1][0] - due, curve[-1][1] - due)
    out["tax"] += due
    out["tax_if_sold"] = max(if_sold - due, 0.0)
    return out | {"trades": trades, "curve": pd.DataFrame(curve, index=dates, columns=["equity", "cash"])}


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
    ORDERS = {day: rank_stocks(closes, day) for day in refresh_dates(CLOSES.index)}
    return left_out


def job(a: Tuple[str, bool, float, int]) -> dict:
    how, slippage, dp, seed = a
    # Slippage goes in as brokerage, less the GST added to brokerage: exactly 0.1% of each side
    slip = SLIPPAGE_PCT / (1 + CFG.charges.gst_pct / 100) if slippage else 0.0
    charges = dataclasses.replace(CFG.charges, dp_charge_per_sell=dp, brokerage_pct=CFG.charges.brokerage_pct + slip)
    capital = CFG.capital.total_capital
    if how == "Production":
        bt = make_prod_bt(CFG, START, charges)
        bt.end_date, bt.tax_cfg = pd.Timestamp(END), CFG.tax
        r = bt.run(DFS)
        m = metrics(r["equity_df"], capital, [(t.pnl, t.holding_days) for t in r["closed_trades"]])
        assert np.allclose([m["end"], m["cagr"], m["dd"], m["sharpe"]],
                           [r["ending_equity"], r["cagr_pct"], r["max_drawdown_pct"], r["sharpe_ratio"]])
        extra = {"charges": r["total_charges"], "tax": r["total_tax"], "tax_if_sold": r["liquidation_tax_estimate"],
                 "turnover": r["buy_turnover"] + r["sell_turnover"]}
    else:
        r = simulate(OPENS, CLOSES, ORDERS, capital, charges, CFG.tax)
        if how == "Random":
            r = simulate(OPENS, CLOSES, ORDERS, capital, charges, CFG.tax, r["plan"], seed)
        m = metrics(r["curve"], capital, r["trades"])
        extra = {k: r[k] for k in ("charges", "tax", "tax_if_sold", "turnover", "buys", "small_buys", "past_top", "off_plan")}
    slip_paid = extra.pop("turnover") * SLIPPAGE_PCT / 100 if slippage else 0.0
    extra["charges"] -= slip_paid
    return {"how": how, "slippage": slippage, "dp": dp, "seed": seed, **m, **extra, "slip_paid": slip_paid}


def index_row(capital: float) -> dict:
    """Bought at the first open and held: no costs, tax or dividends."""
    d = pd.read_csv(INDEX_CSV)
    d.index = pd.to_datetime(d["date"]).dt.tz_localize(None)
    d = d.loc[START:END]
    curve = pd.DataFrame({"equity": capital * d["close"] / d["open"].iloc[0], "cash": 0.0})
    return {"how": "Nifty 500", **metrics(curve, capital, [])}


def verdict(df: pd.DataFrame, index_end: float) -> Dict[str, bool]:
    a, prod, rand = (df[df["how"] == h] for h in ("Version A", "Production", "Random"))
    end = a["end"].median()
    beaten = (rand["end"] < end).mean()
    return {
        "ends above the Nifty 500": bool(end > index_end),
        "ends above production": bool(end > prod["end"].median()),
        f"beats at least 95% of random runs (beat {beaten:.0%})": bool(beaten >= 0.95),
        f"worst fall at most {MAX_DD_EXTRA:g} points deeper than production":
            bool(a["dd"].median() >= prod["dd"].median() - MAX_DD_EXTRA),
    }


def print_results(df: pd.DataFrame, index: dict) -> None:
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
    print(tabulate(rows, headers=["Median (range)", *groups, "Nifty 500"], tablefmt="github", disable_numparse=True))
    a, rand = groups["Version A"], groups["Random"]
    print(f"Version A buys (median run): {a['buys'].median():.0f}, under half the target amount: "
          f"{a['small_buys'].median():.0f}, past rank {SLOTS}: {a['past_top'].median():.0f}. "
          f"Random refreshes that missed version A's counts: {rand['off_plan'].sum():.0f} of {len(rand) * len(ORDERS)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=("A",), default="A")
    version = f"Version {ap.parse_args().version}"
    left_out = init()
    print(f"{version}, {START} to {END}. Stocks used: {len(DFS)}. Left out of every version: {', '.join(left_out)}")
    print("Today's stock list is used, so every stock result looks better than reality (survivorship bias).")
    jobs = [(h, slip, dp, 0) for slip in (True, False) for h in (version, "Production") for dp in DP]
    jobs += [("Random", slip, DP[i % len(DP)], i) for slip in (True, False) for i in range(SEEDS)]
    with get_context("spawn").Pool(8, initializer=init) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=1))
    Path("reports").mkdir(exist_ok=True)
    df.to_csv("reports/monthly_momentum_A.csv", index=False)
    index = index_row(CFG.capital.total_capital)
    for slip, label in ((True, f"After charges, tax and {SLIPPAGE_PCT}% slippage per side"), (False, "Without slippage")):
        print(f"\n{label}")
        print_results(df[df["slippage"] == slip], index)
    main_runs = df[df["slippage"]]
    res = verdict(main_runs, index["end"])
    print("\n" + "\n".join(f"{'PASS' if ok else 'FAIL'}: {name}" for name, ok in res.items()))
    print(f"{version.upper()}: {'PASS' if all(res.values()) else 'FAIL'}")
    t = main_runs.loc[main_runs["how"] == version, "t"].median()
    print(f"t score {t:.2f} against {T_NEEDED}: {'clears it' if t >= T_NEEDED else 'could be luck'}")


if __name__ == "__main__":
    main()
