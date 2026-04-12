"""
tests/test_excel_handler.py
---------------------------
Unit tests for calculator/excel_handler.py — detect_columns() and read_csv().
"""

import csv
import os
import tempfile

import pytest

from calculator.excel_handler import detect_columns, read_csv

# ---------------------------------------------------------------------------
# detect_columns
# ---------------------------------------------------------------------------

class TestDetectColumns:
    def test_standard_headers(self):
        headers = ["buy date", "sell date", "buy value", "sell value", "expenses", "asset type"]
        result = detect_columns(headers)
        assert result["buy_date"] == 0
        assert result["sell_date"] == 1
        assert result["buy_value"] == 2
        assert result["sell_value"] == 3
        assert result["expenses"] == 4
        assert result["asset_type"] == 5

    def test_alternate_names(self):
        headers = ["purchase date", "sale date", "cost price", "exit price"]
        result = detect_columns(headers)
        assert result["buy_date"] == 0
        assert result["sell_date"] == 1
        assert result["buy_value"] == 2
        assert result["sell_value"] == 3

    def test_missing_columns_are_none(self):
        headers = ["buy date", "sell date"]
        result = detect_columns(headers)
        assert result["buy_value"] is None
        assert result["sell_value"] is None

    def test_cost_not_mapped_to_expenses(self):
        """'cost' keyword removed from expenses — should NOT match expenses."""
        headers = ["buy date", "sell date", "cost", "sale value"]
        result = detect_columns(headers)
        # 'cost' should map to buy_value (keyword present there), not expenses
        assert result["buy_value"] == 2
        assert result["expenses"] is None

    def test_case_insensitive(self):
        headers = ["BUY DATE", "SELL DATE", "BUY VALUE", "SELL VALUE"]
        # headers should already be lowercased before calling detect_columns
        lower = [h.lower() for h in headers]
        result = detect_columns(lower)
        assert result["buy_date"] == 0
        assert result["sell_date"] == 1

    def test_no_duplicate_index_assignment(self):
        """Each column index should be assigned to at most one canonical field."""
        headers = ["buy date", "sell date", "buy value", "sell value", "brokerage", "type"]
        result = detect_columns(headers)
        assigned = [v for v in result.values() if v is not None]
        assert len(assigned) == len(set(assigned)), "Duplicate index assignments found"


# ---------------------------------------------------------------------------
# read_csv
# ---------------------------------------------------------------------------

def _write_csv(rows, headers=None):
    """Helper: write rows to a temp CSV file and return its path."""
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="")
    writer = csv.writer(tmp)
    if headers:
        writer.writerow(headers)
    writer.writerows(rows)
    tmp.close()
    return tmp.name


class TestReadCsv:
    def test_basic_happy_path(self):
        path = _write_csv(
            headers=["Buy Date", "Sell Date", "Buy Value", "Sell Value", "Asset Type", "Expenses"],
            rows=[
                ["01-01-2022", "01-06-2023", "50000", "75000", "Equity", "500"],
            ],
        )
        try:
            results, errors = read_csv(path)
            assert len(errors) == 0
            assert len(results) == 1
            r = results[0]
            assert r.buy_value == pytest.approx(50_000.0)
            assert r.sell_value == pytest.approx(75_000.0)
            assert r.expenses == pytest.approx(500.0)
            assert r.gain_type == "LTCG"
        finally:
            os.unlink(path)

    def test_missing_required_columns_raises(self):
        path = _write_csv(
            headers=["Foo", "Bar"],
            rows=[["a", "b"]],
        )
        try:
            with pytest.raises(ValueError, match="required columns"):
                read_csv(path)
        finally:
            os.unlink(path)

    def test_invalid_row_logged_as_error(self):
        path = _write_csv(
            headers=["Buy Date", "Sell Date", "Buy Value", "Sell Value"],
            rows=[
                ["01-01-2024", "not-a-date", "5000", "6000"],
            ],
        )
        try:
            results, errors = read_csv(path)
            assert len(errors) == 1
            assert len(results) == 0
        finally:
            os.unlink(path)

    def test_empty_rows_are_skipped(self):
        path = _write_csv(
            headers=["Buy Date", "Sell Date", "Buy Value", "Sell Value"],
            rows=[
                ["01-01-2022", "01-06-2023", "50000", "75000"],
                ["", "", "", ""],
                ["01-03-2023", "01-12-2023", "30000", "35000"],
            ],
        )
        try:
            results, errors = read_csv(path)
            assert len(results) == 2
            assert len(errors) == 0
        finally:
            os.unlink(path)

    def test_file_not_found_raises(self):
        with pytest.raises(FileNotFoundError):
            read_csv("/tmp/nonexistent_file_xyz.csv")

    def test_default_asset_type_is_equity(self):
        path = _write_csv(
            headers=["Buy Date", "Sell Date", "Buy Value", "Sell Value"],
            rows=[["01-01-2022", "01-06-2023", "50000", "75000"]],
        )
        try:
            results, errors = read_csv(path)
            assert results[0].asset_type == "equity"
        finally:
            os.unlink(path)
