"""Data Toolbox - inspect, clean, and analyze CSV/Excel files.

Phase 1: upload, detect, summarize, preview.
Phase 2: cleaning, transformation history, export.
Phase 3: data profiling and visual insights.
Phase 4: interface polish and release preparation.

Data never leaves this application process and is never sent to any
third-party API. When you run Data Toolbox on your own computer,
uploaded files stay on that computer for the entire session. If this
instance is running as a shared online demo (DATA_TOOLBOX_HOSTED_DEMO
set to "true"), files are still processed only in memory for your
session and are never stored - but you should not upload confidential
or sensitive data to a public demo. See the privacy notice below and
the README for details.
"""

import io
import os
from pathlib import Path

import altair as alt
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
from src.profiling import (
    build_profile_summary,
    categorical_value_counts,
    is_suitable_for_bar_chart,
    missing_values_summary,
    numeric_columns,
    numeric_histogram,
    text_columns as profiling_text_columns,
)
from src.session import apply_transformation, compute_file_key, ensure_session_state, reset_to_original, undo_last

APP_DIR = Path(__file__).parent
SAMPLE_CSV_PATH = APP_DIR / "sample_data" / "sample_data.csv"

IS_HOSTED_DEMO = os.getenv("DATA_TOOLBOX_HOSTED_DEMO", "false").strip().lower() in ("1", "true", "yes")

st.set_page_config(
    page_title="Data Toolbox",
    page_icon="🧰",
    layout="wide",
)

# --- Header & privacy notice ------------------------------------------------

st.title("🧰 Data Toolbox")
st.caption("Upload a CSV or Excel file, clean it up, and explore it — in three simple steps.")

if IS_HOSTED_DEMO:
    st.warning(
        "⚠️ **Public demo** — this copy of Data Toolbox runs on a shared online server "
        "for demonstration purposes. Your file is processed only for this session and "
        "is never permanently stored, but please **do not upload confidential or "
        "sensitive data** here. For guaranteed on-machine privacy, run Data Toolbox "
        "locally (see the README)."
    )
else:
    st.caption(
        "🔒 This app runs entirely on your own computer. Your file is processed in "
        "memory for this session only and is never uploaded anywhere."
    )

with st.container(border=True):
    step1, step2, step3 = st.columns(3)
    with step1:
        st.markdown("**① Upload**")
        st.caption("Add a CSV or Excel file.")
    with step2:
        st.markdown("**② Clean**")
        st.caption("Fix duplicates, blanks, and formatting.")
    with step3:
        st.markdown("**③ Analyze**")
        st.caption("Spot patterns and quality issues.")

st.divider()


def render_bar_chart(df, x_col: str, y_col: str, x_title: str, y_title: str) -> None:
    """A static (non-zoomable, non-pannable) bar chart with hover tooltips.

    Deliberately avoids .interactive() / scale-bound selections so the
    chart never captures the mouse wheel - scrolling the page always
    scrolls the page, even with the pointer over a chart.
    """
    chart = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X(f"{x_col}:N", title=x_title, sort=None),
            y=alt.Y(f"{y_col}:Q", title=y_title),
            tooltip=[alt.Tooltip(f"{x_col}:N", title=x_title), alt.Tooltip(f"{y_col}:Q", title=y_title)],
        )
        .properties(height=300)
    )
    st.altair_chart(chart, use_container_width=True)


def apply_operation(build_result) -> None:
    """Run a cleaning operation, showing a friendly message on failure."""
    try:
        cleaning_result = build_result()
    except CleaningError as err:
        st.error(str(err))
        return
    except Exception as err:  # noqa: BLE001 - surface unexpected errors as a friendly message
        st.error(f"Something went wrong while applying this step: {err}")
        return

    apply_transformation(cleaning_result)
    st.rerun()


# --- Step 1: Upload ---------------------------------------------------------

st.header("① Upload your file")
st.caption("Supported formats: CSV, TXT, XLSX, XLS. Nothing is uploaded until you choose a file below.")

uploaded_file = st.file_uploader("Upload a .csv or .xlsx file", type=["csv", "txt", "xlsx", "xls"])

if uploaded_file is None:
    st.info("👆 Choose a file above to get started.")

    if SAMPLE_CSV_PATH.exists():
        st.markdown("**New here?** Try Data Toolbox with our example dataset:")
        st.download_button(
            "Download example dataset (CSV)",
            data=SAMPLE_CSV_PATH.read_bytes(),
            file_name="sample_data.csv",
            mime="text/csv",
            help="Download this file, then upload it above to explore every feature.",
        )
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

st.success(f"✅ Loaded **{uploaded_file.name}** successfully.")

upload_summary = summarize(original_df, uploaded_file.name)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("File name", upload_summary.filename)
col2.metric("Rows", f"{upload_summary.n_rows:,}")
col3.metric("Columns", f"{upload_summary.n_columns:,}")
col4.metric("Missing values", f"{upload_summary.n_missing:,}")
col5.metric("Duplicate rows", f"{upload_summary.n_duplicate_rows:,}")

if result.file_type == "csv":
    st.caption(f"Detected separator: `{result.detected_separator}` · Detected encoding: `{result.detected_encoding}`")
else:
    st.caption(f"Sheet: `{result.selected_sheet}`")

with st.expander("Columns detected in this file"):
    st.dataframe(column_overview(original_df), use_container_width=True, hide_index=True)

st.markdown("**Preview of your uploaded data** (first 20 rows)")
st.dataframe(original_df.head(20), use_container_width=True)

st.divider()

# --- Step 2: Clean -----------------------------------------------------

st.header("② Clean your data")
st.caption("Each tool below only changes your data once you click its own Apply button — nothing happens automatically.")

status_summary = summarize(working_df, uploaded_file.name)
status_col1, status_col2, status_col3, status_col4 = st.columns(4)
status_col1.metric("Rows", f"{status_summary.n_rows:,}")
status_col2.metric("Columns", f"{status_summary.n_columns:,}")
status_col3.metric("Missing values", f"{status_summary.n_missing:,}")
status_col4.metric("Duplicate rows", f"{status_summary.n_duplicate_rows:,}")

with st.expander("Columns in your current (cleaned) data"):
    st.dataframe(column_overview(working_df), use_container_width=True, hide_index=True)

text_columns = working_df.select_dtypes(include="object").columns.tolist()
all_columns = working_df.columns.tolist()

with st.expander("1. Remove duplicate rows", expanded=False):
    n_dupes = int(working_df.duplicated().sum())
    if n_dupes == 0:
        st.success("✅ No duplicate rows found.")
    else:
        st.caption(f"{n_dupes} duplicate row(s) currently detected.")
    if st.button("Apply: Remove duplicate rows", key="apply_dedupe", disabled=n_dupes == 0):
        apply_operation(lambda: remove_duplicate_rows(working_df))

with st.expander("2. Trim whitespace", expanded=False):
    if not text_columns:
        st.caption("No text columns available in the current data.")
    else:
        st.caption("Remove extra spaces from the start and end of values.")
        trim_cols = st.multiselect("Text columns to trim", options=text_columns, key="trim_cols")
        if st.button("Apply: Trim whitespace", key="apply_trim"):
            apply_operation(lambda: trim_whitespace(working_df, trim_cols))

with st.expander("3. Change text case", expanded=False):
    if not text_columns:
        st.caption("No text columns available in the current data.")
    else:
        case_cols = st.multiselect("Text columns", options=text_columns, key="case_cols")
        case_mode_label = st.radio(
            "New case", ["lowercase", "UPPERCASE", "Title Case"], horizontal=True, key="case_mode_label"
        )
        case_mode = {"lowercase": "lower", "UPPERCASE": "upper", "Title Case": "title"}[case_mode_label]
        if st.button("Apply: Change case", key="apply_case"):
            apply_operation(lambda: change_case(working_df, case_cols, case_mode))

with st.expander("4. Handle missing values", expanded=False):
    cols_with_na = [c for c in all_columns if working_df[c].isna().any()]
    if not cols_with_na:
        st.success("🎉 No missing values in the current data — nothing to fix here.")
    else:
        st.caption("Choose how to handle blank cells in the columns you select.")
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
    if len(all_columns) <= 1:
        st.caption("Only one column left — nothing to drop.")
    else:
        cols_to_drop = st.multiselect("Columns to drop", options=all_columns, key="drop_cols_select")
        if st.button("Apply: Drop columns", key="apply_drop_cols"):
            apply_operation(lambda: drop_columns(working_df, cols_to_drop))

st.subheader("Transformation history")

if st.session_state.history:
    for i, message in enumerate(st.session_state.history, start=1):
        st.write(f"{i}. {message}")
else:
    st.caption("No transformations applied yet.")

col_undo, col_reset = st.columns(2)
with col_undo:
    if st.button("↩️ Undo last action", disabled=not st.session_state.undo_stack, use_container_width=True):
        undo_last()
        st.rerun()
with col_reset:
    if st.button("🔄 Reset to original", disabled=not st.session_state.history, use_container_width=True):
        reset_to_original()
        st.rerun()

st.markdown("**Preview your cleaned data**")
tab_cleaned, tab_original = st.tabs(["Cleaned", "Original (for comparison)"])
with tab_cleaned:
    st.dataframe(working_df.head(20), use_container_width=True)
with tab_original:
    st.dataframe(original_df.head(20), use_container_width=True)

st.markdown("**Download your cleaned data**")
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

st.divider()

# --- Step 3: Analyze --------------------------------------------------------

st.header("③ Analyze your data")
st.caption("These insights reflect your current cleaned data and update automatically as you clean.")

st.markdown("**Missing values by column**")
missing_df = missing_values_summary(working_df)
if missing_df["missing_count"].sum() == 0:
    st.success("No missing values in the current data.")
else:
    render_bar_chart(missing_df, "column", "missing_count", "Column", "Missing values")

st.markdown("**Numeric column histograms**")
numeric_cols = numeric_columns(working_df)
if not numeric_cols:
    st.caption("No numeric columns to chart.")
else:
    for column in numeric_cols:
        hist_df = numeric_histogram(working_df, column)
        if hist_df.empty:
            st.caption(f"`{column}`: no values to chart (all missing).")
            continue
        st.caption(f"`{column}`")
        render_bar_chart(hist_df, "bin", "count", "Range", "Count")

st.markdown("**Categorical column charts**")
cat_cols = profiling_text_columns(working_df)
chartable_cat_cols = [c for c in cat_cols if is_suitable_for_bar_chart(working_df, c)]
if not chartable_cat_cols:
    st.caption("No categorical columns with a small enough number of unique values to chart.")
else:
    for column in chartable_cat_cols:
        counts_df = categorical_value_counts(working_df, column)
        st.caption(f"`{column}`")
        render_bar_chart(counts_df, "value", "count", "Value", "Count")

skipped_cat_cols = [c for c in cat_cols if c not in chartable_cat_cols]
if skipped_cat_cols:
    st.caption(f"Too many unique values to chart usefully: {', '.join(skipped_cat_cols)}.")

st.markdown("**Per-column statistical summary**")
profile_df = build_profile_summary(working_df)
st.dataframe(profile_df, use_container_width=True, hide_index=True)

profile_csv_bytes = profile_df.to_csv(index=False).encode("utf-8")
profile_json_bytes = profile_df.to_json(orient="records", indent=2).encode("utf-8")

profile_col_csv, profile_col_json = st.columns(2)
with profile_col_csv:
    st.download_button(
        "Download profile as CSV",
        data=profile_csv_bytes,
        file_name=f"{base_name}_profile.csv",
        mime="text/csv",
        use_container_width=True,
    )
with profile_col_json:
    st.download_button(
        "Download profile as JSON",
        data=profile_json_bytes,
        file_name=f"{base_name}_profile.json",
        mime="application/json",
        use_container_width=True,
    )

st.divider()
st.caption(
    "Data Toolbox · a local-first CSV/Excel cleaning tool. "
    + ("Public demo instance — avoid uploading sensitive data." if IS_HOSTED_DEMO else "Running locally on your machine.")
)
