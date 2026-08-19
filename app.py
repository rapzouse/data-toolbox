"""Data Toolbox - inspect and preview CSV/Excel files locally.

Phase 1 (MVP): upload, detect, summarize, preview.
All processing happens in-memory, in this process. No data is sent
to any external API or service.
"""

import streamlit as st

from src.analysis import column_overview, summarize
from src.loader import FileLoadError, detect_file_type, list_excel_sheets, load_csv, load_excel

st.set_page_config(
    page_title="Data Toolbox",
    page_icon="🧰",
    layout="wide",
)

st.title("🧰 Data Toolbox")
st.caption("Upload a CSV or Excel file to inspect its structure, quality, and content — 100% local, nothing leaves your machine.")

uploaded_file = st.file_uploader("Upload a .csv or .xlsx file", type=["csv", "txt", "xlsx", "xls"])

if uploaded_file is None:
    st.info("Choose a file above to get started.")
    st.stop()

file_bytes = uploaded_file.getvalue()

try:
    file_type = detect_file_type(uploaded_file.name)
except FileLoadError as err:
    st.error(str(err))
    st.stop()

result = None

if file_type == "csv":
    try:
        result = load_csv(file_bytes)
    except FileLoadError as err:
        st.error(str(err))
        st.stop()

else:  # excel
    try:
        sheet_names = list_excel_sheets(file_bytes)
    except FileLoadError as err:
        st.error(str(err))
        st.stop()

    if len(sheet_names) > 1:
        selected_sheet = st.selectbox("This file has multiple sheets — choose one:", sheet_names)
    else:
        selected_sheet = sheet_names[0]

    try:
        result = load_excel(file_bytes, selected_sheet)
    except FileLoadError as err:
        st.error(str(err))
        st.stop()

df = result.dataframe

if df.empty:
    st.warning("This file was read successfully but contains no data rows.")
    st.stop()

summary = summarize(df, uploaded_file.name)

st.subheader("File summary")

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("File name", summary.filename)
col2.metric("Rows", f"{summary.n_rows:,}")
col3.metric("Columns", f"{summary.n_columns:,}")
col4.metric("Missing values", f"{summary.n_missing:,}")
col5.metric("Duplicate rows", f"{summary.n_duplicate_rows:,}")

if result.file_type == "csv":
    st.caption(f"Detected separator: `{result.detected_separator}` · Detected encoding: `{result.detected_encoding}`")
else:
    st.caption(f"Sheet: `{result.selected_sheet}`")

st.subheader("Columns")
st.dataframe(column_overview(df), use_container_width=True, hide_index=True)

st.subheader("Preview (first 20 rows)")
st.dataframe(df.head(20), use_container_width=True)

st.divider()
st.caption("More tools (cleaning, deduplication, export) are coming in the next phase.")
