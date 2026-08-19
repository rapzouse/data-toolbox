"""Pure data-cleaning transformations for Data Toolbox.

Every function takes a DataFrame and returns a new one wrapped in a
CleaningResult - the input DataFrame is never modified. Invalid
requests (missing columns, wrong dtype, empty selections, ...) raise
CleaningError with a message safe to show directly to the user.

No Streamlit dependency, so these are easy to unit test and to reuse
if the UI changes later.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

MISSING_VALUE_STRATEGIES = (
    "drop_rows",
    "fill_value",
    "fill_mean",
    "fill_median",
    "fill_mode",
)

CASE_MODES = ("lower", "upper", "title")


class CleaningError(ValueError):
    """Raised when a requested cleaning operation cannot be applied."""


@dataclass
class CleaningResult:
    dataframe: pd.DataFrame
    message: str


def _require_columns(df: pd.DataFrame, columns: list[str]) -> None:
    if not columns:
        raise CleaningError("Select at least one column.")
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise CleaningError(f"Column(s) not found: {', '.join(missing)}.")


def _is_text_column(df: pd.DataFrame, column: str) -> bool:
    return pd.api.types.is_object_dtype(df[column]) or pd.api.types.is_string_dtype(df[column])


def remove_duplicate_rows(df: pd.DataFrame) -> CleaningResult:
    n_before = len(df)
    result = df.drop_duplicates().reset_index(drop=True)
    n_removed = n_before - len(result)

    if n_removed == 0:
        message = "No duplicate rows found."
    else:
        message = f"Removed {n_removed} duplicate row{'s' if n_removed != 1 else ''}."

    return CleaningResult(result, message)


def trim_whitespace(df: pd.DataFrame, columns: list[str]) -> CleaningResult:
    _require_columns(df, columns)

    non_text = [c for c in columns if not _is_text_column(df, c)]
    if non_text:
        raise CleaningError(f"Trimming only works on text columns. Not text: {', '.join(non_text)}.")

    result = df.copy()
    n_changed = 0

    for column in columns:
        original = result[column]
        trimmed = original.apply(lambda v: v.strip() if isinstance(v, str) else v)
        n_changed += sum(
            1 for o, t in zip(original.tolist(), trimmed.tolist()) if isinstance(o, str) and o != t
        )
        result[column] = trimmed

    message = f"Trimmed whitespace in {len(columns)} column(s); {n_changed} value(s) changed."
    return CleaningResult(result, message)


def change_case(df: pd.DataFrame, columns: list[str], mode: str) -> CleaningResult:
    _require_columns(df, columns)

    if mode not in CASE_MODES:
        raise CleaningError(f"Unknown case mode: {mode}.")

    non_text = [c for c in columns if not _is_text_column(df, c)]
    if non_text:
        raise CleaningError(f"Changing case only works on text columns. Not text: {', '.join(non_text)}.")

    case_func = {"lower": str.lower, "upper": str.upper, "title": str.title}[mode]
    result = df.copy()
    n_changed = 0

    for column in columns:
        original = result[column]
        transformed = original.apply(lambda v: case_func(v) if isinstance(v, str) else v)
        n_changed += sum(
            1 for o, t in zip(original.tolist(), transformed.tolist()) if isinstance(o, str) and o != t
        )
        result[column] = transformed

    label = {"lower": "lowercase", "upper": "UPPERCASE", "title": "Title Case"}[mode]
    message = f"Changed case to {label} in {len(columns)} column(s); {n_changed} value(s) changed."
    return CleaningResult(result, message)


def handle_missing(
    df: pd.DataFrame,
    columns: list[str],
    strategy: str,
    custom_value: str | None = None,
) -> CleaningResult:
    _require_columns(df, columns)

    if strategy not in MISSING_VALUE_STRATEGIES:
        raise CleaningError(f"Unknown missing-value strategy: {strategy}.")

    result = df.copy()

    if strategy == "drop_rows":
        n_before = len(result)
        result = result.dropna(subset=columns).reset_index(drop=True)
        n_dropped = n_before - len(result)
        message = f"Dropped {n_dropped} row(s) with missing values in {', '.join(columns)}."
        return CleaningResult(result, message)

    if strategy == "fill_value":
        if custom_value is None or custom_value == "":
            raise CleaningError("Enter a value to fill missing cells with.")
        n_filled = 0
        for column in columns:
            n_filled += int(result[column].isna().sum())
            result[column] = result[column].fillna(custom_value)
        message = f"Filled {n_filled} missing value(s) with '{custom_value}'."
        return CleaningResult(result, message)

    if strategy in ("fill_mean", "fill_median"):
        non_numeric = [c for c in columns if not pd.api.types.is_numeric_dtype(result[c])]
        if non_numeric:
            label = "Mean" if strategy == "fill_mean" else "Median"
            raise CleaningError(f"{label} fill only works on numeric columns. Not numeric: {', '.join(non_numeric)}.")

        n_filled = 0
        for column in columns:
            n_missing = int(result[column].isna().sum())
            if n_missing == 0:
                continue
            fill_value = result[column].mean() if strategy == "fill_mean" else result[column].median()
            result[column] = result[column].fillna(fill_value)
            n_filled += n_missing

        label = "mean" if strategy == "fill_mean" else "median"
        message = f"Filled {n_filled} missing value(s) with the column {label}."
        return CleaningResult(result, message)

    # fill_mode
    n_filled = 0
    for column in columns:
        n_missing = int(result[column].isna().sum())
        if n_missing == 0:
            continue
        modes = result[column].mode(dropna=True)
        if modes.empty:
            continue
        result[column] = result[column].fillna(modes.iloc[0])
        n_filled += n_missing

    message = f"Filled {n_filled} missing value(s) with the most frequent value."
    return CleaningResult(result, message)


def _to_snake_case(name: object) -> str:
    text = str(name).strip()
    text = re.sub(r"[^\w\s]", "_", text)
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", text)
    text = re.sub(r"[\s\-]+", "_", text)
    text = re.sub(r"_+", "_", text)
    text = text.strip("_").lower()
    return text or "column"


def standardize_column_names(df: pd.DataFrame) -> CleaningResult:
    result = df.copy()
    new_names: list[str] = []
    seen: dict[str, int] = {}
    n_changed = 0

    for original in df.columns:
        candidate = _to_snake_case(original)
        base = candidate
        while candidate in seen:
            seen[base] += 1
            candidate = f"{base}_{seen[base]}"
        seen.setdefault(candidate, 1)
        new_names.append(candidate)
        if candidate != str(original):
            n_changed += 1

    result.columns = new_names

    if n_changed == 0:
        message = "Column names already standardized."
    else:
        message = f"Standardized {n_changed} column name(s) to snake_case."

    return CleaningResult(result, message)


def rename_column(df: pd.DataFrame, old_name: str, new_name: str) -> CleaningResult:
    if old_name not in df.columns:
        raise CleaningError(f"Column '{old_name}' not found.")

    new_name = (new_name or "").strip()
    if not new_name:
        raise CleaningError("Enter a new column name.")

    if new_name != old_name and new_name in df.columns:
        raise CleaningError(f"Column '{new_name}' already exists.")

    result = df.rename(columns={old_name: new_name})
    message = f"Renamed column '{old_name}' to '{new_name}'."
    return CleaningResult(result, message)


def drop_columns(df: pd.DataFrame, columns: list[str]) -> CleaningResult:
    _require_columns(df, columns)

    if len(set(columns)) >= df.shape[1]:
        raise CleaningError("Cannot drop all columns - at least one must remain.")

    result = df.drop(columns=columns)
    message = f"Dropped {len(columns)} column(s): {', '.join(columns)}."
    return CleaningResult(result, message)
