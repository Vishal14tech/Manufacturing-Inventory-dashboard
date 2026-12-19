"""Manufacturing Inventory Data Cleaner & Dashboard.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from inventory_core import (
    DISPLAY_COLUMNS,
    clean_inventory,
    dashboard_metrics,
    export_cleaned_excel,
    search_inventory,
    summarise_by,
)

BASE_DIR = Path(__file__).parent
SAMPLE_FILE = BASE_DIR / "data" / "sample_inventory.csv"

st.set_page_config(
    page_title="Manufacturing Inventory Dashboard",
    page_icon="🏭",
    layout="wide",
)

st.title("🏭 Manufacturing Inventory Data Cleaner & Dashboard")
st.caption(
    "Clean factory inventory spreadsheets, check data quality, trace material "
    "by heat/batch/invoice, and understand stock by grade, supplier and ageing."
)

with st.sidebar:
    st.header("Data source")
    uploaded_file = st.file_uploader(
        "Upload inventory Excel or CSV",
        type=["xlsx", "xls", "csv"],
        help="Expected fields include inward date, supplier, grade, weight and status.",
    )
    use_sample = st.toggle("Use synthetic sample data", value=uploaded_file is None)
    st.divider()
    st.markdown(
        "**Privacy note:** Use sample or approved data for public demos. "
        "Do not upload confidential company files to a public deployment."
    )


def load_data() -> pd.DataFrame | None:
    if uploaded_file is not None and not use_sample:
        if uploaded_file.name.lower().endswith(".csv"):
            return pd.read_csv(uploaded_file)
        return pd.read_excel(uploaded_file)
    if SAMPLE_FILE.exists():
        return pd.read_csv(SAMPLE_FILE)
    st.error("Sample data is missing. Run `python generate_sample_data.py` first.")
    return None


raw_df = load_data()
if raw_df is None:
    st.stop()

try:
    inventory, report = clean_inventory(raw_df)
except Exception as exc:  # Keep the user-facing error simple and actionable.
    st.error(f"Could not process this file: {exc}")
    st.stop()

metrics = dashboard_metrics(inventory)

metric_columns = st.columns(5)
metric_columns[0].metric("Total lots", f"{metrics['total_lots']:,}")
metric_columns[1].metric("Active lots", f"{metrics['active_lots']:,}")
metric_columns[2].metric(
    "Active stock", f"{metrics['active_weight_kg'] / 1000:,.1f} tonnes"
)
metric_columns[3].metric(
    "Old stock (180+ days)", f"{metrics['old_stock_weight_kg'] / 1000:,.1f} tonnes"
)
metric_columns[4].metric("Rows needing review", f"{report.rows_with_issues:,}")

st.divider()

left, right = st.columns(2)
with left:
    st.subheader("Stock by grade")
    grade_summary = summarise_by(inventory, "grade")
    fig = px.bar(
        grade_summary,
        x="grade",
        y="weight_kg",
        text="share_percent",
        labels={"grade": "Grade", "weight_kg": "Weight (kg)"},
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_xaxes(
        type="category",
        categoryorder="array",
        categoryarray=grade_summary["grade"].tolist(),
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Stock by status")
    status_summary = summarise_by(inventory, "status")
    fig = px.pie(
        status_summary,
        names="status",
        values="weight_kg",
        hole=0.45,
    )
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Top suppliers by weight")
    supplier_summary = summarise_by(inventory, "supplier").head(10)
    fig = px.bar(
        supplier_summary.sort_values("weight_kg"),
        x="weight_kg",
        y="supplier",
        orientation="h",
        labels={"supplier": "Supplier", "weight_kg": "Weight (kg)"},
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Inventory ageing")
    age_order = ["0-30 days", "31-90 days", "91-180 days", "180+ days", "Unknown"]
    age_summary = summarise_by(inventory, "age_bucket")
    age_summary["age_bucket"] = pd.Categorical(
        age_summary["age_bucket"], categories=age_order, ordered=True
    )
    age_summary = age_summary.sort_values("age_bucket")
    fig = px.bar(
        age_summary,
        x="age_bucket",
        y="weight_kg",
        labels={"age_bucket": "Age bucket", "weight_kg": "Weight (kg)"},
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Traceability search")
search_query = st.text_input(
    "Search by heat number, batch number, invoice, supplier, grade or location",
    placeholder="Example: H123456, B0010, 316L, Mangalam",
)
filtered = search_inventory(inventory, search_query)

filter_columns = st.columns(3)
selected_grades = filter_columns[0].multiselect(
    "Grade", sorted(inventory["grade"].dropna().unique())
)
selected_statuses = filter_columns[1].multiselect(
    "Status", sorted(inventory["status"].dropna().unique())
)
selected_suppliers = filter_columns[2].multiselect(
    "Supplier", sorted(inventory["supplier"].dropna().unique())
)

if selected_grades:
    filtered = filtered[filtered["grade"].isin(selected_grades)]
if selected_statuses:
    filtered = filtered[filtered["status"].isin(selected_statuses)]
if selected_suppliers:
    filtered = filtered[filtered["supplier"].isin(selected_suppliers)]

st.write(f"Showing **{len(filtered):,}** of **{len(inventory):,}** lots")
st.dataframe(
    filtered[[column for column in DISPLAY_COLUMNS if column in filtered.columns]],
    use_container_width=True,
    hide_index=True,
)

st.divider()
st.subheader("Data-quality report")
quality_columns = st.columns(4)
quality_columns[0].metric("Missing required cells", report.missing_required_cells)
quality_columns[1].metric("Supplier variants merged", report.supplier_variants_merged)
quality_columns[2].metric("Possible duplicate rows", report.duplicate_rows)
quality_columns[3].metric("Invalid dates", report.invalid_dates)

issues = inventory[inventory["data_issues"] != ""]
if issues.empty:
    st.success("No data-quality issues found.")
else:
    st.warning(
        "Review these rows before using the data for ERP import or management reporting."
    )
    st.dataframe(
        issues[
            [
                "inward_date",
                "supplier",
                "grade",
                "heat_no",
                "batch_no",
                "invoice_no",
                "weight_kg",
                "status",
                "data_issues",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

st.download_button(
    label="⬇️ Download cleaned inventory workbook",
    data=export_cleaned_excel(inventory),
    file_name="cleaned_inventory.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

st.caption(
    "Built by Vishal Yadav — Manufacturing ERP & Digital Operations | "
    "SAP ERP, Python Automation, Data & AI"
)
