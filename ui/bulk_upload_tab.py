"""
bulk_upload_tab.py
------------------
Tab 2 — Bulk Upload (Excel / CSV).

Allows the user to upload a .xlsx or .csv file from any Indian trading platform,
processes all rows, and displays results in a scrollable Treeview table.
Provides export-to-Excel and error-log viewing.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List

from calculator.engine import GainResult, format_inr
from calculator.excel_handler import export_results_to_excel, read_excel


class BulkUploadTab(ttk.Frame):
    """Ttk frame hosting the Excel bulk upload UI."""

    # Treeview column definitions: (id, display_header, width, anchor)
    # Note: Treeview anchor values are Tk compass directions: center, e, w
    _COLUMNS = [
        ("#",            "#",               50,  "center"),
        ("buy_date",     "Buy Date",       100,  "center"),
        ("sell_date",    "Sell Date",      100,  "center"),
        ("asset",        "Asset Type",     100,  "center"),
        ("buy_value",    "Buy Value (₹)",  120,  "e"),
        ("sell_value",   "Sell Value (₹)", 120,  "e"),
        ("expenses",     "Expenses (₹)",   100,  "e"),
        ("holding",      "Holding Period", 160,  "center"),
        ("gain_type",    "Gain Type",       80,  "center"),
        ("capital_gain", "Capital Gain (₹)",130, "e"),
    ]

    def __init__(self, parent: ttk.Notebook, results_store: List[GainResult]) -> None:
        """Initialise the tab.

        Args:
            parent: Notebook parent widget.
            results_store: Shared list to append processed GainResults to.
        """
        super().__init__(parent)
        self._results_store = results_store
        self._bulk_results: List[GainResult] = []   # Results from THIS upload
        self._errors: List[Dict[str, Any]] = []
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Build all widgets for this tab."""
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill="both", expand=True)

        # ── Title + toolbar ──────────────────────────────────────────────
        title_frame = ttk.Frame(outer)
        title_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(
            title_frame,
            text="Bulk Upload — Excel / CSV Import",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        # Toolbar buttons (right-aligned)
        btn_frame = ttk.Frame(title_frame)
        btn_frame.pack(side="right")

        ttk.Button(btn_frame, text="📂  Upload File (xlsx / csv)", command=self._on_upload).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="💾  Export to Excel",   command=self._on_export).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="⚠  View Error Log",    command=self._on_view_errors).pack(side="left", padx=4)

        # ── Status bar ────────────────────────────────────────────────────
        self._status_var = tk.StringVar(value="No file loaded. Click 'Upload File' to begin (.xlsx or .csv).")
        ttk.Label(
            outer,
            textvariable=self._status_var,
            font=("Segoe UI", 9, "italic"),
            foreground="#555555",
        ).pack(fill="x", pady=(0, 6))

        # ── Treeview ─────────────────────────────────────────────────────
        table_frame = ttk.LabelFrame(outer, text="Transactions", padding=6)
        table_frame.pack(fill="both", expand=True)

        col_ids = [c[0] for c in self._COLUMNS]
        self._tree = ttk.Treeview(
            table_frame,
            columns=col_ids,
            show="headings",
            selectmode="browse",
        )

        for col_id, header, width, anchor in self._COLUMNS:
            self._tree.heading(col_id, text=header, command=lambda c=col_id: self._sort_column(c))
            self._tree.column(col_id, width=width, anchor=anchor, minwidth=50, stretch=True)

        # Scrollbars
        v_scroll = ttk.Scrollbar(table_frame, orient="vertical",   command=self._tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self._tree.xview)
        self._tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        # Row tag styles for alternating colours and gain/loss colouring
        self._tree.tag_configure("odd",  background="#FFFFFF")
        self._tree.tag_configure("even", background="#EAF4FB")
        self._tree.tag_configure("loss", foreground="#C0392B")
        self._tree.tag_configure("gain", foreground="#1A5276")

        # ── Summary footer ────────────────────────────────────────────────
        footer = ttk.Frame(outer, padding=(0, 6, 0, 0))
        footer.pack(fill="x")

        self._summary_var = tk.StringVar(value="")
        ttk.Label(footer, textvariable=self._summary_var, font=("Segoe UI", 9)).pack(side="left")

        # Sort state
        self._sort_col: str = ""
        self._sort_reverse: bool = False

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_upload(self) -> None:
        """Open file dialog and process selected Excel or CSV file."""
        file_path = filedialog.askopenfilename(
            title="Select Excel or CSV File",
            filetypes=[
                ("Supported files", "*.xlsx *.csv"),
                ("Excel files", "*.xlsx"),
                ("CSV files", "*.csv"),
                ("All files", "*.*"),
            ],
        )
        if not file_path:
            return

        # Reject unsupported formats with a clear message
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".xls":
            messagebox.showerror(
                "Unsupported Format",
                "Legacy .xls files are not supported.\n"
                "Please save your file as .xlsx (Excel Workbook) and try again.",
            )
            return
        if ext not in (".xlsx", ".csv"):
            messagebox.showerror(
                "Unsupported Format",
                f"Unsupported file type '{ext}'.\nPlease select a .xlsx or .csv file.",
            )
            return

        self._status_var.set(f"Loading: {os.path.basename(file_path)} …")
        self.update_idletasks()

        try:
            if ext == ".csv":
                from calculator.excel_handler import read_csv
                results, errors = read_csv(file_path)
            else:
                results, errors = read_excel(file_path)
        except FileNotFoundError as exc:
            messagebox.showerror("File Not Found", str(exc))
            self._status_var.set("Failed to load file.")
            return
        except ValueError as exc:
            messagebox.showerror("Column Detection Error", str(exc))
            self._status_var.set("Failed to detect columns.")
            return
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Could not read file:\n{exc}")
            self._status_var.set("Failed to load file.")
            return

        # Replace previous bulk-upload results in the shared store so that
        # uploading a file multiple times does not cause duplicates.
        for old in self._bulk_results:
            if old in self._results_store:
                self._results_store.remove(old)

        self._bulk_results = results
        self._errors = errors

        # Extend the shared store with the new results
        self._results_store.extend(results)

        self._populate_table(results)

        status = (
            f"✔ Loaded: {os.path.basename(file_path)}  |  "
            f"{len(results)} rows processed  |  "
            f"{len(errors)} error(s)"
        )
        self._status_var.set(status)

        if errors:
            messagebox.showwarning(
                "Rows Skipped",
                f"{len(errors)} row(s) were skipped due to errors.\n"
                "Click 'View Error Log' for details.",
            )

    def _on_export(self) -> None:
        """Export current results to a new Excel file."""
        if not self._bulk_results:
            messagebox.showinfo("No Data", "No results to export. Please upload a file first.")
            return

        save_path = filedialog.asksaveasfilename(
            title="Save As",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="capital_gain_results.xlsx",
        )
        if not save_path:
            return

        try:
            export_results_to_excel(self._bulk_results, self._errors, save_path)
            messagebox.showinfo("Export Successful", f"Results exported to:\n{save_path}")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc))

    def _on_view_errors(self) -> None:
        """Show a popup with the error log."""
        if not self._errors:
            messagebox.showinfo("Error Log", "No errors recorded for the current upload.")
            return

        # Build popup
        popup = tk.Toplevel(self)
        popup.title("Error Log")
        popup.geometry("600x350")
        popup.resizable(True, True)

        ttk.Label(popup, text="Rows skipped during processing:", font=("Segoe UI", 10, "bold")).pack(
            anchor="w", padx=10, pady=(10, 4)
        )

        err_tree = ttk.Treeview(popup, columns=("row", "message"), show="headings")
        err_tree.heading("row", text="Row #")
        err_tree.heading("message", text="Error Message")
        err_tree.column("row", width=60, anchor="center")
        err_tree.column("message", width=480, anchor="w")

        v = ttk.Scrollbar(popup, orient="vertical", command=err_tree.yview)
        err_tree.configure(yscrollcommand=v.set)

        err_tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=(0, 10))
        v.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))

        for err in self._errors:
            err_tree.insert("", "end", values=(err["row"], err["message"]))

        ttk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 10))

    # ------------------------------------------------------------------
    # Table helpers
    # ------------------------------------------------------------------

    def _populate_table(self, results: List[GainResult]) -> None:
        """Clear the Treeview and insert new rows."""
        # Clear existing rows
        for item in self._tree.get_children():
            self._tree.delete(item)

        total_gain = 0.0
        ltcg_count = 0
        stcg_count = 0

        for idx, r in enumerate(results, start=1):
            is_even = (idx % 2 == 0)
            is_loss = r.capital_gain < 0

            tags = ["even" if is_even else "odd", "loss" if is_loss else "gain"]

            self._tree.insert(
                "", "end",
                iid=str(idx),
                values=(
                    idx,
                    r.buy_date.strftime("%d-%m-%Y"),
                    r.sell_date.strftime("%d-%m-%Y"),
                    r.asset_type.capitalize(),
                    format_inr(r.buy_value),
                    format_inr(r.sell_value),
                    format_inr(r.expenses),
                    r.holding_label,
                    r.gain_type,
                    format_inr(r.capital_gain),
                ),
                tags=tuple(tags),
            )
            total_gain += r.capital_gain
            if r.gain_type == "LTCG":
                ltcg_count += 1
            else:
                stcg_count += 1

        self._summary_var.set(
            f"Total: {len(results)} transactions  |  "
            f"LTCG: {ltcg_count}  |  STCG: {stcg_count}  |  "
            f"Net Gain: {format_inr(total_gain)}"
        )

    def _sort_column(self, col_id: str) -> None:
        """Sort Treeview by clicking a column header."""
        # Get all items and their values
        items = [(self._tree.set(child, col_id), child) for child in self._tree.get_children()]
        if not items:
            return

        # Toggle sort direction if same column clicked again
        if self._sort_col == col_id:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_col = col_id
            self._sort_reverse = False

        def sort_key(item: tuple) -> tuple:
            val = item[0]
            # Try numeric sort (strip ₹ and commas)
            try:
                clean = val.replace("₹", "").replace(",", "").replace("−", "-").strip()
                return (0, float(clean))
            except (ValueError, AttributeError):
                return (1, str(val).lower())

        items.sort(key=sort_key, reverse=self._sort_reverse)

        for idx, (_, child) in enumerate(items):
            self._tree.move(child, "", idx)
            # Reapply alternating row colour
            new_tags = ["even" if idx % 2 == 0 else "odd"]
            existing_tags = list(self._tree.item(child, "tags"))
            gain_tag = [t for t in existing_tags if t in ("gain", "loss")]
            self._tree.item(child, tags=tuple(new_tags + gain_tag))
