# Methodological and business-logic audit, acceptance and lessons learned

**Scope** All analytical steps from the source files to the recommendations, and the project against the full analytics lifecycle.

**Method** Every statement below was recomputed on the SQLite database built by `2_Analysis/run_sqlite.py` from the source files (174 operating stores, 2010–2021). Intervals are 95% store-level bootstrap intervals (5,000 resamples of stores); they describe variation between stores, with stores treated as exchangeable and years and price basis fixed, and are descriptive, not causal.

**Status of the findings** Section 4 gives the status of F1–F16 after the fixes; section 3 covers the lifecycle; sections 5–6 give the acceptance criteria and lessons learned.

## 1. What holds

| Result | Check | Outcome |
|---|---|---|
| Transactions −9.5% (2010 → 2021) | Bootstrap interval | −11.1% to −7.8%: the interval excludes zero under store resampling (store-level variability only; years and price basis fixed) |
| Real revenue −27.5% | Bootstrap interval | −28.9% to −26.2%, conditional on F1 |
| Same stores in every year | Stores with transactions per year | 174 in all 12 years: no openings or closures, so no like-for-like bias |
| Revenue = transactions × average transaction value | Identity | Holds exactly; the log split (31% / 69%) is arithmetic, not an estimate |
| Region of stores | Coordinates and official boundaries | All 174 operating stores match the boundaries |
| Review flag | Recomputed with 3-year averages instead of the 2010 and 2021 endpoints | 26 of 29 flagged stores are flagged again (90%): the list is reasonably stable |
| Amounts | Minimum 20, maximum 6,794, none missing or non-positive, no duplicate document numbers | Clean |

## 2. Findings

| ID | Severity | Finding | Evidence | Fix |
|---|---|---|---|---|
| F1 | High | The inflation adjustment determines the headline. The nominal average transaction value is flat for 12 years (3,150–3,161; trend −0.01% a year; interval −0.7% to +0.5%) while consumer prices rose 24.7%. Either the amounts are already in constant prices (then the adjustment double-counts) or prices were not passed on. The real fall in the average transaction value (−19.9%) is therefore a consequence of the assumption, not an observation. | Yearly values of the average transaction value and the CPI | Present −9.6% (current prices) as the observed result and −27.5% as the result under the stated assumption; keep Question 1 to the data owner as the first open item; state both in every summary |
| F2 | High | "All 29 flagged stores are below the staffing plan" is largely mechanical. The plan follows floor area (r = +0.96) and is unrelated to revenue (r = −0.09); actual headcount follows revenue (r = +0.95) and is unrelated to the plan (r = −0.07). A store with a large area and ordinary revenue is flagged on revenue per m² and is below a plan driven by area. Reverse direction is also possible: headcount follows revenue. | Correlations; below plan 29 of 29 flagged vs 43 of 145 others; the difference remains after controlling for the plan (t = 6.2) but the direction cannot be established | Word the finding as "staffing follows revenue, the plan follows area"; do not present understaffing as a driver of the decline |
| F3 | Medium | Revenue per m² mostly ranks stores by area. Revenue per store is unrelated to area (r = −0.06) and log revenue per m² is strongly related to log area (r = −0.77); the 21× spread is largely a spread in area (150–644 m²). The area unit and definition are unconfirmed. | Correlations; minimum and maximum | Report revenue per store beside revenue per m²; keep the flag but name the area effect in the method note |
| F4 | Medium | Store-level growth is noisy. Each store has about 333 transactions a year (minimum 91). The standard deviation of store growth between consecutive years, when nothing changes, is 9–10%, against 12.3% for 2010 → 2021. About two thirds of the variance in store growth is noise; growth in two non-overlapping periods correlates at only r = 0.36. | Year-on-year standard deviations; correlation between periods | Define growth on 3-year averages; show the stability of the flag (90% overlap) next to the list |
| F5 | Medium | The extract holds about one transaction per store per day (0.91–1.01) with no holiday or weekday pattern, so it does not look like complete trading data. The data is not from a real company. Levels, revenue per employee and per m² describe the extract only. Relative changes are usable only if its coverage is stable. | Transactions per store-day by year | Already stated as a limit; add a line that levels are not comparable with the chain's reported revenue |
| F6 | Medium | No uncertainty is shown with the 13 hypotheses. Tests are descriptive; there are no intervals, no tests and no correction for 13 comparisons. | Search of code and documents | Add the intervals from section 1 to the evidence workbook; mark each hypothesis as clearly supported, rejected or not testable |
| F7 | Low | The deflator is the all-items consumer price index. Retail prices follow food and goods indices more than services. Alternatives were not run; the price basis is covered by two scenarios instead. | `5_Reference/CPI_Source_and_Method.md` | Report the real result under two price-basis scenarios (`5_Reference/CPI_Source_and_Method.md`, section 6) |
| F8 | Low | The data quality index averages seven dimensions with equal weight regardless of the number of rules (accuracy has five rules, others more) and regardless of severity. Two rules passed because the test was too weak (the lookup rule at 99.98%) and were replaced. | `3_Data_Quality/Data_Quality_Report.md` | State the weighting; report the number of critical issues beside the index |
| F9 | High | The flagged stores were presented without their share of the decline. They hold 29% of it; 71% is in the other 145 stores, so the list alone does not answer why revenue fell. | Q16 | State the share beside the list; add an action for the whole chain |
| F10 | Medium | The opportunity size compared revenue per m² with the chain median: 21.8M, more than the whole chain lost (19.4M). Revenue per m² mirrors area, so the figure was not realistic. | Q15 | Removed from the results. A comparison with median growth was tried, but growth shuffled between stores gives about the same amount |
| F11 | Medium | Most hypotheses test levels (season, age, region of residence), which cannot explain a change over time. Customer numbers and purchase frequency were not tested. | Q17, Q17b | Add hypothesis H14: buying customers −2.4%, purchases per customer −7.6% |
| F12 | Medium | The size of transactions is unchanged in every decile, which does not fit amounts in current prices while prices rose 24.7%. | Q18 | Report the signal; make the price basis the first action |
| F13 | Low | Age bands use the age on the reference date (2022), not at the time of purchase, so many older transactions sit in a higher band. | With age at purchase, the averages stay flat | State the limit in Q13; conclusion unchanged |
| F14 | High | The share of the decline in the flagged stores (29% against 13% of revenue) was read as evidence that they stand out. Low growth is part of the rule, so the group falls faster by design. | The same rule on growth shuffled between stores gives a median of 29% (95% range 23% to 36%). Stores flagged on 2010–2015 later changed by −6.1%, the others by −5.3% (difference −0.8 points, interval −3.9 to 2.3) | Keep the list as a place to start; state the effect of the rule beside the share; make no claim that flagged stores will keep falling faster |
| F15 | Medium | The success measure "growth of the group against the other stores" would improve without any action, because stores picked after a weak year tend to recover part of the fall (regression to the mean). | Correlation of growth between periods 0.36 (`uncertainty_check.py`, section 2); F4 | Compare reviewed stores with similar flagged stores not yet reviewed, on averages of several years |
| F16 | Low | With about two purchases per customer a year in the extract, the change of a single customer is mostly chance. The split into buying customers (−2.4%) and purchases per customer (−7.6%) is close to what an even fall over a stable group of customers gives. | 17,549 customers with a purchase; spreading each year's purchases evenly at random gives 15,567 buying customers in 2010 and 15,093 in 2021, against 15,519 and 15,147 observed | The finding stands (no sign of lost customers); compare groups of customers in action 3, not single customers |

## 3. Lifecycle coverage

| Step | Status | Evidence or gap |
|---|---|---|
| Business understanding: question, decision, success measure | Partly | Question and deliverable defined; the success measure and the decision owner are not stated in one place |
| Stakeholders and requirements | Partly | Roles are in the security design; no list of consumers with the question each one asks |
| Data gathering and inventory | Done | Nine files, formats, encodings, external CPI source with access date |
| Lineage: source → table → measure | Done | `4_BI_Model/Data_Lineage.md` |
| Profiling | Done | `01_Data_Inspection.sql`, data dictionary |
| Cleaning | Done | 38 issues logged with treatment and status |
| Integration and modelling | Done | Star schema, keys, join gates |
| Exploratory analysis | Done | Distributions, robust outliers, seasonality |
| Descriptive uncertainty analysis | Done | Store-level bootstrap intervals and flag stability (`uncertainty_check.py`; sheet Uncertainty in `Analysis_Evidence.xlsx`). The intervals describe variation between stores under stated assumptions; no causal inference was made |
| Sensitivity analysis | Partly | F1 stated as a condition on every headline; F7 addressed as two price-basis scenarios; an alternative deflator not run |
| Insight and recommendations | Partly | Five actions with proposed owners, dates and measures; the flagged stores' share of the decline is stated (Q16); no action has a money value |
| Validation and reproducibility | Done | SQL and Python; tests; CI. Packages listed in `2_Analysis/requirements.txt` |
| Reporting and visualisation | Partly | HTML dashboard and PDF; the Power BI report is proposed, not built |
| Deployment and refresh | Partly | Refresh logic and review-flag column designed; not run in Power BI |
| Security and privacy | Partly | Data minimisation done; row-level security designed and its access logic simulated in Python; not implemented or tested in Power BI |
| Monitoring and maintenance | Designed | `4_BI_Model/KPI_Monitoring_Guide.md`, freshness rule; not running |
| Documentation and handover | Done | README, terminology, changelog, evidence workbooks |
| Acceptance (user acceptance and sign-off) | Partly | Criteria in section 5; A7–A8 belong to the proposed Power BI monitoring report |
| Post-project review | Done | Lessons learned in the same file |

## 4. Status after the fixes

| ID | Status | What was done |
|---|---|---|
| F1 | Fixed in wording | Every headline gives −9.6% as recorded and −27.5% as conditional on the amounts being in current prices: summaries, README, dashboard and PDF. Question 1 is documented as the first clarification question |
| F2 | Fixed in wording | The plan follows area and headcount follows revenue; the gap is not read as understaffing causing the decline |
| F3 | Fixed | Revenue per store is a column beside revenue per m² in the evidence workbook (Store Performance, column G) and in the dashboard store table (Rev 2021 next to Rev / m²); the workbook note names the area effect |
| F4 | Fixed | Noise and flag stability reported in the sheet Uncertainty; the flag itself is unchanged (29 stores; 26 are flagged again with 3-year averages) |
| F5 | Open | Stated as a limit |
| F6 | Fixed | Bootstrap intervals in the sheet Uncertainty; `python/uncertainty_check.py` reproduces them |
| F7 | Addressed as scenarios | Two price-basis scenarios documented (current prices, constant prices); an alternative deflator is not used |
| F8 | Fixed | Weighting stated in `Data_Quality_Report.md`: unweighted mean of dimensions (94.8%); equal weight per rule gives 94.4%; critical and open issue counts shown beside the index |
| F14–F16 | Fixed | Two tests added to `python/uncertainty_check.py` and the sheet Uncertainty; wording of the share, the success measure of action 2 and the first step of action 3 changed in the business case, dashboard, summaries and KPI guide |
| F9–F13 | Fixed | Queries Q15–Q19 added or replaced; business case, dashboard, summary and KPI guide rewritten around them; H14 added to the evidence workbook |

Pending: the Power BI report and its reconciliation, and the security tests T1–T12.

## 5. Acceptance criteria

| # | Criterion | Evidence | Status |
|---|---|---|---|
| A1 | Every figure in the summary is reproduced by a query and a second method | `3_Data_Quality/AI_Augmented_Workflow_and_Validation.md`, section 3 | Met |
| A2 | The pipeline runs from the source files to the figures in under 2 minutes with no manual step | `run_sqlite.py` (about 45 s) | Met |
| A3 | All integrity, join and calendar gates return 0 and the five test suites pass | `2_Analysis/tests`; CI workflow | Met |
| A4 | Each assumption has a question, an owner and a stated effect if wrong | `3_Data_Quality/Data_Owner_Questions.md` (11 questions) | Met |
| A5 | Headline results are given with their conditions and intervals | `2_Analysis/Analysis_Evidence.xlsx`, sheet Uncertainty | Met |
| A6 | Personal data (names, e-mails, birth dates) are not in the model | `4_BI_Model/Data_Model_Description.md` | Met |
| A7 | The Power BI model matches the SQL totals (rows, revenue, headcount) | `2_Analysis/Analysis_Evidence.xlsx`, sheet Reconciliation | Pending, with the proposed Power BI monitoring report |
| A8 | Row-level security tests T1–T12 pass in the Power BI Service | `4_BI_Model/RLS_Design_and_Testing.md` | Pending, with the proposed Power BI monitoring report |
| A9 | Each open question has a working assumption and a stated effect if it differs (stakeholder clarification step) | `3_Data_Quality/Data_Owner_Questions.md` | Met |

Sign-off: met for the analysis; A7–A8 belong to the proposed Power BI monitoring report.

## 6. Lessons learned

| Area | What happened | What changed |
|---|---|---|
| Assumptions | The first result ignored inflation and pointed to fewer transactions only | The price adjustment was added; later the audit showed that the real-terms result depends on an assumption about the amounts, so both results are stated |
| Execution order | A data-quality gate used a view created in a later script, so the full run failed while the unit tests passed | Views moved before the gates; the full pipeline is run after every change |
| Performance | The temporal audit ran for more than 25 minutes on the raw view | `fact_transaction` became an indexed table; the full run takes about 45 s |
| Lookup tables | A town-name lookup gave the wrong region to 9 stores and 734 customers | Coordinates and a spatial join to the official boundaries now set the region |
| Scoring | A rule that tested "a row was found" scored 99.98% while the answer was wrong | Two accuracy rules were added; the index was restated with the reason |
| Metrics | Revenue per m² mostly ranks stores by area, and store growth is noisy | Both are stated; the flag is shown with its stability |
| Completeness of the answer | The store list was correct, but its share of the decline was missing | Every shortlist is shown with the part of the problem it covers |
| Wording | "Proves", "causes" and a staffing gap read as a driver | Associations only; plan and headcount relations stated |
| Consistency | A figure (home-region share) was stale in two documents | All figures are searched across every document after a change |
