"""
tests/test_tax_rates.py
-----------------------
Unit tests for calculator/tax_rates.py — calculate_tax() for each FY and
surcharge calculation.
"""

import pytest

from calculator.tax_rates import FY_LIST, calculate_tax, get_surcharge_rate, get_tax_rates

# ---------------------------------------------------------------------------
# get_tax_rates
# ---------------------------------------------------------------------------

class TestGetTaxRates:
    def test_all_fy_defined(self):
        for fy in FY_LIST:
            rates = get_tax_rates(fy)
            assert "equity" in rates
            assert "other" in rates
            assert "cess_rate" in rates

    def test_unknown_fy_raises(self):
        with pytest.raises(KeyError):
            get_tax_rates("FY 1999-00")


# ---------------------------------------------------------------------------
# calculate_tax — FY-wise validation
# ---------------------------------------------------------------------------

class TestCalculateTaxFy202425:
    FY = "FY 2024-25"

    def test_equity_ltcg_below_exemption(self):
        result = calculate_tax(ltcg=80_000, stcg=0, asset_type="equity", fy=self.FY)
        # ₹80k < ₹1L exemption → taxable = 0 → no tax
        assert result["ltcg_tax"] == 0.0
        assert result["total_tax_payable"] == 0.0

    def test_equity_ltcg_above_exemption(self):
        result = calculate_tax(ltcg=2_00_000, stcg=0, asset_type="equity", fy=self.FY)
        # taxable LTCG = 2L - 1L exemption = 1L at 10% = ₹10,000
        assert result["ltcg_tax"] == pytest.approx(10_000.0)

    def test_equity_stcg(self):
        result = calculate_tax(ltcg=0, stcg=50_000, asset_type="equity", fy=self.FY)
        # 50k at 15% = 7,500
        assert result["stcg_tax"] == pytest.approx(7_500.0)

    def test_cess_applied(self):
        result = calculate_tax(ltcg=0, stcg=1_00_000, asset_type="equity", fy=self.FY)
        # 1L at 15% = 15,000 base; cess = 600
        assert result["cess"] == pytest.approx(600.0)
        assert result["total_tax_payable"] == pytest.approx(15_600.0)

    def test_negative_gain_no_tax(self):
        result = calculate_tax(ltcg=-50_000, stcg=-20_000, asset_type="equity", fy=self.FY)
        assert result["ltcg_tax"] == 0.0
        assert result["stcg_tax"] == 0.0
        assert result["total_tax_payable"] == 0.0


class TestCalculateTaxFy202526:
    FY = "FY 2025-26"

    def test_equity_ltcg_rate_12_5_percent(self):
        result = calculate_tax(ltcg=2_25_000, stcg=0, asset_type="equity", fy=self.FY)
        # taxable LTCG = 2.25L - 1.25L = 1L at 12.5% = 12,500
        assert result["ltcg_tax"] == pytest.approx(12_500.0)

    def test_equity_stcg_rate_20_percent(self):
        result = calculate_tax(ltcg=0, stcg=50_000, asset_type="equity", fy=self.FY)
        # 50k at 20% = 10,000
        assert result["stcg_tax"] == pytest.approx(10_000.0)

    def test_other_ltcg_no_indexation(self):
        result = calculate_tax(ltcg=5_00_000, stcg=0, asset_type="other", fy=self.FY)
        # 5L at 12.5% = 62,500
        assert result["ltcg_tax"] == pytest.approx(62_500.0)


class TestCalculateTaxFy202627:
    FY = "FY 2026-27"

    def test_same_rates_as_fy2526_equity_ltcg(self):
        r1 = calculate_tax(ltcg=3_00_000, stcg=0, asset_type="equity", fy="FY 2025-26")
        r2 = calculate_tax(ltcg=3_00_000, stcg=0, asset_type="equity", fy=self.FY)
        assert r1["ltcg_tax"] == r2["ltcg_tax"]


# ---------------------------------------------------------------------------
# Surcharge
# ---------------------------------------------------------------------------

class TestGetSurchargeRate:
    def test_below_threshold_no_surcharge(self):
        assert get_surcharge_rate(30_00_000) == 0.0

    def test_above_50_lakh(self):
        assert get_surcharge_rate(60_00_000) == pytest.approx(0.10)

    def test_above_1_crore(self):
        assert get_surcharge_rate(1_10_00_000) == pytest.approx(0.15)

    def test_above_2_crore(self):
        assert get_surcharge_rate(2_50_00_000) == pytest.approx(0.25)

    def test_above_5_crore(self):
        assert get_surcharge_rate(6_00_00_000) == pytest.approx(0.37)

    def test_equity_ltcg_cap_at_15_percent(self):
        # Even above ₹5 crore, equity LTCG surcharge is capped at 15%
        assert get_surcharge_rate(6_00_00_000, is_equity_ltcg=True) == pytest.approx(0.15)


class TestCalculateTaxWithSurcharge:
    def test_no_surcharge_by_default(self):
        r = calculate_tax(ltcg=2_00_000, stcg=0, asset_type="equity", fy="FY 2025-26")
        assert r["surcharge"] == 0.0

    def test_surcharge_applied_when_opted_in(self):
        # 2L LTCG equity, taxable = 75k at 12.5% = 9,375
        # total income > 50L → 10% surcharge on 9,375 = 937.5
        r = calculate_tax(
            ltcg=2_00_000, stcg=0, asset_type="equity",
            fy="FY 2025-26", total_income=60_00_000, apply_surcharge=True
        )
        assert r["surcharge"] > 0.0
