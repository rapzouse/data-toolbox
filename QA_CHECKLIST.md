# Data Toolbox — Manual QA Checklist

Use this checklist before any release or deployment. Run `pytest` first (see
below); this list covers what automated tests can't: the actual look, feel,
and click-through experience.

## 0. Automated tests

- [ ] `pip install -r requirements-dev.txt && pytest` — all tests pass

## 1. First impression (no file uploaded)

- [ ] Page loads with no errors in the browser console
- [ ] Privacy notice matches the environment:
  - Local run (no env var set): blue "runs entirely on your own computer" caption
  - `DATA_TOOLBOX_HOSTED_DEMO=true`: orange "Public demo" warning, no claim of local-only processing
- [ ] The ① Upload / ② Clean / ③ Analyze step summary is visible and readable
- [ ] "Download example dataset (CSV)" button works and the file opens correctly
- [ ] Uploading that same example file back into the app works end-to-end

## 2. Step ① — Upload

- [ ] Uploading `sample_data/sample_data.csv` (semicolon-separated, Latin-1) is
      auto-detected correctly (separator `;`, encoding shown)
- [ ] Uploading `sample_data/sample_data.xlsx` shows a sheet selector (2 sheets)
      and switching sheets reloads the data and resets Step ② state
- [ ] Uploading an empty file shows a clear, friendly error (no stack trace)
- [ ] Uploading a corrupted `.xlsx` shows a clear, friendly error
- [ ] Uploading an unsupported file type (e.g. `.json`) shows a clear, friendly error
- [ ] "Columns detected in this file" expander shows correct names/types/missing counts
- [ ] Preview table shows the first 20 rows of the untouched upload

## 3. Step ② — Clean

For each tool, confirm: the Apply button is the only thing that changes data,
the "Current status" metrics update immediately after, and a new line appears
in Transformation history with a sensible count.

- [ ] Remove duplicate rows — shows "No duplicate rows found" when none exist
- [ ] Trim whitespace — hidden/replaced with a message when there are no text columns
- [ ] Change text case (lower/UPPER/Title) — applies only to selected columns
- [ ] Handle missing values — all 5 strategies (drop rows, custom value, mean,
      median, most frequent); shows a success message when there's nothing to fix;
      selecting mean/median on a text column shows a friendly validation error
      instead of crashing
- [ ] Standardize column names — messy headers become clean `snake_case`
- [ ] Rename a column — renaming to an existing column name shows a friendly error
- [ ] Drop columns — dropping every column is blocked with a friendly error;
      section shows a message instead of controls when only one column remains
- [ ] Undo last action — reverts exactly one step and removes its history entry
- [ ] Reset to original — clears all changes and history in one click
- [ ] "Cleaned" vs "Original (for comparison)" preview tabs both show correct data
- [ ] Downloaded CSV and XLSX open correctly and match the on-screen cleaned data
- [ ] The original uploaded data is never altered by any cleaning action

## 4. Step ③ — Analyze

- [ ] Missing-values chart matches the actual missing counts (or shows a
      success message when there are none)
- [ ] A histogram appears for every numeric column
- [ ] A bar chart appears for every categorical column with a small number of
      unique values; columns with too many unique values are listed as skipped
      instead of rendering a useless chart
- [ ] Per-column statistical summary table has one row per column with
      sensible values (numeric stats for numeric columns, top value for text)
- [ ] "Download profile as CSV" and "as JSON" produce correct, well-formed files
- [ ] All insights update immediately after any Step ② cleaning action

## 5. Layout & accessibility

- [ ] Resize the browser to a narrow (mobile) width — no horizontal scrolling,
      columns stack sensibly, buttons remain usable
- [ ] Switch the OS/browser to dark mode — all text remains readable, no
      invisible text or clashing colors (Data Toolbox uses Streamlit's
      automatic theme; it should not need any app-specific dark-mode fix)
- [ ] All headings, captions, and button labels are in clear, professional
      English with no leftover placeholder or debug text

## 6. Privacy review

- [ ] Every on-screen privacy statement is accurate for the environment the
      app is actually running in
- [ ] The hosted-demo warning is prominent and appears before any file is
      uploaded, not after
- [ ] No uploaded or exported data is written to disk anywhere in the app
      (confirm in code: no `open(..., "w")` / `to_csv(path)` / `to_excel(path)`
      calls outside of in-memory buffers and Streamlit's own download mechanism)

## 7. Deployment readiness (do not actually deploy)

- [ ] `render.yaml` build/start commands run locally without modification:
      `pip install -r requirements.txt` then
      `streamlit run app.py --server.port=8501 --server.address=0.0.0.0`
- [ ] Setting `DATA_TOOLBOX_HOSTED_DEMO=true` locally shows the public-demo
      warning (see section 1)
- [ ] `.streamlit/config.toml` hides the "Deploy" button/menu clutter
- [ ] README's deployment section is accurate and doesn't require secrets
