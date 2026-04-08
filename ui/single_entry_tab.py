"""
single_entry_tab.py
-------------------
Tab 1 — Single Transaction Calculator.

Allows the user to enter one trade manually and compute the capital gain.
Results are appended to the shared `results_store` list so the Summary tab
can aggregate them.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from typing import List

from calculator.engine import calculate_gain, format_inr, format_holding_period, GainResult
from calculator.validators import parse_date, validate_positive_number, validate_expense, validate_asset_type


class SingleEntryTab(ttk.Frame):
    """Ttk frame that hosts the single-transaction calculator UI."""

    # Asset type options shown in the dropdown
    _ASSET_OPTIONS = [
        "Equity (Listed Shares / Equity MF)",
        "Other Assets (Property, Gold, Debt MF, etc.)",
    ]

    def __init__(self, parent: ttk.Notebook, results_store: List[GainResult]) -> None:
        """Initialise the tab.

        Args:
            parent: The Notebook widget that owns this tab.
            results_store: Shared mutable list to which computed GainResults
                           are appended (also used by Summary tab).
        """
        super().__init__(parent)
        self._results_store = results_store
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Build all widgets for this tab."""
        # ── Outer padding frame ──────────────────────────────────────────
        outer = ttk.Frame(self, padding=20)
        outer.pack(fill="both", expand=True)

        # ── Title ────────────────────────────────────────────────────────
        ttk.Label(
            outer,
            text="Single Transaction Capital Gain Calculator",
            font=("Segoe UI", 14, "bold"),
        ).grid(row=0, column=0, columnspan=2, pady=(0, 18), sticky="w")

        # ── Input form ───────────────────────────────────────────────────
        form = ttk.LabelFrame(outer, text="Transaction Details", padding=14)
        form.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        outer.columnconfigure(0, weight=1)
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(1, weight=1)

        labels = [
            "Asset Type:",
            "Purchase Date (dd-mm-yyyy):",
            "Sale Date (dd-mm-yyyy):",
            "Purchase Value (₹):",
            "Sale Value (₹):",
            "Expenses / Charges (₹):",
        ]
        for i, text in enumerate(labels):
            ttk.Label(form, text=text, anchor="w").grid(
                row=i, column=0, sticky="w", pady=6, padx=(0, 12)
            )

        # Asset type combobox
        self._asset_var = tk.StringVar(value=self._ASSET_OPTIONS[0])
        self._asset_combo = ttk.Combobox(
            form,
            textvariable=self._asset_var,
            values=self._ASSET_OPTIONS,
            state="readonly",
            width=38,
        )
        self._asset_combo.grid(row=0, column=1, sticky="ew", pady=6)

        # Date / value entry widgets
        self._buy_date_var = tk.StringVar()
        self._sell_date_var = tk.StringVar()
        self._buy_value_var = tk.StringVar()
        self._sell_value_var = tk.StringVar()
        self._expense_var = tk.StringVar()

        entries = [
            self._buy_date_var,
            self._sell_date_var,
            self._buy_value_var,
            self._sell_value_var,
            self._expense_var,
        ]
        self._entry_widgets: list = []
        for i, var in enumerate(entries):
            e = ttk.Entry(form, textvariable=var, width=40)
            e.grid(row=i + 1, column=1, sticky="ew", pady=6)
            self._entry_widgets.append(e)

        form.columnconfigure(1, weight=1)

        # ── Buttons ──────────────────────────────────────────────────────
        btn_frame = ttk.Frame(form)
        btn_frame.grid(row=len(labels), column=0, columnspan=2, pady=(14, 0))

        ttk.Button(
            btn_frame, text="  Calculate  ", command=self._on_calculate
        ).pack(side="left", padx=6)
        ttk.Button(
            btn_frame, text="  Clear  ", command=self._on_clear
        ).pack(side="left", padx=6)

        # ── Result panel ─────────────────────────────────────────────────
        result_frame = ttk.LabelFrame(outer, text="Result", padding=14)
        result_frame.grid(row=1, column=1, sticky="nsew")

        result_labels = [
            ("Holding Period:", "_hp_var"),
            ("Gain Type:", "_type_var"),
            ("Capital Gain:", "_gain_var"),
        ]
        self._hp_var = tk.StringVar(value="—")
        self._type_var = tk.StringVar(value="—")
        self._gain_var = tk.StringVar(value="—")

        for row_i, (label_text, attr) in enumerate(result_labels):
            ttk.Label(result_frame, text=label_text, font=("Segoe UI", 10, "bold"), anchor="w").grid(
                row=row_i, column=0, sticky="w", pady=8, padx=(0, 12)
            )
            var = getattr(self, attr)
            lbl = ttk.Label(result_frame, textvariable=var, font=("Segoe UI", 10), anchor="w", width=28)
            lbl.grid(row=row_i, column=1, sticky="w", pady=8)
            # Keep reference to gain label for colour changes
            if attr == "_gain_var":
                self._gain_label = lbl

        result_frame.columnconfigure(1, weight=1)

        # Status / error message below the form
        self._status_var = tk.StringVar()
        ttk.Label(outer, textvariable=self._status_var, foreground="red", wraplength=500).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_calculate(self) -> None:
        """Read form inputs, validate, compute gain and update result panel."""
        self._status_var.set("")
        self._gain_label.config(foreground="black")

        # -- Asset type --
        asset_raw = self._asset_var.get()
        asset_type, _ = validate_asset_type(asset_raw)

        # -- Dates --
        buy_date_raw = self._buy_date_var.get().strip()
        sell_date_raw = self._sell_date_var.get().strip()

        buy_date_obj, buy_err = parse_date(buy_date_raw)
        if buy_err:
            messagebox.showerror("Invalid Input", f"Purchase Date: {buy_err}")
            return

        sell_date_obj, sell_err = parse_date(sell_date_raw)
        if sell_err:
            messagebox.showerror("Invalid Input", f"Sale Date: {sell_err}")
            return

        if sell_date_obj < buy_date_obj:
            messagebox.showerror("Invalid Input", "Sale Date must be on or after Purchase Date.")
            return

        # -- Values --
        buy_value, bv_err = validate_positive_number(self._buy_value_var.get(), "Purchase Value")
        if bv_err:
            messagebox.showerror("Invalid Input", bv_err)
            return

        sell_value, sv_err = validate_positive_number(self._sell_value_var.get(), "Sale Value")
        if sv_err:
            messagebox.showerror("Invalid Input", sv_err)
            return

        expenses, exp_err = validate_expense(self._expense_var.get())
        if exp_err:
            messagebox.showerror("Invalid Input", exp_err)
            return

        # -- Compute --
        try:
            result = calculate_gain(
                buy_date=buy_date_obj,
                sell_date=sell_date_obj,
                buy_value=buy_value,
                sell_value=sell_value,
                expenses=expenses,
                asset_type=asset_type,
            )
        except Exception as exc:
            messagebox.showerror("Calculation Error", str(exc))
            return

        # -- Display --
        self._hp_var.set(result.holding_label)
        self._type_var.set(result.gain_type)
        gain_text = format_inr(result.capital_gain)
        self._gain_var.set(gain_text)

        # Colour coding: red for loss, green for gain
        if result.capital_gain < 0:
            self._gain_label.config(foreground="#C0392B")  # red
        else:
            self._gain_label.config(foreground="#1A5276")  # dark blue

        # Append to shared store for Summary tab
        self._results_store.append(result)

    def _on_clear(self) -> None:
        """Reset all form fields and result display."""
        self._asset_var.set(self._ASSET_OPTIONS[0])
        for var in (
            self._buy_date_var, self._sell_date_var,
            self._buy_value_var, self._sell_value_var, self._expense_var,
        ):
            var.set("")

        self._hp_var.set("—")
        self._type_var.set("—")
        self._gain_var.set("—")
        self._gain_label.config(foreground="black")
        self._status_var.set("")
