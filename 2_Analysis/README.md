# Code

**Purpose** Make every number in the project reproducible from the source files.

**Audience** Analysts and BI developers.

**Status** All scripts were run on the nine source files; the SQL reproduced the 32 quality rules and the headline figures exactly.

## Contents

| File | Purpose |
|---|---|
| `sql/01_Data_Inspection.sql` | Row counts, formats, coverage: understand the data before changing it |
| `sql/02_Data_Transformation.sql` | Cleaning rules as views: the star schema (`fact_transaction`, `stg_store`, `stg_employee`, `stg_customer`, `dim_date`) |
| `sql/03_Data_Quality_Checks.sql` | The 32 data quality rules (Q1), freshness (Q2), and referential integrity / join-multiplication gates (Q3: `I01–I07`, `J01–J05`) |
| `sql/04_Analytical_Queries.sql` | Decomposition of the decline (current and 2010 prices), store performance and flags, staffing, regions, customers (`Q7`, `Q17`), size and share of the flagged stores (`Q15`, `Q16`, `Q19`), price-basis signal (`Q18`), reconciliation |
| `sql/05_Date_and_Temporal_Checks.sql` | Calendar-validity controls (`C01–C06`) and temporal integrity audit (`T01–T14`) |
| `python/analytics.py` | Real-terms decomposition, robust outliers, correlations and the supplementary forecast (exploratory, not a business forecast; not produced on degenerate input) |
| `python/uncertainty_check.py` | Store-level bootstrap intervals review-flag stability check (3-year averages vs 2010/2021 endpoints), and two tests of what the flag shows (shuffled growth, later period) |
| `python/geo_region_check.py` | Spatial join of address and store coordinates to the official region boundaries (needs `pyshp`, `shapely`, `pyproj` and the boundary layer; not part of CI) |
| `run_sqlite.py` | Loads the CSV files into SQLite and runs all five SQL scripts (`01`–`05`) |
| `tests/test_date_validation.py` | Unit tests for `C01–C06`, `T03`/`T08` completed-years ages, `T10`/`T10b` grid completeness, and `v_store_staffing` |
| `tests/test_integrity_and_joins.py` | Unit tests for referential integrity gates (`I01–I07`), join row preservation (`J01–J05`), and M/DAX guards |
| `tests/test_period_and_flag.py` | Unit tests for `Period Is Complete` bounds, `ReviewFlag` parity with `v_store_performance`, and the guard that stops the supplementary forecast on degenerate input |
| `tests/test_reference_and_cpi.py` | Unit tests for Power Query reference paths, CPI base-year handling, and SQL vs Power Query CPI parity |
| `tests/test_rls_logic.py` | Unit tests for `UserAccess.csv` validation and row-level security logic (Python simulation; not Power BI itself) |
| `tests/make_demo_data.py` | Zero-PII demo CSV generator allowing end-to-end execution of `run_sqlite.py` and `analytics.py` in CI or local clones |

## Run

```
pip install -r requirements.txt
python run_sqlite.py --data ../5_Reference/Source_Data
python python/analytics.py --data ../5_Reference/Source_Data
```

The raw files are not in this folder (they hold names, e-mails and birth dates); copy them into `5_Reference/Source_Data/` first.

## Notes

- Dialect: SQL was written in ANSI style and tested on SQLite 3. Date conversion uses `SUBSTR` on `dd.mm.yyyy`; on PostgreSQL use `to_date(x, 'DD.MM.YYYY')`, on SQL Server `TRY_CONVERT(date, x, 104)`. `GLOB` (script 03) becomes `LIKE` or `SIMILAR TO`.
- The tables are loaded as text and converted in script 02, so the cleaning rules are visible and nothing is lost.
- The quartile and median thresholds in `04_Analytical_Queries.sql` use linear interpolation, matching Excel's `PERCENTILE` and the Power BI measures.

## Date validation and tests

`sql/05_Date_and_Temporal_Checks.sql` holds the calendar-validity controls (C01–C06, a failure blocks a refresh) and the temporal integrity audit (T01–T14), while `sql/03_Data_Quality_Checks.sql` (`Q3`) holds referential integrity and join-multiplication gates (`I01–I07`, `J01–J05`). Run all five test suites after any change to the SQL, Power Query, or DAX rules:

```
python tests/test_date_validation.py
python tests/test_integrity_and_joins.py
python tests/test_period_and_flag.py --data <folder with the source files>
python tests/test_reference_and_cpi.py --data <folder with the source files>
python tests/test_rls_logic.py --data <folder with the source files>
```
