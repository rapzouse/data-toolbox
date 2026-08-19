# Data Toolbox

A local web app for inspecting, cleaning, and exporting CSV/Excel files — built with Streamlit, pandas, and openpyxl. All processing happens in-memory on your machine; no uploaded or exported data is sent to any external API or written to disk.

## Features

### Import & inspect (Phase 1)

- Upload a `.csv` or `.xlsx` file
- Automatic file-type detection
- Robust CSV parsing: tries common separators (`,` `;` `\t` `|`) and encodings (UTF-8, UTF-8-sig, Latin-1, CP1252) automatically
- Sheet selector for multi-sheet Excel workbooks
- Summary: filename, row/column count, missing values, duplicate rows, column names and data types
- Preview of the first 20 rows
- Clear error messages for empty, corrupted, or unsupported files

### Data cleaning (Phase 2)

- **Remove duplicate rows**
- **Trim whitespace** from selected text columns
- **Change text case**: lowercase, UPPERCASE, or Title Case
- **Handle missing values**: drop affected rows, fill with a custom value, fill numeric columns with mean/median, or fill with the most frequent value
- **Standardize column names** to clean `snake_case`
- **Rename** an individual column
- **Drop** selected columns

Each operation only runs once you click its own "Apply" button, validates your selection first (e.g. rejects mean/median fill on a text column, or renaming to a name that already exists) and shows a friendly message instead of crashing. Every applied operation is logged in a readable **transformation history** with useful counts (rows dropped, values filled, columns renamed, ...).

- **Undo last action** reverts the most recent operation
- **Reset to original** discards all changes and starts over
- **Original** and **Cleaned** preview tabs let you compare before/after at any time
- The original uploaded data is never modified — cleaning always works on a separate "working" copy
- Uploading a new file, or switching Excel sheet, automatically resets the working data and transformation history

### Export

- Download the cleaned data as **CSV** or **XLSX**
- Filenames are generated automatically, e.g. `sample_data_cleaned.csv`
- Export files are generated in memory and streamed directly to your browser — nothing is written to disk

## Getting started

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Sample data

`sample_data/sample_data.csv` and `sample_data/sample_data.xlsx` are included for testing. The CSV uses a semicolon separator and Latin-1 encoding, and the Excel file has two sheets, so you can exercise the auto-detection and sheet-selector features right away. Both files include duplicate rows and missing values so the cleaning tools have something to work on.

## Project structure

```
app.py                            # Streamlit UI
src/loader.py                     # file-type detection, CSV/Excel loading
src/analysis.py                   # summary statistics (pure functions, no UI code)
src/cleaning.py                   # data-cleaning transformations (pure functions, no UI code)
src/session.py                    # Streamlit session-state management for the cleaning workflow
tests/test_cleaning.py            # unit tests for every cleaning operation
sample_data/                      # sample files for manual testing
scripts/generate_sample_data.py   # regenerates the sample files
```

`src/loader.py`, `src/analysis.py`, and `src/cleaning.py` have no Streamlit dependency, so they're easy to test in isolation and to extend in future phases without touching the UI.

## Roadmap

Ideas for a future phase: charts/visual profiling, column type conversion, more advanced text operations (regex find/replace, splitting columns), saving/loading a cleaning "recipe".
