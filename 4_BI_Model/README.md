# BI model and Power BI specification

**Purpose** Specify the proposed Power BI monitoring report: model, import code, measures, security and the steps to build it.

**Audience** BI developers.

**Status** The analysis dashboard (`../1_Results/Dashboard_Interactive_Demo.html`) is a demonstration of a one-time analysis and stays HTML. The recurring KPI monitoring dashboard is proposed for Power BI, because it is refreshed repeatedly (`KPI_Monitoring_Guide.md`); the build guide, import code and DAX below specify it, and its numbers have to match the expected values in `DAX_Measures.md`.

## 1. Files

| File | Content |
|---|---|
| `Data_Model_Description.md`, `Data_Model.png` | Star schema, relationships, design decisions |
| `Data_Lineage.md` | Each model field traced to its source column and transformation |
| `DAX_Measures.md` | Measures with expected values for verification |
| `RLS_Design_and_Testing.md` | Row-level security design and test plan T1–T12 (designed, not tested in Power BI) |
| `Data_Catalogue.xlsx` | Sources, data dictionary, KPI dictionary |
| `KPI_Monitoring_Guide.md` | KPI set, monthly runbook, alert rules and the roadmap |
| `Power_Query_Import.m` | Import and shaping code for the fact table and three dimensions |
| Power BI monitoring report | Proposed; specified by the build guide, import code and DAX, not built in this case study |

## 2. Build steps

1. **Parameters.** Create `ProjectRoot` (the project folder; the only machine-specific value), `DataStartDate` (`2010-01-01`), `DataEndDate` (`2022-10-09`), `AnalysisEndDate` (`2021-12-31`), `ReferenceDate` (`2022-09-30`), `BaseYear` (`2010`), and `AnalysisYear` (`2021`), then the folder queries `SourceFolder` (`5_Reference\Source_Data\`) and `ReferenceFolder` (`5_Reference\`), which are derived from `ProjectRoot`, the helper functions (`ReadCsv` for source files, `ReadReferenceCsv` for reference files, `CompletedYears`, `PercentileInc`), the shared staging query (`Stg_AddressRegion`), and the reference queries (`Ref_CPI`, `Ref_Parameters`, `UserAccess`). Place the nine source files in `5_Reference\Source_Data\`; they are not in the repository.
2. **Import.** Create the model queries in `Power_Query_Import.m` (explicit delimiter, encoding and the Czech locale). Check the row counts against `../2_Analysis/Analysis_Evidence.xlsx`, sheet Reconciliation.
3. **Model.** Create `Dim_Date` and the relationships in `Data_Model_Description.md`; set every ID column to *Don't summarize*.
4. **Measures.** Paste the measures from `DAX_Measures.md` into the table `Measures`.
5. **Pages.** Build the analytical pages below.
6. **Security.** Create the role in `RLS_Design_and_Testing.md` and run tests T1–T12 in Power BI Desktop (View as) and in the Power BI Service before any user gets access.
7. **Verify.** Compare the measures with the expected values in `DAX_Measures.md`, section 4, and fill in the yellow cells of the Reconciliation sheet.

## 3. Report pages

| Page | Question | Visuals | Measures |
|---|---|---|---|
| 1 Overview | Why did revenue fall? | Four KPI cards; columns of transactions per year; indexed lines (2010 = 100) of transactions, revenue and average transaction value | `Revenue`, `Transactions`, `Average Transaction Value`, `Transactions YoY` |
| 2 Store map | Which stores perform worst? | Map of stores coloured by growth; table of flagged stores; store detail through drill-through | `Revenue per m2`, `Revenue Growth 2010-2021`, `Flagged Stores`, `Dim_Store[ReviewFlag]` |
| 3 Customers | What is associated with the decline: customers? | Donut of transactions with and without a customer ID; average transaction value by group | `Anonymous Share`, `ATV Uplift` |
| 4 Regions and staffing | What is associated with it: regions and staffing? | Bars of revenue per store by region; scatter of plan and headcount against revenue; table of largest gaps | `Planned Headcount`, `Active Headcount at Period End`, `Staffing Gap at Period End` |
| 5 Data trust & roadmap *(HTML demo)* | Can management trust these numbers & what next? | DQI scorecard (94.8% across 32 rules), temporal controls (C01–C06, T01–T14), region fix log, action plan | None (governance & roadmap view) |

## 4. Design rules

- Each page title states the finding; the first visual answers the page question.
- One colour for problems (orange), one for the reference (teal), grey for context; text contrast of at least 4.5:1.
- A page title uses *transactions*, not *traffic*; differences between groups are described as associations, never as causes.
- The indicative forecast is supplementary and exploratory, not a business forecast: off by default and never part of a headline.

## 5. Where the review flag is calculated

The review flag and its inputs (`Revenue2010`, `Revenue2021`, `RevenuePerM2_2021`, `Growth_2010_2021`, `ReviewFlag`) are columns of `Dim_Store` created in Power Query, with the parameters `BaseYear` (2010) and `AnalysisYear` (2021) and the function `PercentileInc`; DAX only counts the flagged stores (`Flagged Stores`). The SQL view `v_store_performance` is not imported: Power BI reads the CSV files, and a refresh-time column uses the whole network, which a DAX measure cannot do under row-level security. After the first refresh, check that `Flagged Stores` equals 29 and that `Transactions YoY` is blank for the year 2022 and −2.8% for January–September 2022. Details: `Data_Model_Description.md`, sections 5 and 6.
