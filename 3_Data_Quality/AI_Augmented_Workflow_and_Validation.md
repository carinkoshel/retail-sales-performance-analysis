# AI-augmented workflow and cross-validation

**Purpose** Describe how this human-directed, AI-assisted analytical project was produced, which controls kept the output reliable, which results were reproduced with more than one method, and what is still unverified.

**Audience** Reviewers and anyone maintaining the project.

**Status** Complete for the current scope; pending items are in section 6. Validation labels are defined in section 3.

## 1. Roles

The analyst directed the work and owned the decisions, using an AI assistant for the code implementation, documentation drafting and running the checks. Nothing was accepted because the AI produced it: each result needed a test or a second method (section 2).

The code and documents were also audited by a separate AI tool. The analyst checked each of its findings and decided whether to apply it: for example, a median error in `Q15` was corrected, and a filter proposed for `analytics.py` alone was rejected because it would have broken parity with the SQL view and Power Query.

| Area | Analyst | Use of the AI assistant |
|---|---|---|
| Problem framing and scope | Set the business question, the fictional case and its limits (no further data except public data; no data owner; the HTML dashboard is a one-time demonstration and the recurring report is proposed for Power BI); widened the staffing-only angle to a driver analysis | Proposed alternatives and questions on request |
| Hypotheses and conclusions | Chose which drivers to test; decided the wording rules (associations, not causes; the forecast is supplementary) and accepted or rejected each conclusion | Ran the tests and drafted the findings |
| Data model, KPI definitions, rules | Specified the definitions and approved each one | Wrote the SQL, Python, DAX and Power Query |
| Code and tests | Reviewed the output, asked for audits and decided what is kept | Wrote the pipeline, the tests and the CI workflow; treated generated code as unverified until a test or a second method confirmed it |
| Deliverables | Set the standard (impersonal past tense, bordered tables, one terminology file) and the structure | Drafted the documents, the PDF, the charts and the HTML dashboard prototype to that standard |
| Reviews | Commissioned the audits, including this remediation, and decided which findings to apply | Carried out the audits and the fixes, and reported what could not be verified |

## 2. Principles

1. Generated code is a draft. A result counts only when a test or a second, independent method reproduces it.
2. Every number in a deliverable has a query and a place where it is reproduced.
3. A control that fails is logged with its cause and fix (section 5), not silently corrected.
4. A claim that is not verified is marked Pending (section 6); nothing is described as tested in a tool where it was not run.

## 3. Validation labels

| Label | Meaning |
|---|---|
| Verified against the original source dataset | Run on the nine source files of the case (not in the repository: personal data) |
| Verified against generated test data | Run on the deterministic generated data of `2_Analysis/tests/make_demo_data.py` (seed 42); proves the logic, not the figures |
| Static/code-level validation only | Code read, parsed or re-implemented; not executed in its target tool |
| Not yet verified | Not run anywhere yet |

The tests print one of these labels on every line, and `[SKIPPED]` where the source files are needed.

## 4. Cross-validation matrix

| Result | Method 1 | Method 2 | Outcome | Label |
|---|---|---|---|---|
| Revenue, transactions, yearly series | SQL (SQLite pipeline, `2_Analysis/sql`) | Python (`analytics.py`) | Identical; 787,418 in-period transactions, revenue 2,485,619,209.5 | Verified against the original source dataset |
| Two independent builds of the pipeline | Version A | Version B | `stg_store` identical; transactions and revenue identical | Verified against the original source dataset |
| Review flag (29 stores) | SQL view `v_store_performance` | Power Query rule re-implemented in `test_period_and_flag.py` | Same 29 stores; q25 revenue per m² = 2,139; median growth −9.7%. On generated data the two rules also agree | Verified against the original source dataset (logic of the M code; M not run in Power BI) |
| CPI, 2010 = 100 | SQL view `ref_cpi` | Power Query `Ref_CPI` logic re-implemented in `test_reference_and_cpi.py`, reading `CPI_Czechia_2010_2021.csv` | CPI 2010 = 100, 2021 = 124.7373; largest difference 2.8e-14 over 12 years; a blank base-year rate gives 100, a missing later rate or a gap in years stops with an error; rates in the CSV, the SQL view and `analytics.py` identical | Static/code-level validation only |
| Reference file paths in Power Query | `Power_Query_Import.m` | `test_reference_and_cpi.py` (parses the M code) | Four reference files read through `ReadReferenceCsv` from `5_Reference`, all present with the expected columns; six source files read through `ReadCsv` from `5_Reference/Source_Data` | Static/code-level validation only; source files present: Verified against the original source dataset |
| Region overrides | SQL view `ref_region_override` | `Region_Corrections.csv` (read by Power Query) | Same 9 stores and regions | Static/code-level validation only |
| Row-level security logic | Design in `RLS_Design_and_Testing.md` | Rules re-implemented in `test_rls_logic.py` | Executive: 174 operating stores, 182.8M; Jihočeský: 10 stores, 11.8M; two regions: 19 stores, 20.9M; stores 1 and 22: 3,409 and 3,119 transactions; no record: nothing; anonymous transactions kept | Verified against the original source dataset (logic only); Power BI enforcement Not yet verified |
| Inflation adjustment | ČSÚ annual consumer price inflation | OECD via FRED (CPALTT01CZA657N) | Within 0.06 points in every year | Verified against public data |
| Store and customer regions | Town-name lookup (`ObecKraj`) | Spatial join of coordinates to official region boundaries (`geo_region_check.py`, check G7) | 9 stores corrected; all 174 operating stores match the boundaries; 858 of 21,000 addresses differ, and 734 of 18,283 customers live at one of them (`Geodata_Check.md`, section 1a) | Verified against the original source dataset |
| Integrity of joins | Gates I01–I07, J01–J05 in SQL | Unit tests (`test_integrity_and_joins.py`) | All gates 0; tests pass, including a duplicate-row case | Verified against the original source dataset and generated test data |
| Calendar validity | Controls C01–C06 in SQL | `test_date_validation.py` | Pass | Verified against generated test data |
| Workbook formulas | Written with openpyxl | Recalculated in LibreOffice | 0 errors; formula counts unchanged | Static/code-level validation only |
| Dashboard | Source HTML | Rendered in headless Chromium | 5 pages, 0 script errors | Verified against the original source dataset (figures embedded) |
| Pipeline on other data | Original extract | Generated test data | Runs end to end twice on the same database; CI runs every test | Verified against generated test data |
| Customer-ID uplift | Q7 | Q7b, per year | Anonymous share 40.1–40.6%; real uplift 15.9–17.7% | Verified against the original source dataset |
| Real revenue split | Log decomposition (Q2b) | Exact yearly revenue from SQL; standard log-additive form `ln(R_b/R_a) = ln(tx_b/tx_a) + ln(ATV_b/ATV_a)` | 31% transactions, 69% average transaction value | Verified against the original source dataset |
| SQL correctness (fan-out, LEFT JOIN filters, divide-by-zero, average-of-ratios) | Automated lint of the five SQL scripts | Manual check of every flagged line | 9 of 9 warnings were false positives for this schema (rebuild pattern `DROP ... IF EXISTS`; `NOT EXISTS` orphan counts; the intentional unweighted average in Q12). One leftover `DROP VIEW` on a table did break re-runs; fixed in version 18 | Static/code-level validation only |
| Statistical method | `uncertainty_check.py`, `analytics.py`, sheet Hypotheses | Statistics checklist | Bootstrap resamples stores (store-level variability only; stores exchangeable, years and price basis fixed); MAD-based outlier score; confounders named (simultaneity, selection bias). Mean vs median ATV checked (`Q9`): 3,157 vs 3,071, ratio 1.03 | Verified against the original source dataset |
| Opportunity size of the 29 flagged stores | `Q15` in `04_Analytical_Queries.sql` | `analytics.py` | SQL and Python agree. Not reported as a result: growth shuffled between stores gives a gap of about the same size | Verified against the original source dataset |
| Share of the decline, purchase frequency, review order | SQL `Q16`, `Q17`, `Q19` | `analytics.py` from the raw files | Identical: 29% of the decline in 13% of 2010 revenue; buying customers −2.4%, purchases per customer −7.6%; 20 of 29 stores first | Verified against the original source dataset |
| What the review flag shows | Share of the decline (Q16) | The same rule on shuffled growth, and stores flagged on 2010–2015 followed to 2019–2021 (`uncertainty_check.py`, sections 6 and 7) | Observed 29%, shuffled 29% (23% to 36%); later growth −6.1% against −5.3%, interval of the difference includes zero. The list is a place to start, not evidence that these stores differ | Verified on the yearly revenue per store embedded in the dashboard, which matches the SQL totals |
| "Stable to 2014, declining every year from 2015" | The claim | Q1 year-on-year column | 2011 +0.3%, 2012 −0.6%, 2013 0.0%, 2014 −0.1%; 2015–2021 all negative (−0.9% to −3.4%). The claim holds; no break test was run (12 annual points) | Verified against the original source dataset |
| KPI definitions | `Data_Catalogue.xlsx` (KPI Dictionary) | `DAX_Measures.md` and `Terminology.md` | First pass: the period-end staffing gap was missing (row added). A later audit found that formulas and filters for several KPIs still differed, including the review flag and planned headcount; the KPI Dictionary formulas are now copied from `DAX_Measures.md` | Static/code-level validation only |
| Dashboard charts | Dataviz caveat checklist (61 items) | Reading of the chart code | 60 of 61 clean; map bubbles were drawn unsorted, so small stores could be hidden (fixed). SVG labels at 10–11 px are below a 14 px reading size; kept for density | Static/code-level validation only |
| Pre-delivery QA (join explosion, survivorship, incomplete periods, average of averages, selection, look-ahead) | QA checklist | Reading of the SQL and controls | Already controlled: I/J gates, `T10b` (all 174 stores traded all months of both base years), 2022 out of year-on-year, pooled regional growth, `Q7b`. One gap: `area_m2` is one value per store for every year; stated in `Terminology.md` | Static/code-level validation only |

## 5. Defects found by cross-checking

| Defect | Found by | Fix |
|---|---|---|
| No inflation adjustment; the main message was wrong | Review of the first result | CPI added; real revenue −27.5% |
| Region of 9 stores wrong (homonym towns) | Coordinates against the lookup | Corrected; confirmed by boundaries |
| Gate J05 used a view created later; the runner failed with `no such table` | Running the full pipeline on the real data | View moved to script 02 |
| Temporal audit did not finish in 25+ minutes | Running the full pipeline | `fact_transaction` materialised with indexes; about 45 s |
| Per-day seasonality overstated February | Review of the distinct-dates normalisation | Divided by calendar days of each month |
| Regression label dropped the "not a valid control" warning | Review of the Python output | Label restored |
| Home-region share 9.6% stale in two documents | Search of every document for the figure | Updated to 9.9% |
| "Proves" and "causes" wording | Terminology review | Associations only |
| Inconsistent staffing count; claim that all cross-check years matched | Re-computation | Corrected in the evidence workbook |
| Supplementary forecast's R² divided by zero on a flat sample; generated test data then gave a flat forecast with an undefined fit | Running `analytics.py` on generated test data | `trend_forecast()` produces no forecast on degenerate input (flat series, incomplete 2015–2021 window, zero counts, an exact straight line) and states the reason; the five cases are tested in `test_period_and_flag.py`; the output is labelled exploratory, not a business forecast. Figures on the source data unchanged |
| Pipeline failed when re-run on an existing database (`DROP VIEW` on a table) | Running the pipeline twice | Statement removed; CI runs the pipeline twice |
| Dashboard opened in the conditional real-terms view; its current-price headline reused the real-terms text | Rendering both price modes | Opens in recorded prices; separate headline |
| Store map bubbles drawn unsorted | Chart-level review | Sorted largest first |
| Power Query read the four reference files from `SourceFolder`, where they do not exist | Remediation inspection of the file paths | Single parameter `ProjectRoot`; `SourceFolder` and `ReferenceFolder` derived from it; `ReadReferenceCsv` for reference files; path test added |
| Power Query CPI: the 2010 rate is blank in the CSV, so the cumulative product was null for every year | Remediation inspection of `Ref_CPI` | Base year set to 100 explicitly; later blank rates and gaps raise an error; regression test against SQL added |
| RLS design: no `UserAccess` table in the model, no default deny for executives, customers protected only by a visual filter, anonymous transactions lost under a customer filter | Remediation review of the security design | `UserAccess` and `Customer_Store` loaded; one role with grants as data; `CustomerKey` 0 for anonymous transactions; logic test added; design and testing separated |
| Recommendation "re-base the staffing plan on revenue" was not supported: revenue is not a staffing driver, and the reason the plan follows area is unknown | Remediation review of the recommendations | Replaced everywhere by a review of the plan against workload, split into observation, possible explanation, hypothesis and the data needed (clarification question 11) |
| Causal wording ("does not drive", "drag down", "all of it because", "the decline is not noise"); r = −0.06 used as evidence about revenue per m² | Remediation wording sweep | Association wording; both correlations stated with what they measure; bootstrap assumptions stated |
| Driver tree image showed the lookup-region range (−1.9% to −17.3%), the 30 Sep 2022 staffing count (33 of 145) and 3,372 | Remediation review of the PDF | Image corrected to −1.8% to −18.6%, 43 of 145 (31 Dec 2021) and 3,373 |
| "Data as of 30 September 2022" mixed the extract end, the last complete month and the comparison period | Remediation date sweep | The three dates stated separately everywhere |
| The geodata counts (858 and 734) had no stated units | Remediation trace from the data | Units and denominators documented (`Geodata_Check.md`, section 1a) |
| The store list was shown without its share of the decline; the opportunity size (21.8M) exceeded the loss of the whole chain | Business-logic audit | Share added (29%); opportunity size removed from the results, because the selection rule alone gives about the same amount |
| The 29% share of the decline was read as a sign that the flagged stores stand out, although low growth is part of the rule | Methodology audit: shuffled growth and a later period | Wording changed; success measure of action 2 compares similar stores not yet reviewed |
| "About 40% of revenue" without a customer ID in the evidence workbook: 40.3% is the share of transactions | Recalculation from the store figures | Corrected to 36.6% of revenue |
| Tests that need the source files were skipped silently in CI | Remediation review of CI | Generated-data versions run in CI; skips printed with a label |

## 6. Pending

- Power Query M and DAX have been checked by static tests and their logic re-implemented in Python, but they have not run in Power BI Desktop.
- Reconciliation of the Power BI model with the SQL totals.
- Row-level security tests T1–T12 in Power BI Desktop and the Power BI Service.
- Network benchmarks for restricted users: a business decision (clarification question 10).
- Workload data for the staffing review: not in the extract (clarification question 11).

## 7. Limits of the method

AI-drafted code can be consistent and still wrong. Cross-checks catch differences between two methods, not an error that both share (for example a wrong business definition). Definitions were therefore approved by the analyst and are documented in `5_Reference/Terminology.md` and `4_BI_Model/DAX_Measures.md`. A Python re-implementation of M or DAX checks the logic, not the behaviour of Power BI. An audit by a second AI tool can share the blind spots of the first, so it complements the second-method checks on the data and does not replace them.
