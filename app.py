"""Data Toolbox - inspect, clean, and export CSV/Excel files locally.

Phase 1: upload, detect, summarize, preview.
Phase 2: cleaning, transformation history, export.
All processing happens in-memory, in this process. No data is sent
to any external API or service.
"""

import io
from pathlib import Path

import streamlit as st

from src.analysis import column_overview, summarize
from src.cleaning import (
    CleaningError,
    change_case,
    drop_columns,
    handle_missing,
    remove_duplicate_rows,
    rename_column,
    standardize_column_names,
    trim_whitespace,
)
from src.loader import FileLoadError, detect_file_type, list_excel_sheets, load_csv, load_excel
from src.session import apply_transformation, compute_file_key, ensure_session_state, reset_to_original, undo_last

st.set_page_config(
    page_title="Data Toolbox",
    page_icon="🧰",
    layout="wide",
)

st.title("🧰 Data Toolbox")
st.caption("Upload a CSV or Excel file to inspect, clean, and export it — 100% local, nothing leaves your machine.")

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
selected_sheet = None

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

loaded_df = result.dataframe

if loaded_df.empty:
    st.warning("This file was read successfully but contains no data rows.")
    st.stop()

file_key = compute_file_key(file_bytes, selected_sheet)
ensure_session_state(loaded_df, file_key)

original_df = st.session_state.original_df
working_df = st.session_state.working_df


def apply_operation(build_result) -> None:
    """Run a cleaning operation, showing a friendly message on failure."""
    try:
        cleaning_result = build_result()
    except CleaningError as err:
        st.error(str(err))
        return
    except Exception as err:  # noqa: BLE001 - surface unexpected errors as a friendly message
        st.error(f"Unexpected error while applying this operation: {err}")
        return

    apply_transformation(cleaning_result)
    st.rerun()


# --- File summary (reflects the current working data) ---------------------

summary = summarize(working_df, uploaded_file.name)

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
st.dataframe(column_overview(working_df), use_container_width=True, hide_index=True)

st.subheader("Preview")
tab_original, tab_cleaned = st.tabs(["Original", "Cleaned"])
with tab_original:
    st.dataframe(original_df.head(20), use_container_width=True)
with tab_cleaned:
    st.dataframe(working_df.head(20), use_container_width=True)

st.divider()

# --- Data cleaning -----------------------------------------------------

st.header("Data cleaning")
st.caption("Each operation below only applies once you click its Apply button.")

text_columns = working_df.select_dtypes(include="object").columns.tolist()
all_columns = working_df.columns.tolist()

with st.expander("1. Remove duplicate rows", expanded=False):
    n_dupes = int(working_df.duplicated().sum())
    st.caption(f"{n_dupes} duplicate row(s) currently detected.")
    if st.button("Apply: Remove duplicate rows", key="apply_dedupe", disabled=n_dupes == 0):
        apply_operation(lambda: remove_duplicate_rows(working_df))

with st.expander("2. Trim whitespace", expanded=False):
    trim_cols = st.multiselect("Text columns to trim", options=text_columns, key="trim_cols")
    if st.button("Apply: Trim whitespace", key="apply_trim"):
        apply_operation(lambda: trim_whitespace(working_df, trim_cols))

with st.expander("3. Change text case", expanded=False):
    case_cols = st.multiselect("Text columns", options=text_columns, key="case_cols")
    case_mode_label = st.radio(
        "New case", ["lowercase", "UPPERCASE", "Title Case"], horizontal=True, key="case_mode_label"
    )
    case_mode = {"lowercase": "lower", "UPPERCASE": "upper", "Title Case": "title"}[case_mode_label]
    if st.button("Apply: Change case", key="apply_case"):
        apply_operation(lambda: change_case(working_df, case_cols, case_mode))

with st.expander("4. Handle missing values", expanded=False):
    cols_with_na = [c for c in all_columns if working_df[c].isna().any()]
    missing_cols = st.multiselect(
        "Columns", options=all_columns, default=cols_with_na, key="missing_cols"
    )
    strategy_label = st.selectbox(
        "Strategy",
        [
            "Drop affected rows",
            "Fill with a custom value",
            "Fill with column mean",
            "Fill with column median",
            "Fill with most frequent value",
        ],
        key="missing_strategy_label",
    )
    strategy_map = {
        "Drop affected rows": "drop_rows",
        "Fill with a custom value": "fill_value",
        "Fill with column mean": "fill_mean",
        "Fill with column median": "fill_median",
        "Fill with most frequent value": "fill_mode",
    }
    custom_value = None
    if strategy_label == "Fill with a custom value":
        custom_value = st.text_input("Fill value", key="missing_fill_value")
    if st.button("Apply: Handle missing values", key="apply_missing"):
        apply_operation(
            lambda: handle_missing(working_df, missing_cols, strategy_map[strategy_label], custom_value)
        )

with st.expander("5. Standardize column names to snake_case", expanded=False):
    st.caption("Example: \"Customer Name \" → \"customer_name\", \"OrderID\" → \"order_id\".")
    if st.button("Apply: Standardize column names", key="apply_snake"):
        apply_operation(lambda: standardize_column_names(working_df))

with st.expander("6. Rename a column", expanded=False):
    rename_col = st.selectbox("Column", options=all_columns, key="rename_col_select")
    new_col_name = st.text_input("New name", key="rename_col_new_name")
    if st.button("Apply: Rename column", key="apply_rename"):
        apply_operation(lambda: rename_column(working_df, rename_col, new_col_name))

with st.expander("7. Drop columns", expanded=False):
    cols_to_drop = st.multiselect("Columns to drop", options=all_columns, key="drop_cols_select")
    if st.button("Apply: Drop columns", key="apply_drop_cols"):
        apply_operation(lambda: drop_columns(working_df, cols_to_drop))

# --- Transformation history ---------------------------------------------

st.subheader("Transformation history")

if st.session_state.history:
    for i, message in enumerate(st.session_state.history, start=1):
        st.write(f"{i}. {message}")
else:
    st.caption("No transformations applied yet.")

col_undo, col_reset = st.columns(2)
with col_undo:
    if st.button("Undo last action", disabled=not st.session_state.undo_stack, use_container_width=True):
        undo_last()
        st.rerun()
with col_reset:
    if st.button("Reset to original", disabled=not st.session_state.history, use_container_width=True):
        reset_to_original()
        st.rerun()

st.divider()

# --- Export ---------------------------------------------------------------

st.header("Export cleaned data")

base_name = Path(uploaded_file.name).stem
export_df = st.session_state.working_df

csv_bytes = export_df.to_csv(index=False).encode("utf-8")

excel_buffer = io.BytesIO()
export_df.to_excel(excel_buffer, index=False, engine="openpyxl")
excel_bytes = excel_buffer.getvalue()

col_csv, col_xlsx = st.columns(2)
with col_csv:
    st.download_button(
        "Download as CSV",
        data=csv_bytes,
        file_name=f"{base_name}_cleaned.csv",
        mime="text/csv",
        use_container_width=True,
    )
with col_xlsx:
    st.download_button(
        "Download as XLSX",
        data=excel_bytes,
        file_name=f"{base_name}_cleaned.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
