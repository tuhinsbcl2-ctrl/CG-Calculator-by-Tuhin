"""
tax_rates.py
------------
Defines FY-wise capital gain tax rates as per Indian tax law.

Post Union Budget 2024 changes:
  - Equity LTCG rate raised from 10% → 12.5%  (effective 23 Jul 2024)
  - Equity STCG rate raised from 15% → 20%     (effective 23 Jul 2024)
  - Equity LTCG exemption raised from ₹1,00,000 → ₹1,25,000
  - Indexation for Other Assets (property/gold/bonds) removed post Jul 2024

Each entry in TAX_RATES is keyed by FY string (e.g. "FY 2025-26") and maps
asset-type categories to their respective rate information.
"""

from typing import Dict, Any

# ---------------------------------------------------------------------------
# Tax rate table
# ---------------------------------------------------------------------------

TAX_RATES: Dict[str, Dict[str, Any]] = {
    # ── FY 2024-25 (old regime, before 23-Jul-2024 Budget changes took full effect) ──
    "FY 2024-25": {
        "equity": {
            "ltcg_rate": 0.10,          # 10 % LTCG on listed equity / equity MF
            "stcg_rate": 0.15,          # 15 % STCG (STT paid)
            "ltcg_exemption": 100_000,  # First ₹1,00,000 LTCG is exempt
            "stcg_exemption": 0,
        },
        "other": {
            "ltcg_rate": 0.20,          # 20 % with indexation (simplified here as flat)
            "stcg_rate": 0.30,          # Slab rate — using 30 % as conservative default
            "ltcg_exemption": 0,
            "stcg_exemption": 0,
            "note": "LTCG with indexation benefit",
        },
        "cess_rate": 0.04,              # 4 % Health & Education Cess on total tax
    },

    # ── FY 2025-26 (post-Budget 2024 rates) ──
    "FY 2025-26": {
        "equity": {
            "ltcg_rate": 0.125,         # 12.5 % LTCG
            "stcg_rate": 0.20,          # 20 % STCG (STT paid)
            "ltcg_exemption": 125_000,  # First ₹1,25,000 LTCG is exempt
            "stcg_exemption": 0,
        },
        "other": {
            "ltcg_rate": 0.125,         # 12.5 % (no indexation post Jul 2024)
            "stcg_rate": 0.30,          # Slab rate default 30 %
            "ltcg_exemption": 0,
            "stcg_exemption": 0,
            "note": "No indexation post July 2024",
        },
        "cess_rate": 0.04,
    },

    # ── FY 2026-27 (same rates as FY 2025-26 unless Budget changes them) ──
    "FY 2026-27": {
        "equity": {
            "ltcg_rate": 0.125,
            "stcg_rate": 0.20,
            "ltcg_exemption": 125_000,
            "stcg_exemption": 0,
        },
        "other": {
            "ltcg_rate": 0.125,
            "stcg_rate": 0.30,
            "ltcg_exemption": 0,
            "stcg_exemption": 0,
            "note": "No indexation post July 2024",
        },
        "cess_rate": 0.04,
    },
}

# Ordered list for dropdown display (most recent first)
FY_LIST = ["FY 2026-27", "FY 2025-26", "FY 2024-25"]


def get_tax_rates(fy: str) -> Dict[str, Any]:
    """Return the tax rate dictionary for the given financial year.

    Args:
        fy: Financial year string, e.g. "FY 2025-26".

    Returns:
        Dictionary with keys 'equity', 'other', 'cess_rate'.

    Raises:
        KeyError: If the requested FY is not defined.
    """
    if fy not in TAX_RATES:
        raise KeyError(f"Tax rates not defined for '{fy}'. Available: {list(TAX_RATES.keys())}")
    return TAX_RATES[fy]


def calculate_tax(
    ltcg: float,
    stcg: float,
    asset_type: str,
    fy: str,
) -> Dict[str, float]:
    """Calculate capital gain tax for a given gain amount and asset type.

    Args:
        ltcg: Long-term capital gain amount (₹). Can be negative (loss).
        stcg: Short-term capital gain amount (₹). Can be negative (loss).
        asset_type: "equity" or "other".
        fy: Financial year string.

    Returns:
        Dictionary with tax breakdown:
            ltcg_tax, stcg_tax, total_tax_before_cess, cess, total_tax_payable
    """
    rates = get_tax_rates(fy)
    asset_rates = rates[asset_type]
    cess_rate = rates["cess_rate"]

    # Apply LTCG exemption (only if gain is positive; losses cannot use exemption)
    ltcg_exempt = asset_rates.get("ltcg_exemption", 0)
    taxable_ltcg = max(0.0, ltcg - ltcg_exempt) if ltcg > 0 else 0.0

    # STCG exemption (currently 0 for both categories)
    stcg_exempt = asset_rates.get("stcg_exemption", 0)
    taxable_stcg = max(0.0, stcg - stcg_exempt) if stcg > 0 else 0.0

    ltcg_tax = taxable_ltcg * asset_rates["ltcg_rate"]
    stcg_tax = taxable_stcg * asset_rates["stcg_rate"]

    total_before_cess = ltcg_tax + stcg_tax
    cess = total_before_cess * cess_rate
    total_payable = total_before_cess + cess

    return {
        "ltcg_tax": round(ltcg_tax, 2),
        "stcg_tax": round(stcg_tax, 2),
        "total_tax_before_cess": round(total_before_cess, 2),
        "cess": round(cess, 2),
        "total_tax_payable": round(total_payable, 2),
        "ltcg_exemption_applied": ltcg_exempt if ltcg > 0 else 0,
    }
