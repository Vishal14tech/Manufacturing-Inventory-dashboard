import sys
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from inventory_core import clean_inventory, dashboard_metrics, search_inventory


class InventoryCoreTests(unittest.TestCase):
    def setUp(self):
        self.raw = pd.DataFrame(
            [
                {
                    "Inward Date": "01-01-2026",
                    "Supplier": "Mangalam Wordwide",
                    "Grade": "316l",
                    "Shape": "round",
                    "Size (mm)": 25,
                    "Heat No": "H100",
                    "Batch No": "B001",
                    "Invoice No": "INV-1",
                    "Pieces": 100,
                    "Weight (kg)": 1000,
                    "Status": "In Stock",
                    "Location": "RM-A1",
                },
                {
                    "Inward Date": "10-01-2026",
                    "Supplier": "Mangalam Worldwide",
                    "Grade": "304L",
                    "Shape": "Round",
                    "Size (mm)": 32,
                    "Heat No": "H101",
                    "Batch No": "B002",
                    "Invoice No": "INV-2",
                    "Pieces": 80,
                    "Weight (kg)": 800,
                    "Status": "10-01-2026",
                    "Location": "RM-A2",
                },
            ]
        )

    def test_supplier_variants_are_merged(self):
        cleaned, report = clean_inventory(self.raw, as_of=date(2026, 2, 1))
        self.assertEqual(cleaned["supplier"].nunique(), 1)
        self.assertEqual(cleaned.iloc[0]["supplier"], "Mangalam Worldwide")
        self.assertGreaterEqual(report.supplier_variants_merged, 1)

    def test_date_in_status_is_flagged(self):
        cleaned, _ = clean_inventory(self.raw, as_of=date(2026, 2, 1))
        flagged = cleaned[cleaned["batch_no"] == "B002"].iloc[0]
        self.assertEqual(flagged["status"], "Unknown")
        self.assertIn("Date entered in status", flagged["data_issues"])

    def test_metrics_and_search(self):
        cleaned, _ = clean_inventory(self.raw, as_of=date(2026, 2, 1))
        metrics = dashboard_metrics(cleaned)
        self.assertEqual(metrics["total_lots"], 2)
        self.assertEqual(metrics["in_stock_weight_kg"], 1000)
        self.assertEqual(len(search_inventory(cleaned, "H100")), 1)


if __name__ == "__main__":
    unittest.main()
