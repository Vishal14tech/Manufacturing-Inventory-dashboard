"""Core data-cleaning and analysis logic for the Manufacturing Inventory Dashboard.

The functions in this module are deliberately independent from Streamlit so they
can be tested and reused in notebooks, scripts, or a future ERP integration.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from difflib import get_close_matches
from io import BytesIO
from typing import Iterable

import pandas as pd


# Canonical column names used throughout the project.
COLUMN_ALIASES = {
    "inward_date": ["inward date", "date", "receipt date", "material inward date"],
    "supplier": ["supplier", "supplier name", "vendor", "vendor name"],
    "grade": ["grade", "material grade", "steel grade"],
    "shape": ["shape", "material shape", "form"],
    "size_mm": ["size", "size mm", "size (mm)", "diameter", "dia"],
    "heat_no": ["heat no", "heat number", "heat", "supplier heat no"],
    "batch_no": ["batch no", "batch number", "batch", "lot no", "lot number"],
    "invoice_no": ["invoice no", "invoice number", "invoice", "supplier invoice"],
    "pieces": ["pieces", "pcs", "quantity", "qty", "no of pieces"],
    "weight_kg": ["weight", "weight kg", "weight (kg)", "qty kg", "quantity kg"],
    "status": ["status", "stock status", "material status"],
    "location": ["location", "store location", "rack", "bin"],
}

REQUIRED_COLUMNS = ["inward_date", "supplier", "grade", "weight_kg", "status"]
DISPLAY_COLUMNS = [
    "inward_date",
    "supplier",
    "grade",
    "shape",
    "size_mm",
    "heat_no",
    "batch_no",
    "invoice_no",
    "pieces",
    "weight_kg",
    "status",
    "location",
    "age_days",
    "age_bucket",
    "data_issues",
]

STATUS_ALIASES = {
    "in stock": "In Stock",
    "stock": "In Stock",
    "available": "In Stock",
    "wip": "WIP",
    "work in progress": "WIP",
    "in process": "WIP",
    "processing": "WIP",
    "dispatched": "Dispatched",
    "dispatch": "Dispatched",
    "sold": "Dispatched",
    "hold": "On Hold",
    "on hold": "On Hold",
    "rejected": "Rejected",
    "reject": "Rejected",
}

# Common spelling variations found in manually maintained factory spreadsheets.
SUPPLIER_ALIASES = {
    "mangalam wordwide": "Mangalam Worldwide",
    "mangalam worldwide ltd": "Mangalam Worldwide",
    "mangalam worldwide limited": "Mangalam Worldwide",
    "laxcon steels": "Laxcon Steels",
    "laxcon steel": "Laxcon Steels",
    "rajputana stainless ltd": "Rajputana Stainless",
    "viraj profile": "Viraj Profiles",
    "viraj profiles ltd": "Viraj Profiles",
    "mukand ltd": "Mukand",
    "mukand limited": "Mukand",
    "panchmahal steel ltd": "Panchmahal Steel",
}


@dataclass
class CleaningReport:
    total_rows: int
    rows_with_issues: int
    missing_required_cells: int
    duplicate_rows: int
    supplier_variants_merged: int
    invalid_dates: int
    invalid_weights: int


def _normalise_header(value: object) -> str:
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _normalise_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def standardise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename known spreadsheet headers to the project's canonical names."""
    alias_to_canonical: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        alias_to_canonical[_normalise_header(canonical)] = canonical
        for alias in aliases:
            alias_to_canonical[_normalise_header(alias)] = canonical

    rename_map: dict[object, str] = {}
    used: set[str] = set()
    for column in df.columns:
        canonical = alias_to_canonical.get(_normalise_header(column))
        if canonical and canonical not in used:
            rename_map[column] = canonical
            used.add(canonical)

    result = df.rename(columns=rename_map).copy()
    for column in COLUMN_ALIASES:
        if column not in result.columns:
            result[column] = pd.NA
    return result


def _canonical_supplier(value: object, known_suppliers: Iterable[str]) -> str:
    text = _normalise_text(value)
    if not text:
        return ""

    key = _normalise_header(text)
    if key in SUPPLIER_ALIASES:
        return SUPPLIER_ALIASES[key]

    # Title-case ordinary names while preserving common business suffixes.
    cleaned = text.title().replace("Ltd", "Ltd").replace("Pvt", "Pvt")

    # Conservative fuzzy matching catches small typing differences without
    # merging clearly different suppliers.
    matches = get_close_matches(cleaned, list(known_suppliers), n=1, cutoff=0.92)
    return matches[0] if matches else cleaned


def age_bucket(days: object) -> str:
    if pd.isna(days):
        return "Unknown"
    days = int(days)
    if days <= 30:
        return "0-30 days"
    if days <= 90:
        return "31-90 days"
    if days <= 180:
        return "91-180 days"
    return "180+ days"


def clean_inventory(
    raw_df: pd.DataFrame, as_of: date | pd.Timestamp | None = None
) -> tuple[pd.DataFrame, CleaningReport]:
    """Clean an inventory dataframe and return it with a data-quality report."""
    if raw_df is None or raw_df.empty:
        raise ValueError("The uploaded file does not contain any data rows.")

    df = standardise_columns(raw_df)
    original_suppliers = df["supplier"].map(_normalise_text)

    # Dates and numeric fields.
    parsed_dates = pd.to_datetime(df["inward_date"], errors="coerce", dayfirst=True)
    invalid_dates = int((df["inward_date"].notna() & parsed_dates.isna()).sum())
    df["inward_date"] = parsed_dates

    for column in ["size_mm", "pieces", "weight_kg"]:
        df[column] = pd.to_numeric(
            df[column].astype(str).str.replace(",", "", regex=False),
            errors="coerce",
        )
    invalid_weights = int((df["weight_kg"].isna() | (df["weight_kg"] <= 0)).sum())

    # Text fields.
    for column in ["grade", "shape", "heat_no", "batch_no", "invoice_no", "location"]:
        df[column] = df[column].map(_normalise_text)
    df["grade"] = df["grade"].str.upper()
    df["shape"] = df["shape"].str.title()

    # Supplier standardisation. First collect frequent clean names, then use
    # them as references for conservative fuzzy matching.
    preliminary = original_suppliers.map(
        lambda value: SUPPLIER_ALIASES.get(
            _normalise_header(value), _normalise_text(value).title()
        )
    )
    frequent_suppliers = preliminary[preliminary != ""].value_counts()
    known_suppliers = frequent_suppliers[frequent_suppliers >= 2].index.tolist()
    df["supplier"] = original_suppliers.map(
        lambda value: _canonical_supplier(value, known_suppliers)
    )
    supplier_variants_merged = int(
        sum(
            1
            for original, cleaned in zip(original_suppliers, df["supplier"])
            if original and original.title() != cleaned
        )
    )

    # Status standardisation. Dates accidentally typed into Status are flagged
    # instead of being treated as a real stock status.
    raw_status = df["status"].map(_normalise_text)
    status_as_date = pd.to_datetime(
        raw_status, errors="coerce", dayfirst=True, format="mixed"
    )
    cleaned_status: list[str] = []
    status_issues: list[str] = []
    for value, parsed in zip(raw_status, status_as_date):
        key = _normalise_header(value)
        if not value:
            cleaned_status.append("Unknown")
            status_issues.append("Missing status")
        elif key in STATUS_ALIASES:
            cleaned_status.append(STATUS_ALIASES[key])
            status_issues.append("")
        elif pd.notna(parsed) and re.search(r"\d", value):
            cleaned_status.append("Unknown")
            status_issues.append("Date entered in status")
        else:
            cleaned_status.append(value.title())
            status_issues.append("Unrecognised status")
    df["status"] = cleaned_status

    # Ageing.
    reference_date = pd.Timestamp(as_of or date.today()).normalize()
    df["age_days"] = (reference_date - df["inward_date"].dt.normalize()).dt.days
    df.loc[df["age_days"] < 0, "age_days"] = pd.NA
    df["age_bucket"] = df["age_days"].map(age_bucket)

    # Row-level issue list for review before ERP import.
    duplicate_mask = df.duplicated(
        subset=["heat_no", "batch_no", "grade", "size_mm", "weight_kg"],
        keep=False,
    ) & df["heat_no"].ne("") & df["batch_no"].ne("")

    issues: list[str] = []
    missing_required_cells = 0
    for index, row in df.iterrows():
        row_issues: list[str] = []
        if status_issues[df.index.get_loc(index)]:
            row_issues.append(status_issues[df.index.get_loc(index)])
        if pd.isna(row["inward_date"]):
            row_issues.append("Missing/invalid inward date")
        if not row["supplier"]:
            row_issues.append("Missing supplier")
        if not row["grade"]:
            row_issues.append("Missing grade")
        if pd.isna(row["weight_kg"]) or row["weight_kg"] <= 0:
            row_issues.append("Missing/invalid weight")
        if not row["heat_no"]:
            row_issues.append("Missing heat number")
        if not row["batch_no"]:
            row_issues.append("Missing batch number")
        if bool(duplicate_mask.loc[index]):
            row_issues.append("Possible duplicate lot")
        issues.append("; ".join(row_issues))

        for column in REQUIRED_COLUMNS:
            value = row[column]
            if pd.isna(value) or (isinstance(value, str) and not value.strip()):
                missing_required_cells += 1

    df["data_issues"] = issues
    df = df.sort_values(
        by=["inward_date", "grade", "supplier"], ascending=[False, True, True]
    ).reset_index(drop=True)

    report = CleaningReport(
        total_rows=len(df),
        rows_with_issues=int(df["data_issues"].ne("").sum()),
        missing_required_cells=int(missing_required_cells),
        duplicate_rows=int(duplicate_mask.sum()),
        supplier_variants_merged=supplier_variants_merged,
        invalid_dates=invalid_dates,
        invalid_weights=invalid_weights,
    )
    return df, report


def dashboard_metrics(df: pd.DataFrame) -> dict[str, float | int]:
    """Return headline metrics for material that is still available or in WIP."""
    active = df[df["status"].isin(["In Stock", "WIP", "On Hold"])]
    return {
        "total_lots": int(len(df)),
        "active_lots": int(len(active)),
        "active_weight_kg": float(active["weight_kg"].fillna(0).sum()),
        "in_stock_weight_kg": float(
            df.loc[df["status"] == "In Stock", "weight_kg"].fillna(0).sum()
        ),
        "wip_weight_kg": float(
            df.loc[df["status"] == "WIP", "weight_kg"].fillna(0).sum()
        ),
        "old_stock_weight_kg": float(
            active.loc[active["age_days"].fillna(0) > 180, "weight_kg"]
            .fillna(0)
            .sum()
        ),
        "suppliers": int(df.loc[df["supplier"] != "", "supplier"].nunique()),
        "grades": int(df.loc[df["grade"] != "", "grade"].nunique()),
    }


def summarise_by(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Summarise lots and weight by a selected dimension."""
    if column not in df.columns:
        raise ValueError(f"Unknown summary column: {column}")
    working = df.copy()
    working[column] = working[column].replace("", "Unknown").fillna("Unknown")
    summary = (
        working.groupby(column, dropna=False)
        .agg(lots=("weight_kg", "size"), weight_kg=("weight_kg", "sum"))
        .reset_index()
        .sort_values("weight_kg", ascending=False)
    )
    total = summary["weight_kg"].sum()
    summary["share_percent"] = (
        (summary["weight_kg"] / total * 100).round(1) if total else 0.0
    )
    return summary


def search_inventory(df: pd.DataFrame, query: str) -> pd.DataFrame:
    """Search traceability fields by heat, batch, invoice, supplier or grade."""
    query = _normalise_text(query).lower()
    if not query:
        return df
    searchable_columns = [
        "supplier",
        "grade",
        "heat_no",
        "batch_no",
        "invoice_no",
        "location",
        "status",
    ]
    mask = pd.Series(False, index=df.index)
    for column in searchable_columns:
        mask |= df[column].astype(str).str.lower().str.contains(
            re.escape(query), na=False
        )
    return df[mask]


def export_cleaned_excel(df: pd.DataFrame) -> bytes:
    """Create a cleaned workbook with inventory, issues and summary sheets."""
    output = BytesIO()
    export_df = df[[column for column in DISPLAY_COLUMNS if column in df.columns]].copy()
    issues_df = export_df[export_df["data_issues"].ne("")]

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        export_df.to_excel(writer, sheet_name="Cleaned Inventory", index=False)
        issues_df.to_excel(writer, sheet_name="Data Issues", index=False)
        summarise_by(df, "grade").to_excel(
            writer, sheet_name="Stock by Grade", index=False
        )
        summarise_by(df, "supplier").to_excel(
            writer, sheet_name="Stock by Supplier", index=False
        )
        summarise_by(df, "status").to_excel(
            writer, sheet_name="Stock by Status", index=False
        )

        # Basic formatting: freeze headers, filters and readable widths.
        for worksheet in writer.book.worksheets:
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions
            for column_cells in worksheet.columns:
                max_length = max(
                    len(str(cell.value)) if cell.value is not None else 0
                    for cell in column_cells
                )
                worksheet.column_dimensions[column_cells[0].column_letter].width = min(
                    max(max_length + 2, 12), 42
                )
    return output.getvalue()
