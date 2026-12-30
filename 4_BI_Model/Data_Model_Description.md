# Data model description

**Purpose** Explain how the proposed Power BI model turns the nine source tables into one star schema, and why.

**Audience** BI developers and anyone who maintains or extends the model.

**Status** Proposal: designed, not built in Power BI. The same rules already run in SQL for the analysis.

![Data model: proposed star schema](Data_Model.png)

## 1. From the source to the model

The nine source files hold transactions, stores, employees, customers, addresses, regions, two warehouse tables and a date file. A transaction reached its region only through three joins (transactions → stores → addresses → regions), customers had a second path to the same address table, and the date file covers only three days. The proposed model is a star schema with one fact table, four dimensions, one reference table (CPI), one parameter table and one measure table.

| Model table | Type | One row = | Key | Built from (SQL view) |
|---|---|---|---|---|
| `Fact_Transactions` | Fact | One transaction | `TransactionID` | `fact_transaction` |
| `Dim_Store` | Dimension | One store | `StoreID` | `stg_store` (store + address + region; region corrected by coordinates for 9 stores, `ref_region_override`); the performance columns `Revenue2010`, `Revenue2021`, `RevenuePerM2_2021`, `Growth_2010_2021` and `ReviewFlag` are computed in Power Query (see section 6) |
| `Dim_Customer` | Dimension | One customer, plus one row `CustomerKey` = 0 for anonymous transactions | `CustomerKey` | `stg_customer`; `RegistrationYear` only (no full dates) |
| `Dim_Employee` | Dimension | One employee | `EmployeeID` | `stg_employee` |
| `Dim_Date` | Dimension | One day | `Date` | calendar from 2010-01-01 to the end of the data year (`Year`, `Quarter`, `Month`), with `IsCompleteMonth` and `LastCompleteDate` derived from the last transaction date |
| `Ref_CPI` | Reference | One year | `Year` | Power Query `Ref_CPI` from `CPI_Czechia_2010_2021.csv` (ČSÚ average annual inflation, unrounded cumulative `CPI2010` matching SQL `ref_cpi`); read through a calculated column on `Dim_Date` |
| `Ref_Parameters` | Parameter table | One row | none | Disconnected single-row Power Query table exposing `AnalysisEndDate` (`2021-12-31`) and model parameters to DAX measures |
| `Measures` | Measure table | none | none | see `DAX_Measures.md` |

The sources `Sklad` and `SkladProdejna` (warehouses) were left out of the model: no analysis used them and the unit of the warehouse area was unclear (a median 12 times the store area).

## 2. Relationships

| From (many) | To (one) | Active | Direction | Note |
|---|---|---|---|---|
| `Fact_Transactions[StoreID]` | `Dim_Store[StoreID]` | Yes | Single | All transactions have a store |
| `Fact_Transactions[CustomerKey]` | `Dim_Customer[CustomerKey]` | Yes | Single | 0 for the 40.3% anonymous transactions (`CustomerID` stays blank); the anonymous member gives every transaction a customer row, so the anonymous group has a name in reports |
| `Fact_Transactions[TransactionDate]` | `Dim_Date[Date]` | Yes | Single | Date table 2010-01-01 to 2022-12-31; periods after `LastCompleteDate` (2022-09-30) are not compared year on year |
| `Fact_Transactions[EmployeeID]` | `Dim_Employee[EmployeeID]` | No | Single | Used only for validation with `USERELATIONSHIP` |
| `Dim_Employee[StoreID]` | `Dim_Store[StoreID]` | Yes | Single | Staffing by store |

All relationships are one-to-many with single-direction filtering. Bidirectional filtering is not used, because it creates ambiguous filter paths.

## 3. Rules applied before the model

| Rule | Reason |
|---|---|
| Amounts and FTE were converted from the decimal comma; dates from `dd.mm.yyyy` | A default import would have misread half of the amounts |
| The 4 transactions dated after 2022-10-09 were excluded | They sat outside the continuous data period (4 of 787,422 rows) |
| Employees who had left were kept and flagged (`IsActive` on 2022-09-30); headcount compared with 2010–2021 revenue is taken on 2021-12-31 from the hire and leave dates, and a store with no employee row is blank, not zero | Counting leavers inflated headcount and FTE by about 13%; a 2022 snapshot does not describe 2021 |
| Transactions without a customer ID were kept (`has_customer = 0`) | Anonymous transactions are legitimate revenue |
| Names, e-mails and birth dates were not loaded; age band and region were derived | Data minimisation: no measure needed them |
| Store 175 was flagged `is_operating = 0` | It had a plan of 14 but no employees and no transactions |
| Town names were matched case-insensitively | 'Františkovy Lázně' and 'Františkovy lázně' differed by one capital letter |

## 4. Where the details are

- The ten design decisions, with the reason for each: `4_BI_Model/Data_Catalogue.xlsx`, sheet Data Model.
- Every column with its Czech source name: sheet Data Dictionary of the same workbook.
- The transformation as code: `2_Analysis/sql/02_Data_Transformation.sql`.

## 5. Limitations

- The model was designed on the nine files provided; a refresh schedule and data owner were not defined.
- The base years, the thresholds of the review flag and the period dates must be set again before the first monthly use: as written, the flag compares 2010 with 2021 and is recalculated at every refresh.
- The unit of `PlannedHeadcount` (people or FTE) and of the warehouse area are working assumptions (clarification questions 2 and 8 in `3_Data_Quality/Data_Owner_Questions.md`).

## 6. Store performance columns and the review flag

`Dim_Store[ReviewFlag]` needs revenue per m² and growth for every store, so these columns are created in Power Query (`Dim_Store` in `4_BI_Model/Power_Query_Import.m`), not in DAX and not imported from the SQL view:

| Column | Definition |
|---|---|
| `Revenue2010`, `Revenue2021` | Sum of `Amount` of the store in `BaseYear` and `AnalysisYear` (parameters, 2010 and 2021) |
| `RevenuePerM2_2021` | `Revenue2021` ÷ `AreaM2` for operating stores |
| `Growth_2010_2021` | `Revenue2021` ÷ `Revenue2010` − 1 (current prices) |
| `ReviewFlag` | `RevenuePerM2_2021` ≤ 25th percentile (linear interpolation) and `Growth_2010_2021` ≤ median, over operating stores |

Why Power Query: Power BI reads the source CSV files, not the SQLite database, so the SQL view `v_store_performance` is not available to the model; it stays the reference implementation, and the expected result is 29 flagged stores with thresholds of 2,139 per m² and −9.7%. Why not a DAX measure: a measure would have to ignore every filter in the report, and one missed filter would change the thresholds. A column computed at refresh always uses the whole network. `tests/test_period_and_flag.py` re-implements the Power Query algorithm and confirms it returns the same 29 stores as the SQL view.

## 7. Period completeness

The date table derives `LastCompleteDate` (the end of the last complete month, 2022-09-30) from the last transaction date, so it is not hardcoded. `Transactions YoY` is blank unless BOTH bounds are complete (`MIN(Dim_Date[Date])` is at least 12 months after the start of `Dim_Date` and `MAX(Dim_Date[Date]) <= LastCompleteDate`): the year 2022 and multi-year totals starting in 2010 return blank instead of partial or prior-less comparisons, while January–September 2022 compares cleanly with January–September 2021 (−2.8%).

## 8. Joins that must not lose or multiply rows

Town names and store corrections are deduplicated before each join. The gates I01–I12 and J01–J05 in `03_Data_Quality_Checks.sql` stop the run before the analysis if a key has no match, an amount is invalid, a row is dropped without a documented reason or a join multiplies rows. `tests/test_integrity_and_joins.py` tests each gate with a planted error.

## 9. From source field to measure

Column names in the source are in Czech; the full list is in `Data_Catalogue.xlsx`, sheet Data Dictionary.

| Measure | Definition | Fields | Reproduced by |
|---|---|---|---|
| Revenue | Sum of `Amount` | `Uctenka.amount` | Q1; `analytics.py` |
| Transactions | Count of rows | `Uctenka.transaction_id` | Q1 |
| Average transaction value | Revenue ÷ Transactions | as above | Q2 |
| Real Revenue | Revenue ÷ (`CPI2010` ÷ 100) | `Uctenka.amount`, `Ref_CPI` | Q2b |
| Revenue per m² | Revenue 2021 ÷ `AreaM2`, operating stores | `Uctenka.amount`, `Prodejna.area` | Q3 |
| Review flag | Revenue per m² in the bottom quartile and growth 2010 → 2021 at or below the median | as above | `v_store_performance`; Power Query column; `test_period_and_flag.py` |
| Active Headcount | Employees hired and not left on the date | `zamestnanec.hire_date`, `leave_date` | Q5; `v_store_staffing` |
| Staffing Gap | Planned headcount − Active Headcount | `Prodejna.plan`, as above | Q5 |
| Purchases per Customer | Transactions with a customer ID ÷ buying customers | `Uctenka.customer_id` | Q17; `analytics.py` |
| Home-region share | Transactions of customers in the store's region ÷ transactions with a customer ID | `zakaznik.address`, `Prodejna.address`, regions | Q14 |
