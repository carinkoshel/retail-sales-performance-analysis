# DAX measures

**Purpose** One definition for every KPI, ready to paste into the model.

**Audience** BI developers; business readers can use the business question column.

**Status** Proposal: written for the proposed Power BI model, not run in Power BI; each measure has an expected value (section 4) to confirm after loading.

## 1. Conventions

- All measures live in the table `Measures`, grouped in display folders: *Revenue*, *Stores*, *Staffing*, *Customers*.
- `Dim_Date[Year]` limits time-based measures; 2022 is partial and excluded from comparisons.
- ID columns are set to *Don't summarize*; counting is always done with a measure.

## 2. Calendar

```dax
Dim_Date =
VAR DataEnd = MAX ( Fact_Transactions[TransactionDate] )                                              -- last date in the extract (2022-10-09)
VAR LastCompleteDate = IF ( DataEnd = EOMONTH ( DataEnd, 0 ), DataEnd, EOMONTH ( DataEnd, -1 ) )       -- end of the last complete month (2022-09-30)
RETURN
ADDCOLUMNS (
    CALENDAR ( DATE ( 2010, 1, 1 ), DATE ( YEAR ( DataEnd ), 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", QUARTER ( [Date] ),
    "Month", MONTH ( [Date] ),
    "IsCompleteMonth", IF ( [Date] <= LastCompleteDate, 1, 0 ),
    "LastCompleteDate", LastCompleteDate
)
```

## 2a. Price deflator (reference table)

`Ref_CPI` holds the average annual consumer price inflation published by the Czech Statistical Office (`5_Reference/CPI_Czechia_2010_2021.csv`; source, method and cross-check in `5_Reference/CPI_Source_and_Method.md`). A calculated column on `Dim_Date` looks up the CPI, so no extra relationship is needed:

```dax
CPI2010 = LOOKUPVALUE ( Ref_CPI[CPI2010], Ref_CPI[Year], Dim_Date[Year] )   -- calculated column on Dim_Date, 2010 = 100
```

## 3. Measures

| Measure | Business question | Folder |
|---|---|---|
| `Revenue` | How much are the stores selling? | Revenue |
| `Transactions` | Is the decline associated with fewer transactions? | Revenue |
| `Average Transaction Value` | Are customers spending less per transaction? | Revenue |
| `Real Revenue`, `Real Average Transaction Value` | How did revenue develop after removing inflation? | Revenue |
| `Transactions YoY` | When did the decline begin, and how fast was it? | Revenue |
| `Revenue per m2` | Which stores use their space least effectively? | Stores |
| `Revenue Growth 2010-2021` | Which stores are deteriorating? | Stores |
| `Flagged Stores`, `Dim_Store[ReviewFlag]` | Which stores should be reviewed first? | Stores |
| `Active Headcount`, `Active FTE` | How many people worked in each store on the reference date? | Staffing |
| `Active Headcount at Period End`, `Staffing Gap at Period End` | How was each store staffed on the last day of the revenue period? | Staffing |
| `Planned Headcount`, `Staffing Gap` | Which stores are below their staffing plan? | Staffing |
| `Purchases per Customer` | Do regular customers buy as often as before? | Customers |
| `Anonymous Share`, `ATV Uplift` | How much of the revenue cannot be linked to a customer, and do those transactions differ? | Customers |

### Revenue

```dax
Revenue = SUM ( Fact_Transactions[Amount] )

Transactions = COUNTROWS ( Fact_Transactions )

Average Transaction Value = DIVIDE ( [Revenue], [Transactions] )

-- A period is valid for YoY only when BOTH bounds are safe:
--   1) upper bound: MAX(Date) <= LastCompleteDate (blocks partial October 2022 and full-year 2022), AND
--   2) lower bound: MIN(Date) is at least 12 months after the start of Dim_Date (prevents IsCompleteMonth=1 or multi-year
--      totals from comparing 2010-2022 against empty 2009 via SAMEPERIODLASTYEAR).
Last Complete Date = MAX ( Dim_Date[LastCompleteDate] )

Period Is Complete =
VAR MinPriorSupported = EDATE ( CALCULATE ( MIN ( Dim_Date[Date] ), ALL ( Dim_Date ) ), 12 )
RETURN
    MIN ( Dim_Date[Date] ) >= MinPriorSupported && MAX ( Dim_Date[Date] ) <= [Last Complete Date]

Transactions YoY =
VAR previous = CALCULATE ( [Transactions], SAMEPERIODLASTYEAR ( Dim_Date[Date] ) )
RETURN IF ( [Period Is Complete], DIVIDE ( [Transactions] - previous, previous ), BLANK () )
```

```dax
-- Amounts in 2010 prices: each year's amount is divided by that year's CPI (2010 = 100).
-- Note: Ref_CPI covers 2010-2021 only, so 2022 returns BLANK() deliberately.
Real Revenue =
SUMX ( VALUES ( Dim_Date[Year] ), DIVIDE ( CALCULATE ( [Revenue] ), CALCULATE ( MAX ( Dim_Date[CPI2010] ) ) / 100 ) )

Real Average Transaction Value = DIVIDE ( [Real Revenue], [Transactions] )
```

The nominal measures answer *what was sold in current prices*; the real measures answer *what was sold in constant purchasing power*. A change in the CPI does not alter the ranking of stores, because every store is deflated by the same index.

### Stores

```dax
Revenue 2010 = CALCULATE ( [Revenue], REMOVEFILTERS ( Dim_Date ), Dim_Date[Year] = 2010 )

Revenue 2021 = CALCULATE ( [Revenue], REMOVEFILTERS ( Dim_Date ), Dim_Date[Year] = 2021 )

Revenue Growth 2010-2021 = DIVIDE ( [Revenue 2021], [Revenue 2010] ) - 1

Revenue per m2 =
DIVIDE (
    [Revenue 2021],
    SUMX (
        FILTER ( VALUES ( Dim_Store[StoreID] ), CALCULATE ( MAX ( Dim_Store[IsOperating] ) ) = TRUE () ),
        CALCULATE ( MAX ( Dim_Store[AreaM2] ) )
    )
)

-- Review flag: bottom-quartile revenue per m2 AND growth at or below the median (operating stores only).
-- Chosen approach: the flag is a Power Query column of Dim_Store (Power_Query_Import.m, query Dim_Store), together with
-- Revenue2010, Revenue2021, RevenuePerM2_2021 and Growth_2010_2021. The SQL view v_store_performance is not imported because
-- Power BI reads the CSV files, not the SQLite database; the view remains the reference implementation and its result (29 flagged
-- stores, bottom-quartile threshold 2,139 per m2, median growth -9.7%) is the expected value.
-- Why not a query-time measure: the quartile and the median would have to ignore every filter in the report, and one missed filter would
-- change the thresholds. A column computed at refresh always uses the whole network. DAX only reads the column.
Flagged Stores = CALCULATE ( COUNTROWS ( Dim_Store ), Dim_Store[IsOperating] = TRUE (), Dim_Store[ReviewFlag] = TRUE () )
```

### Staffing

```dax
Active Headcount = CALCULATE ( COUNTROWS ( Dim_Employee ), Dim_Employee[IsActive] = TRUE (), Dim_Store[IsOperating] = TRUE () )

Active FTE = CALCULATE ( SUM ( Dim_Employee[FTE] ), Dim_Employee[IsActive] = TRUE (), Dim_Store[IsOperating] = TRUE () )

-- Filtered to IsOperating=TRUE() to exclude Store 175 (never opened; plan = 14). Returns 1,421 instead of 1,435.
Planned Headcount = CALCULATE ( SUM ( Dim_Store[PlannedHeadcount] ), Dim_Store[IsOperating] = TRUE () )

-- Preserves BLANK() for missing HR records (prevents Planned - BLANK() = Planned zero-fill)
Staffing Gap =
IF ( ISBLANK ( [Active Headcount] ), BLANK (), [Planned Headcount] - [Active Headcount] )   -- positive = below plan; current state on the reference date

-- Staffing for comparison with a period (revenue 2010-2021): active headcount on the last day of the period, from hire and leave dates.
-- A store with no employee row is BLANK (a missing HR record), not zero; a store with rows but nobody active is 0.
Active Headcount at Period End =
VAR d = COALESCE ( MAX ( Ref_Parameters[AnalysisEndDate] ), DATE ( 2021, 12, 31 ) )   -- disconnected Ref_Parameters table
RETURN
    IF (
        COUNTROWS ( Dim_Employee ) = 0, BLANK (),
        CALCULATE (
            COUNTROWS ( Dim_Employee ),
            FILTER ( Dim_Employee, Dim_Employee[HireDate] <= d && ( ISBLANK ( Dim_Employee[LeaveDate] ) || Dim_Employee[LeaveDate] > d ) )
        ) + 0   -- COUNTROWS of no rows is BLANK; + 0 turns it into the real zero
    )

-- Preserves BLANK() for missing HR records (prevents Planned - BLANK() = Planned zero-fill)
Staffing Gap at Period End =
IF ( ISBLANK ( [Active Headcount at Period End] ), BLANK (), [Planned Headcount] - [Active Headcount at Period End] )   -- positive = below plan
```

### Customers

```dax
-- Customers with an ID only; anonymous customers cannot be counted.
Purchases per Customer =
DIVIDE (
    CALCULATE ( [Transactions], NOT ISBLANK ( Fact_Transactions[CustomerID] ) ),
    DISTINCTCOUNTNOBLANK ( Fact_Transactions[CustomerID] )
)

Anonymous Share =
DIVIDE ( CALCULATE ( [Transactions], ISBLANK ( Fact_Transactions[CustomerID] ) ), [Transactions] )

ATV Uplift =
DIVIDE (
    CALCULATE ( [Average Transaction Value], NOT ISBLANK ( Fact_Transactions[CustomerID] ) ),
    CALCULATE ( [Average Transaction Value], ISBLANK ( Fact_Transactions[CustomerID] ) )
) - 1
```

The uplift is a comparison, not an effect: in this data the maximum amount is exactly 1,000 higher with an ID, a sign of generated data (`3_Data_Quality/Data_Quality_Report.md`, section 8).

## 4. Expected values after loading

| Measure | Filter | Expected value | Source of the value |
|---|---|---|---|
| `Transactions` | Year 2021 | 57,915 | `04_Analytical_Queries.sql`, Q1 |
| `Revenue` | Year 2021 | 182,751,391.5 | Q1 |
| `Average Transaction Value` | Year 2021 | 3,155.5 | Q1 |
| `Transactions YoY` | Year 2021 | −1.2% | Q1 |
| `Transactions YoY` | Year 2022 | BLANK (the period includes October, a partial month) | Q1b |
| `Transactions YoY` | January–September 2022 | −2.8% against the same months of 2021 | Q1b |
| `Real Revenue` | Year 2021 | 146,509,013 (2010 prices) | `04_Analytical_Queries.sql`, Q2b |
| `Real Average Transaction Value` | Year 2021 | 2,530 (2010 prices) | Q2b |
| `Revenue` | All years in the model | 2,485,619,209.5 | Q9 |
| `Active Headcount` | Reference date 2022-09-30 | 1,532 | Q8 |
| `Active FTE` | Reference date 2022-09-30 | 1,366.7 | Q8 |
| `Planned Headcount` | 174 operating stores | 1,421 | Q8 |
| `Active Headcount at Period End` | Period end 2021-12-31 | 1,467 | Q5c |
| `Staffing Gap at Period End` | Flagged stores (29) / other stores (145), stores below plan | 29 / 43 | Q5 |
| `Purchases per Customer` | Year 2010 / year 2021 | 2.47 / 2.28 | Q17 |
| `Anonymous Share` | 2010–2021 | 40.3% | Q7 |
| `ATV Uplift` | 2010–2021 | +16.8% | Q7 |
| `Flagged Stores` | 174 operating stores | 29 | Q3 |

A difference from these values means a relationship, a filter or an exclusion differs from the SQL views (see `Data_Model_Description.md`, section 3).
