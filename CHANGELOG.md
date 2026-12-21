# Changelog

An **Impact** column marks how much each version mattered, so a reader can scan for what counts without reading every row: **High** = a headline figure, conclusion, or data-trust issue changed; **Medium** = methodology strengthened, a gap closed, or a non-headline figure corrected; **Low** = wording, structure, code hygiene, or presentation only.

**Status** Current version: 49 (21 December 2026). Versions 1–37 were developed before the repository was published on 15 December 2026; from version 38, every version is one or more commits, and the commit history gives the dates.

**Since publication** Versions 38–49 are all Low impact: no headline figure, threshold or conclusion changed. They tightened wording, documentation and code safeguards (forecast guard, border handling in the geodata check).

| v | Impact | Change | Effect on the result |
|---|---|---|---|
| 1 | High | First analysis: data checks, star schema, store and staffing analysis, dashboard demonstration | Revenue −9.6%, fewer transactions as the driver |
| 2 | High | Price adjustment with the ČSÚ CPI; 13 drivers tested with a driver tree | Real revenue −27.5%: 31% transactions, 69% real average transaction value |
| 3 | Low | One terminology standard for all files (`5_Reference/Terminology.md`) | None |
| 4 | Medium | Region of 9 stores corrected from coordinates; timeliness rule measured against the extract period | Regional growth −18.6% to −1.8%; quality index 94.8% over 32 rules (was 91.3%) |
| 5 | Low | Calendar-validity controls C01–C06 and the temporal audit | No impossible dates; 38 issues in total, 5 open |
| 6 | Medium | Staffing compared on the last day of the revenue period (31 Dec 2021); missing HR records kept as missing | Other stores below plan 43 of 145 (was 33); r(headcount, revenue) 0.95 |
| 7 | Low | Ages as completed years, with leap-day tests | 4 customers changed age band |
| 8 | Low | Planned headcount for operating stores only; review flag stored at refresh (row-level security) | None |
| 9 | Medium | DAX and Power Query defects fixed (review flag, year-on-year on incomplete years) | 2022 no longer compared as a full year |
| 10 | Low | Missing reference queries and guards added to Power Query and DAX | None |
| 11 | Low | Script order fixed (a gate used a view created later); indexed tables; full run about 45 s | None |
| 12 | Medium | Spatial join of all addresses and stores to the official region boundaries | Confirms the 9 store corrections; 734 customers (4.0%) with a different region |
| 13 | Low | Boundary regions applied in the model, with tests | Home-region share 9.9% |
| 14 | Low | AI-augmented workflow and cross-validation documented | None |
| 15 | Low | Methodological and business-logic audit with bootstrap intervals | None |
| 16 | Low | Headline stated as observed (−9.6%) and conditional (−27.5%); uncertainty script and sheet; data lineage | Wording only |
| 17 | Low | Data availability stated: only the extract and public sources | Wording only |
| 18 | Low | Roles stated: HTML dashboard for the one-time analysis; Power BI proposed for recurring monitoring | Wording only |
| 19 | Medium | Two price-basis scenarios (`5_Reference/CPI_Source_and_Method.md`, section 6) | Both readings reported |
| 20 | Low | Weighting of the quality index stated | 94.8% by dimension, 94.4% by rule |
| 21 | Low | Business case PDF read through and corrected; revenue per store shown beside revenue per m² | None |
| 22 | Low | Slide titles state findings; audience stated | None |
| 23 | Medium | Code formatted and linted (PEP 8, ruff, in CI); `.gitignore` for personal data; consistency sweep | Home-region share in the PDF corrected to 9.9% |
| 24 | Low | Consolidation: drivers summary merged into `Analysis_Evidence.xlsx`; one data dictionary; acceptance criteria and lessons learned merged into the method audit; geodata and temporal audits moved to appendix; one answer block in the README; one roadmap | None |
| 25 | Low | Restructured into five folders by question; static dashboard preview, driver-tree image and diagram page removed (the PDF and `Data_Model.png` hold them); every path updated | None; pipeline output identical |
| 26 | Medium | Independent SQL review of all five scripts (fan-out, LEFT JOIN filters, divide-by-zero, average-of-ratios) and pipeline re-run on generated demo data; unguarded zero-variance denominator fixed in the supplementary forecast | None on headline figures |
| 27 | Low | Independent review of chart choice and colour accessibility, and of the narrative structure, against data-visualisation and data-storytelling checklists | None; no defect found |
| 28 | Low | Last "to be confirmed" phrases replaced by references to the clarification questions | Wording only |
| 29 | Medium | Bug fixes: pipeline no longer fails on re-run; dashboard price-basis consistency; stale owner wording and "proves" removed; region-correction status updated; age-segment range corrected; workbook CPI unrounded | Real revenue 2021 in the workbook 146,509,013 (was 146,505,845); no headline change |
| 30 | Low | Independent statistics check (bootstrap unit, outlier method, multiple-comparisons/confidence handling); `Q9` added to check the headline average transaction value against the median | None on headline figures; mean 3,157 vs median 3,071 (ratio 1.03) confirms the average is a fair summary |
| 31 | Medium | Impact sizing of the 29 flagged stores: `Q15` added (gap to the chain median revenue per m², 25%/50%/100% of the gap closed), a scenario, not a forecast | 5.4M / 10.8M / 21.6M; read as an upper bound, because revenue per m² largely mirrors store area |
| 32 | Low | `Data_Catalogue.xlsx` checked against `DAX_Measures.md`; row "Staffing gap at period end" added | None on headline figures |
| 33 | Low | Claim "stable to 2014, declining every year from 2015" checked against `Q1`; no break test at 12 annual points | Holds on the source data: 2011–2014 between −0.6% and +0.3%, 2015–2021 all negative |
| 34 | Medium | Dashboard charts reviewed against a 61-item dataviz checklist; map bubbles drawn largest first | Small stores no longer hidden on the map |
| 35 | Low | Pre-delivery QA pass (join explosion, survivorship, incomplete periods, average of averages, selection, look-ahead); one area value per store stated as used for every year | Wording only |
| 36 | High | Remediation pass: Power Query parameterized and hardened; row-level security redesigned with a test plan (T1–T12); new tests added; staffing recommendation rebuilt as observation → explanation → hypothesis → data needed; causal wording removed; dates and geodata units stated precisely; attribution (human-directed, AI-assisted) added throughout | No headline figure changed; pipeline output identical before and after |
| 37 | Medium | Final consistency pass: price basis stated as a working assumption everywhere with a status table; row/date counts reconciled across every document; store-flagging language softened from "underperforming" to "flagged for review"; targets labelled illustrative, not approved; RLS filter direction documented; found and fixed a cached-formula staleness defect in the evidence workbook | No figure, threshold or calculation changed; pipeline and `analytics.py` output identical |
| 38 | Low | Published on GitHub: header lines separated in 16 documents so they render on their own lines; links to private online versions removed (`README.md`, `KPI_Monitoring_Guide.md`) | None |
| 39 | Low | `analytics.py`: explanatory comments added (source files and formats, the 2010–2021 filter, headcount dates, review and outlier flags, the real-terms split, the regressions and the forecast). Code unchanged: the parsed program is identical to version 38 | None; output byte-identical on the original source data and on generated test data |
| 40 | Low | README rewritten for a first-time reader: a one-paragraph summary of the case, a dashboard screenshot (`1_Results/images/dashboard_overview.png`), a CI status badge, a capability-to-evidence table and a short list of limits (Power BI not built, security tested in Python only, real terms conditional on the price basis) | None |
| 41 | Low | README: data-quality section with the scale of the checks (51 checks, 32 scored rules, 38 logged issues, 18 controls at zero violations, 21,000 addresses matched to official boundaries) and the five problems that would have changed a headline | None |
| 42 | Low | Dashboard, store quadrant chart: the labels Brno 4 and Rumburk 1 overlapped; Rumburk 1 now sits above its dot and Brno 4 below, and every label has a background-coloured outline so it stays readable over other dots | None |
| 43 | Low | Dashboard wording: dashes in seven English and Czech notes replaced by colons, commas or semicolons | None |
| 44 | Low | Remaining dashes used as punctuation removed: dashboard forecast note (English and Czech), `4_BI_Model/README.md`, comments in `make_demo_data.py`. A dash alone in a table cell still means "not applicable" | None |
| 45 | Low | `Methodology_and_Logic_Audit.md` row A3: "three test suites" corrected to five, as run in CI. `geo_region_check.py`: a point on a shared region border now takes the alphabetically first region instead of whichever polygon the boundary file lists first, and the run reports points without coordinates, outside every polygon and on a border separately | Not re-run here (the boundary files are not in the repository); the counts can change only if an address lies exactly on a region border |
| 46 | Low | README opening and Business case page 1: the transactions file is described as 787,422 source transaction records, with 787,418 transactions in the model after the 4 out-of-period rows were excluded; previously the opening gave only 787,418 | None |
| 47 | Low | Supplementary forecast: `trend_forecast()` in `analytics.py` refuses degenerate input (flat series, incomplete 2015–2021 window, zero counts, an exact straight line) and prints the reason instead of a flat forecast; five cases tested in `test_period_and_flag.py`; output, dashboard note (English and Czech) and docs label it exploratory, not a business forecast | None on the source data: trend −940 a year, R² 0.965 and the 2022–2024 figures unchanged; on generated test data the forecast is now "not produced" instead of flat |
| 48 | Low | README opening: "every figure can be reproduced from the raw files" replaced by "every analytical figure is reproducible using the documented pipeline and the original source files (not included in the repository: personal data)" | Wording only |
| 49 | Low | Changelog: status line (current version and date) and a summary of what changed since publication | None |
