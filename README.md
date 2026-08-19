# Data Toolbox

Data Toolbox is a Streamlit app that helps non-technical users clean up and
understand messy CSV or Excel files, without writing a single line of code.
Upload a file, fix common data-quality problems with a few clicks, and get
instant visual insights — all in one guided, three-step workflow.

Built with **Streamlit**, **pandas**, and **openpyxl**. No AI, no cloud
storage, no accounts, no databases — just a focused, reliable data-cleaning
tool.

## Why it exists

Spreadsheets that come from exports, forms, or other people are rarely
clean: inconsistent capitalization, stray whitespace, duplicate rows, blank
cells, and messy column names are everywhere. Data Toolbox turns that
cleanup into a guided, visual, undo-friendly process instead of a fragile
spreadsheet macro or a one-off script.

## Features

### ① Upload

- Upload a `.csv` or `.xlsx` file (drag-and-drop or file picker)
- Automatic file-type detection
- Robust CSV parsing: tries common separators (`,` `;` `\t` `|`) and
  encodings (UTF-8, UTF-8-sig, Latin-1, CP1252) automatically
- Sheet selector for multi-sheet Excel workbooks
- Instant summary: row/column count, missing values, duplicate rows, column
  names and data types
- Preview of the first 20 rows of your uploaded data
- Clear, friendly error messages for empty, corrupted, or unsupported files
- A downloadable example dataset if you don't have a file handy

### ② Clean

- **Remove duplicate rows**
- **Trim whitespace** from selected text columns
- **Change text case**: lowercase, UPPERCASE, or Title Case
- **Handle missing values**: drop affected rows, fill with a custom value,
  fill numeric columns with mean/median, or fill with the most frequent value
- **Standardize column names** to clean `snake_case`
- **Rename** an individual column
- **Drop** selected columns

Every operation only runs once you click its own "Apply" button, validates
your selection first (e.g. rejects mean/median fill on a text column, or
renaming to a name that already exists), and shows a friendly message
instead of crashing. Sections that don't apply to your current data (no text
columns to trim, no missing values left) show a short explanation instead of
empty controls.

Every applied operation is logged in a readable **transformation history**
with useful counts (rows dropped, values filled, columns renamed, ...).

- **Undo last action** reverts the most recent operation
- **Reset to original** discards all changes and starts over
- **Cleaned** and **Original (for comparison)** preview tabs let you check
  your work at any time
- The original uploaded data is never modified — cleaning always works on a
  separate "working" copy
- Uploading a new file, or switching Excel sheet, automatically resets the
  working data and transformation history
- Download the cleaned data as **CSV** or **XLSX** once you're happy with it

### ③ Analyze

- **Missing-values chart** across all columns
- **Histograms** for every numeric column, with automatic binning
- **Bar charts** for categorical columns with a manageable number of unique
  values (columns that are effectively unique, like names or IDs, are
  skipped with an explanation instead of producing a useless chart)
- **Per-column statistical summary**: count, missing, unique values, and for
  numeric columns min/max/mean/median plus outliers detected with the IQR
  (interquartile range) method; for text columns, the most frequent value
- Download the full profiling summary as **CSV** or **JSON**
- Insights update automatically as you clean your data — no extra step

## Getting started

```bash
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Install dependencies and launch:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens automatically at `http://localhost:8501`.

## Usage workflow

1. **Upload** a CSV or Excel file (or download the example dataset first to
   try the app risk-free).
2. **Clean** it using any combination of the seven tools — apply one at a
   time, check the transformation history, undo if something looks wrong.
3. **Analyze** the cleaned result with the built-in charts and statistics,
   and download either the cleaned data or the profiling summary.

Nothing is saved between sessions — closing the browser tab (or refreshing
with a new file) starts over with a clean slate.

## Privacy

- **Running locally** (the default, e.g. via `streamlit run app.py` on your
  own computer): your file never leaves your machine. It's processed
  entirely in memory for the current session and is never written to disk
  or sent to any external API.
- **Running as a hosted demo** (e.g. deployed to Render with
  `DATA_TOOLBOX_HOSTED_DEMO=true`): the app clearly displays a public-demo
  warning instead of claiming your file stays local, since it's now running
  on a shared server you don't control. Files are still processed only in
  memory for your session and are never permanently stored, but you should
  **not upload confidential or sensitive data** to a public demo instance.
- In both cases, Data Toolbox never calls any third-party API, never uses
  AI/ML on your data, and has no database or persistent storage of any kind.

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

See [`QA_CHECKLIST.md`](QA_CHECKLIST.md) for the manual QA checklist used
before every release (things automated tests can't catch: layout, theming,
click-through flows).

## Project structure

```
app.py                            # Streamlit UI (the three-step workflow)
src/loader.py                     # file-type detection, CSV/Excel loading
src/analysis.py                   # summary statistics (pure functions, no UI code)
src/cleaning.py                   # data-cleaning transformations (pure functions, no UI code)
src/profiling.py                  # data profiling / statistics for charts (pure functions, no UI code)
src/session.py                    # Streamlit session-state management for the cleaning workflow
tests/test_cleaning.py            # unit tests for every cleaning operation
tests/test_profiling.py           # unit tests for every profiling function
sample_data/                      # sample files for manual testing and the in-app example download
scripts/generate_sample_data.py   # regenerates the sample files
.streamlit/config.toml            # UI polish (hides the Streamlit "Deploy" menu) and headless server default
render.yaml                       # Render deployment blueprint (see below) — not deployed by default
```

`src/loader.py`, `src/analysis.py`, `src/cleaning.py`, and `src/profiling.py`
have no Streamlit dependency, so they're easy to test in isolation and to
extend without touching the UI.

## Deploying (optional — not deployed by default)

This repository is prepared for deployment on [Render](https://render.com)
but is **not deployed anywhere**, and deploying it requires your own Render
account — no credentials are included or required by this project.

To deploy it yourself:

1. Push this repository to your own GitHub account.
2. In the Render dashboard, choose **New +** → **Blueprint** and point it at
   your repo (Render will read `render.yaml` automatically), or create a
   **Web Service** manually with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true`
3. Set the environment variable `DATA_TOOLBOX_HOSTED_DEMO=true` so the app
   shows the public-demo privacy warning instead of the "runs on your
   computer" message (see [Privacy](#privacy) above). Leave it unset (or
   `false`) for a private/internal deployment where you control who has
   access.

## Sample data

`sample_data/sample_data.csv` and `sample_data/sample_data.xlsx` are
included for testing, and the CSV is also offered as an in-app download for
first-time users. The CSV uses a semicolon separator and Latin-1 encoding,
and the Excel file has two sheets, so you can exercise the auto-detection
and sheet-selector features right away. Both files include duplicate rows
and missing values so the cleaning tools have something to work on.

## Roadmap

Ideas for a future phase: column type conversion, more advanced text
operations (regex find/replace, splitting columns), saving/loading a
cleaning "recipe" to replay on similar files.
