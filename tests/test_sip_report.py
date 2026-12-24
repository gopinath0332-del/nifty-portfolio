"""Monthly additions in the monthly momentum backtest and the measures in scripts/sip_report.py."""

import pandas as pd
import pytest

from scripts import sip_report as sip
from scripts import test_monthly_momentum as mm
from scripts.backtest import PortfolioBacktester
from src.config import ChargesConfig, TaxConfig

FREE = ChargesConfig(enabled=False)


def prices(days, names=60):
    return pd.DataFrame(100.0, index=days, columns=[f"S{i:02d}" for i in range(1, names + 1)])


def test_additions_are_not_counted_as_profit():
    px = prices(pd.bdate_range("2024-01-01", "2024-06-28"))
    deposits = sip.month_starts(px.index, 5_000.0)
    assert [f"{d:%Y-%m-%d}" for d in deposits] == ["2024-02-01", "2024-03-01", "2024-04-01", "2024-05-01", "2024-06-03"]
    r = mm.simulate(px, px, {px.index[5]: list(px)}, 100_000.0, FREE, TaxConfig(), deposits=deposits)
    equity = r["curve"]["equity"]
    assert equity.iloc[-1] == pytest.approx(125_000)
    assert sip.unit_value(equity, deposits, 100_000.0).tolist() == pytest.approx([100_000.0] * (len(px) + 1))
    assert sip.own_return(equity, deposits, 100_000.0) == pytest.approx(0, abs=0.01)


def test_unit_value_shows_a_fall_that_an_addition_hides():
    days = pd.bdate_range("2024-01-31", periods=2)
    equity = pd.Series([100.0, 100.0], days)  # 25 added, then a 20% fall
    assert sip.unit_value(equity, {days[1]: 25.0}, 100.0).tolist() == pytest.approx([100, 100, 80])


def test_addition_waits_while_all_slots_are_full_and_then_makes_the_next_purchase_bigger():
    px = prices(pd.bdate_range("2024-01-01", periods=4))
    names, days = list(px), px.index
    fallen = names[1:51] + ["S01"] + names[51:]  # S01 falls to rank 51 and is sold
    r = mm.simulate(px, px, {days[0]: names, days[2]: names, days[3]: fallen}, 100_000.0, FREE, TaxConfig(), deposits={days[1]: 20_000.0})
    assert r["curve"]["cash"].tolist() == pytest.approx([0, 20_000, 20_000, 19_000])  # sold for 5,000, bought for 1,20,000 / 20
    assert r["still_held"][-1]["qty"] == 60 and r["top_ups"] == 0


def test_an_addition_on_a_day_without_prices_is_refused():
    px = prices(pd.bdate_range("2024-01-01", periods=2))
    with pytest.raises(AssertionError):
        mm.simulate(px, px, {}, 100_000.0, FREE, TaxConfig(), deposits={pd.Timestamp("2024-01-06"): 1.0})


def test_index_gets_the_same_money():
    days = pd.bdate_range("2024-01-01", periods=3)
    got = sip.with_deposits(pd.Series([100.0, 110.0, 121.0], days), {days[2]: 90.0}, 100.0)
    assert got.tolist() == pytest.approx([110, 220])


def test_account_adds_up_to_the_tax_that_was_paid():
    px = prices(pd.bdate_range("2024-01-01", periods=5))
    px.loc[px.index[2]:, "S01"] = 150.0
    px.loc[px.index[3]:, "S02"] = 80.0
    names, days, charges = list(px), px.index, ChargesConfig()
    deposits = {days[1]: 20_000.0}
    run = mm.simulate(px, px, {days[0]: names, days[3]: names[1:51] + ["S01"] + names[51:]}, 100_000.0, charges, TaxConfig(), deposits=deposits)
    d = sip.daily_account(run, deposits, 100_000.0, charges)
    assert run["tax"] > 0 and d["tax"].tolist() == pytest.approx([0, 0, 0, 0, run["tax"]], abs=1e-6)
    assert d["paid"].tolist() == [100_000, 120_000, 120_000, 120_000, 120_000] and d["held"].tolist() == [20] * 5
    assert d["invested"].iloc[0] == 20 * 49 * 100
    assert (d["paid"] + d["realised"] + d["unrealised"] - d["tax"]).tolist() == pytest.approx(run["curve"]["equity"].tolist())


def test_candles_stamped_during_the_day_share_the_day_with_the_others(tmp_path):
    days = pd.bdate_range("2018-01-01", periods=80)
    for name, time in (("AAA", "00:00:00"), ("BBB", "09:15:00")):
        pd.DataFrame({"date": [f"{d:%Y-%m-%d} {time}+05:30" for d in days], **dict.fromkeys(("open", "high", "low", "close"), 100.0), "volume": 1_000}
                     ).to_csv(tmp_path / f"{name}_1.csv", index=False)
    data = PortfolioBacktester(universe_csv=None).load_universe_data(str(tmp_path), ["AAA", "BBB"])
    assert list(data["AAA"]["dt"]) == list(data["BBB"]["dt"]) == list(days)


def test_year_returns_include_a_first_year_that_starts_in_june():
    value = pd.Series([100.0, 110.0, 120.0, 60.0], pd.to_datetime(["2018-05-31", "2018-06-01", "2018-12-31", "2019-12-31"]))
    assert sip.year_returns(value).to_dict() == pytest.approx({2018: 20.0, 2019: -50.0})
