"""
tests/test_tax.py
=================
Unit tests for Indian capital-gains tax (src/tax.py) and its use in the backtester.
"""

import pandas as pd
import pytest

from src.config import ChargesConfig, TaxConfig, load_config
from src.tax import CapitalGainsTaxBook, fy_label, fy_of, is_long_term, regime_for

CESS = 1.04
T = pd.Timestamp


def test_fy_helpers():
    assert fy_of(T("2024-03-31")) == 2023
    assert fy_of(T("2024-04-01")) == 2024
    assert fy_label(2024) == "FY 2024-25"


def test_holding_period_boundary():
    assert not is_long_term(T("2023-05-10"), T("2024-05-10"))  # exactly 12 months => short-term
    assert is_long_term(T("2023-05-10"), T("2024-05-11"))


def test_regime_switch_on_23_july_2024():
    cfg = TaxConfig()
    assert regime_for(T("2024-07-22"), cfg)[1]["stcg_pct"] == 15.0
    assert regime_for(T("2024-07-23"), cfg)[1]["stcg_pct"] == 20.0
    assert regime_for(T("2024-07-23"), cfg)[1]["ltcg_exemption"] == 125000.0


def test_stcg_old_and_new_rates_in_same_fy():
    book = CapitalGainsTaxBook(TaxConfig())
    book.record(T("2024-05-01"), "ST", 100000.0)  # 15%
    book.record(T("2024-09-01"), "ST", 100000.0)  # 20%
    r = book.settle_fy(2024)
    assert r.tax == pytest.approx((15000 + 20000) * CESS)


def test_ltcg_exemption_new_regime():
    book = CapitalGainsTaxBook(TaxConfig())
    book.record(T("2025-06-01"), "LT", 200000.0)
    r = book.settle_fy(2025)
    assert r.exemption_used == pytest.approx(125000.0)
    assert r.tax == pytest.approx(75000 * 0.125 * CESS)


def test_ltcg_exemption_old_regime():
    book = CapitalGainsTaxBook(TaxConfig())
    book.record(T("2022-06-01"), "LT", 150000.0)
    r = book.settle_fy(2022)
    assert r.tax == pytest.approx(50000 * 0.10 * CESS)


def test_st_loss_offsets_lt_gain_but_lt_loss_does_not_offset_st_gain():
    book = CapitalGainsTaxBook(TaxConfig())
    book.record(T("2025-06-01"), "LT", 300000.0)
    book.record(T("2025-07-01"), "ST", -100000.0)
    r = book.settle_fy(2025)
    # 300k LT - 100k ST loss - 125k exemption = 75k @ 12.5%
    assert r.tax == pytest.approx(75000 * 0.125 * CESS)

    book2 = CapitalGainsTaxBook(TaxConfig())
    book2.record(T("2025-06-01"), "ST", 100000.0)
    book2.record(T("2025-07-01"), "LT", -100000.0)
    r2 = book2.settle_fy(2025)
    assert r2.tax == pytest.approx(100000 * 0.20 * CESS)  # LT loss cannot offset ST gain
    assert r2.carry_forward == pytest.approx(100000.0)


def test_loss_carry_forward_and_expiry():
    cfg = TaxConfig(loss_carry_forward_years=8)
    book = CapitalGainsTaxBook(cfg)
    book.record(T("2020-06-01"), "ST", -50000.0)
    assert book.settle_fy(2020).tax == 0.0
    book.record(T("2021-06-01"), "ST", 80000.0)
    r = book.settle_fy(2021)
    assert r.bf_losses_used == pytest.approx(50000.0)
    assert r.tax == pytest.approx(30000 * 0.15 * CESS)

    old = CapitalGainsTaxBook(cfg)
    old.record(T("2010-06-01"), "ST", -50000.0)
    old.settle_fy(2010)
    old.record(T("2019-06-01"), "ST", 50000.0)  # 9 FYs later => loss expired
    assert old.settle_fy(2019).tax == pytest.approx(50000 * 0.15 * CESS)


def test_preview_does_not_mutate_book():
    book = CapitalGainsTaxBook(TaxConfig())
    book.record(T("2025-06-01"), "ST", 10000.0)
    preview = book.preview_fy(2025, [(T("2025-12-01"), "ST", 10000.0)])
    assert preview.tax == pytest.approx(4000 * CESS)
    assert book.settle_fy(2025).tax == pytest.approx(2000 * CESS)


def test_settings_yaml_loads_tax():
    cfg = load_config()
    assert cfg.tax.enabled is True
    assert cfg.tax.cess_pct == 4.0
    assert len(cfg.tax.regimes) == 2
    assert cfg.tax.regimes[-1]["ltcg_pct"] == 12.5


def test_backtest_pays_tax():
    from scripts.backtest import PortfolioBacktester
    from tests.test_charges import _trending_stock

    def run(tax):
        bt = PortfolioBacktester(
            initial_capital=200000.0, max_positions=5, use_market_regime=False,
            start_date="2024-06-01", partial_tp_enabled=False,
            charges_cfg=ChargesConfig(), tax_cfg=tax,
        )
        return bt.run({f"SYN{i}": _trending_stock(i) for i in range(4)})

    pre = run(None)
    post = run(TaxConfig())
    assert pre["total_tax"] == 0.0 and not pre["tax_enabled"]
    assert post["tax_enabled"]
    assert post["total_tax"] == pytest.approx(sum(r.tax for r in post["tax_by_fy"]))
    assert post["yearly_df"]["tax"].sum() == pytest.approx(post["total_tax"])
    if post["total_tax"] > 0:
        assert post["ending_equity"] < pre["ending_equity"]
