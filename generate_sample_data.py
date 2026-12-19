"""Generate safe, synthetic inventory data for demos and screenshots.

No real company data is used. The file intentionally contains a few common
spreadsheet problems (supplier spelling variants, blank status, and a date in
the status column) so the cleaning features can be demonstrated.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(14)
OUTPUT = Path(__file__).parent / "data" / "sample_inventory.csv"

SUPPLIERS = [
    "Mangalam Worldwide",
    "Mangalam Wordwide",  # intentional spelling variant
    "Laxcon Steels",
    "Laxcon Steel",  # intentional spelling variant
    "Rajputana Stainless",
    "Viraj Profiles",
    "Mukand Ltd",
    "Panchmahal Steel",
]
GRADES = ["303", "304L", "316L", "410", "420"]
SHAPES = ["Round", "Hexagon", "Square", "Flat"]
STATUSES = ["In Stock", "In Stock", "In Stock", "WIP", "Dispatched", "On Hold", ""]


def main() -> None:
    rows = []
    start = date(2025, 1, 5)
    for index in range(1, 121):
        inward_date = start + timedelta(days=random.randint(0, 690))
        grade = random.choices(GRADES, weights=[28, 42, 24, 3, 3])[0]
        shape = random.choices(SHAPES, weights=[72, 12, 9, 7])[0]
        size = random.choice([8, 10, 12, 16, 20, 25, 32, 40, 50, 63, 80])
        pieces = random.randint(20, 450)
        weight = round(pieces * random.uniform(2.5, 18.0), 1)
        status = random.choice(STATUSES)
        if index in {17, 58, 91}:
            status = inward_date.strftime("%d-%m-%Y")  # intentional data issue

        rows.append(
            {
                "Inward Date": inward_date.strftime("%d-%m-%Y"),
                "Supplier": random.choice(SUPPLIERS),
                "Grade": grade,
                "Shape": shape,
                "Size (mm)": size,
                "Heat No": f"H{random.randint(100000, 999999)}",
                "Batch No": f"B{index:04d}",
                "Invoice No": f"INV-{2025 + (index % 2)}-{1000 + index}",
                "Pieces": pieces,
                "Weight (kg)": weight,
                "Status": status,
                "Location": random.choice(["RM-A1", "RM-A2", "RM-B1", "WIP-01", "FG-01"]),
            }
        )

    # One possible duplicate lot to demonstrate the duplicate warning.
    duplicate = rows[10].copy()
    duplicate["Invoice No"] = "INV-DUPLICATE-CHECK"
    rows.append(duplicate)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUTPUT, index=False)
    print(f"Created {OUTPUT} with {len(rows)} synthetic rows")


if __name__ == "__main__":
    main()
