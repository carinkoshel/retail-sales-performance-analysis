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

- **44 validation checks and 32 scored rules** in 7 dimensions: data quality index 94.8%.
- **An issue log of 38 problems,** each with evidence, impact and treatment; 5 remain open.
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

## How this would run in a real company

| Step | In this project | In a real company |
|---|---|---|
| Questions to the data owner | 10 questions, each with the assumption used meanwhile (`3_Data_Quality/Data_Owner_Questions.md`). The data owner is hypothetical, so nobody has answered | Answers replace the assumptions |
| Query optimisation | The date checks had not finished after 25 minutes; with the transactions saved as an indexed table, the whole run takes about 45 seconds (`2_Analysis/sql/02_Data_Transformation.sql`) | The refresh is fast enough to repeat |
| Monitoring | A proposal only: monthly KPIs and alert rules in Power BI, designed but not built (`4_BI_Model/KPI_Monitoring_Guide.md`) | The report is refreshed and flagged stores are reviewed every month |

## Limits

- **The data is not from a real company,** so the results show the method, not a real market. It holds about one transaction per store per day, with no weekday or holiday pattern: trends and shares are safer than store totals.
- **Associations, not causes:** the results show where to look. They do not prove why revenue fell.
- **Real terms:** the −27.5% holds only if the recorded amounts are in current prices.
- **Power BI monitoring is a proposal:** the analysis, the data checks and the HTML dashboard are complete; the monthly KPI report is designed (model, DAX, Power Query) but not built.

## Personal data

This is practice data, not data from a real company. Two of the files contain names, e-mails and birth dates, so they are treated the way real personal data would be:

- The source files are not published; the tests run on generated data.
- Names and e-mails were used only to check for duplicates. They are not in the analysis tables.
- Birth dates are used for age checks and age bands; only the age band is kept.

This follows the GDPR principle of data minimisation: keep only what the question needs.

## How it was made

The analyst developed the analytical approach, defined the KPIs and hypotheses, interpreted the findings and checked the main figures with a second method, using an AI assistant for the code implementation and documentation drafting. Roles, checks and mistakes found: `3_Data_Quality/How_the_Work_Was_Checked.md`.

## What is in this folder

Each folder answers one question.

| Folder | Question | Contents |
|---|---|---|
| `1_Results` | What was found? | `Business_Case.pdf` (start here), `Dashboard_Interactive_Demo.html` (English and Czech), `Executive_Summary_CS.md`, `images/` (dashboard screenshot) |
| `2_Analysis` | How was it computed? | `Analysis_Evidence.xlsx` (calculations, hypotheses, uncertainty), five SQL scripts, Python, tests, `run_sqlite.py` |
| `3_Data_Quality` | Can the numbers be trusted? | `Data_Quality_Report.md` (start here), issue log (`Quality_Tracker.xlsx`), questions to the data owner, `How_the_Work_Was_Checked.md` |
| `4_BI_Model` | How could it be monitored? | Proposal, not built: Power BI report for monthly KPI monitoring (data model, DAX, Power Query, KPI guide with roadmap); data catalogue with KPI definitions; `README.md` is the build guide |
| `5_Reference` | What went in? | Data notes, CPI method and reference data (CSV); source files are not included (see Personal data) |

## Reproduce

The source files are not included. This runs everything on generated test data:

```
cd 2_Analysis
pip install -r requirements.txt
python -m pytest tests                                    # all tests
python tests/make_demo_data.py --out /tmp/demo_data       # generate test data
python run_sqlite.py --data /tmp/demo_data --quiet        # SQL: cleaning, quality rules, analysis
python python/analytics.py --data /tmp/demo_data          # Python: outliers, correlations, customer frequency
```

With the source files in `5_Reference/Source_Data`, use that folder after `--data`; `pytest` accepts it too and then also checks the published figures.
