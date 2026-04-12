"""
tests/test_validators.py
------------------------
Unit tests for calculator/validators.py — parse_date() and related helpers.
"""

from datetime import date, datetime

import pytest

from calculator.validators import (
    parse_date,
    validate_asset_type,
    validate_date_pair,
    validate_expense,
    validate_positive_number,
)


class TestParseDate:
    """Tests for parse_date() across all supported format strings."""

    def test_dd_mm_yyyy_hyphen(self):
        d, err = parse_date("25-03-2024")
        assert err == ""
        assert d == date(2024, 3, 25)

    def test_dd_mm_yyyy_slash(self):
        d, err = parse_date("25/03/2024")
        assert err == ""
        assert d == date(2024, 3, 25)

    def test_yyyy_mm_dd(self):
        d, err = parse_date("2024-03-25")
        assert err == ""
        assert d == date(2024, 3, 25)

    def test_dd_month_yyyy(self):
        d, err = parse_date("25 Mar 2024")
        assert err == ""
        assert d == date(2024, 3, 25)

    def test_dd_month_long_yyyy(self):
        d, err = parse_date("25 March 2024")
        assert err == ""
        assert d == date(2024, 3, 25)

    def test_month_dd_yyyy_us(self):
        d, err = parse_date("Mar 25, 2024")
        assert err == ""
        assert d == date(2024, 3, 25)

    def test_datetime_object(self):
        dt = datetime(2024, 5, 10, 12, 0, 0)
        d, err = parse_date(dt)
        assert err == ""
        assert d == date(2024, 5, 10)

    def test_date_object_passthrough(self):
        orig = date(2024, 7, 4)
        d, err = parse_date(orig)
        assert err == ""
        assert d == orig

    def test_none_returns_error(self):
        d, err = parse_date(None)
        assert d is None
        assert err != ""

    def test_empty_string_returns_error(self):
        d, err = parse_date("")
        assert d is None
        assert err != ""

    def test_invalid_string_returns_error(self):
        d, err = parse_date("not-a-date")
        assert d is None
        assert err != ""

    def test_two_digit_year(self):
        d, err = parse_date("25-03-24")
        assert err == ""
        assert d == date(2024, 3, 25)


class TestValidatePositiveNumber:
    def test_integer_string(self):
        val, err = validate_positive_number("50000", "Buy Value")
        assert err == ""
        assert val == pytest.approx(50_000.0)

    def test_float_string(self):
        val, err = validate_positive_number("1234.56", "Buy Value")
        assert err == ""
        assert val == pytest.approx(1234.56)

    def test_with_currency_symbol(self):
        val, err = validate_positive_number("₹1,23,456.78", "Buy Value")
        assert err == ""
        assert val == pytest.approx(123_456.78)

    def test_zero_is_valid(self):
        val, err = validate_positive_number("0", "Buy Value")
        assert err == ""
        assert val == 0.0

    def test_negative_returns_error(self):
        val, err = validate_positive_number("-100", "Buy Value")
        assert val is None
        assert err != ""

    def test_none_returns_error(self):
        val, err = validate_positive_number(None, "Buy Value")
        assert val is None
        assert err != ""

    def test_non_numeric_returns_error(self):
        val, err = validate_positive_number("N/A", "Buy Value")
        assert val is None
        assert err != ""


class TestValidateExpense:
    def test_none_defaults_to_zero(self):
        val, err = validate_expense(None)
        assert err == ""
        assert val == 0.0

    def test_empty_string_defaults_to_zero(self):
        val, err = validate_expense("")
        assert err == ""
        assert val == 0.0

    def test_valid_amount(self):
        val, err = validate_expense("250.5")
        assert err == ""
        assert val == pytest.approx(250.5)

    def test_negative_returns_error(self):
        val, err = validate_expense("-50")
        assert err != ""


class TestValidateAssetType:
    def test_equity_lowercase(self):
        val, err = validate_asset_type("equity")
        assert val == "equity"
        assert err == ""

    def test_equity_listed_shares(self):
        val, err = validate_asset_type("Equity (Listed Shares / Equity MF)")
        assert val == "equity"

    def test_other_assets(self):
        val, err = validate_asset_type("Other Assets")
        assert val == "other"

    def test_gold(self):
        val, err = validate_asset_type("gold")
        assert val == "other"

    def test_unknown_defaults_to_equity(self):
        val, err = validate_asset_type("some unknown type")
        assert val == "equity"
        assert err == ""


class TestValidateDatePair:
    def test_valid_pair(self):
        buy, sell, err = validate_date_pair("01-01-2023", "01-06-2023")
        assert err == ""
        assert buy == date(2023, 1, 1)
        assert sell == date(2023, 6, 1)

    def test_sell_before_buy_returns_error(self):
        buy, sell, err = validate_date_pair("01-06-2023", "01-01-2023")
        assert err != ""
        assert buy is None

    def test_same_date_is_valid(self):
        buy, sell, err = validate_date_pair("01-03-2024", "01-03-2024")
        assert err == ""
        assert buy == sell
