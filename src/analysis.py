"""Summary statistics for an uploaded DataFrame.

Pure functions with no Streamlit dependency, so they can be reused by
the UI and by future cleaning/transformation tools.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class FileSummary:
    filename: str
    n_rows: int
    n_columns: int
    n_missing: int
    n_duplicate_rows: int


def summarize(df: pd.DataFrame, filename: str) -> FileSummary:
    return FileSummary(
        filename=filename,
        n_rows=df.shape[0],
        n_columns=df.shape[1],
        n_missing=int(df.isna().sum().sum()),
        n_duplicate_rows=int(df.duplicated().sum()),
    )


def column_overview(df: pd.DataFrame) -> pd.DataFrame:
    """Return a table of column name, dtype, and missing-value count."""
    return pd.DataFrame(
        {
            "Column": df.columns,
            "Data type": [str(dtype) for dtype in df.dtypes],
            "Missing values": df.isna().sum().values,
        }
    )
