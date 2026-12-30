# Code

**Purpose** Make every number in the project reproducible from the source files.

**Audience** Analysts and BI developers.

**Status** All scripts were run on the nine source files; the main published figures are checked by a test (`pytest --data`).

## Contents

| File | Purpose |
|---|---|
| `sql/01_Data_Inspection.sql` | Row counts, formats, coverage: understand the data before changing it |
| `sql/02_Data_Transformation.sql` | Cleaning rules as views: the star schema (`fact_transaction`, `stg_store`, `stg_employee`, `stg_customer`, `dim_date`) |
| `sql/03_Data_Quality_Checks.sql` | The 31 data quality rules (Q1), age of the extract (Q2), and the gates for keys, amounts, excluded rows and joins (Q3: `I01–I12`, `J01–J05`) |
| `sql/04_Analytical_Queries.sql` | Decomposition of the decline (current and 2010 prices), store performance and flags, staffing, regions, customers (`Q7`, `Q17`), size and share of the flagged stores (`Q15`, `Q16`, `Q19`), price-basis signal (`Q18`), reconciliation |
| `sql/05_Date_and_Temporal_Checks.sql` | Calendar-validity controls (`C01–C06`) and temporal integrity audit (`T01–T14`) |
| `python/analytics.py` | Real-terms decomposition, robust outliers and correlations |
| `python/uncertainty_check.py` | Store-level bootstrap intervals, a stability check of the review flag (3-year averages vs 2010/2021 endpoints), two tests of what the flag shows (shuffled growth, later period), and what the customer and regional results look like by chance |
| `python/geo_region_check.py` | Spatial join of address and store coordinates to the official region boundaries (needs `pyshp`, `shapely`, `pyproj` and the boundary layer; not part of CI) |
| `run_sqlite.py` | Loads the CSV files into SQLite and runs the five SQL scripts; `05` runs before `04`, because a failed gate stops the run before the analysis |
| `tests/test_date_validation.py` | Unit tests for `C01–C06`, `T03`/`T08` completed-years ages, `T10`/`T10b` grid completeness, and `v_store_staffing` |
| `tests/test_integrity_and_joins.py` | Tests that every gate (`I01–I12`, `J01–J05`) catches a planted error and that the run stops, and M/DAX guards |
| `tests/test_period_and_flag.py` | Unit tests for `Period Is Complete` bounds and `ReviewFlag` parity with `v_store_performance` |
| `tests/test_reference_and_cpi.py` | Unit tests for Power Query reference paths, CPI base-year handling, and SQL vs Power Query CPI parity |
| `tests/conftest.py` | The optional `--data` setting shared by the tests |
| `tests/make_demo_data.py` | Zero-PII demo CSV generator allowing end-to-end execution of `run_sqlite.py` and `analytics.py` in CI or local clones |

## Run

```
pip install -r requirements.txt
python run_sqlite.py --data ../5_Reference/Source_Data
python python/analytics.py --data ../5_Reference/Source_Data
```

The source files are not in this folder. This is practice data, not data from a real company, but `zakaznik.csv` and `zamestnanec.csv` hold names, e-mails and birth dates, so they are treated like real personal data and not published. To use them, copy them into `5_Reference/Source_Data/` first; without them, use the generated test data (`tests/make_demo_data.py`).

## Notes

- A database saved with `--db` holds the source tables, including names, e-mails and birth dates. Delete it after use.
- The SQL was written for and tested on SQLite 3.
- The tables are loaded as text and converted in script 02, so the cleaning rules are visible and nothing is lost.
- The quartile and median thresholds in `04_Analytical_Queries.sql` use linear interpolation, matching Excel's `PERCENTILE` and the rule in the proposed Power BI model.

## Date validation and tests

`sql/05_Date_and_Temporal_Checks.sql` holds the calendar-validity controls (C01–C06) and the temporal integrity audit (T01–T14), while `sql/03_Data_Quality_Checks.sql` (`Q3`) holds the gates for keys, amounts, excluded rows and joins (`I01–I12`, `J01–J05`). A failure in any of these 23 stops `run_sqlite.py` before the analysis. Run the tests after any change to the SQL, Power Query, or DAX rules:

```
python -m pytest tests                                       # generated test data
python -m pytest tests --data <folder with the source files>  # also checks the main published figures
```
