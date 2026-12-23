"""Refresh dates, ranking, sell cutoff, share count and money flow of scripts/test_monthly_momentum.py."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from scripts import monthly_momentum_html as report
from scripts import test_ema_exit as ema_exit
from scripts import test_exit_rank as exit_rank
from scripts import test_monthly_momentum as mm
from scripts import test_supertrend_exit as supertrend_exit
from scripts import test_volatility_rank as volatility_rank
from src import momentum
from src.config import ChargesConfig, TaxConfig

NO_CHARGES = ChargesConfig(enabled=False)


def test_refresh_is_last_monday_or_next_trading_day():
    days = pd.bdate_range("2024-01-01", "2024-07-30")
    holidays = pd.to_datetime(["2024-03-25", "2024-04-29", "2024-04-30", "2024-05-01"])
    got = mm.refresh_dates(days.drop(holidays))
    assert [str(d.date()) for d in got] == [
        "2024-01-29", "2024-02-26", "2024-03-26",
        "2024-05-02",  # April's refresh rolls into May
        "2024-05-27", "2024-06-24", "2024-07-29"]


def test_refresh_dropped_when_no_trading_day_is_left():
    assert mm.refresh_dates(pd.bdate_range("2024-12-02", "2024-12-27")) == []


def test_check_on_the_21st_or_next_trading_day():
    days = pd.bdate_range("2024-01-01", "2024-07-19").drop(pd.Timestamp("2024-03-21"))
    got = volatility_rank.on_date(days, 21, pd.Timestamp("2023-02-01"))
    assert [str(d.date()) for d in got] == [  # January lacks 12 months of prices, July has not reached the 21st
        "2024-02-21", "2024-03-22", "2024-04-22", "2024-05-21", "2024-06-21"]


def closes(n=30, end="2024-03-29", seed=1):
    days = pd.bdate_range("2022-06-01", end)
    steps = np.random.default_rng(seed).normal(0, 0.02, (len(days), n))
    return pd.DataFrame(100 * np.exp(steps.cumsum(axis=0)), index=days, columns=[f"S{i:02d}" for i in range(n)])


def test_exit_rank_versions_all_use_the_live_ranking(monkeypatch):
    monkeypatch.setattr(ema_exit, "RULES", {})
    monkeypatch.setattr(ema_exit, "RANK", {})
    exit_rank.set_rules()
    assert ema_exit.RULES == {"50": (50, None), "75": (75, None), "100": (100, None)}
    c, day = closes(), pd.Timestamp("2024-01-29")
    live = momentum.rank_per_volatility(c, day)
    assert live != mm.rank_stocks(c, day)
    assert all(ema_exit.RANK[name](c, day) == live for name in exit_rank.NAMES)


def test_ranking_ignores_refresh_day_and_later_prices():
    c, day = closes(), pd.Timestamp("2024-01-29")
    before = mm.rank_stocks(c, day)
    changed = c.copy()
    changed.loc[day:] *= np.random.default_rng(2).uniform(0.1, 10, changed.loc[day:].shape)
    assert mm.rank_stocks(changed, day) == before
    changed = c.copy()
    changed.loc["2024-01-26", before[-1]] *= 100  # the previous close does count
    assert mm.rank_stocks(changed, day) != before


def test_ranking_averages_percentiles_at_calendar_lookbacks():
    day = pd.Timestamp("2024-01-30")  # signal date Monday 29 January
    c = pd.DataFrame(100.0, index=pd.bdate_range("2022-06-01", day), columns=list("ABC"))
    # 12 months back is Sunday 29 January 2023, so Friday the 27th is the base
    c.loc["2023-01-27", "A"] = 50.0
    c.loc["2023-01-30", "B"] = 1.0  # one day too late to count
    c.loc["2023-12-29", "C"] = 200.0  # the 1-month base
    assert mm.rank_stocks(c, day) == ["A", "B", "C"]


def test_version_d_ranks_on_the_12_month_return_up_to_the_previous_close():
    c, day = closes(), pd.Timestamp("2024-01-30")  # signal date Monday 29 January
    # 12 months back is Sunday 29 January 2023, so Friday the 27th is the base
    want = (c.loc["2024-01-29"] / c.loc["2023-01-27"]).sort_values(ascending=False)
    assert mm.rank_stocks(c, day, mm.LOOKBACKS["D"]) == list(want.index)
    assert mm.rank_stocks(c, day, mm.LOOKBACKS["A"]) != list(want.index)
    c.loc[day:] *= np.random.default_rng(2).uniform(0.1, 10, c.loc[day:].shape)
    assert mm.rank_stocks(c, day, mm.LOOKBACKS["D"]) == list(want.index)


def test_version_s_ranks_on_the_6_month_return_but_needs_12_months_of_prices():
    c, day = closes(), pd.Timestamp("2024-01-30")
    c.loc[:"2023-03-01", "S00"] = np.nan  # listed under 12 months ago
    want = (c.loc["2024-01-29"] / c.loc["2023-07-28"]).drop("S00").sort_values(ascending=False)  # 29 July is a Saturday
    assert mm.rank_stocks(c, day, mm.LOOKBACKS["S"]) == list(want.index)


@pytest.mark.parametrize("version, bases, first_close", [
    ("R", ("2023-10-27", "2023-07-28", "2023-04-28"), "2023-10-30"),  # the 29ths are weekend days
    ("X", ("2023-10-27", "2023-07-28", "2023-04-28", "2023-01-27"), "2023-10-02")])
def test_versions_r_and_x_divide_the_summed_returns_by_volatility(version, bases, first_close):
    c, day = closes(), pd.Timestamp("2024-01-30")  # signal date Monday 29 January
    c.loc[:"2023-03-01", "S00"] = np.nan  # listed under 12 months ago
    c["S01"] = 100.0  # suspended: no volatility, must not come first
    last = c.loc["2024-01-29"]
    total = sum(last / c.loc[base] - 1 for base in bases)
    daily = c.loc[first_close:"2024-01-29"].pct_change()
    want = (total / daily.std()).drop(["S00", "S01"]).sort_values(ascending=False)
    rank = lambda: mm.rank_per_volatility(c, day, mm.LOOKBACKS[version], volatility_months=mm.PER_VOLATILITY[version])
    assert rank() == list(want.index)
    assert list(want.index) != list(total[want.index].sort_values(ascending=False).index)
    c.loc[day:] *= np.random.default_rng(2).uniform(0.1, 10, c.loc[day:].shape)
    assert rank() == list(want.index)


def test_version_r_prefers_the_calmer_of_two_equal_gains():
    days = pd.bdate_range("2022-06-01", "2024-01-30")
    calm = np.linspace(100, 200, len(days))
    wild = calm * np.where(np.arange(len(days)) % 2, 1.05, 1.0)
    wild[-2] = calm[-2] * 1.1  # the wilder stock has also gained more
    c = pd.DataFrame({"CALM": calm, "WILD": wild}, index=days)
    assert mm.rank_per_volatility(c, days[-1]) == ["CALM", "WILD"]
    assert mm.rank_per_volatility(c, days[-1], divide=False) == ["WILD", "CALM"]


def test_average_shared_holdings():
    a, b = {1: {"X", "Y"}, 2: {"X", "Y"}}, {1: {"X", "Z"}, 2: {"X", "Y"}}
    assert mm.average_shared(a, b) == 1.5


def test_tied_scores_are_ordered_by_symbol():
    day = pd.Timestamp("2024-01-30")
    names = [f"S{i:02d}" for i in range(28)]
    c = pd.DataFrame(100.0, index=pd.bdate_range("2022-06-01", day), columns=names)
    # each stock leads on one look-back and trails on another, so every average is the same
    c.loc["2023-12-29"] = np.arange(100.0, 128)
    c.loc["2023-10-27"] = np.arange(100.0, 128)[::-1]
    c.loc["2023-07-28"] = np.arange(100.0, 128)
    c.loc["2023-01-27"] = np.arange(100.0, 128)[::-1]
    assert mm.rank_stocks(c, day) == names


def test_ranking_skips_under_12_months_of_prices():
    c, day = closes(), pd.Timestamp("2024-01-29")  # signal date 26 January
    c.loc[:"2023-01-26", "S00"] = np.nan  # first price one day too late
    c.loc[:"2023-01-25", "S01"] = np.nan  # exactly 12 months
    order = mm.rank_stocks(c, day)
    assert "S00" not in order and "S01" in order


@pytest.mark.parametrize("version, cutoff", [("A", 50), ("B", 20), ("C", 50), ("D", 50), ("E", 50), ("L", 100)])
def test_cutoff_rank_is_kept_and_the_next_is_sold(version, cutoff):
    order = [f"S{i}" for i in range(1, 201)]
    held = ["S1", f"S{cutoff}", f"S{cutoff + 1}", "S200"]
    assert mm.to_sell(held, order, mm.SELL_BELOW[version]) == held[2:]


@pytest.mark.parametrize("target, cash, price, mult, shares", [
    (10_000, 50_000, 3_000, 1.0, 3), (10_000, 6_500, 3_000, 1.0, 2), (10_000, 50_000, 10_001, 1.0, 0),
    (10_000, 50_000, 10_000, 1.001, 0), (10_000, -500, 100, 1.0, 0)])
def test_share_count(target, cash, price, mult, shares):
    assert mm.share_count(target, cash, price, mult) == shares


def flat(n=60, days=("2024-01-01", "2024-01-02", "2024-01-03")):
    names = [f"S{i:02d}" for i in range(1, n + 1)]
    return names, pd.DataFrame(100.0, index=pd.to_datetime(days), columns=names)


def test_buys_next_rank_when_one_share_is_too_dear_and_keeps_winners_unsized():
    names, px = flat()
    px["S01"] = 6_000.0  # above 1,00,000 / 20
    px.iloc[1:, 1] = 200.0  # S02 doubles
    first, second = px.index[0], px.index[1]
    order2 = names[2:51] + ["S01", "S02"] + names[51:]  # S02 falls to 51st
    r = mm.simulate(px, px, {first: names, second: order2}, 100_000.0, NO_CHARGES, TaxConfig())
    assert r["plan"] == {first: (0, 20), second: (1, 20)}
    assert r["past_top"] == 1  # S21 replaces the dear S01; the second refresh buys S22, ranked 20th
    assert r["trades"] == [(5_000.0, 1)]
    assert r["curve"]["equity"].iloc[-1] == pytest.approx(105_000 - r["tax"])


def test_never_buys_below_the_sell_cutoff():
    names, px = flat()
    px[names[10:50]] = 6_000.0
    r = mm.simulate(px, px, {px.index[0]: names}, 100_000.0, NO_CHARGES, TaxConfig())
    assert r["plan"][px.index[0]] == (0, 10)
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(50_000)


def test_version_b_sells_rank_21_and_keeps_cash_instead_of_buying_it():
    names, px = flat()
    px["S05"] = 6_000.0  # too dear, and S21 is below version B's cutoff
    first, second = px.index[0], px.index[1]
    orders = {first: names, second: names[1:21] + ["S01"] + names[21:]}  # S01 falls to 21st, S21 rises to 20th
    a, b = (mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), sell_below=mm.SELL_BELOW[v]) for v in "AB")
    assert a["plan"] == {first: (0, 20), second: (0, 20)}
    assert b["plan"] == {first: (0, 19), second: (1, 19)}
    assert b["past_top"] == 0


def test_version_c_holds_50_with_a_fiftieth_each_and_counts_dear_stocks():
    names, px = flat()
    px["S05"] = 6_000.0  # above 1,00,000 / 50, and S51 is below the cutoff
    r = mm.simulate(px, px, {px.index[0]: names}, 100_000.0, NO_CHARGES, TaxConfig(),
                    slots=mm.SLOTS["C"], sell_below=mm.SELL_BELOW["C"])
    assert r["plan"][px.index[0]] == (0, 49) and r["held"] == 49
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(2_000)
    assert (r["too_dear"], r["cash_short"]) == (1, 0)


def test_running_out_of_cash_is_not_counted_as_too_dear():
    names, px = flat()
    px.iloc[1:, :19] = 300.0  # 19 winners lift the amount per stock above the cash left
    px[names[25]] = 9_000.0
    orders = {px.index[0]: names, px.index[1]: names[:19] + names[25:] + names[19:25]}
    r = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig())
    assert r["plan"][px.index[1]] == (1, 20)
    assert (r["too_dear"], r["cash_short"]) == (0, 1)


def test_charges_slippage_and_tax_reach_the_final_value():
    names, px = flat(80)
    px.iloc[1:] = 150.0
    ch = dataclasses.replace(ChargesConfig(), brokerage_pct=0.1 / 1.18)
    orders = {px.index[0]: names, px.index[1]: names[20:] + names[:20]}  # all 20 are sold and replaced
    r = mm.simulate(px, px, orders, 100_000.0, ch, TaxConfig())
    assert r["plan"][px.index[1]] == (20, 20)
    profit = 20 * 49 * 50  # 50 shares each would not leave room for charges
    assert r["curve"]["equity"].iloc[-1] == pytest.approx(100_000 + profit - r["charges"] - r["tax"])
    assert [(t["pnl"], t["days"]) for t in r["closed"]] == r["trades"]  # the report's trade list
    assert {(t["buy_rank"], t["sell_rank"]) for t in r["closed"]} == {(i, i + 60) for i in range(1, 21)}
    worth = sum(h["value"] for h in r["still_held"])
    assert len(r["still_held"]) == 20 and worth + r["curve"]["cash"].iloc[-1] == pytest.approx(r["curve"]["equity"].iloc[-1])
    assert r["charges"] > 0.001 * r["turnover"] + 20 * 15.34  # slippage and DP are both in there
    assert 0.15 * 1.04 * (profit - r["charges"]) < r["tax"] < 0.15 * 1.04 * profit


def resized(orders, px, capital=100_000.0, charges=NO_CHARGES):
    return mm.simulate(px, px, orders, capital, charges, TaxConfig(), **mm.rules("E"))


def test_version_e_puts_8_percent_in_ranks_1_to_10_and_half_a_percent_in_the_rest():
    assert sum(mm.WEIGHTS["E"]) == pytest.approx(1)
    names, px = flat()
    r = resized({px.index[0]: names}, px)
    assert {h["symbol"]: h["value"] for h in r["still_held"]} == {s: 8_000 if i < 10 else 500 for i, s in enumerate(names[:50])}
    assert r["top_weight"] == pytest.approx(0.8)


def test_version_e_keeps_cash_when_the_target_is_below_one_share():
    names, px = flat()
    px["S20"] = 501.0
    r = resized({px.index[0]: names}, px)
    assert "S20" not in {h["symbol"] for h in r["still_held"]} and r["too_dear"] == 1
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(500)


def test_version_e_resizes_up_down_and_out_with_sales_paying_for_buys():
    names, px = flat()
    order2 = ["S11"] + names[1:10] + ["S01"] + names[11:49] + ["S51", "S50"] + names[51:]  # S01 and S11 swap, S50 leaves
    r = resized({px.index[0]: names, px.index[1]: order2}, px)
    value = {h["symbol"]: h["value"] for h in r["still_held"]}
    assert (value["S01"], value["S11"], value["S51"]) == (500, 8_000, 500) and "S50" not in value
    assert (r["trims"], r["top_ups"], r["buys"], len(r["trades"])) == (1, 1, 51, 1)
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(0)


def test_every_resize_pays_charges_and_ends_reconciled():
    names, px = flat()
    px.iloc[1:, :5] = 150.0
    ch = dataclasses.replace(ChargesConfig(), brokerage_pct=0.1 / 1.18)
    r = resized({px.index[0]: names, px.index[1]: names}, px, 1_000_000.0, ch)
    assert r["trims"] == 5 and r["top_ups"] > 0 and r["trades"] == []
    assert r["resize_cost"] > 5 * 15.34
    assert r["tax"] > 0  # the trims realise gains
    gain = sum(h["pnl"] for h in r["still_held"])
    assert r["curve"]["equity"].iloc[-1] == pytest.approx(1_000_000 + gain - r["tax"])


def test_partial_sales_are_taxed_on_the_oldest_shares():
    names = [f"S{i:02d}" for i in range(1, 61)]
    days = pd.to_datetime(["2022-05-02", "2023-04-03", "2023-06-01", "2023-06-02"])
    px = pd.DataFrame(100.0, index=days, columns=names)
    px.iloc[2:, 0] = 400.0
    low, high = names[1:11] + ["S01"] + names[11:], names  # S01 ranks 11th, then 1st
    r = resized({days[0]: low, days[1]: high, days[2]: low}, px, 10_000_000.0)
    # 500 shares from May 2022, 7,500 from April 2023, then trimmed to about 0.5%. Oldest first: 500 sold are long term
    left = next(h["qty"] for h in r["still_held"] if h["symbol"] == "S01")
    short = (8_000 - left - 500) * 300
    long = 500 * 300 - 100_000
    assert r["tax"] == pytest.approx((short * 0.15 + long * 0.10) * 1.04)


def test_random_orders_change_as_many_names_as_the_real_ones():
    rng, names = np.random.default_rng(3), [f"S{i:02d}" for i in range(80)]
    days = pd.bdate_range("2024-01-01", periods=8)
    real = {d: list(rng.permutation(names[:70])) for d in days}
    fake = mm.random_orders(real, pd.DataFrame(100.0, index=days, columns=names), 50, 1)

    def moves(orders):
        sets = [(set(o[:10]), set(o[10:50])) for o in orders.values()]
        return [[len(x & y) for x in a for y in b] for a, b in zip(sets, sets[1:])]

    assert moves(fake) == moves(real) and fake != real
    assert all(sorted(fake[d]) == sorted(real[d]) for d in days)
    assert fake == mm.random_orders(real, pd.DataFrame(100.0, index=days, columns=names), 50, 1)


def test_random_follows_the_plan_and_seed():
    names, px = flat()
    plan = {px.index[0]: (0, 20), px.index[1]: (7, 20)}
    orders = dict.fromkeys(plan, names)
    runs = [mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), plan, seed) for seed in (1, 1, 2)]
    assert all(r["plan"] == plan and r["off_plan"] == 0 and len(r["trades"]) == 7 for r in runs)
    assert runs[0]["curve"].equals(runs[1]["curve"])


def test_report_monthly_returns_compound_to_the_total():
    days = pd.bdate_range("2024-01-01", "2024-06-28")
    equity = pd.Series(np.linspace(110_000, 90_000, len(days)), days)
    months = report.monthly_returns(equity, 100_000.0)
    assert len(months) == 6
    assert (1 + months / 100).prod() == pytest.approx(0.9)


def test_report_histogram_counts_every_run():
    h = report.histogram({"Random": pd.Series(range(100_000, 200_000, 1_000)), "Version A": pd.Series([2_400_000.0] * 7)})
    assert sum(h["series"]["Random"]) == 100 and h["series"]["Version A"][-1] == 7
    assert h["labels"][-1].endswith("24.0 lakh")


def test_without_best_year_drops_only_the_best_one():
    row = pd.Series({str(y): 10.0 for y in range(2020, 2027)} | {"2021": 300.0})
    assert mm.without_best_year(row) == pytest.approx(10)


def test_top_five_adds_up_each_stock_first():
    gains = [("A", 10), ("B", 30), ("A", 25), ("C", 5), ("D", 4), ("E", 3), ("F", 2), ("G", -9)]
    assert mm.top_five(gains) == (("A", "B", "C", "D", "E"), pytest.approx(77 / 70 * 100))


def test_filter_uses_the_average_up_to_the_previous_close():
    days = pd.bdate_range("2023-01-02", periods=210)
    index = pd.Series(100.0, index=days)
    index.iloc[204] = 90.0
    index.iloc[205] = 150.0
    # the 90 close blocks the next day only; the filter day's own close is never used
    assert mm.below_average(index, [days[204], days[205], days[206]]) == {days[205]}


def test_version_f_sells_but_does_not_buy_on_a_blocked_day():
    names, px = flat()
    order2 = names[1:51] + ["S01"] + names[51:]  # S01 falls to rank 51
    orders = {px.index[0]: names, px.index[1]: order2}
    free = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig())
    r = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), no_buy={px.index[1]})
    assert free["plan"][px.index[1]] == (1, 20) and r["plan"][px.index[1]] == (1, 19)
    assert r["curve"]["cash"].iloc[-1] == pytest.approx(5_000)
    fake = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), r["plan"], 1, no_buy={px.index[1]})
    assert fake["plan"] == r["plan"]


def test_version_g_keeps_a_quarter_in_cash():
    names, px = flat()
    order2 = names[1:51] + ["S01"] + names[51:]  # S01 falls to rank 51 and is replaced
    orders = {px.index[0]: names, px.index[1]: order2}
    r = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), **mm.rules("G"))
    assert {h["value"] for h in r["still_held"]} == {3_700}  # 75% / 20 is 3,750: 37 whole shares of 100
    assert len(r["still_held"]) == 20 and (r["curve"]["cash"] >= 25_000).all()


def test_version_g_does_not_spend_the_kept_cash_after_winners_grow():
    names, px = flat()
    px.iloc[1:, :5] = 1_000.0  # stocks are now far more than 75% of the portfolio
    order2 = names[:19] + names[20:51] + ["S20"] + names[51:]
    orders = {px.index[0]: names, px.index[1]: order2}
    r = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), **mm.rules("G"))
    assert r["plan"][px.index[1]] == (1, 19)  # S20 is sold, its money refills the cash


def test_version_h_takes_the_next_rank_when_a_sector_is_full(monkeypatch):
    names, px = flat()
    monkeypatch.setattr(mm, "SECTORS", {s: "X" if i < 8 or i == 25 else s for i, s in enumerate(names)})
    order2 = names[1:51] + ["S01"] + names[51:]  # S01 (sector X) falls to rank 51 and frees a place in X
    orders = {px.index[0]: names, px.index[1]: order2}
    r = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), **mm.rules("H"))
    first, second = r["holdings"].values()
    assert first == set(names[:5]) | set(names[8:23])  # S06-S08 skipped, S21-S23 fill in
    assert second == first - {"S01"} | {"S06"} and r["sector_skips"] == 3
    fake = mm.simulate(px, px, orders, 100_000.0, NO_CHARGES, TaxConfig(), r["plan"], 1, **mm.rules("H"))
    assert fake["plan"] == r["plan"]
    assert all(sum(mm.SECTORS[s] == "X" for s in h) <= 5 for h in fake["holdings"].values())


def test_version_v_trades_on_the_first_trading_day_with_a_year_of_prices():
    days = pd.bdate_range("2024-01-01", "2024-05-31").drop(pd.Timestamp("2024-04-01"))
    got = mm.first_days(days, pd.Timestamp("2023-01-31"))  # February's signal, 31 January, has exactly 12 months
    assert [str(d.date()) for d in got] == ["2024-02-01", "2024-03-01", "2024-04-02", "2024-05-01"]
    assert mm.first_days(days, pd.Timestamp("2023-02-01"))[0] == pd.Timestamp("2024-03-01")


def test_version_v_holds_12_and_sells_rank_13():
    names, px = flat()
    order2 = names[1:13] + ["S01"] + names[13:]  # S01 falls to 13th, S13 rises to 12th
    orders = {px.index[0]: names, px.index[1]: order2}
    r = mm.simulate(px, px, orders, 120_000.0, NO_CHARGES, TaxConfig(), **mm.rules("V"))
    first, second = r["holdings"].values()
    assert (first, second) == (set(names[:12]), set(names[1:13]))
    assert {h["value"] for h in r["still_held"]} == {10_000}


def test_far_from_high_uses_the_previous_close(monkeypatch):
    days = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"])
    dist = {"A": [-10.0, -10.1, 0.0], "B": [-30.0, -9.0, -50.0]}
    monkeypatch.setattr(mm, "DFS", {s: pd.DataFrame({"dt": days, "dist_52w_high_pct": v}) for s, v in dist.items()})
    assert mm.far_from_high(list(days[1:]), 10.0) == {days[1]: {"B"}, days[2]: {"A"}}


def test_version_w_skips_buying_far_stocks_but_keeps_held_ones():
    names, px = flat()
    first, second = px.index[0], px.index[1]
    order2 = names[1:51] + ["S01"] + names[51:]  # S01 falls to rank 51 and is replaced
    far = {first: {"S02"}, second: {"S02", "S03"}}  # S03 is held by then and stays
    r = mm.simulate(px, px, {first: names, second: order2}, 100_000.0, NO_CHARGES, TaxConfig(), far=far)
    assert r["holdings"][first] == set(names[:21]) - {"S02"}
    assert r["holdings"][second] == set(names[:22]) - {"S01", "S02"} and r["far_skips"] == 2


def test_reset_every_january_starts_each_year_half_and_half():
    days = pd.to_datetime(["2020-01-01", "2020-12-31", "2021-01-01", "2021-12-31"])
    a = pd.Series([100.0, 300.0, 330.0, 330.0], index=days)  # triples, then +10%
    b = pd.Series([100.0, 100.0, 100.0, 50.0], index=days)  # flat, then halves
    assert mm.reset_every_january(a, b).tolist() == pytest.approx([200, 400, 420, 320])


def test_stocks_taken_by_the_other_pot_are_replaced_by_the_next_rank():
    names, px = flat()
    steps = mm.simulate_steps(px, px, {px.index[0]: names}, 100_000.0, NO_CHARGES, TaxConfig())
    assert not next(steps)
    with pytest.raises(StopIteration) as done:
        steps.send({"S02", "S05"})
    assert done.value.value["holdings"][px.index[0]] == {s for s in names[:22] if s not in ("S02", "S05")}


def weak_days(px, **days):
    """Frame of `weak` flags: weak_days(px, S01=[1]) marks S01 on the second day."""
    weak = pd.DataFrame(False, index=px.index, columns=px.columns)
    for s, at in days.items():
        weak.iloc[at, weak.columns.get_loc(s)] = True
    return weak


def test_below_ema_uses_the_previous_close_and_needs_enough_closes():
    days = pd.bdate_range("2024-01-01", periods=6)
    close = [10.0, 10, 10, 5, 50, 50]
    dfs = {"X": pd.DataFrame({"dt": days, "close": close}), "NEW": pd.DataFrame({"dt": days[3:], "close": [9.0, 8, 7]})}
    weak = ema_exit.below_ema(dfs, days, span=3)
    assert list(weak["X"]) == [False, False, False, False, True, False]  # the drop on day 4 is seen on day 5
    assert not weak["NEW"].any()  # its third close comes on the last day


def test_weak_stock_is_sold_at_the_refresh_and_not_bought_back():
    names, px = flat()
    first, second = px.index[0], px.index[1]
    r = mm.simulate(px, px, {first: names, second: names}, 100_000.0, NO_CHARGES, TaxConfig(), weak=weak_days(px, S01=[1]))
    assert r["holdings"][second] == set(names[1:21]) and r["weak_sales"] == 1
    # between refreshes only the daily rule sells
    r = mm.simulate(px, px, {first: names}, 100_000.0, NO_CHARGES, TaxConfig(), weak=weak_days(px, S01=[1]))
    assert not r["trades"]


def test_daily_rule_sells_at_the_open_and_the_cash_waits_for_the_refresh():
    names, px = flat(days=("2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"))
    opens = px.copy()
    opens.iloc[1, 0] = np.nan  # not traded, so it is sold a day later
    opens.iloc[2, 0] = 90.0
    r = mm.simulate(opens, px, {px.index[0]: names, px.index[3]: names}, 100_000.0, NO_CHARGES, TaxConfig(),
                    weak=weak_days(px, S01=[1, 2]), weak_daily=True)
    assert [(t["symbol"], t["sold"], t["sell_price"]) for t in r["closed"]] == [("S01", px.index[2], 90.0)]
    assert list(r["curve"]["cash"].iloc[:3]) == pytest.approx([0, 0, 4_500])
    assert "S01" in r["holdings"][px.index[3]] and r["weak_sales"] == 1


def test_supertrend_sell_state_is_known_the_next_day_or_after_the_week():
    days = pd.bdate_range("2024-01-01", periods=60)  # starts on a Monday
    close = np.r_[np.arange(100.0, 152), np.full(8, 60.0)]  # crashes on day 52, a Wednesday
    dfs = {"X": pd.DataFrame({"dt": days, "high": close + 1, "low": close - 1, "close": close})}
    daily = supertrend_exit.in_sell_state(dfs, days, 5, 3.0, False)["X"]
    weekly = supertrend_exit.in_sell_state(dfs, days, 5, 2.0, True)["X"]
    assert days[52].day_name() == "Wednesday"
    assert daily.idxmax() == days[53] and daily.iloc[53:].all()
    assert weekly.idxmax() == days[55] and weekly.iloc[55:].all()  # the Monday after
