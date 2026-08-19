"""File loading utilities for Data Toolbox.

Handles automatic file-type detection and robust CSV/Excel parsing.
Kept separate from the UI (app.py) so it can be reused by future
cleaning/transformation modules without depending on Streamlit.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import pandas as pd

CSV_EXTENSIONS = (".csv", ".txt")
EXCEL_EXTENSIONS = (".xlsx", ".xls")

CANDIDATE_SEPARATORS = [",", ";", "\t", "|"]
CANDIDATE_ENCODINGS = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]


class FileLoadError(Exception):
    """Raised when a file cannot be read into a usable DataFrame."""


@dataclass
class LoadResult:
    dataframe: pd.DataFrame
    file_type: str  # "csv" or "excel"
    sheet_names: list[str] = field(default_factory=list)
    selected_sheet: str | None = None
    detected_separator: str | None = None
    detected_encoding: str | None = None


def detect_file_type(filename: str) -> str:
    """Return 'csv' or 'excel' based on the file extension."""
    lower = filename.lower()
    if lower.endswith(CSV_EXTENSIONS):
        return "csv"
    if lower.endswith(EXCEL_EXTENSIONS):
        return "excel"
    raise FileLoadError(
        f"Unsupported file type for '{filename}'. "
        "Please upload a .csv or .xlsx file."
    )


def list_excel_sheets(file_bytes: bytes) -> list[str]:
    try:
        excel_file = pd.ExcelFile(io.BytesIO(file_bytes))
    except Exception as exc:
        raise FileLoadError(
            "This Excel file appears to be corrupted or unreadable."
        ) from exc

    if not excel_file.sheet_names:
        raise FileLoadError("This Excel file does not contain any sheets.")

    return excel_file.sheet_names


def load_excel(file_bytes: bytes, sheet_name: str) -> LoadResult:
    try:
        df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name, engine="openpyxl")
    except Exception as exc:
        raise FileLoadError(
            f"Could not read sheet '{sheet_name}'. The file may be corrupted."
        ) from exc

    if df.shape[1] == 0:
        raise FileLoadError(f"Sheet '{sheet_name}' does not contain any columns.")

    if df.empty and df.shape[1] == 0:
        raise FileLoadError(f"Sheet '{sheet_name}' is empty.")

    return LoadResult(
        dataframe=df,
        file_type="excel",
        sheet_names=list_excel_sheets(file_bytes),
        selected_sheet=sheet_name,
    )


def load_csv(file_bytes: bytes) -> LoadResult:
    if len(file_bytes) == 0:
        raise FileLoadError("This file is empty.")

    last_error: Exception | None = None
    best: tuple[pd.DataFrame, str, str] | None = None

    for encoding in CANDIDATE_ENCODINGS:
        for separator in CANDIDATE_SEPARATORS:
            try:
                df = pd.read_csv(
                    io.BytesIO(file_bytes),
                    sep=separator,
                    encoding=encoding,
                    engine="python",
                )
            except Exception as exc:  # noqa: BLE001 - trying multiple combos on purpose
                last_error = exc
                continue

            if df.shape[1] == 0:
                continue

            # A combo that yields more than one column is a strong signal
            # we found the real separator/encoding - stop searching.
            if df.shape[1] > 1:
                return LoadResult(
                    dataframe=df,
                    file_type="csv",
                    detected_separator=separator,
                    detected_encoding=encoding,
                )

            if best is None or df.shape[1] > best[0].shape[1]:
                best = (df, separator, encoding)

    if best is not None:
        df, separator, encoding = best
        return LoadResult(
            dataframe=df,
            file_type="csv",
            detected_separator=separator,
            detected_encoding=encoding,
        )

    raise FileLoadError(
        "Could not parse this CSV file. It may be empty, corrupted, "
        "or use an unsupported separator/encoding."
        + (f" Last error: {last_error}" if last_error else "")
    )


def load_file(filename: str, file_bytes: bytes, sheet_name: str | None = None) -> LoadResult:
    """Detect the file type and dispatch to the right loader."""
    file_type = detect_file_type(filename)

    if file_type == "csv":
        return load_csv(file_bytes)

    if sheet_name is None:
        raise FileLoadError("A sheet name is required to load an Excel file.")
    return load_excel(file_bytes, sheet_name)
