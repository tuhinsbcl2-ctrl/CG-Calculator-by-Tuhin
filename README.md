# 💹 Capital Gain Calculator — by Tuhin

[![CI](https://github.com/tuhinsbcl2-ctrl/CG-Calculator-by-Tuhin/actions/workflows/ci.yml/badge.svg)](https://github.com/tuhinsbcl2-ctrl/CG-Calculator-by-Tuhin/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A full-featured Python desktop application for calculating **Capital Gains on Indian financial assets**, built with **tkinter**.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Single Entry** | Calculate capital gain for one transaction with instant results |
| **Bulk Upload** | Import `.xlsx` **or `.csv`** files from Groww, Zerodha, 5Paisa, Angel One, Upstox, Paytm Money, HDFC Securities, Dhan, M Stock, and more |
| **Dynamic Column Detection** | Fuzzy/partial matching — works with any column naming convention |
| **Summary & Tax** | Aggregated LTCG/STCG totals with tax calculation per FY |
| **Export to Excel** | Export results with formatting to a new `.xlsx` file |
| **Clear All Results** | One-click button to reset the shared results store |
| **Error Log** | Rows with invalid data are logged, not crashed |
| **Surcharge support** | Optional surcharge slabs for high-income users (see Tax section) |

---

## 🚀 Installation

### Prerequisites
- Python 3.9 or later
- `pip`

### Steps

```bash
# Clone the repository
git clone https://github.com/tuhinsbcl2-ctrl/CG-Calculator-by-Tuhin.git
cd CG-Calculator-by-Tuhin

# Install dependencies
pip install -r requirements.txt

# Run the app
python main.py
```

---

## 📁 Project Structure

```
CG-Calculator-by-Tuhin/
├── main.py                    # Entry point — launches the GUI
├── requirements.txt           # Runtime Python dependencies
├── requirements-dev.txt       # Dev/test dependencies (pytest, ruff)
├── pyproject.toml             # Tool configuration (pytest, ruff)
├── LICENSE                    # MIT License
├── calculator/
│   ├── engine.py              # Core capital gain logic (UI-independent)
│   ├── tax_rates.py           # FY-wise tax rate definitions + surcharge slabs
│   ├── excel_handler.py       # Excel/CSV reading, column detection, export
│   └── validators.py          # Input validation functions
├── ui/
│   ├── app.py                 # Main window with Notebook tabs
│   ├── single_entry_tab.py    # Tab 1 — Single transaction calculator
│   ├── bulk_upload_tab.py     # Tab 2 — Bulk upload (xlsx / csv)
│   └── summary_tab.py         # Tab 3 — Summary, tax calculation, Clear button
├── tests/
│   ├── test_engine.py         # Tests for engine.py
│   ├── test_validators.py     # Tests for validators.py
│   ├── test_excel_handler.py  # Tests for excel_handler.py (incl. read_csv)
│   └── test_tax_rates.py      # Tests for tax_rates.py
└── sample/
    └── sample_trades.xlsx     # Sample file with test data (auto-created)
```

---

## 📋 Sample File Format

The app auto-detects columns from any Indian trading platform export.
For best results ensure your file has columns matching these (case-insensitive):

| Column | Accepted Names |
|--------|---------------|
| Buy Date | `Buy Date`, `Purchase Date`, `Trade Date`, `Date of Purchase` |
| Sell Date | `Sell Date`, `Sale Date`, `Exit Date`, `Redemption Date` |
| Buy Value | `Buy Value`, `Buy Price`, `Cost`, `Purchase Price`, `Avg Cost` |
| Sell Value | `Sell Value`, `Sell Price`, `Net Value`, `Exit Price` |
| Asset Type | `Asset Type`, `Segment`, `Category` *(optional, defaults to Equity)* |
| Expenses | `Expenses`, `Charges`, `Brokerage` *(optional)* |

Load `sample/sample_trades.xlsx` to see an example. The same column names work
for `.csv` files too — just save your export as a UTF-8 CSV.

### CSV Import

The app now accepts `.csv` files in the Bulk Upload tab alongside `.xlsx`.
To use:
1. Export your trading data as CSV from your broker platform.
2. Click **Upload File (xlsx / csv)** in the Bulk Upload tab.
3. Select the `.csv` file — column detection works identically to Excel.

> **Note:** Legacy `.xls` files are not supported. Please re-save them as
> `.xlsx` using Excel or LibreOffice before uploading.

---

## 💰 Tax Rates Reference

### FY 2025-26 / FY 2026-27 (post-Budget 2024)

| Asset Type | LTCG Rate | STCG Rate | LTCG Exemption |
|------------|-----------|-----------|----------------|
| Equity (Listed Shares & Equity MF) | **12.5%** | **20%** | First ₹1,25,000/year |
| Other Assets (Property, Gold, Bonds, Debt MF) | **12.5%** | 30% (slab) | None |

*+ 4% Health & Education Cess on total tax*

### FY 2024-25 (pre-Budget 2024 rates)

| Asset Type | LTCG Rate | STCG Rate | LTCG Exemption |
|------------|-----------|-----------|----------------|
| Equity | **10%** | **15%** | First ₹1,00,000/year |
| Other Assets | **20%** (with indexation) | 30% (slab) | None |

### Surcharge (High-Income Users)

For users with total income exceeding ₹50 lakh, surcharge applies on top of
the base tax. The surcharge on equity LTCG is **capped at 15%** per the
Finance Act 2022.

| Total Income | Surcharge Rate |
|-------------|---------------|
| Up to ₹50 lakh | Nil |
| ₹50 lakh – ₹1 crore | 10% |
| ₹1 crore – ₹2 crore | 15% |
| ₹2 crore – ₹5 crore | 25% |
| Above ₹5 crore | 37% (capped at 15% for equity LTCG) |

> **Limitation:** The app uses the capital-gain amount as a proxy for total
> income when computing surcharge. For accurate figures, use the
> `calculate_tax(..., total_income=<your_total_income>, apply_surcharge=True)`
> API. The UI currently shows base tax + cess only; surcharge support is
> available via the programmatic API. Consult a CA for surcharge applicability.

### Grandfathering Clause (Pre-2018 Equity)

For equity assets purchased **before 31-Jan-2018**, the Indian IT Act allows
the Fair Market Value (FMV) on 31-Jan-2018 to be used as the cost of
acquisition (capped at the actual sale price) — this is called the
grandfathering clause.

> **Current limitation:** The app does not automatically apply the
> grandfathering clause. If your buy value is pre-2018 equity, manually
> enter the **higher of your actual purchase price or the FMV on 31-Jan-2018**
> as the Buy Value. Full FMV lookup and automatic grandfathering are planned
> for a future release.

---

## 🧪 Running Tests

```bash
# Install dev dependencies (includes pytest and ruff)
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run linter
ruff check .
```

---

## 📸 Screenshots

*(Add screenshots here after first run — run `python main.py` and capture the
Single Entry, Bulk Upload, and Summary tabs.)*

---

## 🏷️ Suggested Topics

`python` · `capital-gain` · `tax-calculator` · `india` · `tkinter` · `finance`
· `ltcg` · `stcg` · `budget-2024`

---

## 👤 Credits

Built by **Tuhin** — Python desktop application using tkinter + openpyxl.

> **Disclaimer:** Tax figures shown are estimates only. Please consult a
> Chartered Accountant before filing your returns.

