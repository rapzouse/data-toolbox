# Data Toolbox

A local web app for inspecting and previewing CSV/Excel files — built with Streamlit, pandas, and openpyxl. All processing happens in-memory on your machine; no uploaded data is sent to any external API.

## Features (Phase 1 - Import & Inspect)

- Upload a `.csv` or `.xlsx` file
- Automatic file-type detection
- Robust CSV parsing: tries common separators (`,` `;` `\t` `|`) and encodings (UTF-8, UTF-8-sig, Latin-1, CP1252) automatically
- Sheet selector for multi-sheet Excel workbooks
- Summary: filename, row/column count, missing values, duplicate rows, column names and data types
- Preview of the first 20 rows
- Clear error messages for empty, corrupted, or unsupported files

## Getting started

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Sample data

`sample_data/sample_data.csv` and `sample_data/sample_data.xlsx` are included for testing. The CSV uses a semicolon separator and Latin-1 encoding, and the Excel file has two sheets, so you can exercise the auto-detection and sheet-selector features right away.

## Project structure

```
app.py                        # Streamlit UI
src/loader.py                 # file-type detection, CSV/Excel loading
src/analysis.py                # summary statistics (pure functions, no UI code)
sample_data/                  # sample files for manual testing
scripts/generate_sample_data.py  # regenerates the sample files
```

`src/loader.py` and `src/analysis.py` have no Streamlit dependency, so future phases (cleaning, deduplication, transformations, export) can be added as new modules without touching the existing import/analysis logic.

## Roadmap

Next phase: data cleaning and transformation tools (missing-value handling, deduplication, type conversion, export).
