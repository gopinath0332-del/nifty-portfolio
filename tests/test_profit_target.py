"""Choosing the profit target (scripts/test_profit_target.py)."""

import pandas as pd
import pytest

from scripts import test_profit_target as pt


def test_a_lone_spike_is_not_chosen():
    assert pt.choose(pd.Series({"a": 10.0, "b": 90.0, "c": 10.0, "d": 60.0, "e": 65.0, "f": 60.0, "g": 10.0})) == "e"


def test_growth_of_each_half():
    df = pt.with_halves(pd.DataFrame([{y: 10.0 if y < "2022" else 0.0 for y in pt.be.YEARS}]))
    assert df[pt.EARLY][0] == pytest.approx((1.1 ** 5 - 1) * 100)
    assert df[pt.LATE][0] == pytest.approx(0)


def test_rules_look_at_the_target_on_the_check_only():
    assert pt.rules("+70%") == {"take_profit": 0.7, "take_daily": False}
    assert pt.rules(pt.be.LIVE) == {}
