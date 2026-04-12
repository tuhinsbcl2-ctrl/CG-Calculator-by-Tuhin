"""
app.py
------
Main application window.  Builds a ttk.Notebook with three tabs and wires
them together through a shared `results_store` list.
"""

import tkinter as tk
from tkinter import ttk
from typing import List

from calculator.engine import GainResult
from ui.bulk_upload_tab import BulkUploadTab
from ui.single_entry_tab import SingleEntryTab
from ui.summary_tab import SummaryTab


class CapitalGainApp(tk.Tk):
    """Root window of the Capital Gain Calculator."""

    def __init__(self) -> None:
        super().__init__()

        self.title("Capital Gain Calculator — by Tuhin")
        self.minsize(920, 680)
        self.geometry("1050x720")

        # Centre window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - self.winfo_reqwidth())  // 2
        y = (self.winfo_screenheight() - self.winfo_reqheight()) // 2
        self.geometry(f"+{x}+{y}")

        self._apply_style()

        # Shared results list — all tabs read/write the same list
        self._results_store: List[GainResult] = []

        self._build_ui()

    # ------------------------------------------------------------------
    # Styling
    # ------------------------------------------------------------------

    def _apply_style(self) -> None:
        """Configure ttk styles for a clean modern look."""
        style = ttk.Style(self)

        # Use a built-in theme as base
        available = style.theme_names()
        for preferred in ("clam", "alt", "default"):
            if preferred in available:
                style.theme_use(preferred)
                break

        # Notebook tab styling
        style.configure(
            "TNotebook.Tab",
            padding=(14, 8),
            font=("Segoe UI", 10, "bold"),
        )
        style.configure("TNotebook", tabmargins=[4, 6, 0, 0])

        # Frame / LabelFrame
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground="#1F4E79")

        # Buttons
        style.configure(
            "TButton",
            font=("Segoe UI", 9),
            padding=6,
        )
        style.map("TButton", relief=[("pressed", "sunken"), ("active", "raised")])

        # Entry
        style.configure("TEntry", font=("Segoe UI", 10), padding=4)

        # Combobox
        style.configure("TCombobox", font=("Segoe UI", 10))

        # Treeview
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=24)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#2E86C1")], foreground=[("selected", "white")])

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Build the top-level notebook with all three tabs."""

        # ── Header bar ───────────────────────────────────────────────────
        header = tk.Frame(self, bg="#1F4E79", height=52)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="  💹  Capital Gain Calculator — India",
            bg="#1F4E79",
            fg="white",
            font=("Segoe UI", 15, "bold"),
        ).pack(side="left", padx=14, pady=10)

        tk.Label(
            header,
            text="As per Indian Tax Law  |  FY 2024-25 · 2025-26 · 2026-27",
            bg="#1F4E79",
            fg="#AED6F1",
            font=("Segoe UI", 9),
        ).pack(side="right", padx=14)

        # ── Notebook ─────────────────────────────────────────────────────
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        # Instantiate tabs
        single_tab = SingleEntryTab(notebook, self._results_store)
        bulk_tab   = BulkUploadTab(notebook, self._results_store)
        self._summary_tab = SummaryTab(notebook, self._results_store)

        notebook.add(single_tab,          text="📊  Single Entry")
        notebook.add(bulk_tab,            text="📁  Bulk Upload")
        notebook.add(self._summary_tab,   text="📋  Summary & Tax")

        # Refresh summary whenever the user switches to it
        notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

        # ── Status / footer ───────────────────────────────────────────────
        footer = tk.Frame(self, bg="#ECF0F1", height=24)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        tk.Label(
            footer,
            text="  Disclaimer: Tax figures are estimates only. Please consult a CA before filing.",
            bg="#ECF0F1",
            fg="#7F8C8D",
            font=("Segoe UI", 8),
        ).pack(side="left", pady=3)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_tab_change(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        """Refresh the summary tab whenever it is selected."""
        notebook: ttk.Notebook = event.widget
        selected = notebook.index(notebook.select())
        if selected == 2:  # Summary tab index
            self._summary_tab.refresh()
