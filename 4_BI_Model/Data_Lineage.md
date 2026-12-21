# Data lineage: source field → model → measure

**Purpose** This document traces each figure in the report back to the source file and field, through the transformation that changed it. It supports the check "a reader can reproduce any number".

## 1. Source to model

| Source file | Field used | Transformation (script and object) | Model table and column | Used in |
|---|---|---|---|---|
| `Uctenka.csv` | Transaction ID, store, employee, customer, date, amount, document number | Decimal comma and `dd.mm.yyyy` converted; rows after 2022-10-09 excluded (4); `has_customer` derived (`02_Data_Transformation.sql`, `fact_transaction`) | `Fact_Transactions[TransactionID, StoreID, EmployeeID, CustomerID, TransactionDate, Amount]`; `CustomerKey` 0 marks anonymous transactions | Revenue, Transactions, Average transaction value, every year-on-year measure |
| `Prodejna.csv` | Store ID, name, area, opening hours, address ID, planned headcount | Joined to address; `is_operating` set (store 175 has no employees and no transactions) (`stg_store`) | `Dim_Store[StoreID, StoreName, AreaM2, OpeningHours, PlannedHeadcount, IsOperating]` | Revenue per m², Planned Headcount, the review flag |
| `Adresa.csv` | Address ID, town, postal code, coordinates (columns X and Y, reversed) | Coordinates swapped back; town matched case-insensitively (`stg_address`) | `Dim_Store[Town, PostalCode, Latitude, Longitude]` | Map, geodata checks |
| `ObecKraj.csv` | Town, district, region | Deduplicated on trimmed lowercase town (`ref_town`); region replaced by the boundary region where the spatial join differs (`ref_address_region`), by the store correction where the coordinates contradict the lookup (`ref_region_override`) | `Dim_Store[District, Region, RegionLookup, RegionSource]`; customer region in `Dim_Customer[Region]` | Regional analysis, row-level security by region |
| `Address_Region_Polygon_Check.csv` | Address ID, lookup region, boundary region | Produced by `python/geo_region_check.py` from the official region boundaries; loaded into `raw_address_region_polygon` | Region columns above | Region correction: the 858 discrepant addresses only (494 customer addresses with 734 customers, 9 store addresses, 355 unused) |
| `Region_Corrections.csv` | Store ID, corrected region | Deduplicated on store ID | `Dim_Store[Region]` | Region of 9 stores |
| `zamestnanec.csv` | Employee ID, store, hire date, leave date, FTE | Dates and decimal comma converted; missing records kept as missing (`stg_employee`, `v_store_staffing`) | `Dim_Employee[EmployeeID, StoreID, HireDate, LeaveDate, FTE, IsActive]` | Active Headcount, Staffing Gap |
| `zakaznik.csv` | Customer ID, birth date, gender, address ID | Birth date converted to an age band in completed years; names, e-mails and birth dates not loaded (`stg_customer`) | `Dim_Customer[CustomerID, AgeBand, Gender, Region]` | Customer analysis |
| `Sklad.csv`, `SkladProdejna.csv` | Warehouse and its link to stores | Loaded for inspection; not used in any measure | not in the model | none |
| `dates.csv` | Calendar dates | Not used: holds three days only | `Dim_Date` is generated, not loaded | none |
| `CPI_Czechia_2010_2021.csv` | Year, annual inflation (%) | Chained to a price level, 2010 = 100 (`ref_cpi`) | `Ref_CPI[Year, InflationPct, CPI2010]` | Real revenue, real average transaction value |

## 2. Measures to source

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

## 3. Controls on the path

Each step above is covered by a gate in `03_Data_Quality_Checks.sql` (I01–I07 referential integrity, J01–J05 join multiplication), by the calendar controls C01–C06, and by the tests in `2_Analysis/tests`.
