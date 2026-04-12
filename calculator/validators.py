"""
validators.py
-------------
Input validation helpers used by both the UI and the engine.
All functions return (is_valid: bool, error_message: str) tuples.
"""

import re
from datetime import date, datetime
from typing import Optional, Tuple, Union

from dateutil import parser as dateutil_parser

# Accepted explicit date formats (tried in order before falling back to dateutil)
_EXPLICIT_FORMATS = [
    "%d-%m-%Y",   # 25-03-2024
    "%d/%m/%Y",   # 25/03/2024
    "%Y-%m-%d",   # 2024-03-25
    "%d-%m-%y",   # 25-03-24
    "%d/%m/%y",   # 25/03/24
    "%Y/%m/%d",   # 2024/03/25
    "%d %b %Y",   # 25 Mar 2024
    "%d %B %Y",   # 25 March 2024
    "%b %d, %Y",  # Mar 25, 2024
]


def parse_date(value: Union[str, datetime, date, None]) -> Tuple[Optional[date], str]:
    """Parse a date from various string formats or date/datetime objects.

    Args:
        value: Date as string, datetime, date, or None.

    Returns:
        (date object, "") on success, or (None, error message) on failure.
    """
    if value is None:
        return None, "Date value is empty."

    # Already a date/datetime
    if isinstance(value, datetime):
        return value.date(), ""
    if isinstance(value, date):
        return value, ""

    value = str(value).strip()
    if not value:
        return None, "Date value is empty."

    # Try explicit formats first for predictable behaviour
    for fmt in _EXPLICIT_FORMATS:
        try:
            return datetime.strptime(value, fmt).date(), ""
        except ValueError:
            continue

    # Fallback to dateutil's flexible parser (dayfirst=True for Indian convention)
    try:
        parsed = dateutil_parser.parse(value, dayfirst=True)
        return parsed.date(), ""
    except (ValueError, OverflowError):
        return None, f"Cannot parse date: '{value}'. Use dd-mm-yyyy format."


def validate_date_pair(
    buy_date_raw: Union[str, datetime, date, None],
    sell_date_raw: Union[str, datetime, date, None],
) -> Tuple[Optional[date], Optional[date], str]:
    """Parse and validate a buy/sell date pair.

    Returns:
        (buy_date, sell_date, error_message).
        error_message is "" if both dates are valid and sell >= buy.
    """
    buy_date, err = parse_date(buy_date_raw)
    if err:
        return None, None, f"Purchase date error — {err}"

    sell_date, err = parse_date(sell_date_raw)
    if err:
        return None, None, f"Sale date error — {err}"

    if sell_date < buy_date:
        return None, None, "Sale date must be on or after Purchase date."

    return buy_date, sell_date, ""


def validate_positive_number(value: Union[str, float, int, None], field_name: str = "Value") -> Tuple[Optional[float], str]:
    """Validate that a value is a positive (≥ 0) number.

    Args:
        value: Raw value (string, float, int, or None).
        field_name: Human-readable field name for error messages.

    Returns:
        (float, "") on success, or (None, error message) on failure.
    """
    if value is None or str(value).strip() == "":
        return None, f"{field_name} is required."

    # Strip currency symbols and commas
    cleaned = re.sub(r"[₹,\s]", "", str(value))
    try:
        num = float(cleaned)
    except ValueError:
        return None, f"{field_name} must be a numeric value. Got: '{value}'."

    if num < 0:
        return None, f"{field_name} cannot be negative."

    return num, ""


def validate_expense(value: Union[str, float, int, None]) -> Tuple[float, str]:
    """Validate expense/charges field (optional, defaults to 0).

    Returns:
        (float, "") — defaults to 0.0 if empty.
    """
    if value is None or str(value).strip() == "":
        return 0.0, ""

    result, err = validate_positive_number(value, "Expenses")
    if err:
        return 0.0, err
    return result if result is not None else 0.0, ""


def validate_asset_type(value: str) -> Tuple[str, str]:
    """Normalise asset type string to 'equity' or 'other'.

    Args:
        value: Raw asset type string.

    Returns:
        ('equity' | 'other', "") on success, or ("", error) on failure.
    """
    mapping = {
        "equity": "equity",
        "equity (listed shares / equity mf)": "equity",
        "listed equity": "equity",
        "equity mf": "equity",
        "mutual fund equity": "equity",
        "other": "other",
        "other assets": "other",
        "other assets (property, gold, debt mf, etc.)": "other",
        "property": "other",
        "gold": "other",
        "debt mf": "other",
        "bonds": "other",
        "debt mutual fund": "other",
    }
    normalised = mapping.get(value.lower().strip())
    if normalised is None:
        # Default to equity when unknown (common case for trading app exports)
        return "equity", ""
    return normalised, ""
