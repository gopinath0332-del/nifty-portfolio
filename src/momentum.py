"""
src/momentum.py
===============
Monthly momentum (version X of the research): own the 20 strongest stocks of momentum.universe_csvs, check once a month.
Rules: doc/MONTHLY_MOMENTUM_RULES.md. The ranking and sizing functions are shared with scripts/test_monthly_momentum.py.

This module only works out a list of trades. It never places an order.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.charges import buy_cost_multiplier, delivery_charges
from src.config import BASE_DIR, AppConfig, ChargesConfig
from src.formatting import rs
from src.market_data import MarketDataFetcher
from src.universe import StockInfo

logger = logging.getLogger(__name__)

MONTHS = (3, 6, 9, 12)  # returns added together
VOLATILITY_MONTHS = 4  # daily returns whose standard deviation divides that sum
MAX_GAP = 0.20  # a larger opening gap is mostly a demerger or bad data
HISTORY_DAYS = 450  # 12 months plus room for holidays; the breakout scan's 365 days is too short
MIN_FRESH = 0.95  # share of the stocks that must have an up-to-date price
CLOSE_READY = "15:45"
TURNOVER_DAYS = 126  # trading days of the median traded value; a stock needs at least half of them


@dataclass
class RebalanceTrade:
    symbol: str
    quantity: int
    price: float
    rank: Optional[int]  # None = not ranked


@dataclass
class Rebalance:
    trade_date: str  # planned day; the next trading day if that is a holiday
    price_date: str
    ranked: int
    sells: List[RebalanceTrade] = field(default_factory=list)
    buys: List[RebalanceTrade] = field(default_factory=list)
    kept: Dict[str, int] = field(default_factory=dict)  # shares left after the sales
    no_price: List[str] = field(default_factory=list)
    start_over: bool = False
    skipped: List[RebalanceTrade] = field(default_factory=list)  # ranked above the last purchase, but one share cost too much or the purchase was too small
    amount: float = 0.0  # portfolio value / slots, before charges
    gapped: List[str] = field(default_factory=list)  # left out of the ranking for a large opening gap
    thin: List[str] = field(default_factory=list)  # would have been in the top ranks, but trade too little
    warnings: List[str] = field(default_factory=list)  # stock lists that could not be refreshed
    min_purchase: float = 0.0  # smallest purchase of a new stock, in rupees
    empty: int = 0  # places that stay empty until the next check

    def skipped_why(self) -> str:
        small = f", or the purchase would be below {rs(self.min_purchase)}" if self.min_purchase else ""
        return f"Skipped, one share costs more than the money for it (about {rs(self.amount)} per stock){small}"

    def empty_why(self) -> str:
        least = f"a purchase of at least {rs(self.min_purchase)}" if self.min_purchase else "another purchase"
        return f"{self.empty} place{'s' if self.empty > 1 else ''} left empty: not enough money for {least}. It waits for the next check."


def rebalance_date(month: date, day: int) -> date:
    """Day `day` of the month, or the Monday after it when that is a weekend. Market holidays are not known here."""
    wanted = month.replace(day=day)
    return wanted + timedelta(days=7 - wanted.weekday() if wanted.weekday() > 4 else 0)


def list_is_due(today: date, day: int) -> bool:
    """The two weekdays before the check. The first covers a holiday on the second, when there is no Kite login."""
    return pd.Timestamp(today) in pd.bdate_range(end=rebalance_date(today, day), periods=3)[:2]


def rank_stocks(closes: pd.DataFrame, refresh: pd.Timestamp, months: Tuple[int, ...] = (1, 3, 6, 12)) -> List[str]:
    """Research only: the ranking of version L and earlier. Symbols with 12 months of prices, best first, from closes before `refresh` only."""
    past = closes.loc[closes.index < refresh].ffill()
    asof = past.index[-1]
    returns = pd.DataFrame({m: past.iloc[-1] / past.loc[:asof - pd.DateOffset(months=m)].iloc[-1] - 1
                            for m in {*months, 12}})
    score = returns.dropna(subset=[12])[list(months)].rank(pct=True).mean(axis=1).round(12)  # so float noise cannot order ties
    return list(score.sort_index().sort_values(ascending=False, kind="stable").index)


def volatility_scores(closes: pd.DataFrame, refresh: pd.Timestamp, months: Tuple[int, ...] = MONTHS,
                      divide: bool = True, volatility_months: int = VOLATILITY_MONTHS) -> pd.Series:
    """Sum of the returns over `months`, divided by the standard deviation of the last `volatility_months` of daily returns.

    From closes before `refresh` only, for stocks with 12 months of prices. A stock whose price never moved has no score.
    """
    raw = closes.loc[closes.index < refresh]
    past, asof = raw.ffill(), raw.index[-1]
    base = lambda m: past.loc[:asof - pd.DateOffset(months=m)].iloc[-1]
    score = sum(past.iloc[-1] / base(m) - 1 for m in months)
    volatility = raw.loc[raw.index > asof - pd.DateOffset(months=volatility_months)].pct_change(fill_method=None).std()
    usable = base(12).notna() & (volatility > 0)
    return (score / volatility if divide else score)[usable].round(12)


def rank_per_volatility(closes: pd.DataFrame, refresh: pd.Timestamp, months: Tuple[int, ...] = MONTHS, divide: bool = True,
                        volatility_months: int = VOLATILITY_MONTHS) -> List[str]:
    """Symbols by `volatility_scores`, best first."""
    score = volatility_scores(closes, refresh, months, divide, volatility_months)
    return list(score.sort_index().sort_values(ascending=False, kind="stable").index)


def to_sell(held: List[str], order: List[str], sell_below: int) -> List[str]:
    """Holdings ranked worse than `sell_below`."""
    keep = set(order[:sell_below])
    return [s for s in held if s not in keep]


def share_count(target: float, cash: float, price: float, buy_mult: float) -> int:
    """Whole shares that fit in the amount per stock, charges included."""
    return max(int(min(target, cash) // (price * buy_mult)), 0)


def smallest_purchase(min_purchase: float, target: float) -> float:
    """At most half of a normal purchase, so that a small portfolio can still buy."""
    return min(min_purchase, target / 2)


def plan_trades(order: List[str], prices: Dict[str, float], held: Dict[str, int], cash: float, charges: ChargesConfig,
                slots: int, sell_below: int, start_over: bool = False, min_purchase: float = 0.0) -> Tuple[Dict[str, int], Dict[str, int]]:
    """(sells, buys) as {symbol: shares}. Holdings without a price are left alone.

    start_over: the first check after the breakout strategy. Everything goes except stocks in the new list, and those
    are brought to the normal size, so nothing is sold and bought back.
    min_purchase: a new stock is not bought for less than this; the next rank is tried.
    """
    mult = buy_cost_multiplier(charges)
    tradable = [s for s in held if prices.get(s, 0) > 0]
    fee = lambda s, qty: delivery_charges(qty * prices[s], "sell", charges).total
    value = sum(held[s] * prices[s] for s in tradable)
    size = lambda s, target, money: share_count(target, money, prices[s], mult) if prices.get(s, 0) > 0 else 0

    if start_over:
        room = slots - (len(held) - len(tradable))
        target = (cash + value - sum(fee(s, held[s]) for s in tradable)) / slots
        goal: Dict[str, int] = {}
        for s in order[:sell_below]:
            if len(goal) < room and size(s, target, target):
                goal[s] = size(s, target, target)
        sells = {s: held[s] - goal.get(s, 0) for s in tradable if held[s] > goal.get(s, 0)}
        cash += sum(q * prices[s] - fee(s, q) for s, q in sells.items())
        wanted = {s: q - held.get(s, 0) for s, q in goal.items() if q > held.get(s, 0)}
    else:
        sells = {s: held[s] for s in to_sell(tradable, order, sell_below)}
        cash += sum(q * prices[s] - fee(s, q) for s, q in sells.items())
        target = (cash + value - sum(q * prices[s] for s, q in sells.items())) / slots
        wanted = {s: size(s, target, target) for s in order[:sell_below] if s not in held}

    least = smallest_purchase(min_purchase, target)
    buys: Dict[str, int] = {}
    left = len(set(held) - set(sells))
    for s, q in wanted.items():
        if not start_over and left + len(buys) >= slots:
            break
        q = min(q, size(s, float("inf"), cash))
        if q and (s in held or q * prices[s] >= least):
            buys[s] = q
            cash -= q * prices[s] * mult
    return sells, buys


def has_big_gap(candles: pd.DataFrame) -> bool:
    """An opening gap above 20% in the last 12 months."""
    gap = (candles["open"] / candles["close"].shift(1) - 1).abs()
    return bool((gap[candles.index > candles.index[-1] - pd.DateOffset(months=12)] > MAX_GAP).any())


def median_turnover(candles: Dict[str, pd.DataFrame]) -> pd.Series:
    """Median traded value of the last TURNOVER_DAYS trading days, in Rs crore a day. NaN for a stock without enough days."""
    traded = pd.DataFrame({s: d["close"] * d["volume"] for s, d in candles.items()}).sort_index().tail(TURNOVER_DAYS)
    return traded.median().where(traded.count() >= TURNOVER_DAYS // 2) / 1e7


def plain_symbol(symbol: str) -> str:
    """Zerodha may add the series to the name of a delivery-only stock (STLTECH-BE); the stock lists do not."""
    return symbol.removesuffix("-BE").removesuffix("-BZ")


def load_candles(config: AppConfig, kite, stocks: List[StockInfo], now: datetime) -> Tuple[Dict[str, pd.DataFrame], pd.Timestamp]:
    """Finished daily candles by symbol, and the date of the newest one (from the Nifty 500 index)."""
    fetcher = MarketDataFetcher(config, kite=kite)
    # Own folder: the breakout scan's shorter files would not be extended backwards.
    fetcher.cache_dir = BASE_DIR / config.files.cache_dir / "momentum_candles"
    fetcher.cache_dir.mkdir(parents=True, exist_ok=True)
    closed = now.strftime("%H:%M") >= CLOSE_READY

    def fetch(token: int, symbol: str) -> Optional[pd.DataFrame]:
        # During market hours today's candle is unfinished: do not save it, and drop it.
        df = fetcher.fetch_daily_candles(token, symbol, days=HISTORY_DAYS, use_cache=closed)
        if df is None or df.empty:
            return None
        df = df.set_index(pd.to_datetime(df["date"].astype(str).str[:10])).sort_index()
        df = df if closed else df[df.index < pd.Timestamp(now.date())]
        return df if len(df) else None

    index = fetch(config.market_regime.index_token, "NIFTY_500")
    if index is None:
        raise RuntimeError("No Nifty 500 index prices from Zerodha. No momentum list was made.")
    out = {s.symbol: fetch(s.instrument_token, s.symbol) for s in stocks if s.instrument_token}
    return {s: d for s, d in out.items() if d is not None}, index.index[-1]


def build_rebalance(config: AppConfig, candles: Dict[str, pd.DataFrame], price_date: pd.Timestamp, stock_count: int,
                    held: Dict[str, int], entry_dates: List[str], cash: float, exchange_prices: Dict[str, float],
                    today: date) -> Rebalance:
    """This month's sell and buy list."""
    m = config.momentum
    held = {plain_symbol(s): q for s, q in held.items()}
    exchange_prices = {plain_symbol(s): p for s, p in exchange_prices.items()}
    if (pd.Timestamp(today) - price_date).days > 5:
        raise RuntimeError(f"Newest price is from {price_date.date()}. No momentum list was made.")
    fresh = {s: d for s, d in candles.items() if d.index[-1] == price_date}
    if len(fresh) < MIN_FRESH * stock_count:
        raise RuntimeError(f"Only {len(fresh)} of {stock_count} stocks have prices for {price_date.date()}. No momentum list was made.")

    gapped = [s for s, d in fresh.items() if s not in held and has_big_gap(d)]
    logger.info("Left out for an opening gap above 20%% in 12 months: %s", ", ".join(gapped) or "none")
    closes = pd.DataFrame({s: d["close"] for s, d in fresh.items() if s not in gapped}).sort_index()
    order, thin = rank_per_volatility(closes, price_date + pd.Timedelta(days=1)), []
    if m.min_turnover_crore > 0:
        turnover = median_turnover({s: fresh[s] for s in order})
        enough = set(turnover.index[turnover >= m.min_turnover_crore])
        thin = [s for s in order[:m.sell_below_rank] if s not in enough]
        order = [s for s in order if s in enough]
        logger.info("Top %d stocks that trade below Rs %g crore a day: %s", m.sell_below_rank, m.min_turnover_crore, ", ".join(thin) or "none")

    # A holding whose candles are old is probably suspended: leave it. One outside the stock list uses Zerodha's price.
    prices = {s: float(p) for s, p in closes.iloc[-1].items()}
    prices.update({s: p for s, p in exchange_prices.items() if s in held and s not in candles and p > 0})
    start_over = bool(m.start_date) and all(d < m.start_date for d in entry_dates)
    sells, buys = plan_trades(order, prices, held, cash, config.charges, m.slots, m.sell_below_rank, start_over, m.min_purchase)

    rank = {s: i for i, s in enumerate(order, 1)}
    kept = {s: q - sells.get(s, 0) for s, q in held.items() if s in prices and q > sells.get(s, 0)}
    last_bought = max((rank[s] for s in buys), default=0)
    trades = lambda d: [RebalanceTrade(s, q, prices[s], rank.get(s)) for s, q in d.items()]
    planned = rebalance_date(today, m.rebalance_day)
    # Today's finished candle means the market has closed, so a late list is for the next weekday.
    soonest = (pd.Timestamp(today) + pd.offsets.BDay()).date() if price_date.date() == today else today
    amount = (cash + sum(q * prices[s] for s, q in held.items() if s in prices)) / m.slots
    no_price = [s for s in held if s not in prices]
    return Rebalance(
        trade_date=max(planned, soonest).isoformat(),
        price_date=str(price_date.date()),
        ranked=len(order),
        sells=trades(sells),
        buys=trades(buys),
        kept=kept,
        no_price=no_price,
        start_over=start_over and bool(held),
        skipped=[RebalanceTrade(s, 0, prices[s], rank[s]) for s in order[:last_bought] if s not in buys and s not in kept],
        amount=amount,
        min_purchase=smallest_purchase(m.min_purchase, amount),
        empty=max(m.slots - len({*kept, *no_price, *buys}), 0),
        gapped=sorted(gapped),
        thin=thin,
    )
