"""
summary_tab.py
--------------
Tab 3 — Summary & Tax Calculation.

Aggregates results from Single Entry and Bulk Upload tabs and shows:
  - Transaction totals (LTCG / STCG / net gain)
  - Profitable vs. loss-making count
  - Tax calculation based on selected Financial Year
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List

from calculator.engine import GainResult, aggregate_results, format_inr
from calculator.excel_handler import export_results_to_excel
from calculator.tax_rates import FY_LIST, calculate_tax


class SummaryTab(ttk.Frame):
    """Ttk frame hosting the summary and tax-calculation UI."""

    def __init__(self, parent: ttk.Notebook, results_store: List[GainResult]) -> None:
        """Initialise the tab.

        Args:
            parent: Notebook parent widget.
            results_store: Shared list of all GainResults (read-only here).
        """
        super().__init__(parent)
        self._results_store = results_store
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Build all widgets for this tab."""
        outer = ttk.Frame(self, padding=20)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.columnconfigure(1, weight=1)

        # ── Title + buttons ──────────────────────────────────────────────
        title_frame = ttk.Frame(outer)
        title_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))

        ttk.Label(
            title_frame,
            text="Summary & Tax Calculation",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        btn_frame = ttk.Frame(title_frame)
        btn_frame.pack(side="right")

        ttk.Button(btn_frame, text="🔄  Refresh Summary", command=self.refresh).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="💾  Export to Excel",  command=self._on_export).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="🗑  Clear All Results", command=self._on_clear).pack(side="left", padx=4)

        # ── Gain Summary panel ───────────────────────────────────────────
        summary_frame = ttk.LabelFrame(outer, text="Capital Gain Summary", padding=14)
        summary_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10))

        # Metric labels and StringVars
        metrics = [
            ("Total Transactions:",          "_txn_var"),
            ("Profitable Transactions:",     "_profit_var"),
            ("Loss-making Transactions:",    "_loss_var"),
            ("Total LTCG:",                  "_ltcg_var"),
            ("Total STCG:",                  "_stcg_var"),
            ("Net Capital Gain / (Loss):",   "_net_var"),
        ]

        self._txn_var    = tk.StringVar(value="0")
        self._profit_var = tk.StringVar(value="0")
        self._loss_var   = tk.StringVar(value="0")
        self._ltcg_var   = tk.StringVar(value="₹0.00")
        self._stcg_var   = tk.StringVar(value="₹0.00")
        self._net_var    = tk.StringVar(value="₹0.00")

        self._net_label: ttk.Label  # forward-declare for colour updates

        for row_i, (label_text, attr) in enumerate(metrics):
            ttk.Label(summary_frame, text=label_text, font=("Segoe UI", 10, "bold"), anchor="w").grid(
                row=row_i, column=0, sticky="w", pady=7, padx=(0, 16)
            )
            var = getattr(self, attr)
            lbl = ttk.Label(summary_frame, textvariable=var, font=("Segoe UI", 10), anchor="e", width=20)
            lbl.grid(row=row_i, column=1, sticky="e", pady=7)
            if attr == "_net_var":
                self._net_label = lbl

        summary_frame.columnconfigure(0, weight=1)

        # ── Tax Calculation panel ────────────────────────────────────────
        tax_frame = ttk.LabelFrame(outer, text="Estimated Tax Calculation", padding=14)
        tax_frame.grid(row=1, column=1, sticky="nsew")

        # FY selector
        fy_row = ttk.Frame(tax_frame)
        fy_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        ttk.Label(fy_row, text="Financial Year:", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 8))
        self._fy_var = tk.StringVar(value=FY_LIST[0])
        fy_combo = ttk.Combobox(fy_row, textvariable=self._fy_var, values=FY_LIST,
                                state="readonly", width=14)
        fy_combo.pack(side="left")
        fy_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        # Asset type selector for tax (summary-level)
        at_row = ttk.Frame(tax_frame)
        at_row.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        ttk.Label(at_row, text="Primary Asset Type:", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 8))
        self._tax_asset_var = tk.StringVar(value="equity")
        at_combo = ttk.Combobox(at_row, textvariable=self._tax_asset_var,
                                values=["equity", "other"], state="readonly", width=10)
        at_combo.pack(side="left")
        at_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(at_row, text="(used when transactions have mixed types)",
                  font=("Segoe UI", 8), foreground="#888888").pack(side="left", padx=6)

        # Tax result rows
        tax_metrics = [
            ("LTCG Tax:",               "_ltcg_tax_var"),
            ("STCG Tax:",               "_stcg_tax_var"),
            ("Total Tax (before cess):", "_pre_cess_var"),
            ("Health & Education Cess (4%):", "_cess_var"),
            ("Total Tax Payable:",       "_total_tax_var"),
        ]

        self._ltcg_tax_var  = tk.StringVar(value="₹0.00")
        self._stcg_tax_var  = tk.StringVar(value="₹0.00")
        self._pre_cess_var  = tk.StringVar(value="₹0.00")
        self._cess_var      = tk.StringVar(value="₹0.00")
        self._total_tax_var = tk.StringVar(value="₹0.00")

        self._total_tax_label: ttk.Label  # for bold styling

        for row_i, (label_text, attr) in enumerate(tax_metrics, start=2):
            is_total = (attr == "_total_tax_var")
            font = ("Segoe UI", 10, "bold") if is_total else ("Segoe UI", 10)
            ttk.Label(tax_frame, text=label_text, font=font, anchor="w").grid(
                row=row_i, column=0, sticky="w", pady=7, padx=(0, 16)
            )
            var = getattr(self, attr)
            lbl = ttk.Label(tax_frame, textvariable=var, font=font, anchor="e", width=20)
            lbl.grid(row=row_i, column=1, sticky="e", pady=7)
            if is_total:
                self._total_tax_label = lbl

        final_row = row_i + 1  # row after the last tax metric row
        ttk.Label(
            tax_frame,
            text="* Tax is estimated. Consult a tax professional for filing.",
            font=("Segoe UI", 8, "italic"),
            foreground="#888888",
            wraplength=320,
        ).grid(row=final_row, column=0, columnspan=2, sticky="w", pady=(8, 0))

        tax_frame.columnconfigure(0, weight=1)

        outer.rowconfigure(1, weight=1)

    # ------------------------------------------------------------------
    # Refresh logic
    # ------------------------------------------------------------------

    def refresh(self) -> None:
        """Re-aggregate all results and recalculate tax. Called externally too."""
        results = self._results_store
        if not results:
            self._reset_display()
            return

        summary = aggregate_results(results)

        self._txn_var.set(str(summary["total_transactions"]))
        self._profit_var.set(str(summary["profitable_count"]))
        self._loss_var.set(str(summary["loss_count"]))
        self._ltcg_var.set(format_inr(summary["total_ltcg"]))
        self._stcg_var.set(format_inr(summary["total_stcg"]))
        self._net_var.set(format_inr(summary["net_gain"]))

        # Colour net gain label
        if summary["net_gain"] < 0:
            self._net_label.config(foreground="#C0392B")
        else:
            self._net_label.config(foreground="#1A5276")

        # --- Tax calculation ---
        fy = self._fy_var.get()
        # TODO: expose a surcharge toggle in the UI that passes total_income
        # and apply_surcharge=True to calculate_tax() once the income-slab
        # input field is added (see tax_rates.py for the existing API).

        # For simplicity, calculate tax separately for equity and other gains
        # then combine. This handles mixed portfolios correctly.
        try:
            eq_ltcg = summary.get("ltcg_equity", 0.0)
            eq_stcg = summary.get("stcg_equity", 0.0)
            ot_ltcg = summary.get("ltcg_other", 0.0)
            ot_stcg = summary.get("stcg_other", 0.0)

            eq_tax = calculate_tax(eq_ltcg, eq_stcg, "equity", fy) if (eq_ltcg or eq_stcg) else {}
            ot_tax = calculate_tax(ot_ltcg, ot_stcg, "other", fy) if (ot_ltcg or ot_stcg) else {}

            ltcg_tax = eq_tax.get("ltcg_tax", 0) + ot_tax.get("ltcg_tax", 0)
            stcg_tax = eq_tax.get("stcg_tax", 0) + ot_tax.get("stcg_tax", 0)
            pre_cess = ltcg_tax + stcg_tax
            cess     = round(pre_cess * 0.04, 2)
            total    = round(pre_cess + cess, 2)

            self._ltcg_tax_var.set(format_inr(ltcg_tax))
            self._stcg_tax_var.set(format_inr(stcg_tax))
            self._pre_cess_var.set(format_inr(pre_cess))
            self._cess_var.set(format_inr(cess))
            self._total_tax_var.set(format_inr(total))
        except KeyError as exc:
            messagebox.showerror("Tax Rate Error", str(exc))

    def _reset_display(self) -> None:
        """Reset all display fields to zero."""
        zero = "₹0.00"
        for var in (
            self._ltcg_var, self._stcg_var, self._net_var,
            self._ltcg_tax_var, self._stcg_tax_var,
            self._pre_cess_var, self._cess_var, self._total_tax_var,
        ):
            var.set(zero)
        for var in (self._txn_var, self._profit_var, self._loss_var):
            var.set("0")
        self._net_label.config(foreground="black")

    # ------------------------------------------------------------------
    # Clear
    # ------------------------------------------------------------------

    def _on_clear(self) -> None:
        """Clear all results from the shared store and reset the display."""
        if not self._results_store:
            messagebox.showinfo("Clear Results", "There are no results to clear.")
            return
        confirmed = messagebox.askyesno(
            "Clear All Results",
            "This will remove all transactions from the shared results store.\n"
            "This cannot be undone. Continue?",
        )
        if confirmed:
            self._results_store.clear()
            self._reset_display()

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _on_export(self) -> None:
        """Export all results in the shared store to Excel."""
        if not self._results_store:
            messagebox.showinfo("No Data", "No results to export yet.")
            return

        save_path = filedialog.asksaveasfilename(
            title="Save As",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="capital_gain_summary.xlsx",
        )
        if not save_path:
            return

        try:
            export_results_to_excel(self._results_store, [], save_path)
            messagebox.showinfo("Export Successful", f"Results exported to:\n{save_path}")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc))
