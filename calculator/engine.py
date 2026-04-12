"""
engine.py
---------
Core capital gain calculation logic — completely independent of any UI.

Public API
~~~~~~~~~~
    calculate_gain(buy_date, sell_date, buy_value, sell_value,
                   expenses, asset_type) -> GainResult
    format_holding_period(days: int) -> str
    format_inr(amount: float) -> str
"""

from dataclasses import dataclass, field
from datetime import date

# ---------------------------------------------------------------------------
# Result data-class
# ---------------------------------------------------------------------------

@dataclass
class GainResult:
    """Holds the output of a single capital gain calculation."""

    buy_date: date
    sell_date: date
    buy_value: float
    sell_value: float
    expenses: float
    asset_type: str               # "equity" or "other"

    holding_days: int = field(init=False)
    holding_months: int = field(init=False)
    holding_label: str = field(init=False)
    gain_type: str = field(init=False)   # "LTCG" or "STCG"
    capital_gain: float = field(init=False)

    def __post_init__(self) -> None:
        self.holding_days = (self.sell_date - self.buy_date).days
        self.holding_months = _months_between(self.buy_date, self.sell_date)
        self.holding_label = format_holding_period(self.holding_days)
        self.gain_type = _classify_gain(self.holding_months, self.asset_type)
        self.capital_gain = round(
            self.sell_value - self.buy_value - self.expenses, 2
        )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _months_between(start: date, end: date) -> int:
    """Return the whole number of complete calendar months between two dates.

    Day-aware: if the end day is before the start day the month has not fully
    elapsed, so we subtract one month from the raw year/month difference.

    Examples:
        buy 15-Jan-2023, sell 10-Jan-2024 → 11 (< 12 months, correctly STCG)
        buy 01-Jan-2023, sell 01-Jan-2024 → 12 (exactly 12 months)
        buy 01-Jan-2023, sell 15-Jan-2024 → 12 (12 full months elapsed)
    """
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return months


def _classify_gain(holding_months: int, asset_type: str) -> str:
    """Return 'LTCG' or 'STCG' based on holding period and asset type.

    Indian rules:
        Equity (listed shares / equity MF) — LTCG if > 12 months
        Other assets (property, gold, debt MF, bonds) — LTCG if > 24 months
    """
    threshold = 12 if asset_type == "equity" else 24
    return "LTCG" if holding_months > threshold else "STCG"


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def calculate_gain(
    buy_date: date,
    sell_date: date,
    buy_value: float,
    sell_value: float,
    expenses: float = 0.0,
    asset_type: str = "equity",
) -> GainResult:
    """Calculate capital gain for a single transaction.

    Args:
        buy_date:   Date of purchase.
        sell_date:  Date of sale (must be >= buy_date).
        buy_value:  Total purchase value in ₹.
        sell_value: Total sale value in ₹.
        expenses:   Transaction charges / brokerage in ₹ (default 0).
        asset_type: "equity" or "other" (default "equity").

    Returns:
        GainResult dataclass with all computed fields populated.

    Raises:
        ValueError: If sell_date is before buy_date, or values are negative.
    """
    if sell_date < buy_date:
        raise ValueError("Sale date must be on or after purchase date.")
    if buy_value < 0 or sell_value < 0 or expenses < 0:
        raise ValueError("Buy value, sell value, and expenses must be non-negative.")

    return GainResult(
        buy_date=buy_date,
        sell_date=sell_date,
        buy_value=buy_value,
        sell_value=sell_value,
        expenses=expenses,
        asset_type=asset_type,
    )


def format_holding_period(days: int) -> str:
    """Convert a number of days into a human-readable holding period string.

    Examples:
        365  → "1 year, 0 months, 0 days"
        400  → "1 year, 1 month, 5 days"
        30   → "1 month, 0 days"
        5    → "5 days"
    """
    if days < 0:
        return "0 days"

    years, remainder = divmod(days, 365)
    months, days_left = divmod(remainder, 30)

    parts = []
    if years:
        parts.append(f"{years} year{'s' if years > 1 else ''}")
    if months:
        parts.append(f"{months} month{'s' if months > 1 else ''}")
    if days_left or not parts:
        parts.append(f"{days_left} day{'s' if days_left != 1 else ''}")

    return ", ".join(parts)


def format_inr(amount: float) -> str:
    """Format a number as Indian Rupee string with ₹ symbol and Indian grouping.

    Indian number system uses lakh (1,00,000) and crore (1,00,00,000).

    Examples:
        1234567.89 → "₹12,34,567.89"
        -5000      → "−₹5,000.00"
        0          → "₹0.00"
    """
    negative = amount < 0
    amount = abs(amount)

    # Format with 2 decimal places
    int_part, dec_part = f"{amount:.2f}".split(".")

    # Indian grouping: last 3 digits, then groups of 2
    if len(int_part) <= 3:
        grouped = int_part
    else:
        # Last 3 digits
        grouped = int_part[-3:]
        remaining = int_part[:-3]
        # Groups of 2 from right
        while remaining:
            grouped = remaining[-2:] + "," + grouped
            remaining = remaining[:-2]

    formatted = f"₹{grouped}.{dec_part}"
    if negative:
        formatted = "−" + formatted   # Unicode minus for display
    return formatted


def aggregate_results(results: list) -> dict:
    """Aggregate a list of GainResult objects into summary statistics.

    Returns a dict with keys:
        total_ltcg, total_stcg, net_gain, total_transactions,
        profitable_count, loss_count,
        ltcg_equity, ltcg_other, stcg_equity, stcg_other
    """
    total_ltcg = 0.0
    total_stcg = 0.0
    profitable = 0
    loss = 0

    ltcg_equity = 0.0
    ltcg_other = 0.0
    stcg_equity = 0.0
    stcg_other = 0.0

    for r in results:
        gain = r.capital_gain
        if r.gain_type == "LTCG":
            total_ltcg += gain
            if r.asset_type == "equity":
                ltcg_equity += gain
            else:
                ltcg_other += gain
        else:
            total_stcg += gain
            if r.asset_type == "equity":
                stcg_equity += gain
            else:
                stcg_other += gain

        if gain >= 0:
            profitable += 1
        else:
            loss += 1

    return {
        "total_ltcg": round(total_ltcg, 2),
        "total_stcg": round(total_stcg, 2),
        "net_gain": round(total_ltcg + total_stcg, 2),
        "total_transactions": len(results),
        "profitable_count": profitable,
        "loss_count": loss,
        "ltcg_equity": round(ltcg_equity, 2),
        "ltcg_other": round(ltcg_other, 2),
        "stcg_equity": round(stcg_equity, 2),
        "stcg_other": round(stcg_other, 2),
    }
