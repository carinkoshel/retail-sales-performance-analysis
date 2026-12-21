# Terminology standard

**Purpose** One vocabulary for every document, workbook, query and report in the project.

**Audience** Anyone who writes, reads or extends the project.

**Status** Applied to all files; a term in the left column replaces every term in the right column.

## 1. Retail and sales terms

| Use | Definition | Instead of |
|---|---|---|
| **Transaction** | One sale at the till (the source record is a receipt, file `Uctenka`) | receipt, purchase, ticket, visit, traffic |
| **Average transaction value (ATV)** | Revenue ÷ transactions | average receipt, amount per receipt, basket value |
| **Revenue** | Sum of transaction amounts in the stated price basis | sales (as a measure), turnover |
| **Revenue per m²** | A store's yearly revenue ÷ its area (sales density); the extract gives one area value per store, not one per year, so this divides each year's revenue by the store's current area, not its area in that year | sales per square metre |
| **Operating store** | A store with transactions in the period (174 of 175) | active store, open store |
| **Store flagged for review** | A store meeting the analyst-defined review criteria: bottom-quartile revenue per m² and growth at or below the median. The flag selects stores to examine; it does not establish operational underperformance. The list of these stores is the *Priority Review List* | underperforming store, weak store, watchlist |
| **Active headcount** | Employees hired on or before the reference date and not yet left | active staff, active people |
| **Planned headcount**, **staffing gap** | Plan per store; planned minus active headcount (positive = below plan) | staffing shortfall |
| **FTE** | Full-time equivalent: 0.5, 0.8 or 1.0 per employee | working time |
| **Purchases per customer** | Transactions with a customer ID ÷ customers who bought in the period; anonymous customers cannot be counted | visit frequency |
| **Anonymous transaction** | A transaction without a customer ID | unidentified receipt |

## 2. Prices

| Use | Definition | Instead of |
|---|---|---|
| **Current prices** (nominal) | Amounts as recorded; that they are in current prices is a working assumption (clarification question 1) | — |
| **Real (2010 prices)** | Current amount ÷ (CPI ÷ 100) | inflation-adjusted, deflated, constant-price (use *real*) |
| **CPI** | Consumer price index, 2010 = 100, cumulated from the average annual inflation published by the Czech Statistical Office (ČSÚ) | price level, price index, deflator |

## 3. BI and data terms

| Use | Definition | Instead of |
|---|---|---|
| **KPI** / **measure** | KPI = the business indicator; measure = its DAX implementation | metric |
| **Fact table**, **dimension** | Star-schema tables: `Fact_Transactions`, `Dim_Store`, … | — |
| **Extract** | The delivered snapshot of nine source files | export, dataset |
| **Age** | Completed years from year, month and day (never days ÷ 365.25); a 29 February birthday is reached on 1 March in a non-leap year | age in decimal years |
| **Reference date**, **analysis end date** | 30 September 2022 (current staffing, age bands); 31 December 2021 (last day of the revenue period, used to compare staffing with period revenue) | cut-off date |
| **Extract end**, **last complete month**, **comparison period** | Three different dates, always stated separately: the continuous data ends on 9 October 2022 (the file also holds 4 anomalous rows dated 2023–2024, excluded; 787,422 rows in the file, 787,418 transactions in the model); September 2022 is the last complete month; yearly comparisons use the full years 2010–2021 | "data as of", "complete through 30 September" |
| **Out-of-period row** | A transaction dated after the data period (4 rows) | stray row |
| **Data quality issue** | A logged problem with evidence, impact, severity and treatment (38) | error, defect, problem |
| **Validation check** (51), **data quality rule** (32), **test case** (security) | A test on the data; a check scored as a pass rate; a role-based access test | — |
| **Control** / **audit check** | A control is a pass-or-fail gate that blocks a refresh (C01–C06 calendar validity; I01–I07 / J01–J05 integrity & join preservation); an audit check probes business logic and is not scored (T01–T14) | — |
| **Sheet** (Excel), **page** (report) | Parts of a deliverable | tab |

## 4. Analysis terms

| Use | Definition | Instead of |
|---|---|---|
| **Driver** / **driver tree** | A factor that may explain a change in a KPI; the tree that breaks the KPI down | cause, issue tree |
| **Hypothesis**, **conclusion** and **group** | A statement tested on the data. *Conclusion* (test result, `Analysis_Evidence.xlsx`): *Confirmed*, *Partly confirmed*, *Not confirmed*, *Cannot be tested*. *Group* (business reading, `Analysis_Evidence.xlsx`, sheet Hypotheses, column Group): *Accounts for the larger part*, *Partly accounts for it*, *Association only*, *Not supported*, *Cannot be tested*. These are readings of tests on observational data, not proof of a cause | verdict, supported, ruled out, rejected, explains |
| **Association** vs **cause** | A relationship in the data vs a proven effect (needs a controlled test) | — |
| **Workload** | The work a store has to staff: transactions, opening hours, format, service time per transaction, footfall. Revenue is an outcome, not a workload measure | staffing driver (for revenue) |
| **Validation label** | *Verified against the original source dataset*, *Verified against generated test data*, *Static/code-level validation only*, *Not yet verified* (`3_Data_Quality/AI_Augmented_Workflow_and_Validation.md`, section 3) | tested, validated (without saying where) |
| **Selection bias** | The compared groups already differed before any effect | — |
| **Outlier** | Robust z-score above 2.5 in absolute value (median and MAD) | unusual store |

## 5. Note

*Sales* remains only in the project name (Retail Sales Performance Analysis) as the general business term; the measured KPI is always *revenue*.
