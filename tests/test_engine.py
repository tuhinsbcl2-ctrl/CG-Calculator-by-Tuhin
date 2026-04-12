"""
tests/test_engine.py
---------------------
Unit tests for calculator/engine.py — calculate_gain(), _months_between(),
and holding-period boundary conditions for LTCG/STCG classification.
"""

from datetime import date

import pytest

from calculator.engine import (
    _months_between,
    calculate_gain,
    format_holding_period,
    format_inr,
)

# ---------------------------------------------------------------------------
# _months_between — day-awareness tests
# ---------------------------------------------------------------------------

class TestMonthsBetween:
    def test_exact_months_same_day(self):
        assert _months_between(date(2023, 1, 1), date(2024, 1, 1)) == 12

    def test_end_day_before_start_day_subtracts_one(self):
        # Buy 15-Jan-2023, Sell 10-Jan-2024: has NOT yet reached 12 full months
        assert _months_between(date(2023, 1, 15), date(2024, 1, 10)) == 11

    def test_end_day_after_start_day(self):
        # Buy 01-Jan-2023, Sell 15-Jan-2024: 12 full months + 14 extra days
        assert _months_between(date(2023, 1, 1), date(2024, 1, 15)) == 12

    def test_same_month(self):
        assert _months_between(date(2024, 3, 1), date(2024, 3, 31)) == 0

    def test_february_end_day_before_start_day(self):
        # Buy 31-Jan-2024, Sell 28-Feb-2024: Feb 28 < Jan 31 → 0 months
        assert _months_between(date(2024, 1, 31), date(2024, 2, 28)) == 0

    def test_cross_year(self):
        assert _months_between(date(2021, 6, 15), date(2023, 6, 15)) == 24

    def test_zero_same_date(self):
        d = date(2024, 6, 1)
        assert _months_between(d, d) == 0


# ---------------------------------------------------------------------------
# calculate_gain — happy path, negative gain, edge cases
# ---------------------------------------------------------------------------

class TestCalculateGain:
    def test_basic_profit(self):
        result = calculate_gain(
            buy_date=date(2022, 1, 1),
            sell_date=date(2023, 6, 1),
            buy_value=50_000.0,
            sell_value=75_000.0,
            expenses=500.0,
            asset_type="equity",
        )
        assert result.capital_gain == pytest.approx(24_500.0)
        assert result.gain_type == "LTCG"

    def test_basic_loss(self):
        result = calculate_gain(
            buy_date=date(2024, 1, 1),
            sell_date=date(2024, 6, 1),
            buy_value=80_000.0,
            sell_value=60_000.0,
        )
        assert result.capital_gain == pytest.approx(-20_000.0)
        assert result.gain_type == "STCG"

    def test_zero_expenses_default(self):
        result = calculate_gain(
            buy_date=date(2023, 1, 1),
            sell_date=date(2024, 2, 1),
            buy_value=10_000.0,
            sell_value=12_000.0,
        )
        assert result.expenses == 0.0
        assert result.capital_gain == pytest.approx(2_000.0)

    def test_sell_before_buy_raises(self):
        with pytest.raises(ValueError, match="Sale date"):
            calculate_gain(
                buy_date=date(2024, 6, 1),
                sell_date=date(2024, 1, 1),
                buy_value=10_000.0,
                sell_value=12_000.0,
            )

    def test_negative_buy_value_raises(self):
        with pytest.raises(ValueError):
            calculate_gain(
                buy_date=date(2024, 1, 1),
                sell_date=date(2024, 6, 1),
                buy_value=-500.0,
                sell_value=12_000.0,
            )

    def test_negative_sell_value_raises(self):
        with pytest.raises(ValueError):
            calculate_gain(
                buy_date=date(2024, 1, 1),
                sell_date=date(2024, 6, 1),
                buy_value=10_000.0,
                sell_value=-1.0,
            )

    def test_negative_expenses_raises(self):
        with pytest.raises(ValueError):
            calculate_gain(
                buy_date=date(2024, 1, 1),
                sell_date=date(2024, 6, 1),
                buy_value=10_000.0,
                sell_value=12_000.0,
                expenses=-100.0,
            )

    def test_same_day_buy_sell(self):
        result = calculate_gain(
            buy_date=date(2024, 3, 15),
            sell_date=date(2024, 3, 15),
            buy_value=5_000.0,
            sell_value=5_100.0,
        )
        assert result.holding_days == 0
        assert result.gain_type == "STCG"


# ---------------------------------------------------------------------------
# Holding-period boundary — LTCG / STCG thresholds
# ---------------------------------------------------------------------------

class TestHoldingPeriodClassification:
    """Equity: LTCG if > 12 full months; Other: LTCG if > 24 full months."""

    # ── Equity ──────────────────────────────────────────────────────────────

    def test_equity_exactly_12_months_same_day_is_stcg(self):
        # Buy 01-Jan-2023, Sell 01-Jan-2024 → exactly 12 months (not > 12)
        r = calculate_gain(date(2023, 1, 1), date(2024, 1, 1), 1000, 1500, asset_type="equity")
        assert r.holding_months == 12
        assert r.gain_type == "STCG"

    def test_equity_13_months_is_ltcg(self):
        # Buy 01-Jan-2023, Sell 01-Feb-2024 → 13 full months
        r = calculate_gain(date(2023, 1, 1), date(2024, 2, 1), 1000, 1500, asset_type="equity")
        assert r.holding_months == 13
        assert r.gain_type == "LTCG"

    def test_equity_day_before_12_months_is_stcg(self):
        # Buy 15-Jan-2023, Sell 10-Jan-2024 → 11 months (day-aware)
        r = calculate_gain(date(2023, 1, 15), date(2024, 1, 10), 1000, 1500, asset_type="equity")
        assert r.holding_months == 11
        assert r.gain_type == "STCG"

    def test_equity_day_after_12_months_is_ltcg(self):
        # Buy 15-Jan-2023, Sell 20-Jan-2024 → 12 months (exactly, day-aware)
        r = calculate_gain(date(2023, 1, 15), date(2024, 1, 20), 1000, 1500, asset_type="equity")
        assert r.holding_months == 12
        assert r.gain_type == "STCG"  # 12 is not > 12

    def test_equity_12_months_plus_1_day_is_stcg(self):
        # Still need *more than* 12 months
        r = calculate_gain(date(2023, 1, 1), date(2024, 1, 1), 1000, 1500, asset_type="equity")
        assert r.gain_type == "STCG"

    # ── Other assets ────────────────────────────────────────────────────────

    def test_other_exactly_24_months_is_stcg(self):
        r = calculate_gain(date(2022, 1, 1), date(2024, 1, 1), 1000, 1500, asset_type="other")
        assert r.holding_months == 24
        assert r.gain_type == "STCG"

    def test_other_25_months_is_ltcg(self):
        r = calculate_gain(date(2022, 1, 1), date(2024, 2, 1), 1000, 1500, asset_type="other")
        assert r.holding_months == 25
        assert r.gain_type == "LTCG"

    def test_other_day_aware_just_under_24_months_is_stcg(self):
        # Buy 15-Jan-2022, Sell 10-Jan-2024 → 23 months (day-aware)
        r = calculate_gain(date(2022, 1, 15), date(2024, 1, 10), 1000, 1500, asset_type="other")
        assert r.holding_months == 23
        assert r.gain_type == "STCG"


# ---------------------------------------------------------------------------
# format_holding_period
# ---------------------------------------------------------------------------

class TestFormatHoldingPeriod:
    def test_zero_days(self):
        assert format_holding_period(0) == "0 days"

    def test_negative_days(self):
        assert format_holding_period(-5) == "0 days"

    def test_one_day(self):
        assert format_holding_period(1) == "1 day"

    def test_one_year(self):
        result = format_holding_period(365)
        assert "1 year" in result

    def test_plural_years(self):
        result = format_holding_period(730)
        assert "2 years" in result


# ---------------------------------------------------------------------------
# format_inr
# ---------------------------------------------------------------------------

class TestFormatInr:
    def test_zero(self):
        assert format_inr(0) == "₹0.00"

    def test_thousands(self):
        assert format_inr(1000) == "₹1,000.00"

    def test_lakhs(self):
        assert format_inr(100_000) == "₹1,00,000.00"

    def test_crore(self):
        assert format_inr(10_000_000) == "₹1,00,00,000.00"

    def test_negative(self):
        result = format_inr(-5000)
        assert "₹5,000.00" in result
        assert "−" in result
