# Retail Sales Performance Analysis

[![CI](https://github.com/carinkoshel/retail-sales-performance-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/carinkoshel/retail-sales-performance-analysis/actions/workflows/ci.yml)

**A 174-store retail chain's revenue fell between 2010 and 2021. This case study traces where the revenue went, tests 13 candidate drivers, and gives management a short, evidence-based list of stores to review first. The data is checked before it is used, every assumption is stated, and every analytical figure is reproducible using the documented pipeline and the original source files (not included in the repository: personal data).**

![Interactive dashboard: revenue and drivers](1_Results/images/dashboard_overview.png)

**Business question** Why did the chain's revenue decline, and which stores should management investigate first?

**Decision supported** Which stores to review first, and what the staffing plan should be checked against.

**Data** Nine source files from the chain's systems: 787,422 source transaction records (787,418 transactions in the model after 4 out-of-period rows were excluded), 174 operating stores, 1,730 employees and 18,283 customers, January 2010 to October 2022.

## The answer

- **Revenue as recorded fell 9.6%** between 2010 and 2021, about as much as the number of **transactions** (−9.5%); the average transaction value stayed flat at about 3,150.
- **If the amounts are in current prices**, revenue fell **27.5% in 2010 prices** (consumer prices +24.7%, ČSÚ): about a third from fewer transactions, two thirds from a real average transaction value that fell 19.9%. The price basis is a working assumption, not confirmed; if the amounts are already in constant prices, only the −9.6% applies. Both readings: `5_Reference/CPI_Source_and_Method.md`.
- **Stores differed 21×** in revenue per m². **29 of 174** met the review criteria (bottom-quartile revenue per m² and growth at or below the median) and were flagged for review; the flag marks stores to look at, it does not establish operational underperformance. All 29 were below their staffing plan. The plan follows floor area (r = +0.96), not revenue (r = −0.09), so this is an association, not a cause.
- **13 drivers were tested** (driver tree on page 3 of `1_Results/Business_Case.pdf`): region, store size, seasonality, weekday, opening hours, customer segments and home region were not supported by the data; pricing, discounts, product mix and competition cannot be tested with this data. The +17% average transaction value of identified customers is probably selection bias.
- **Data quality:** checked before any analysis; see below.
- **Explore:** [`1_Results/Dashboard_Interactive_Demo.html`](1_Results/Dashboard_Interactive_Demo.html) (English and Czech; the *View as* selector previews row-level security). GitHub shows HTML as code: download the file and open it in a browser.

Scope: 174 operating stores in 14 regions. The transactions file holds 787,422 rows; 4 anomalous rows dated 2023–2024 are excluded, leaving 787,418 transactions in the model. Continuous data: 1 January 2010 to 9 October 2022; last complete month: September 2022; comparison period: the full years 2010–2021. Staffing snapshots: 31 December 2021 (period end) and 30 September 2022 (reference date).

## Data checked before it was trusted

Nothing was analysed before it was checked.

- **51 validation checks, 32 scored rules, 7 quality dimensions:** data quality index 94.8%.
- **38 issues logged,** each with evidence, impact and a treatment: 24 resolved, 6 mitigated, 3 accepted, 5 open.
- **18 pass/fail controls** for integrity, join preservation and calendar validity run on every build; all at zero violations.
- **21,000 addresses matched to official region boundaries:** 9 stores had been placed in a town of the same name in another region.

Five problems that would have changed a headline if missed:

| Problem found | Effect if ignored |
|---|---|
| Decimal comma in 49.9% of amounts | Revenue misread on import |
| 4 transactions dated 2023–2024 | A false trend at the end of the series |
| 198 former employees still in the staff table | Headcount inflated by 13% |
| 50.9% of transactions dated before the employee's hire date | Revenue per employee unusable, so the analysis stays at store level |
| Region taken from a town-name lookup | 9 stores and 5.3% of revenue in the wrong region; regional growth off by up to 6.6 points |

Details: `3_Data_Quality/Data_Quality_Report.md`.

## What this project demonstrates

| Capability | Evidence |
|---|---|
| Business framing | One question, one audience, one decision; findings stated as associations, not causes (`1_Results/Business_Case.pdf`) |
| Data quality | 51 checks, 32 scored rules, 38 logged issues with a treatment each; store regions corrected from coordinates and official boundaries (`3_Data_Quality`) |
| SQL | Staging, star schema, integrity and join gates, analytical queries, run end to end from the raw files (`2_Analysis/sql`) |
| Analytical method | Price adjustment with official CPI, exact decomposition of the decline, 13 hypotheses tested, descriptive uncertainty intervals (`2_Analysis/Analysis_Evidence.xlsx`) |
| BI design | Star-schema model, DAX measures, Power Query import, row-level security design, KPI monitoring plan (`4_BI_Model`) |
| Reproducibility | One command rebuilds the database; automated tests and lint run in CI on generated data |
| Communication | Business case PDF, bilingual interactive dashboard (English and Czech), Czech executive summary (`1_Results`) |

## Limits

- **Power BI:** the recurring monitoring report is proposed and specified (model, DAX, Power Query, security), not built.
- **Row-level security:** designed; its access logic is tested in Python, not in Power BI.
- **Real terms:** the −27.5% holds only if the recorded amounts are in current prices, which the data does not confirm.

## How it was made

The analyst set the business question, scope, KPI definitions and hypotheses, decided every conclusion and its association-only wording, and validated each figure with a second method, using an AI assistant to write most of the code and draft the documents. Roles and cross-validation controls: `3_Data_Quality/AI_Augmented_Workflow_and_Validation.md`.

## What is in this folder

Each folder answers one question.

| Folder | Question | Contents |
|---|---|---|
| `1_Results` | What was found? | `Business_Case.pdf` (start here), `Dashboard_Interactive_Demo.html` (English and Czech), `Executive_Summary_CS.md`, `images/` (dashboard screenshot) |
| `2_Analysis` | How was it computed? | `Analysis_Evidence.xlsx` (calculations, hypotheses, uncertainty), five SQL scripts, Python, tests, `run_sqlite.py` |
| `3_Data_Quality` | Can the numbers be trusted? | `Data_Quality_Report.md` (start here), quality tracker, method audit, clarification questions, AI-augmented workflow and validation, `appendix/` (geodata, temporal audit) |
| `4_BI_Model` | How is it built and run? | Data model, lineage, DAX, Power Query, security, data catalogue, KPI monitoring and roadmap; `README.md` is the build guide |
| `5_Reference` | What went in, and what do the terms mean? | Terminology, data notes, CPI method and reference data (CSV); raw files are not included (personal data) |

## Reading paths

| Time and goal | Read |
|---|---|
| 5 minutes, the result | `1_Results/Business_Case.pdf` |
| 15 minutes, explore | `1_Results/Dashboard_Interactive_Demo.html` (English and Czech; the *View as* selector previews row-level security) |
| 30 minutes, the method | `4_BI_Model/Data_Model_Description.md`, `3_Data_Quality/Data_Quality_Report.md` |
| Why these drivers and not others | `2_Analysis/Analysis_Evidence.xlsx`, sheet Hypotheses (tests, conclusions, data still needed) |
| Verify a figure | `2_Analysis/Analysis_Evidence.xlsx`, then `2_Analysis/sql/04_Analytical_Queries.sql` |
| Maintain the model | `4_BI_Model/DAX_Measures.md`, `4_BI_Model/Data_Catalogue.xlsx` |

## Reproduce

```
cd 2_Analysis
pip install -r requirements.txt
python run_sqlite.py --data ../5_Reference/Source_Data        # inspection, transformation, 32 quality rules, integrity/join gates, analysis
python python/analytics.py --data ../5_Reference/Source_Data   # outliers, correlations, supplementary forecast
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
