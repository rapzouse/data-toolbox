"""Data profiling for Data Toolbox.

Pure, non-mutating functions that compute descriptive statistics for a
DataFrame: numeric summaries (min/max/mean/median/unique/IQR outliers),
text summaries (unique/missing/most frequent), a missing-values summary
for every column, chart-ready data for histograms and bar charts, and a
single per-column profile table suitable for CSV/JSON export.

No Streamlit dependency, so these are easy to unit test and reuse.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

DEFAULT_HISTOGRAM_BINS = 10
DEFAULT_TOP_N_CATEGORIES = 10
DEFAULT_MAX_UNIQUE_FOR_BAR_CHART = 20


@dataclass
class NumericProfile:
    column: str
    count: int
    missing: int
    unique: int
    min: float | None
    max: float | None
    mean: float | None
    median: float | None
    outlier_count: int
    lower_bound: float | None
    upper_bound: float | None


@dataclass
class TextProfile:
    column: str
    count: int
    missing: int
    unique: int
    top_value: object | None
    top_count: int


def numeric_columns(df: pd.DataFrame) -> list[str]:
    """Numeric columns, excluding boolean columns (not meaningfully numeric)."""
    return [
        c
        for c in df.columns
        if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
    ]


def text_columns(df: pd.DataFrame) -> list[str]:
    """Every column that isn't numeric: object, category, bool, datetime, ..."""
    numeric = set(numeric_columns(df))
    return [c for c in df.columns if c not in numeric]


def profile_numeric_column(df: pd.DataFrame, column: str) -> NumericProfile:
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found.")

    series = df[column].dropna()
    missing = int(df[column].isna().sum())

    if series.empty:
        return NumericProfile(
            column=column,
            count=0,
            missing=missing,
            unique=0,
            min=None,
            max=None,
            mean=None,
            median=None,
            outlier_count=0,
            lower_bound=None,
            upper_bound=None,
        )

    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    outlier_count = int(((series < lower_bound) | (series > upper_bound)).sum())

    return NumericProfile(
        column=column,
        count=int(series.count()),
        missing=missing,
        unique=int(series.nunique()),
        min=float(series.min()),
        max=float(series.max()),
        mean=float(series.mean()),
        median=float(series.median()),
        outlier_count=outlier_count,
        lower_bound=float(lower_bound),
        upper_bound=float(upper_bound),
    )


def profile_text_column(df: pd.DataFrame, column: str) -> TextProfile:
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found.")

    series = df[column].dropna()
    missing = int(df[column].isna().sum())

    if series.empty:
        return TextProfile(column=column, count=0, missing=missing, unique=0, top_value=None, top_count=0)

    value_counts = series.value_counts()

    return TextProfile(
        column=column,
        count=int(series.count()),
        missing=missing,
        unique=int(series.nunique()),
        top_value=value_counts.index[0],
        top_count=int(value_counts.iloc[0]),
    )


def profile_numeric_columns(df: pd.DataFrame) -> list[NumericProfile]:
    return [profile_numeric_column(df, c) for c in numeric_columns(df)]


def profile_text_columns(df: pd.DataFrame) -> list[TextProfile]:
    return [profile_text_column(df, c) for c in text_columns(df)]


def missing_values_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Missing-value count and percentage for every column, in column order."""
    n_rows = len(df)
    missing_counts = df.isna().sum()
    missing_pct = (missing_counts / n_rows * 100) if n_rows else missing_counts * 0.0

    return pd.DataFrame(
        {
            "column": df.columns,
            "missing_count": missing_counts.values,
            "missing_percent": missing_pct.round(2).values,
        }
    )


def numeric_histogram(df: pd.DataFrame, column: str, bins: int = DEFAULT_HISTOGRAM_BINS) -> pd.DataFrame:
    """Bin edges and counts for a numeric column, ready for a bar chart.

    Returns a DataFrame with columns "bin" (label) and "count", indexed in
    bin order. Empty (all-missing) columns return an empty DataFrame.
    """
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found.")

    series = df[column].dropna()
    if series.empty:
        return pd.DataFrame(columns=["bin", "count"])

    if series.min() == series.max():
        return pd.DataFrame({"bin": [f"{series.min():g}"], "count": [len(series)]})

    binned = pd.cut(series, bins=bins)
    counts = binned.value_counts(sort=False)
    labels = [f"{interval.left:g} – {interval.right:g}" for interval in counts.index]

    return pd.DataFrame({"bin": labels, "count": counts.values})


def is_suitable_for_bar_chart(
    df: pd.DataFrame, column: str, max_unique: int = DEFAULT_MAX_UNIQUE_FOR_BAR_CHART
) -> bool:
    """A categorical column is chart-friendly if it has a small, non-zero number of unique values."""
    if column not in df.columns:
        return False
    n_unique = df[column].nunique(dropna=True)
    return 0 < n_unique <= max_unique


def categorical_value_counts(
    df: pd.DataFrame, column: str, top_n: int = DEFAULT_TOP_N_CATEGORIES
) -> pd.DataFrame:
    """Top N value counts for a column, ready for a bar chart."""
    if column not in df.columns:
        raise KeyError(f"Column '{column}' not found.")

    series = df[column].dropna()
    if series.empty:
        return pd.DataFrame(columns=["value", "count"])

    counts = series.value_counts().head(top_n)
    return pd.DataFrame({"value": counts.index.astype(str), "count": counts.values})


def build_profile_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column with type-appropriate stats, for CSV/JSON export.

    Numeric-only fields are blank for text columns and vice versa.
    """
    numeric_set = set(numeric_columns(df))
    rows = []

    for column in df.columns:
        if column in numeric_set:
            profile = profile_numeric_column(df, column)
            rows.append(
                {
                    "column": profile.column,
                    "dtype": str(df[column].dtype),
                    "count": profile.count,
                    "missing": profile.missing,
                    "unique": profile.unique,
                    "min": profile.min,
                    "max": profile.max,
                    "mean": profile.mean,
                    "median": profile.median,
                    "outliers_iqr": profile.outlier_count,
                    "top_value": None,
                    "top_value_count": None,
                }
            )
        else:
            profile = profile_text_column(df, column)
            rows.append(
                {
                    "column": profile.column,
                    "dtype": str(df[column].dtype),
                    "count": profile.count,
                    "missing": profile.missing,
                    "unique": profile.unique,
                    "min": None,
                    "max": None,
                    "mean": None,
                    "median": None,
                    "outliers_iqr": None,
                    "top_value": profile.top_value,
                    "top_value_count": profile.top_count,
                }
            )

    return pd.DataFrame(rows)
