# Retail Sales Performance Analysis

**Question** Why did the chain's revenue decline, and which stores should management investigate first?

**Audience** Head of retail and BI lead (decision: which stores to review and how to plan staffing); analysts and reviewers for the method.

**Tools** SQL (SQLite), Python (pandas, NumPy, Shapely), Power Query M and DAX (specified), Excel, HTML/JavaScript (demonstration dashboard).

**How it was made** A human-directed, AI-assisted analytical project: the analyst set the question, scope, definitions and conclusions; Claude (Anthropic) implemented most of the code and documents under that direction. Roles and controls: `3_Data_Quality/AI_Augmented_Workflow_and_Validation.md`.

## The answer

- **Revenue as recorded fell 9.6%** between 2010 and 2021, about as much as the number of **transactions** (−9.5%); the average transaction value stayed flat at about 3,150.
- **If the amounts are in current prices**, revenue fell **27.5% in 2010 prices** (consumer prices +24.7%, ČSÚ): about a third from fewer transactions, two thirds from a real average transaction value that fell 19.9%. The price basis is a working assumption, not confirmed; if the amounts are already in constant prices, only the −9.6% applies. Both readings: `5_Reference/CPI_Source_and_Method.md`.
- **Stores differed 21×** in revenue per m². **29 of 174** met the review criteria (bottom-quartile revenue per m² and growth at or below the median) and were flagged for review; the flag marks stores to look at, it does not establish operational underperformance. All 29 were below their staffing plan. The plan follows floor area (r = +0.96), not revenue (r = −0.09), so this is an association, not a cause.
- **13 drivers were tested** (driver tree on page 3 of `1_Results/Business_Case.pdf`): region, store size, seasonality, weekday, opening hours, customer segments and home region were not supported by the data; pricing, discounts, product mix and competition cannot be tested with this data. The +17% average transaction value of identified customers is probably selection bias.
- **Data quality:** 51 checks, 38 issues logged, index 94.8% over 32 rules; 9 store regions corrected from coordinates. Integrity, period and calendar checks run in CI.
- **Explore:** [`1_Results/Dashboard_Interactive_Demo.html`](1_Results/Dashboard_Interactive_Demo.html) (English and Czech; the *View as* selector previews row-level security).

Scope: 174 operating stores in 14 regions. The transactions file holds 787,422 rows; 4 anomalous rows dated 2023–2024 are excluded, leaving 787,418 transactions in the model. Continuous data: 1 January 2010 to 9 October 2022; last complete month: September 2022; comparison period: the full years 2010–2021. Staffing snapshots: 31 December 2021 (period end) and 30 September 2022 (reference date).

## What is in this folder

Each folder answers one question.

| Folder | Question | Contents |
|---|---|---|
| `1_Results` | What was found? | `Business_Case.pdf` (start here), `Dashboard_Interactive_Demo.html` (English and Czech), `Executive_Summary_CS.md` |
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
python tests/test_period_and_flag.py                         # period completeness & review flag equivalence tests
python tests/test_reference_and_cpi.py                       # Power Query reference paths, CPI base year, SQL = Power Query CPI
python tests/test_rls_logic.py                               # access file and row-level security logic (not Power BI itself)
# add --data ../5_Reference/Source_Data to the last four to check the source-data expectations; otherwise generated test data is used
ruff check . && ruff format --check .                        # code style (PEP 8), also run in CI

# No raw CSVs locally? Generate a zero-PII demo dataset and run the full pipeline:
python tests/make_demo_data.py --out /tmp/demo_data && python run_sqlite.py --data /tmp/demo_data --quiet && python python/analytics.py --data /tmp/demo_data
```

## Status

| Component | Status |
|---|---|
| Analysis, SQL, documentation, interactive demo | Completed; SQL reproduced the quality rules and headline figures. The HTML dashboard is a prototype for one-time use, not a production report |
| Power BI monitoring report | Proposed for recurring use; specified in `4_BI_Model` (build guide, import code, DAX). The HTML dashboard demonstrates the one-time analysis |
| Reconciliation with the Power BI model | Pending, with the Power BI monitoring report (yellow cells in `Analysis_Evidence.xlsx`, sheet Reconciliation) |
| Row-level security | Designed; access logic tested in Python on the source data (`tests/test_rls_logic.py`); not implemented or tested in Power BI (T1–T12 Pending) |
| Stakeholder clarification | Modelled: questions, working assumptions and effects documented (`3_Data_Quality/Data_Owner_Questions.md`); no answers exist |
| Data quality | Index 94.8% over 32 rules; 38 issues logged (24 resolved, 6 mitigated, 3 accepted, 5 open); regions set from coordinates and the official boundaries; date controls C01–C06 pass |

## Conventions

- **Terms:** one vocabulary throughout (transaction, average transaction value, revenue, CPI, driver, issue, conclusion); the standard and the terms it replaces are in `5_Reference/Terminology.md`.
- **Voice:** work done is described in the past tense; open items are marked *Pending*.
- **Numbers:** thousands separated by commas, percentages to one decimal, full years 2010–2021 unless stated; 2022 is partial (continuous data to 9 October 2022, last complete month September 2022).
- **Prices:** "current prices" means the amounts as recorded, which are assumed (not confirmed) to be in current prices; *real* means in 2010 prices, deflated with the average annual consumer price inflation of the Czech Statistical Office (ČSÚ, https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38-); values, method and cross-check in `5_Reference/CPI_Source_and_Method.md`.
- **Names:** Czech source names are mapped to English model names in `4_BI_Model/Data_Catalogue.xlsx`, sheet Data Dictionary.
- **Claims:** differences between groups are associations; a result is called an effect only after a controlled test.

## Online versions

The interactive dashboard (https://claude.ai/artifact/JQbeNXWot9aoVHxjTLDJA9), the presentation of 15 slides (https://claude.ai/artifact/CnA2WnQubDCSVr82Y1ma1g), the report (https://claude.ai/artifact/Ukk2gX3thdYeWFzgo4ibh1), the Czech summary (https://claude.ai/artifact/TvinvZuBteCDvhGXfpfe3C) and the KPI monitoring mockup (https://claude.ai/artifact/UMiFu3zYcJVa7knxWPGNjv) are also available online.
