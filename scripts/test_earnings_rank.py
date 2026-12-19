"""
scripts/test_earnings_rank.py
=============================
Research benchmark: when breakouts exceed free slots, buy stocks with improving quarterly profit
first. Ranking hook, 7-run ensemble and random control follow ../Research/momentum_rank_check.py.

  hook      current ranking through the hook must give exactly production's trades (no profit data needed)
  coverage  signals with a valid score, and how often the new ranking changes what gets bought
  build     2020-2024: production (7 runs), earnings-first (7), random (21)
  check     2025 - 2026-12-11, allowed once and only after build passes

Rules and pass mark were fixed before any run:
  - Score = yearly change in quarterly net profit / standard deviation of the previous 8 yearly
    changes (current one excluded, at least 6 needed). One basis per stock, the one with more
    quarters (consolidated on a tie). First filing of a quarter only; later revisions are ignored.
  - Published after 15:30 counts from the next trading day. Valid 60 trading days, or until the
    stock's next results.
  - Valid score above 0 ranks first; Breakout % x RVOL within each group. Nothing is blocked.
  - After charges, tax and 0.1% slippage per side.

Needs PROFITS_CSV with columns: symbol, quarter_end (YYYY-MM-DD), published (YYYY-MM-DD HH:MM),
basis (consolidated / standalone), net_profit. Scores from January 2020 need quarters from mid-2017.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
from multiprocessing import get_context
from pathlib import Path
from statistics import NormalDist
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts.test_earnings_reaction import INDEX_CSV, production_signals
from scripts.test_turtle_classic import make_prod_bt
from src.config import load_config
from src.formatting import rs

PROFITS_CSV = Path("../backtest-data/stocks-nse/results/quarterly-net-profit.csv")
RESULTS = "reports/earnings_rank_{}.csv"
PERIODS = {"build": ("2020-01-01", "2024-12-31"), "check": ("2025-01-01", "2026-12-11")}
DP = np.linspace(15.00, 15.75, 7)  # tiny cost changes, to show how much one run depends on trade order
JUMP = 0.20  # leave out stocks with a larger opening gap: mostly demergers and bad data
SLIPPAGE_PCT = 0.1
VALID_DAYS = 60
MIN_CHANGED = 30
MAX_DD_EXTRA = 3.0
RANKINGS_TRIED = 4  # Breakout % x RVOL, ProGo-weighted, 12-month momentum, earnings-first

CFG = DFS = SCORES = None


def surprise_scores(profits: pd.DataFrame) -> pd.DataFrame:
    """(symbol, published, score) per quarter; score is NaN when history is too short."""
    p = profits.dropna(subset=["published", "net_profit"]).sort_values("published")
    p = p.assign(quarter=p["quarter_end"].dt.to_period("Q")).drop_duplicates(["symbol", "basis", "quarter"])
    out = []
    for sym, g in p.groupby("symbol"):
        counts = g["basis"].value_counts()
        basis = min(counts[counts == counts.max()].index)  # "consolidated" sorts before "standalone"
        q = g[g["basis"] == basis].set_index("quarter").sort_index()
        q = q.reindex(pd.period_range(q.index[0], q.index[-1], freq="Q"))  # keep missing quarters as gaps
        change = q["net_profit"] - q["net_profit"].shift(4)
        dev = change.shift(1).rolling(8, min_periods=6).std()
        out.append(pd.DataFrame({
            "symbol": sym,
            "published": q["published"].cummax(),  # a late older quarter delays every score that uses it
            "score": (change / dev.where(dev > 0)),
        })[q["net_profit"].notna()])
    return pd.concat(out, ignore_index=True)


def first_day(dates: pd.DatetimeIndex, published: pd.Timestamp) -> int:
    """Position of the first trading day whose close may use these results."""
    after_close = published.time() > pd.Timestamp("15:30").time()
    return int(dates.searchsorted(published.normalize(), side="right" if after_close else "left"))


def daily_scores(dates: pd.DatetimeIndex, results: pd.DataFrame) -> np.ndarray:
    """Score known at each close, NaN when there is none or it is over VALID_DAYS old."""
    out = np.full(len(dates), np.nan)
    for r in results.sort_values("published", kind="stable").itertuples(index=False):
        i = first_day(dates, r.published)
        out[i:] = np.nan  # new results replace the old score even when they have no score of their own
        out[i:i + VALID_DAYS] = r.score
    return out


def rank_value(df: pd.DataFrame, how: str, score: np.ndarray, rng) -> pd.Series:
    """Number the candidates are sorted by, highest first."""
    prev = df["high_50_prev"]
    current = (df["close"] - prev) / prev * 100 * df["rvol"].clip(lower=0.1)
    if how == "random":
        return pd.Series(rng.random(len(df)) + 1, df.index)
    return current + 1e9 * (score > 0) if how == "earnings" else current


def ranked(dfs: Dict[str, pd.DataFrame], how: str, seed: int = 0) -> Dict[str, pd.DataFrame]:
    """The engine scores breakout % x rvol, so set rvol to make that product the value we want."""
    if how == "production":
        return dfs
    rng, out = np.random.default_rng(seed), {}
    for sym in sorted(dfs):
        df = dfs[sym]
        prev = df["high_50_prev"]
        breakout = (df["close"] - prev) / prev * 100
        ok = breakout > 0
        want = rank_value(df, how, SCORES[sym] if how == "earnings" else np.nan, rng)
        assert want[ok & df["is_stage_2"]].notna().all(), sym
        # x 1e6 keeps rvol above the engine's 0.1 floor
        out[sym] = df.assign(rvol=np.where(ok, want * 1e6 / breakout.where(ok), 1.0))
    return out


def init(need_scores: bool) -> List[str]:
    global CFG, DFS, SCORES
    CFG = load_config(env_path=Path("no-such.env"))  # never read .env
    dfs = make_prod_bt(CFG, "2020-01-01", CFG.charges).load_universe_data()
    gap = {s: (d["open"] / d["close"].shift(1) - 1).abs().max() for s, d in dfs.items()}
    DFS = {s: dfs[s] for s in sorted(dfs) if gap[s] <= JUMP}
    if need_scores:
        s = surprise_scores(pd.read_csv(PROFITS_CSV, parse_dates=["quarter_end", "published"]))
        SCORES = {sym: daily_scores(pd.DatetimeIndex(d["dt"]), s[s["symbol"] == sym]) for sym, d in DFS.items()}
    return sorted(set(dfs) - set(DFS))


def make_bt(period: str, dp: float):
    start, end = PERIODS[period]
    ch = CFG.charges
    # Slippage goes in as brokerage, less the GST the engine adds to brokerage: exactly 0.1% of each side
    slip = SLIPPAGE_PCT / (1 + ch.gst_pct / 100)
    bt = make_prod_bt(CFG, start, dataclasses.replace(ch, dp_charge_per_sell=dp, brokerage_pct=ch.brokerage_pct + slip))
    bt.end_date, bt.tax_cfg = pd.Timestamp(end), CFG.tax
    return bt


def job(a: Tuple[str, str, float, int]) -> dict:
    period, how, dp, seed = a
    r = make_bt(period, dp).run(ranked(DFS, how, seed))
    years = (pd.Timestamp(PERIODS[period][1]) - pd.Timestamp(PERIODS[period][0])).days / 365.25
    return {"how": how, "dp": dp, "seed": seed, "end": r["ending_equity"], "cagr": r["cagr_pct"],
            "dd": r["max_drawdown_pct"], "pf": r["profit_factor"], "win": r["win_rate"],
            "trades": r["total_trades"], "hold": r["avg_holding_days"], "t": r["sharpe_ratio"] * years ** 0.5}


def pick(order: List[str], k: int, held: List[str], sector: Dict[str, str], cap: int) -> List[str]:
    """First k names in `order` that fit the sector cap, as the engine fills them."""
    got: List[str] = []
    for s in order:
        if len(got) == k:
            break
        if cap <= 0 or sum(sector.get(h, "Unknown") == sector.get(s, "Unknown") for h in held + got) < cap:
            got.append(s)
    return got


def replay(period: str, use_scores: bool) -> dict:
    """Walk production's own book: signals, days with a choice, and buys the new order would swap.

    Each day starts from production's real holdings, so later knock-on trades are not counted.
    shortcut: ignores that cash may not stretch to the swapped-in stock, fine for a strength check.
    """
    bt = make_bt(period, CFG.charges.dp_charge_per_sell)
    r = bt.run(DFS)
    book = [(t.symbol, pd.Timestamp(t.entry_date), pd.Timestamp(t.exit_date)) for t in r["closed_trades"]]
    book += [(s, pd.Timestamp(p["entry_date"]), pd.Timestamp.max) for s, p in r["open_positions"].items()]
    idx = pd.read_csv(INDEX_CSV)
    idx.index = pd.to_datetime(idx["date"]).dt.tz_localize(None)
    bull = idx["close"] >= idx["close"].ewm(span=bt.index_ema_len, adjust=False).mean()
    signals: Dict[pd.Timestamp, list] = {}
    for sym, df in DFS.items():
        value = rank_value(df, "production", np.nan, None)
        sig = production_signals(df, bt, df["dt"].map(bull).fillna(True).astype(bool))
        for i in np.flatnonzero(sig):
            signals.setdefault(df["dt"].iloc[i], []).append((sym, value.iloc[i], SCORES[sym][i] if use_scores else np.nan))
    days = [d for d in idx.index if bt.start_date <= d <= bt.end_date]
    out = {"signals": 0, "valid": 0, "positive": 0, "buys": 0, "choice_days": 0, "choice_buys": 0,
           "changed_days": 0, "changed_buys": 0, "mismatch_days": 0}
    for day, fill in zip(days, days[1:]):
        owned = {s for s, a, b in book if a <= day < b}
        cands = [c for c in signals.get(day, []) if c[0] not in owned]
        bought = {s for s, a, _ in book if a == fill}
        out["signals"] += len(cands)
        out["valid"] += sum(not np.isnan(c[2]) for c in cands)
        out["positive"] += sum(c[2] > 0 for c in cands)
        out["buys"] += len(bought)
        if not bought or len(cands) <= len(bought):
            continue
        held = [s for s, a, b in book if a < fill < b]
        old_order = sorted(cands, key=lambda c: -c[1])
        new_order = sorted(old_order, key=lambda c: not c[2] > 0)  # stable: keeps the old order inside each group
        old, new = (pick([c[0] for c in o], len(bought), held, bt.symbol_industry_map, bt.max_per_sector)
                    for o in (old_order, new_order))
        swapped = len(set(new) - set(old))
        out["choice_days"] += 1
        out["choice_buys"] += len(bought)
        out["mismatch_days"] += set(old) != bought
        out["changed_days"] += swapped > 0
        out["changed_buys"] += swapped
    return out


def passes(df: pd.DataFrame, period: str) -> Dict[str, bool]:
    prod, earn, rand = (df[df["how"] == h] for h in ("production", "earnings", "random"))
    bar = prod["end"].max() if period == "build" else prod["end"].median()
    return {
        f"median above production's {'best run' if period == 'build' else 'median'}": bool(earn["end"].median() > bar),
        "worst fall (median) at most 3 points deeper": bool(earn["dd"].median() >= prod["dd"].median() - MAX_DD_EXTRA),
        "better than the random median": bool(earn["end"].median() > rand["end"].median()),
    }


def run_period(period: str) -> None:
    jobs = [(period, h, dp, 0) for h in ("production", "earnings") for dp in DP]
    jobs += [(period, "random", DP[i % 7], i) for i in range(21)]
    with get_context("spawn").Pool(8, initializer=init, initargs=(True,)) as pool:
        df = pd.DataFrame(pool.map(job, jobs, chunksize=1))
    Path("reports").mkdir(exist_ok=True)
    df.to_csv(RESULTS.format(period), index=False)
    rows = []
    for how, g in df.groupby("how", sort=False):
        span = lambda c, f: f"{g[c].median():{f}} ({g[c].min():{f}} to {g[c].max():{f}})"  # noqa: E731
        rows.append({"Ranking": how, "Runs": len(g),
                     "Final value": f"{rs(g['end'].median())} ({rs(g['end'].min())} to {rs(g['end'].max())})",
                     "CAGR %": span("cagr", ".1f"), "Max DD %": span("dd", ".1f"), "PF": span("pf", ".2f"),
                     "Win %": span("win", ".0f"), "Trades": span("trades", ".0f"),
                     "Avg hold": span("hold", ".0f"), "t": span("t", ".2f")})
    print(tabulate(rows, headers="keys", tablefmt="github"))
    bar = NormalDist().inv_cdf(1 - 0.05 / RANKINGS_TRIED / 2)
    print(f"t needed after {RANKINGS_TRIED} rankings tried (Bonferroni): {bar:.2f}")
    res = passes(df, period)
    print("\n".join(f"{'PASS' if ok else 'FAIL'}: {name}" for name, ok in res.items()))
    print(f"{period.upper()}: {'PASS' if all(res.values()) else 'FAIL'}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("hook", "coverage", "build", "check"))
    step = ap.parse_args().step
    has_data = PROFITS_CSV.exists()
    if step != "hook" and not has_data:
        sys.exit(f"Missing {PROFITS_CSV}: see the columns in this script's docstring.")
    if step == "check":
        build = Path(RESULTS.format("build"))
        if not build.exists() or not all(passes(pd.read_csv(build), "build").values()):
            sys.exit("Build has not passed, so the check period stays closed.")
        if Path(RESULTS.format("check")).exists():
            sys.exit("The check period was already run once.")
    if step in ("build", "check"):
        if step == "build":
            init(True)
            changed = replay("build", True)["changed_buys"]
            if changed < MIN_CHANGED:
                sys.exit(f"Too weak: the new ranking changes only {changed} buys in 2020-2024 (need {MIN_CHANGED}).")
        run_period(step)
        return

    left_out = init(step == "coverage")
    print(f"Stocks used: {len(DFS)}. Left out of every version: {', '.join(left_out)}")
    if step == "hook":
        a, b = (make_bt("build", CFG.charges.dp_charge_per_sell).run(ranked(DFS, h)) for h in ("production", "same"))
        assert a["closed_trades"] == b["closed_trades"] and a["open_positions"] == b["open_positions"]
        assert a["ending_equity"] == b["ending_equity"]
        print(f"OK: {len(a['closed_trades'])} identical trades and final value through the hook: {rs(a['ending_equity'])}")
    for period in PERIODS if step == "coverage" else ("build",):
        print(period, replay(period, step == "coverage"))


if __name__ == "__main__":
    main()
