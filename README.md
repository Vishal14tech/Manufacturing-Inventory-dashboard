# Manufacturing Inventory Data Cleaner & Dashboard

A Python and Streamlit project that cleans factory inventory spreadsheets and turns them into a simple operations dashboard.

It is designed for manufacturing environments where material stock is maintained in Excel and managers need quick answers about stock by grade, supplier, status and age — without manually checking hundreds of rows.

> **Privacy note:** The included dataset is fully synthetic. No real company data is used in this repository.

## Screenshots

### Dashboard overview

![Dashboard overview](docs/screenshots/dashboard-overview.png)

### Traceability search

![Traceability search](docs/screenshots/traceability-search.png)

### Data-quality report

![Data-quality report](docs/screenshots/data-quality-report.png)

## Problem

Inventory spreadsheets often contain:

- The same supplier written in multiple ways
- Blank or unclear stock status
- Dates accidentally entered in the status column
- Missing heat or batch numbers
- Duplicate material lots
- No quick view of old or slow-moving stock
- Difficult traceability by heat, batch or invoice number

These problems make ERP import, stock reporting and material traceability unreliable.

## What this project does

- Uploads inventory data from Excel or CSV
- Standardises common column names
- Merges known supplier spelling variants
- Standardises stock status values
- Flags missing/invalid dates, weights, heat numbers and batch numbers
- Detects possible duplicate lots
- Calculates inventory ageing buckets
- Shows active stock, WIP stock and old stock
- Summarises stock by grade, supplier, status and age
- Searches material by heat number, batch number, invoice, supplier, grade or location
- Downloads a cleaned Excel workbook with separate sheets for:
  - Cleaned Inventory
  - Data Issues
  - Stock by Grade
  - Stock by Supplier
  - Stock by Status

## Technology

- Python
- Pandas
- Streamlit
- Plotly
- OpenPyXL

## Project structure

```text
manufacturing-inventory-dashboard/
├── app.py
├── inventory_core.py
├── generate_sample_data.py
├── requirements.txt
├── README.md
├── data/
│   └── sample_inventory.csv
├── docs/
│   └── screenshots/
│       ├── dashboard-overview.png
│       ├── traceability-search.png
│       └── data-quality-report.png
└── tests/
    └── test_inventory_core.py
```

## Run locally

```bash
git clone https://github.com/Vishal14tech/Manufacturing-Inventory-dashboard.git
cd Manufacturing-Inventory-dashboard
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Install dependencies and start the app:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens with synthetic sample data. You can also upload your own Excel or CSV file.

## Expected input columns

The app recognises common variations of these fields:

| Field | Example |
|---|---|
| Inward Date | 15-01-2026 |
| Supplier | Mangalam Worldwide |
| Grade | 316L |
| Shape | Round |
| Size (mm) | 25 |
| Heat No | H123456 |
| Batch No | B0010 |
| Invoice No | INV-2026-1010 |
| Pieces | 120 |
| Weight (kg) | 2450.5 |
| Status | In Stock / WIP / Dispatched / On Hold |
| Location | RM-A1 |

## Regenerate sample data

```bash
python generate_sample_data.py
```

## Run tests

```bash
python -m unittest discover -s tests
```

## What I learned

- How manufacturing inventory data is structured around grade, heat, batch and invoice traceability
- How small master-data problems, such as supplier spelling variants, distort management reports
- How to separate reusable data-cleaning logic from the dashboard UI
- How to validate spreadsheet data before ERP import
- How inventory ageing helps identify old and slow-moving stock

## Future improvements

- ERP-ready import templates for ERPNext or Odoo
- Barcode/QR-based batch search
- Low-stock and reorder alerts
- Supplier-wise purchase and rejection analysis
- MTC document linking by heat number
- Role-based access for stores, quality and management users

## Author

**Vishal Yadav**  
Manufacturing ERP & Digital Operations | SAP ERP, Python Automation, Data & AI

- LinkedIn: https://www.linkedin.com/in/vishal-yadav2403031590171
- GitHub: https://github.com/Vishal14tech
- LeetCode: https://leetcode.com/u/Vishal14_tech/
