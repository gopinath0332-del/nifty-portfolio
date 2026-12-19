"""
scripts/test_earnings_reaction.py
=================================
Event study (not a portfolio backtest): do stocks that jump on quarterly results keep beating
the Nifty 500 afterwards?

All choices below were fixed before the first run:
  - Event: NSE board meeting for "Financial Results". Meetings of one stock <= 21 days apart are the
    same quarter's results (rescheduled / re-notified); the meeting in the latest notice is kept.
  - Surprise: stock minus Nifty 500, last close before the meeting day -> close of the first trading
    day after it (the "reaction day").
  - Buy: open of the trading day after the reaction day. Exit: close of the Nth trading day held.
  - Rank: surprise vs. events whose reaction day fell in the 90 calendar days BEFORE this one.
  - (a) every event; (b) the first production entry signal (backtest.py Step C, no slot/sector limits)
    1-60 trading days after results. Reaction day = day 1, its surprise is known at that close.
  - Season = calendar quarter of the meeting. Gap = average over seasons of (top fifth minus all
    events); t uses those season gaps, so one busy week is not counted as hundreds of proofs.
  - Charges: the top fifth pays a Zerodha round trip, the all-events average does not (charging both
    would cancel out).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from tabulate import tabulate

from scripts.test_event_blackout import load_events
from scripts.test_turtle_classic import make_prod_bt
from src.charges import delivery_charges
from src.config import load_config
from src.formatting import rs

MEETINGS_CSV = "../backtest-data/stocks-nse/events/corporate-board-meetings.csv"
INDEX_CSV = "../backtest-data/index-india/NIFTY500_INDEX.csv"
MAIN, HOLDS = 45, (20, 45, 60)
SAME_QUARTER_DAYS = 21
RANK_DAYS, MIN_POOL = 90, 50
SIGNAL_DAYS = 60
MIN_SEASON, MIN_SEASON_TOP = 20, 5
PASS_GAP, PASS_T = 1.0, 1.96
# False jumps listed in ../backtest-data/README.md ("Known gaps")
BAD_JUMPS = {
    "NMDC": "2022-10-27", "VEDL": "2026-04-30", "SCI": "2023-03-31", "HEGAM": "2026-09-07",
    "SIEMENS": "2025-04-07", "TATACHEM": "2020-03-04",
}


def merge_meetings(notices: pd.DataFrame) -> pd.DataFrame:
    """One row per stock and quarter from (symbol, meeting, broadcast): the latest notice wins."""
    n = notices.sort_values(["symbol", "meeting"])
    n = n.assign(group=(n.groupby("symbol")["meeting"].diff().dt.days.fillna(999) > SAME_QUARTER_DAYS).cumsum())
    return n.sort_values("broadcast").groupby("group").last().reset_index(drop=True)


def load_meetings(symbols: Set[str]) -> Tuple[pd.DataFrame, int]:
    """Merged results meetings, plus the number of meeting dates before merging."""
    # load_events returns meeting + 1 calendar day: undo that here
    ev = pd.DataFrame(load_events("results", symbols), columns=["symbol", "meeting"])
    ev["meeting"] -= pd.Timedelta(days=1)
    raw = pd.read_csv(MEETINGS_CSV, encoding="utf-8-sig")
    raw.columns = [c.strip() for c in raw.columns]
    raw = raw[raw["PURPOSE"].str.contains("financial results", case=False, na=False)]
    notices = pd.DataFrame({
        "symbol": raw["SYMBOL"],
        "meeting": pd.to_datetime(raw["MEETING DATE"], format="%d-%b-%Y", errors="coerce"),
        "broadcast": pd.to_datetime(raw["BROADCAST DATE/TIME"], format="%d-%b-%Y %H:%M:%S"),
    })
    return merge_meetings(ev.merge(notices, on=["symbol", "meeting"])), len(ev)


def event_days(dates: pd.DatetimeIndex, meeting: pd.Timestamp) -> Tuple[int, int]:
    """(last trading day before the meeting day, first trading day after it) as positions in `dates`."""
    return int(dates.searchsorted(meeting)) - 1, int(dates.searchsorted(meeting, side="right"))


def rank_fifths(days: pd.Series, surprise: pd.Series) -> pd.Series:
    """Fifth (1-5) of each surprise among events whose reaction day was in the previous 90 days."""
    out = []
    for day, s in zip(days, surprise):
        pool = surprise[(days < day) & (days >= day - pd.Timedelta(days=RANK_DAYS))]
        out.append(min(int((pool < s).mean() * 5), 4) + 1 if len(pool) >= MIN_POOL else np.nan)
    return pd.Series(out, index=days.index)


def hits_bad_jump(symbol: str, after: pd.Timestamp, until: pd.Timestamp) -> bool:
    return symbol in BAD_JUMPS and after < pd.Timestamp(BAD_JUMPS[symbol]) <= until


def excess_return(symbol: str, px: pd.DataFrame, idx: pd.DataFrame, entry: int, hold: int) -> Optional[float]:
    """Stock minus Nifty 500 in %, entry-day open to the close of the `hold`-th day. None = no full window."""
    last = entry + hold - 1
    if last >= len(idx):
        return None
    ret = px["close"].iloc[last] / px["open"].iloc[entry] - idx["close"].iloc[last] / idx["open"].iloc[entry]
    return None if np.isnan(ret) else float(ret * 100)


def production_signals(df: pd.DataFrame, bt, bullish: pd.Series) -> np.ndarray:
    """Vectorised copy of the Step C entry test in PortfolioBacktester.run()."""
    hi = df[f"high_{bt.entry_len}_prev"]
    ok = (df["close"] > hi) & (hi > 0) & (df["dist_52w_high_pct"] >= -bt.within_52w_pct) & bullish
    ok &= (df["close"] >= bt.min_stock_price) & (df["vol_sma_20"] >= bt.min_avg_volume)
    if bt.max_stock_price is not None:
        ok &= df["close"] <= bt.max_stock_price
    if bt.use_stage_2:
        ok &= df["is_stage_2"].eq(True)
    return ok.to_numpy()


def season_gaps(df: pd.DataFrame, col: str, cost: float) -> pd.Series:
    """Per season: top-fifth average after charges minus the all-events average. Thin seasons are dropped."""
    gaps = {}
    for season, g in df.dropna(subset=[col]).groupby("season"):
        top = g.loc[g["fifth"] == 5, col]
        if len(g) >= MIN_SEASON and len(top) >= MIN_SEASON_TOP:
            gaps[season] = top.mean() - cost - g[col].mean()
    return pd.Series(gaps, dtype=float)


def t_stat(x: pd.Series) -> float:
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 else float("nan")


def report(name: str, df: pd.DataFrame, cost: float) -> pd.Series:
    """Print one sample's tables; return its season gaps for the main holding period."""
    print(f"\n=== {name} ===")
    rows: List[dict] = []
    for label, g in [("All", df)] + [(f"Fifth {q}", df[df["fifth"] == q]) for q in range(1, 6)]:
        row = {"Group": label + {"Fifth 1": " (worst)", "Fifth 5": " (best)"}.get(label, ""),
               "Avg surprise": f"{g['surprise'].mean():+.2f}%"}
        for h in HOLDS:
            x = g[f"r{h}"].dropna()
            row |= {f"{h}d n": len(x), f"{h}d avg": f"{x.mean():+.2f}%", f"{h}d median": f"{x.median():+.2f}%"}
        rows.append(row)
    print("Return minus Nifty 500, before charges, every event weighted equally:")
    print(tabulate(rows, headers="keys", tablefmt="github"))

    rows = []
    for h in HOLDS:
        g = df.dropna(subset=[f"r{h}"])
        gaps = season_gaps(df, f"r{h}", cost)
        pooled = g.loc[g["fifth"] == 5, f"r{h}"].mean() - cost - g[f"r{h}"].mean()
        rows.append({"Hold": f"{h}d" + (" (main)" if h == MAIN else ""), "Seasons": len(gaps),
                     "Gap avg": f"{gaps.mean():+.2f}pp", "Gap median": f"{gaps.median():+.2f}pp",
                     "t": f"{t_stat(gaps):.2f}", "Seasons > 0": int((gaps > 0).sum()),
                     "Gap, events pooled": f"{pooled:+.2f}pp"})
    print("\nTop fifth after charges minus all events, by results season:")
    print(tabulate(rows, headers="keys", tablefmt="github"))
    main_gaps = season_gaps(df, f"r{MAIN}", cost)
    print(f"{MAIN}d gap per season: " + ", ".join(f"{s} {v:+.1f}" for s, v in main_gaps.items()))
    return main_gaps


def verdict(gap_a: float, t_a: float, gap_b: float) -> str:
    """'COULD BE LUCK' only when the t-value is the single thing missing."""
    if not (gap_a >= PASS_GAP and gap_b > 0):
        return "FAIL"
    return "PASS" if t_a >= PASS_T else "COULD BE LUCK"


def main() -> None:
    cfg = load_config()
    bt = make_prod_bt(cfg, "2024-01-01", cfg.charges)
    stocks = bt.load_universe_data()
    idx = pd.read_csv(INDEX_CSV)
    idx.index = pd.to_datetime(idx["date"]).dt.tz_localize(None)
    idx = idx.sort_index()
    cal = idx.index
    bullish = idx["close"] >= idx["close"].ewm(span=bt.index_ema_len, adjust=False).mean()
    # One row per index trading day, so a position means the same day for every stock
    px: Dict[str, pd.DataFrame] = {s: d.set_index("dt").reindex(cal) for s, d in stocks.items()}

    slot = cfg.capital.total_capital / bt.max_positions
    cost = sum(delivery_charges(slot, side, cfg.charges).total for side in ("buy", "sell")) / slot * 100

    meetings, n_raw = load_meetings(set(stocks))
    events, no_price, bad = [], 0, []
    for m in meetings.itertuples(index=False):
        pre, react = event_days(cal, m.meeting)
        if react >= len(cal):
            no_price += 1
            continue
        p = px[m.symbol]["close"]
        surprise = (p.iloc[react] / p.iloc[pre] - idx["close"].iloc[react] / idx["close"].iloc[pre]) * 100
        if np.isnan(surprise):
            no_price += 1
        elif hits_bad_jump(m.symbol, cal[pre], cal[react]):
            bad.append(f"{m.symbol} {m.meeting.date()}")
        else:
            events.append({"symbol": m.symbol, "season": str(m.meeting.to_period("Q")), "react": react,
                           "day": cal[react], "surprise": surprise})
    ev = pd.DataFrame(events).sort_values(["day", "symbol"]).reset_index(drop=True)
    ev["fifth"] = rank_fifths(ev["day"], ev["surprise"])
    ranked = ev.dropna(subset=["fifth"])

    print(f"Nifty 500 stocks with prices: {len(stocks)}. Prices to {cal[-1].date()}.")
    print(f"Results meeting dates: {n_raw}; after merging duplicates: {len(meetings)}.")
    print(f"Dropped: {no_price} with no price around the meeting, {len(bad)} with a known bad jump in the surprise {bad}, "
          f"{len(ev) - len(ranked)} with fewer than {MIN_POOL} earlier events to rank against. Ranked: {len(ranked)}.")
    print(f"Round-trip delivery charges on a {rs(slot)} position: {cost:.2f}%.")

    def add_returns(df: pd.DataFrame, label: str) -> pd.DataFrame:
        df = df.copy()
        for h in HOLDS:
            vals, short, jumps = [], 0, []
            for sym, entry in zip(df["symbol"], df["entry"]):
                r = excess_return(sym, px[sym], idx, entry, h)
                if r is None:
                    short += 1
                elif hits_bad_jump(sym, cal[entry - 1], cal[entry + h - 1]):
                    jumps.append(sym)
                    r = None
                vals.append(np.nan if r is None else r)
            df[f"r{h}"] = vals
            print(f"  {label}, {h}d: {len(df)} events, dropped {short} without a full window, "
                  f"{len(jumps)} with a known bad jump {jumps}")
        return df

    print("\nHolding windows:")
    all_events = add_returns(ranked.assign(entry=ranked["react"] + 1), "(a)")

    rows = []
    for sym, g in ranked.groupby("symbol"):
        sig = np.flatnonzero(production_signals(px[sym], bt, bullish))
        # Next event's reaction day ends this event's window (unranked events are only the oldest ones)
        ends = list(g["react"].iloc[1:]) + [len(cal)]
        for e, nxt in zip(g.to_dict("records"), ends):
            hit = sig[(sig >= e["react"]) & (sig < min(e["react"] + SIGNAL_DAYS, nxt))]
            if len(hit):
                rows.append(e | {"entry": int(hit[0]) + 1})
    signals = add_returns(pd.DataFrame(rows), "(b)")

    gaps_a = report("(a) All results events", all_events, cost)
    gaps_b = report("(b) First production entry signal 1-60 trading days after results", signals, cost)

    t_a = t_stat(gaps_a)
    print(f"\nPASS MARK ({MAIN}d): (a) gap >= {PASS_GAP}pp -> {gaps_a.mean():+.2f}pp; t >= {PASS_T} -> {t_a:.2f} "
          f"over {len(gaps_a)} seasons; (b) gap > 0 -> {gaps_b.mean():+.2f}pp")
    print(f"VERDICT: {verdict(gaps_a.mean(), t_a, gaps_b.mean())}")
    print("Survivorship bias: the universe is today's Nifty 500, so stocks that crashed out are missing.")


if __name__ == "__main__":
    main()
