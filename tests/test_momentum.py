"""Live monthly momentum list. It must match the research backtest."""

from datetime import date
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from scripts import test_dated_650
from scripts import test_monthly_momentum as mm
from scripts.test_volatility_rank import on_date
from src import momentum
from src.config import AppConfig, ChargesConfig, MomentumConfig, TaxConfig, load_config
from src.discord_notifier import RECEIPT_WIDTH, DiscordNotifier

FREE = ChargesConfig(enabled=False)


def names(n):
    return [f"S{i:02d}" for i in range(1, n + 1)]


def test_list_comes_on_the_two_weekdays_before_the_21st():
    due = [d.date() for d in pd.date_range("2026-12-01", "2027-03-31") if momentum.list_is_due(d.date(), 21)]
    assert due == [date(2026, 12, 17), date(2026, 12, 18), date(2027, 1, 19), date(2027, 1, 20),
                   date(2027, 2, 18), date(2027, 2, 19), date(2027, 3, 18), date(2027, 3, 19)]
    assert [momentum.rebalance_date(date(2027, m, 1), 21) for m in (1, 2, 8)] == [date(2027, 1, 21), date(2027, 2, 22), date(2027, 8, 23)]


@pytest.mark.parametrize("cutoff, least", [(30, 0.0), (50, 0.0), (30, 3_000.0), (50, 3_000.0)])  # 80 made-up stocks, so the live cutoff of 100 would never sell
def test_plan_matches_the_backtest_every_month(cutoff, least):
    days = pd.bdate_range("2022-01-03", "2024-12-31")
    rng = np.random.default_rng(7)
    px = pd.DataFrame(300 * np.exp(rng.normal(0.0005, 0.03, (len(days), 80)).cumsum(axis=0)), index=days, columns=names(80))
    px["S01"] *= 40  # often too dear for one share
    orders = {d: momentum.rank_per_volatility(px, d) for d in on_date(days, 21, days[0]) if d >= pd.Timestamp("2023-02-01")}
    charges = ChargesConfig()
    steps = mm.simulate_steps(px, px, orders, 200_000.0, charges, TaxConfig(enabled=False, regimes=[
        {"effective_from": "2018-04-01", "stcg_pct": 0.0, "ltcg_pct": 0.0, "ltcg_exemption": 0.0}]), sell_below=cutoff, min_buy=least)
    held, cash, sold, bought = {}, 200_000.0, 0, 0
    book = next(steps)
    mult = mm.buy_cost_multiplier(charges)
    for day, order in orders.items():
        assert {s: p["qty"] for s, p in book.items()} == held
        price = px.loc[day].to_dict()
        sells, buys = momentum.plan_trades(order, price, held, cash, charges, 20, cutoff, min_purchase=least)
        assert all(q * price[s] >= least for s, q in buys.items())
        for s, q in sells.items():
            cash += q * price[s] - mm.delivery_charges(q * price[s], "sell", charges).total
            del held[s]
        for s, q in buys.items():
            cash -= q * price[s] * mult
            held[s] = q
        sold, bought = sold + len(sells), bought + len(buys)
        try:
            book = steps.send(())
        except StopIteration as done:
            assert done.value["holdings"][day] == set(held)
            assert done.value["curve"]["cash"].iloc[-1] == pytest.approx(cash, abs=0.01)
    assert sold > 30 and bought > 50


def test_first_list_clears_old_stocks_and_resizes_the_ones_it_wants():
    order = names(60)
    held = {"OLD": 100, "S30": 50, "S01": 300, "S02": 10}  # S30 would normally be kept
    prices = {s: 100.0 for s in order} | {"OLD": 100.0}
    sells, buys = momentum.plan_trades(order, prices, held, 154_000.0, FREE, 20, 50, start_over=True)
    assert sells == {"OLD": 100, "S30": 50, "S01": 200}
    assert buys == {"S02": 90} | {s: 100 for s in order[2:20]}


def test_small_purchases_are_not_made():
    order, prices = names(60), {s: 100.0 for s in names(60)}
    held = {s: 120 for s in order[:18]}  # Rs 2,16,000, so a normal purchase is above Rs 10,000
    plan = lambda cash, least: momentum.plan_trades(order, prices, held, cash, FREE, 20, 50, min_purchase=least)[1]
    assert plan(12_000.0, 0.0) == {"S19": 114, "S20": 6}
    assert plan(12_000.0, 5_000.0) == {"S19": 114}
    assert plan(16_700.0, 5_000.0) == {"S19": 116, "S20": 51}
    assert plan(4_900.0, 5_000.0) == {}


def test_a_small_portfolio_can_still_buy():
    order = names(60)
    buys = momentum.plan_trades(order, {s: 100.0 for s in order}, {}, 80_000.0, FREE, 20, 50, min_purchase=5_000.0)[1]
    assert buys == {s: 40 for s in order[:20]}  # Rs 4,000 each: the minimum drops to half of that


def test_first_list_may_add_a_little_to_a_stock_it_keeps():
    order = names(60)
    buys = momentum.plan_trades(order, {s: 100.0 for s in order}, {"S01": 99}, 190_100.0, FREE, 20, 50, True, 5_000.0)[1]
    assert buys["S01"] == 1


def test_build_tells_about_places_left_empty():
    data, day = candles()
    cfg = AppConfig(momentum=MomentumConfig(enabled=True, start_date="2026-12-28", min_purchase=5_000.0))
    held = {s: 50 for s in names(19)}
    plan = momentum.build_rebalance(cfg, data, day, 60, held, ["2026-12-28"], 600.0, {}, date(2027, 1, 20))
    assert not plan.buys and plan.empty == 1 and plan.min_purchase == 5_000
    assert plan.empty_why().startswith("1 place left empty: not enough money for a purchase of at least ₹5,000.")
    assert "below ₹5,000" in plan.skipped_why()
    full = build(data, day)
    assert full.empty == 0 and "below" not in full.skipped_why()


def test_holding_without_a_price_is_left_alone_and_uses_a_place():
    order = names(60)
    prices = {s: 100.0 for s in order}
    for start_over in (False, True):
        sells, buys = momentum.plan_trades(order, prices, {"HALTED": 5}, 200_000.0, FREE, 20, 50, start_over)
        assert not sells and len(buys) == 19


def candles(count=60, last="2027-01-19"):
    days = pd.bdate_range(end=last, periods=300)  # every stock is equally bumpy, so the biggest rise ranks first
    return {s: pd.DataFrame({"open": c, "close": c, "volume": 100_000.0}, index=days)
            for i, s in enumerate(names(count)) for c in [np.linspace(100, 300 - i, 300) * (1 + 0.02 * (np.arange(300) % 2))]}, days[-1]


def build(data, day, held=None, entry=(), prices=None, count=60, today=date(2027, 1, 20)):
    cfg = AppConfig(momentum=MomentumConfig(enabled=True, start_date="2026-12-28"))
    return momentum.build_rebalance(cfg, data, day, count, held or {}, list(entry), 200_000.0, prices or {}, today)


def test_build_skips_price_jumps_and_uses_older_prices_when_the_day_before_is_a_holiday():
    data, day = candles()
    data["S01"] = data["S01"].copy()
    data["S01"].iloc[-30:] *= 1.5
    plan = build(data, day)
    assert (plan.trade_date, plan.price_date, plan.ranked) == ("2027-01-21", "2027-01-19", 59)
    assert [t.symbol for t in plan.buys] == names(21)[1:] and not plan.start_over


def test_thinly_traded_stocks_are_not_bought_and_a_holding_is_sold():
    data, day = candles()  # every stock trades at least Rs 1 crore a day
    for s in ("S02", "S05"):
        data[s] = data[s].assign(volume=[1e6] * 200 + [10.0] * 100)  # traded well until 100 days ago
    data["S03"] = data["S03"].assign(volume=[10.0] * 230 + [1e6] * 70)  # busy, but only lately
    cfg = AppConfig(momentum=MomentumConfig(enabled=True, start_date="2026-12-28", min_turnover_crore=1.0))
    plan = momentum.build_rebalance(cfg, data, day, 60, {"S05": 7}, ["2026-12-28"], 200_000.0, {}, date(2027, 1, 20))
    assert plan.thin == ["S02", "S05"] and plan.ranked == 58
    assert [(t.symbol, t.quantity, t.rank) for t in plan.sells] == [("S05", 7, None)]
    assert [t.symbol for t in plan.buys][:3] == ["S01", "S03", "S04"] and len(plan.buys) == 20
    assert len(build(data, day).buys) == 20 and not build(data, day).thin  # no limit set


def test_turnover_needs_63_days_and_equals_the_backtest(monkeypatch):
    from scripts import test_universe as uni
    data, day = candles(3)
    data["S02"] = data["S02"].iloc[-62:]
    data["S03"] = data["S03"].iloc[-63:]
    live = momentum.median_turnover(data)
    assert np.isnan(live["S02"]) and live["S03"] > 0
    after = pd.bdate_range(day, periods=2)[1]
    frames = {s: pd.concat([d, d.iloc[-1:].set_axis([after])]).assign(high=2.0, low=1.0).rename_axis("dt").reset_index() for s, d in data.items()}
    monkeypatch.setattr(mm, "DFS", frames)
    monkeypatch.setattr(mm, "OPENS", pd.DataFrame({s: d.set_index("dt")["open"] for s, d in frames.items()}))
    uni.tradable.cache_clear()
    backtest = uni.tradable()[1].loc[after]
    uni.tradable.cache_clear()
    pd.testing.assert_series_equal(live, backtest, check_names=False)


def test_delivery_only_holding_is_recognised():
    data, day = candles()
    plan = build(data, day, {"S01-BE": 5}, ["2026-12-28"], {"S01-BE": 300.0})
    assert plan.kept == {"S01": 5} and not plan.sells and not plan.no_price


def test_live_lists_are_the_650_stocks_and_map_delivery_only_names(tmp_path):
    from src.universe import UniverseManager
    cfg = load_config(env_path="no-such.env")
    cfg.files.cache_dir = str(tmp_path)
    manager = UniverseManager(cfg)
    symbols = [s.symbol for s in manager.load_symbols()]
    assert 640 <= len(symbols) == len(set(symbols)) <= 655 and not any(s.startswith("DUMMY") for s in symbols)
    with patch.object(manager, "get_instrument_tokens", return_value={symbols[0]: 1, f"{symbols[1]}-BE": 2}):
        assert [(s.symbol, s.instrument_token) for s in manager.get_stocks_with_tokens()] == [(symbols[0], 1), (symbols[1], 2)]
    cfg.momentum.enabled = False
    assert UniverseManager(cfg).csvs == ["data/nifty500.csv"]


def test_failed_ticker_refresh_keeps_the_saved_ones(tmp_path):
    from unittest.mock import Mock
    from src.universe import UniverseManager
    cfg = AppConfig()
    cfg.files.cache_dir = str(tmp_path)
    (tmp_path / "nse_instruments.json").write_text('{"AAA": 7}')
    assert UniverseManager(cfg, kite=Mock(instruments=Mock(side_effect=OSError("down")))).get_instrument_tokens(refresh_cache=True) == {"AAA": 7}


def nse_list(first=0, size=250):
    from src.universe import LIST_COLUMNS
    return pd.DataFrame({c: [f"{c[:2]}{i}" for i in range(first, first + size)] for c in LIST_COLUMNS})


@pytest.fixture
def lists(tmp_path):
    """A manager with one 250-stock list, and a function that sets what NSE's two sites answer."""
    from unittest.mock import Mock
    from src import universe
    nse_list().to_csv(tmp_path / "niftymicrocap250.csv", index=False)
    cfg = AppConfig(momentum=MomentumConfig(enabled=True, universe_csvs=[str(tmp_path / "niftymicrocap250.csv")]))
    cfg.files.cache_dir = str(tmp_path / "cache")
    manager = universe.UniverseManager(cfg)

    def refresh(*answers):
        sent = [a if isinstance(a, Exception) else Mock(content=a if isinstance(a, bytes) else a.to_csv(index=False).encode()) for a in answers]
        with patch.object(universe.requests, "get", side_effect=sent) as get:
            return manager.refresh_lists(), get.call_count
    return manager, refresh


def test_lists_are_refreshed_and_the_second_site_is_a_backup(lists):
    from src.universe import requests
    manager, refresh = lists
    assert refresh(nse_list(60)) == ([], 1)  # 60 replaced
    assert {s.symbol for s in manager.load_symbols()} == set(nse_list(60)["Symbol"])
    assert refresh(requests.ConnectionError(), nse_list(120)) == ([], 2)
    assert {s.symbol for s in manager.load_symbols()} == set(nse_list(120)["Symbol"])


@pytest.mark.parametrize("bad", [b"", b"<html>moved</html>", b"\xff\xfe\x00", nse_list(size=100), nse_list(200), nse_list().rename(columns={"Symbol": "x"}),
                                 pd.concat([nse_list(size=249), nse_list(size=1)])])
def test_a_bad_list_is_refused_and_reported(lists, bad):
    manager, refresh = lists
    warnings, tries = refresh(bad, bad)
    assert tries == 2 and len(warnings) == 1 and "could not be refreshed" in warnings[0]
    assert {s.symbol for s in manager.load_symbols()} == set(nse_list()["Symbol"])


def test_late_list_is_for_the_next_session():
    data, day = candles(last="2027-01-22")  # a Friday, after the 21st
    assert build(data, day, today=date(2027, 1, 22)).trade_date == "2027-01-25"  # market closed: Monday
    assert build(data, day, today=date(2027, 1, 25)).trade_date == "2027-01-25"  # before Monday's close


def test_build_names_the_stocks_it_skips():
    data, day = candles()
    for s in ("S02", "S25"):  # S25 ranks below the last purchase, so it was never tried
        data[s] = data[s] * 100
    data["S50"] = data["S50"].copy()
    data["S50"].iloc[-30:] *= 1.5
    plan = build(data, day, {"S01": 3}, ["2026-12-28"])
    assert [(t.symbol, t.rank) for t in plan.skipped] == [("S02", 2)] and plan.skipped[0].price > plan.amount
    assert plan.amount == pytest.approx((200_000 + 3 * data["S01"]["close"].iloc[-1]) / 20)
    assert plan.gapped == ["S50"] and "S02" not in [t.symbol for t in plan.buys]
    assert not build(*candles()).skipped


def test_build_keeps_a_suspended_holding_and_sells_one_outside_the_list():
    data, day = candles()
    data["S60"] = data["S60"].iloc[:-3]
    plan = build(data, day, {"S60": 5, "GONE": 7}, ["2026-12-28", "2026-12-28"], {"S60": 90.0, "GONE": 50.0})
    assert plan.no_price == ["S60"] and [(t.symbol, t.quantity, t.rank) for t in plan.sells] == [("GONE", 7, None)]
    assert build(data, day, {"S30": 5}, ["2026-11-11"]).start_over
    assert not build(data, day, {"S30": 5}, ["2026-12-28"]).start_over
    trimmed = build(data, day, {"S01": 5_000}, ["2026-11-11"])
    assert trimmed.sells[0].quantity + trimmed.kept["S01"] == 5_000 and "S01" not in [t.symbol for t in trimmed.buys]


def test_build_stops_on_old_or_missing_prices():
    data, day = candles()
    with pytest.raises(RuntimeError, match="Newest price"):
        build(data, day, today=date(2027, 2, 19))
    with pytest.raises(RuntimeError, match="Only 60 of 70"):
        build(data, day, count=70)


def test_intraday_candles_are_not_saved_or_used():
    from datetime import datetime
    from src.universe import StockInfo

    raw = pd.DataFrame({"date": ["2026-12-21 00:00:00+05:30", "2026-12-22 00:00:00+05:30"], "open": 1.0, "close": [1.0, 2.0]})
    with patch.object(momentum.MarketDataFetcher, "fetch_daily_candles", return_value=raw) as fetch:
        stocks = [StockInfo("AAA", "", "", 1)]
        data, day = momentum.load_candles(AppConfig(), None, stocks, datetime(2026, 12, 22, 11, 0))
        assert day == pd.Timestamp("2026-12-21") and len(data["AAA"]) == 1 and not fetch.call_args.kwargs["use_cache"]
        data, day = momentum.load_candles(AppConfig(), None, stocks, datetime(2026, 12, 22, 16, 5))
        assert day == pd.Timestamp("2026-12-22") and fetch.call_args.kwargs["use_cache"]


def test_discord_lists_fit_the_box_and_the_message_limit():
    trade = momentum.RebalanceTrade("LONGSYMBOLNAME", 12345, 1_23_456.7, 50)
    plan = momentum.Rebalance("2026-12-28", "2026-12-24", 480, [trade] * 20, [trade] * 20, {s: 1_000 for s in names(20)} | {trade.symbol: 7}, ["X"], True,
                              [trade] * 80, 1_23_456.0, names(20))
    plan.warnings = ["list X is old"]
    plan.min_purchase, plan.empty = 5_000.0, 2
    notifier = DiscordNotifier("https://example.invalid")
    with patch.object(notifier, "send_embed") as send:
        notifier.notify_rebalance(plan)
    assert len(send.call_args_list) == 3
    for call in send.call_args_list:
        text = call.args[1]
        assert len(text) <= 4096
        assert all(len(line) == RECEIPT_WIDTH for line in text.splitlines() if line[:1] in "┌│├└")
    assert "(keep 7)" in send.call_args_list[0].args[1] and "(keep" not in send.call_args_list[1].args[1]
    notes = send.call_args_list[2].args[1]
    assert notes.startswith("⚠️ **list X is old**")
    assert "2 places left empty" in notes and "below ₹5,000:**" in notes
    assert "about ₹1,23,456 per stock" in notes and "#50 `LONGSYMBOLNAME` ₹1,23,457" in notes and "in 12 months:** S01, S02" in notes
    assert "SELL" in send.call_args_list[0].args[0]


def test_live_settings_match_version_x_on_the_21st():
    m = load_config(env_path="no-such.env").momentum
    assert (m.slots, m.sell_below_rank, momentum.MONTHS) == (mm.SLOTS["X"], mm.SELL_BELOW["X"], mm.LOOKBACKS["X"])
    assert m.min_purchase == 5_000  # the user's choice of 2027-01-01, scripts/test_min_purchase.py
    assert m.min_turnover_crore == test_dated_650.LIMIT  # the limit that was tested
    assert (m.sell_below_rank, m.rebalance_day, momentum.VOLATILITY_MONTHS) == (100, 21, mm.PER_VOLATILITY["X"])
