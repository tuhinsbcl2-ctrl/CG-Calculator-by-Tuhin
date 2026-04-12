"""
excel_handler.py
----------------
Handles reading .xlsx and .csv files exported from various Indian trading
platforms (Groww, Zerodha, 5Paisa, Angel One, Upstox, Paytm Money, HDFC
Securities, Dhan, M Stock, etc.) using dynamic column detection and
normalisation.

Also provides functions to export results to .xlsx.
"""

import csv
import os
from typing import Any, Dict, List, Optional, Tuple

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from calculator.engine import GainResult, aggregate_results
from calculator.validators import (
    parse_date,
    validate_asset_type,
    validate_expense,
    validate_positive_number,
)

# ---------------------------------------------------------------------------
# Column name keyword maps for fuzzy detection
# Keys are canonical names; values are lists of substrings to look for
# (case-insensitive, partial match).
# ---------------------------------------------------------------------------

_COLUMN_KEYWORDS: Dict[str, List[str]] = {
    "buy_date": [
        "buy date", "purchase date", "trade date", "buy_date",
        "date of purchase", "entry date", "open date", "bought date",
        "invest", "acquisition date", "buy dt", "purchasedate",
    ],
    "sell_date": [
        "sell date", "sale date", "exit date", "sell_date",
        "date of sale", "closing date", "sold date", "selldate",
        "sell dt", "redemption date",
    ],
    "buy_value": [
        "buy value", "buy price", "purchase price", "cost price",
        "buy_value", "buy_price", "avg cost", "buy avg", "average cost",
        "purchase value", "cost", "invested amount", "investment",
        "buy amount", "purchase amount", "buyvalue", "purchase_price",
    ],
    "sell_value": [
        "sell value", "sell price", "sale price", "exit price",
        "sell_value", "sell_price", "avg sell", "sell avg",
        "net value", "net proceeds", "redemption value", "sale value",
        "current value", "sell amount", "sale amount", "sellvalue",
    ],
    "asset_type": [
        "asset type", "asset_type", "instrument type", "segment",
        "category", "type", "security type",
    ],
    "expenses": [
        "expenses", "charges", "brokerage", "transaction charges",
        "stt", "fees", "commission", "expense",
    ],
}

# These are columns where we might accidentally match "cost" for both
# buy_value and expenses — buy_value takes priority.
_PRIORITY_ORDER = ["buy_date", "sell_date", "buy_value", "sell_value", "asset_type", "expenses"]


def _detect_header_row(ws) -> Tuple[int, List[str]]:
    """Find the first row that looks like a header row.

    Returns (row_index_1_based, list_of_header_strings_lower).
    Falls back to row 1 if no clear header found.
    """
    for row_idx in range(1, min(10, ws.max_row + 1)):
        row_values = [str(ws.cell(row=row_idx, column=c).value or "").strip()
                      for c in range(1, ws.max_column + 1)]
        # A header row typically has mostly string cells (not all empty/numeric)
        non_empty = [v for v in row_values if v and v.lower() != "none"]
        if len(non_empty) >= 2:
            # Check at least one value is clearly textual
            if any(not _is_numeric(v) for v in non_empty):
                return row_idx, [v.lower() for v in row_values]
    return 1, [str(ws.cell(row=1, column=c).value or "").lower().strip()
               for c in range(1, ws.max_column + 1)]


def _is_numeric(value: str) -> bool:
    """Return True if value looks like a number."""
    try:
        float(value.replace(",", "").replace("₹", "").replace("−", "-"))
        return True
    except ValueError:
        return False


def detect_columns(headers: List[str]) -> Dict[str, Optional[int]]:
    """Map canonical column names to 0-based column indices.

    Uses partial/substring matching (case-insensitive) against known keyword
    lists for each canonical column. First match wins.

    Args:
        headers: List of header strings (already lowercased).

    Returns:
        Dict mapping canonical names ('buy_date', 'sell_date', etc.)
        to 0-based column indices (or None if not found).
    """
    result: Dict[str, Optional[int]] = {col: None for col in _PRIORITY_ORDER}
    used_indices: set = set()

    for canonical in _PRIORITY_ORDER:
        keywords = _COLUMN_KEYWORDS[canonical]
        for idx, header in enumerate(headers):
            if idx in used_indices:
                continue
            # Direct or substring match
            for keyword in keywords:
                if keyword in header:
                    result[canonical] = idx
                    used_indices.add(idx)
                    break
            if result[canonical] is not None:
                break

    return result


def read_excel(file_path: str) -> Tuple[List[GainResult], List[Dict[str, Any]]]:
    """Read an Excel file and compute capital gains for each valid row.

    Args:
        file_path: Absolute path to the .xlsx file.

    Returns:
        (results, errors)
            results — list of GainResult objects for valid rows.
            errors  — list of dicts {row, message} for skipped rows.

    Raises:
        FileNotFoundError: If file does not exist.
        ValueError: If required columns cannot be detected.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active  # Use first/active sheet

    header_row_idx, headers = _detect_header_row(ws)

    col_map = detect_columns(headers)

    # Require at minimum: buy_date, sell_date, buy_value, sell_value
    required = ["buy_date", "sell_date", "buy_value", "sell_value"]
    missing = [c for c in required if col_map[c] is None]
    if missing:
        raise ValueError(
            f"Could not detect required columns: {', '.join(missing)}.\n"
            f"Detected headers: {[h for h in headers if h]}.\n"
            "Please check that your file has columns for Buy Date, Sell Date, "
            "Buy Value, and Sell Value."
        )

    results: List[GainResult] = []
    errors: List[Dict[str, Any]] = []

    # Iterate data rows (below header)
    for row_idx in range(header_row_idx + 1, ws.max_row + 1):
        row_num = row_idx  # 1-based for user messages

        def cell_val(canonical: str) -> Any:
            idx = col_map.get(canonical)
            if idx is None:
                return None
            return ws.cell(row=row_idx, column=idx + 1).value

        # Skip completely empty rows
        row_vals = [ws.cell(row=row_idx, column=c).value
                    for c in range(1, ws.max_column + 1)]
        if all(v is None or str(v).strip() == "" for v in row_vals):
            continue

        try:
            # --- Dates ---
            raw_buy_date = cell_val("buy_date")
            raw_sell_date = cell_val("sell_date")

            buy_date, buy_err = parse_date(raw_buy_date)
            if buy_err:
                raise ValueError(f"Buy date — {buy_err}")

            sell_date, sell_err = parse_date(raw_sell_date)
            if sell_err:
                raise ValueError(f"Sell date — {sell_err}")

            if sell_date < buy_date:
                raise ValueError("Sell date is before buy date.")

            # --- Values ---
            buy_val_raw = cell_val("buy_value")
            sell_val_raw = cell_val("sell_value")
            expense_raw = cell_val("expenses")

            buy_value, bv_err = validate_positive_number(buy_val_raw, "Buy Value")
            if bv_err:
                raise ValueError(bv_err)

            sell_value, sv_err = validate_positive_number(sell_val_raw, "Sell Value")
            if sv_err:
                raise ValueError(sv_err)

            expenses, exp_err = validate_expense(expense_raw)
            if exp_err:
                raise ValueError(exp_err)

            # --- Asset type (optional, default equity) ---
            raw_asset = cell_val("asset_type") or "equity"
            asset_type, _ = validate_asset_type(str(raw_asset))

            from calculator.engine import calculate_gain
            result = calculate_gain(
                buy_date=buy_date,
                sell_date=sell_date,
                buy_value=buy_value,
                sell_value=sell_value,
                expenses=expenses,
                asset_type=asset_type,
            )
            results.append(result)

        except Exception as exc:
            errors.append({"row": row_num, "message": str(exc)})

    return results, errors


def read_csv(file_path: str) -> Tuple[List[GainResult], List[Dict[str, Any]]]:
    """Read a CSV file and compute capital gains for each valid row.

    Produces the same (results, errors) structure as :func:`read_excel` so
    that callers can treat both formats identically.

    Args:
        file_path: Absolute path to the .csv file.

    Returns:
        (results, errors)
            results — list of GainResult objects for valid rows.
            errors  — list of dicts {row, message} for skipped rows.

    Raises:
        FileNotFoundError: If file does not exist.
        ValueError: If required columns cannot be detected.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        rows = list(reader)

    if not rows:
        raise ValueError("CSV file is empty.")

    # Find the first non-empty row as the header
    header_row_idx = 0
    for i, row in enumerate(rows):
        non_empty = [v.strip() for v in row if v.strip()]
        if len(non_empty) >= 2:
            header_row_idx = i
            break

    raw_headers = rows[header_row_idx]
    headers = [h.lower().strip() for h in raw_headers]

    col_map = detect_columns(headers)

    required = ["buy_date", "sell_date", "buy_value", "sell_value"]
    missing = [c for c in required if col_map[c] is None]
    if missing:
        raise ValueError(
            f"Could not detect required columns: {', '.join(missing)}.\n"
            f"Detected headers: {[h for h in headers if h]}.\n"
            "Please check that your file has columns for Buy Date, Sell Date, "
            "Buy Value, and Sell Value."
        )

    results: List[GainResult] = []
    errors: List[Dict[str, Any]] = []

    for row_idx, row in enumerate(rows[header_row_idx + 1:], start=header_row_idx + 2):
        # Skip completely empty rows
        if all(v.strip() == "" for v in row):
            continue

        # Pad short rows with empty strings to avoid index errors
        while len(row) <= max(v for v in col_map.values() if v is not None):
            row.append("")

        def cell_val(canonical: str) -> Any:
            idx = col_map.get(canonical)
            if idx is None:
                return None
            val = row[idx].strip() if idx < len(row) else None
            return val if val else None

        try:
            raw_buy_date = cell_val("buy_date")
            raw_sell_date = cell_val("sell_date")

            buy_date, buy_err = parse_date(raw_buy_date)
            if buy_err:
                raise ValueError(f"Buy date — {buy_err}")

            sell_date, sell_err = parse_date(raw_sell_date)
            if sell_err:
                raise ValueError(f"Sell date — {sell_err}")

            if sell_date < buy_date:
                raise ValueError("Sell date is before buy date.")

            buy_val_raw = cell_val("buy_value")
            sell_val_raw = cell_val("sell_value")
            expense_raw = cell_val("expenses")

            buy_value, bv_err = validate_positive_number(buy_val_raw, "Buy Value")
            if bv_err:
                raise ValueError(bv_err)

            sell_value, sv_err = validate_positive_number(sell_val_raw, "Sell Value")
            if sv_err:
                raise ValueError(sv_err)

            expenses, exp_err = validate_expense(expense_raw)
            if exp_err:
                raise ValueError(exp_err)

            raw_asset = cell_val("asset_type") or "equity"
            asset_type, _ = validate_asset_type(str(raw_asset))

            from calculator.engine import calculate_gain
            result = calculate_gain(
                buy_date=buy_date,
                sell_date=sell_date,
                buy_value=buy_value,
                sell_value=sell_value,
                expenses=expenses,
                asset_type=asset_type,
            )
            results.append(result)

        except Exception as exc:
            errors.append({"row": row_idx, "message": str(exc)})

    return results, errors

_HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
_HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
_ALT_FILL = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
_GAIN_FONT = Font(name="Calibri", size=10, color="1A5276")  # dark blue for gains
_LOSS_FONT = Font(name="Calibri", size=10, color="C0392B")  # red for losses
_THIN_BORDER = Border(
    left=Side(style="thin", color="BDC3C7"),
    right=Side(style="thin", color="BDC3C7"),
    top=Side(style="thin", color="BDC3C7"),
    bottom=Side(style="thin", color="BDC3C7"),
)


def _apply_header(ws, headers: List[str]) -> None:
    """Write styled header row."""
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _THIN_BORDER
    ws.row_dimensions[1].height = 28


def export_results_to_excel(
    results: List[GainResult],
    errors: List[Dict[str, Any]],
    output_path: str,
) -> None:
    """Export calculation results and error log to a formatted Excel file.

    Args:
        results: List of GainResult objects.
        errors:  List of error dicts from read_excel.
        output_path: Destination .xlsx file path.
    """
    wb = Workbook()

    # ── Sheet 1: Transactions ──────────────────────────────────────────────
    ws_txn = wb.active
    ws_txn.title = "Transactions"

    txn_headers = [
        "#", "Buy Date", "Sell Date", "Asset Type",
        "Buy Value (₹)", "Sell Value (₹)", "Expenses (₹)",
        "Holding Period", "Gain Type", "Capital Gain (₹)",
    ]
    _apply_header(ws_txn, txn_headers)

    from calculator.engine import format_inr

    for row_num, r in enumerate(results, start=1):
        col_values = [
            row_num,
            r.buy_date.strftime("%d-%m-%Y"),
            r.sell_date.strftime("%d-%m-%Y"),
            r.asset_type.capitalize(),
            r.buy_value,
            r.sell_value,
            r.expenses,
            r.holding_label,
            r.gain_type,
            r.capital_gain,
        ]
        excel_row = row_num + 1
        for col_idx, val in enumerate(col_values, start=1):
            cell = ws_txn.cell(row=excel_row, column=col_idx, value=val)
            cell.border = _THIN_BORDER
            cell.alignment = Alignment(horizontal="center" if col_idx in (1, 2, 3, 4, 8, 9) else "right")
            if row_num % 2 == 0:
                cell.fill = _ALT_FILL
            # Colour capital gain column
            if col_idx == 10:
                cell.font = _GAIN_FONT if r.capital_gain >= 0 else _LOSS_FONT

    # Auto-size columns
    for col_idx in range(1, len(txn_headers) + 1):
        ws_txn.column_dimensions[get_column_letter(col_idx)].width = 18
    ws_txn.column_dimensions["H"].width = 26  # Holding period is longer

    # ── Sheet 2: Summary ──────────────────────────────────────────────────
    ws_sum = wb.create_sheet("Summary")
    summary = aggregate_results(results)

    _apply_header(ws_sum, ["Metric", "Value"])
    ws_sum.column_dimensions["A"].width = 35
    ws_sum.column_dimensions["B"].width = 22

    summary_rows = [
        ("Total Transactions", summary["total_transactions"]),
        ("Profitable Transactions", summary["profitable_count"]),
        ("Loss-making Transactions", summary["loss_count"]),
        ("Total LTCG (₹)", format_inr(summary["total_ltcg"])),
        ("Total STCG (₹)", format_inr(summary["total_stcg"])),
        ("Net Capital Gain (₹)", format_inr(summary["net_gain"])),
    ]
    for r_idx, (metric, value) in enumerate(summary_rows, start=2):
        ws_sum.cell(row=r_idx, column=1, value=metric).border = _THIN_BORDER
        cell = ws_sum.cell(row=r_idx, column=2, value=value)
        cell.border = _THIN_BORDER
        cell.alignment = Alignment(horizontal="right")

    # ── Sheet 3: Error Log ────────────────────────────────────────────────
    if errors:
        ws_err = wb.create_sheet("Error Log")
        _apply_header(ws_err, ["Row #", "Error Message"])
        ws_err.column_dimensions["A"].width = 10
        ws_err.column_dimensions["B"].width = 70
        for err_idx, err in enumerate(errors, start=2):
            ws_err.cell(row=err_idx, column=1, value=err["row"]).border = _THIN_BORDER
            ws_err.cell(row=err_idx, column=2, value=err["message"]).border = _THIN_BORDER

    wb.save(output_path)


def create_sample_file(output_path: str) -> None:
    """Create a sample trades Excel file for testing.

    Includes a mix of equity/other assets, various date formats,
    and a few intentionally invalid rows.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Trades"

    headers = [
        "Asset Type", "Buy Date", "Sell Date",
        "Buy Value", "Sell Value", "Expenses",
    ]
    _apply_header(ws, headers)

    # (asset_type, buy_date, sell_date, buy_value, sell_value, expenses)
    sample_data = [
        # Valid equity trades (LTCG)
        ("Equity",       "01-04-2022", "15-06-2023", 50000,  72000,  200),
        ("Equity",       "10-01-2021", "20-03-2024", 120000, 185000, 500),
        # Valid equity trades (STCG)
        ("Equity",       "01-11-2023", "15-02-2024", 30000,  27000,  150),
        ("Equity",       "05-06-2024", "20-09-2024", 45000,  52000,  300),
        # Valid other assets (LTCG)
        ("Other Assets", "01-01-2020", "15-03-2024", 200000, 320000, 1000),
        ("Other Assets", "10-07-2018", "20-08-2023", 500000, 850000, 5000),
        # Valid other assets (STCG)
        ("Other Assets", "01-06-2023", "10-12-2023", 80000,  75000,  400),
        # YYYY-MM-DD date format (to test date parsing)
        ("Equity",       "2022-08-15", "2024-01-10", 95000,  140000, 600),
        # Invalid: sell date before buy date
        ("Equity",       "15-03-2024", "01-01-2024", 40000,  50000,  0),
        # Invalid: non-numeric buy value
        ("Equity",       "01-01-2023", "01-06-2024", "N/A",  60000,  0),
        # Invalid: missing sell date
        ("Equity",       "01-01-2023", "",           70000,  80000,  0),
    ]

    for row_idx, row in enumerate(sample_data, start=2):
        for col_idx, val in enumerate(row, start=1):
            ws.cell(row=row_idx, column=col_idx, value=val)

    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 18

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    wb.save(output_path)
