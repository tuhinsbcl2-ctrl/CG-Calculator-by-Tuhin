# 💹 Capital Gain Calculator — by Tuhin

A full-featured Python desktop application for calculating **Capital Gains on Indian financial assets**, built with **tkinter**.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Single Entry** | Calculate capital gain for one transaction with instant results |
| **Bulk Upload** | Import `.xlsx` files from Groww, Zerodha, 5Paisa, Angel One, Upstox, Paytm Money, HDFC Securities, Dhan, M Stock, and more |
| **Dynamic Column Detection** | Fuzzy/partial matching — works with any column naming convention |
| **Summary & Tax** | Aggregated LTCG/STCG totals with tax calculation per FY |
| **Export to Excel** | Export results with formatting to a new `.xlsx` file |
| **Error Log** | Rows with invalid data are logged, not crashed |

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
├── requirements.txt           # Python dependencies
├── calculator/
│   ├── engine.py              # Core capital gain logic (UI-independent)
│   ├── tax_rates.py           # FY-wise tax rate definitions
│   ├── excel_handler.py       # Excel reading, column detection, export
│   └── validators.py          # Input validation functions
├── ui/
│   ├── app.py                 # Main window with Notebook tabs
│   ├── single_entry_tab.py    # Tab 1 — Single transaction calculator
│   ├── bulk_upload_tab.py     # Tab 2 — Excel bulk upload
│   └── summary_tab.py         # Tab 3 — Summary & tax calculation
└── sample/
    └── sample_trades.xlsx     # Sample file with test data (auto-created)
```

---

## 📋 Sample Excel Format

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

Load `sample/sample_trades.xlsx` to see an example.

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

---

## 📸 Screenshots

*(Add screenshots here after first run)*

---

## 👤 Credits

Built by **Tuhin** — Python desktop application using tkinter + openpyxl.

> **Disclaimer:** Tax figures shown are estimates only. Please consult a Chartered Accountant before filing your returns.

