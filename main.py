"""
main.py
-------
Entry point for the Capital Gain Calculator desktop application.

Usage:
    python main.py

Optionally creates the sample Excel file on first run.
"""

import os
import sys


def _ensure_sample_file() -> None:
    """Create the sample trades Excel file if it does not already exist."""
    sample_path = os.path.join(os.path.dirname(__file__), "sample", "sample_trades.xlsx")
    if not os.path.exists(sample_path):
        try:
            from calculator.excel_handler import create_sample_file
            create_sample_file(sample_path)
            print(f"Sample file created at: {sample_path}")
        except Exception as exc:
            # Non-fatal — app still works without the sample file
            print(f"Warning: Could not create sample file — {exc}", file=sys.stderr)


def main() -> None:
    """Launch the Capital Gain Calculator GUI."""
    _ensure_sample_file()

    # Import here so that any import errors are surfaced cleanly
    from ui.app import CapitalGainApp

    app = CapitalGainApp()
    app.mainloop()


if __name__ == "__main__":
    main()
