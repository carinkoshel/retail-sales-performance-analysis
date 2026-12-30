# Retail Sales Performance Analysis

[![CI](https://github.com/carinkoshel/retail-sales-performance-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/carinkoshel/retail-sales-performance-analysis/actions/workflows/ci.yml)

**A 174-store retail chain's revenue fell 9.6% between 2010 and 2021. This case study shows what lies behind the fall, which stores to review first, and how far the data can be trusted.**

**A practice case on data that is not from a real company.**

![Interactive dashboard: revenue and transactions](1_Results/images/dashboard_overview.png)

**Start here:** [`Business_Case.pdf`](1_Results/Business_Case.pdf) (4 pages), or the [interactive dashboard](1_Results/Dashboard_Interactive_Demo.html) in English and Czech (download the file and open it in a browser).

## The answer

1. **Fewer transactions, not smaller ones.** Transactions fell 9.5%; the average transaction value stayed at about 3,150.
2. **Customers stayed but bought less often.** Among customers with an ID, the number of buying customers fell 2.4% and purchases per customer fell 7.6%.
3. **29 stores are the place to start, not the explanation.** They hold 13% of 2010 revenue and 29% of the decline. Low growth is part of the selection rule, so a share of about this size is expected; the other 71% is spread across the chain.
4. **One assumption needs confirming first.** If the amounts are in current prices, revenue fell 27.5% in real terms, because consumer prices rose 24.7%. The data gives a reason for caution, so both readings are reported.

**Recommendation:** confirm the price basis, review the 29 stores (20 of them first), and find out why regular customers buy less often. The staffing plan also needs a check: it follows floor area, while revenue does not.

Regions, seasons, weekdays, opening hours and customer groups did not explain the decline. Prices, product mix and competition could not be tested, because the data does not contain them. All 14 hypotheses are in `2_Analysis/Analysis_Evidence.xlsx`.

## Data checked before it was trusted

Nine source files, 787,422 transaction records with amounts in CZK, 1,730 employees and 18,283 customers. Four records dated 2023–2024 were excluded, which leaves 787,418 transactions from January 2010 to 9 October 2022. Comparisons use the full years 2010–2021.

- **51 validation checks and 32 scored rules** in 7 dimensions: data quality index 94.8%.
- **38 issues logged,** each with evidence, impact and treatment; 5 remain open.
- **18 pass/fail controls** run on every build and stop it if one fails.
- **21,000 addresses matched to official region boundaries.**

Five problems that would have distorted the analysis:

| Problem found | Effect if ignored |
|---|---|
| Decimal comma in 49.9% of amounts | Revenue misread on import |
| 4 transactions dated 2023–2024 | A false trend at the end of the series |
| 198 former employees still in the staff table | Headcount overstated by 13% |
| 50.9% of transactions dated before the employee's hire date | Wrong conclusions about individual employees, so results stay at store level |
| Region taken from a town-name lookup | 9 stores and 5.3% of revenue in the wrong region; regional growth off by up to 6.6 points |

Details: `3_Data_Quality/Data_Quality_Report.md`.

## What this project demonstrates

| Capability | Evidence |
|---|---|
| Business framing | One question, a recommendation, and actions with proposed owners and measures (`1_Results/Business_Case.pdf`) |
| Data quality | 51 checks, 32 scored rules, 38 logged issues with a treatment each; store regions corrected from coordinates (`3_Data_Quality`) |
| SQL | Staging, star schema, integrity gates and analytical queries, run end to end from the raw files (`2_Analysis/sql`) |
| Analytical method | Decomposition of the decline, price adjustment under a stated assumption, 14 hypotheses of which 13 could be tested (`2_Analysis/Analysis_Evidence.xlsx`) |
| BI design | Star-schema model, DAX measures, Power Query import, row-level security, KPI monitoring plan (`4_BI_Model`) |
| Communication | Business case, bilingual dashboard, Czech executive summary (`1_Results`) |

## Limits

- **The data is not from a real company,** so the results show the method, not a real market. It holds about one transaction per store per day, with no weekday or holiday pattern: trends and shares are safer than store totals.
- **Associations, not causes:** the results show where to look. They do not prove why revenue fell.
- **Real terms:** the −27.5% holds only if the recorded amounts are in current prices.
- **Power BI:** the monitoring report is specified (model, DAX, Power Query, security) but not built. The access rules are tested in Python, not in Power BI.

## How it was made

The analyst developed the analytical approach, defined the KPIs and hypotheses, interpreted the findings and validated every figure with a second method, using an AI assistant for the code implementation and documentation drafting. Roles and cross-validation controls: `3_Data_Quality/AI_Augmented_Workflow_and_Validation.md`.

## What is in this folder

Each folder answers one question.

| Folder | Question | Contents |
|---|---|---|
| `1_Results` | What was found? | `Business_Case.pdf` (start here), `Dashboard_Interactive_Demo.html` (English and Czech), `Executive_Summary_CS.md`, `images/` (dashboard screenshot) |
| `2_Analysis` | How was it computed? | `Analysis_Evidence.xlsx` (calculations, hypotheses, uncertainty), five SQL scripts, Python, tests, `run_sqlite.py` |
| `3_Data_Quality` | Can the numbers be trusted? | `Data_Quality_Report.md` (start here), quality tracker, method audit, clarification questions, AI-augmented workflow and validation, `appendix/` (geodata, temporal audit) |
| `4_BI_Model` | How is it built and run? | Data model, lineage, DAX, Power Query, security, data catalogue, KPI monitoring and roadmap; `README.md` is the build guide |
| `5_Reference` | What went in, and what do the terms mean? | Terminology, data notes, CPI method and reference data (CSV); raw files are not included (they hold names, e-mails and birth dates) |

## Reading paths

| Time and goal | Read |
|---|---|
| 5 minutes, the result | `1_Results/Business_Case.pdf` |
| 15 minutes, explore | `1_Results/Dashboard_Interactive_Demo.html` (English and Czech; hover for details, click a store or region to open it; the *View as* selector previews row-level security) |
| 30 minutes, the method | `4_BI_Model/Data_Model_Description.md`, `3_Data_Quality/Data_Quality_Report.md` |
| Why these drivers and not others | `2_Analysis/Analysis_Evidence.xlsx`, sheet Hypotheses (tests, conclusions, data still needed) |
| Verify a figure | `2_Analysis/Analysis_Evidence.xlsx`, then `2_Analysis/sql/04_Analytical_Queries.sql` |
| Maintain the model | `4_BI_Model/DAX_Measures.md`, `4_BI_Model/Data_Catalogue.xlsx` |

## Reproduce

```
cd 2_Analysis
pip install -r requirements.txt
python run_sqlite.py --data ../5_Reference/Source_Data        # inspection, transformation, 32 quality rules, integrity/join gates, analysis
python python/analytics.py --data ../5_Reference/Source_Data   # outliers, correlations, customer frequency, supplementary forecast
python tests/test_date_validation.py                         # calendar controls & completed-years age boundary tests
python tests/test_integrity_and_joins.py                     # referential integrity & join-multiplication guard tests
python tests/test_period_and_flag.py                         # period completeness, review flag equivalence, forecast guard
python tests/test_reference_and_cpi.py                       # Power Query reference paths, CPI base year, SQL = Power Query CPI
python tests/test_rls_logic.py                               # access file and row-level security logic (not Power BI itself)
# add --data ../5_Reference/Source_Data to the last four to check the source-data expectations; otherwise generated test data is used
ruff check . && ruff format --check .                        # code style (PEP 8), also run in CI

# No raw CSVs locally? Generate a zero-PII demo dataset and run the full pipeline:
python tests/make_demo_data.py --out /tmp/demo_data && python run_sqlite.py --data /tmp/demo_data --quiet && python python/analytics.py --data /tmp/demo_data
```
