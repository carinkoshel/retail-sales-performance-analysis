# Data quality report

**Purpose** State how reliable the data was, what was wrong, what was done and what is still open.

**Audience** Quality and BI leads, and the data owner.

**Status** Completed for the nine source files; two issues rest on working assumptions that a data owner would confirm (see `Data_Owner_Questions.md`).

## 1. Summary

The data quality index was **94.8%** (unweighted mean of the seven dimension averages, 32 rules; weighting each rule equally instead gives 94.4%; severity is not weighted, so read it together with the issue counts below: 2 critical issues and 5 open). Reference integrity, validity and key uniqueness were clean. The lowest-performing dimension was accuracy (78.4%): about half of the transactions were dated before the hire date of the employee on them, and about half of the customer transactions before the customer's registration. **38 issues** were logged: 2 critical, 9 high, 14 medium and 13 low; 24 were resolved, 6 mitigated, 3 accepted and 5 remained open. A date validation and temporal integrity audit (`appendix/Temporal_Audit.md`) added four of them (E35–E38): implausible registration ages, transactions on legally closed days, a possibly sampled extract, and a date rule that checked the format but not calendar validity.

## 2. Method

Every source table was profiled, 51 validation checks were run on keys, completeness, ranges, consistency, business logic and coverage, and 32 scored rules were derived from them (`2_Analysis/sql/03_Data_Quality_Checks.sql`). A rule's pass rate is records passed divided by records tested. Thresholds were proposed by the analyst (completeness 95%, except 90% for the customer ID rule, which makes the dimension threshold 94.2%; validity 99%, uniqueness 99.9%, integrity 100%, consistency 98%, accuracy 95%, timeliness 95%) and need agreement with the data owner. Status: Green at or above the threshold, Amber up to 5 points below, Red further below.

## 3. Results by dimension

| Dimension | Rules | Average pass rate | Status | Lowest-performing rule |
|---|---|---|---|---|
| Completeness | 6 | 93.2% | Amber | Customer ID populated (59.7%) |
| Validity | 7 | 100.0% | Green | none |
| Uniqueness | 3 | 99.9% | Green | E-mail unique per customer (99.7%) |
| Integrity | 5 | 100.0% | Green | none |
| Consistency | 4 | 92.4% | Red | Position labels, one diacritics convention (70.5%) |
| Accuracy | 5 | 78.4% | Red | Customer transaction on or after registration date (49.0%) |
| Timeliness | 2 | 100.0% | Green | none |

**Change from the first version (index 91.3%).** The timeliness rule had measured coverage against a hardcoded reporting month (2026-10) instead of the extract period, so it scored 87.9% and understated the index; it now uses the extract period from the parameters, and the age of the extract is reported separately as freshness (1,497 days at 14 November 2026) and is not scored. Two geodata rules were added to Accuracy (address within 30 km of its town name: 141 of 21,000 fail; store region confirmed by its coordinates: 9 of 175 fail). The rise of the index is therefore a correction of the method, not an improvement of the data. Because the index is an unweighted mean, rules that pass raise it: read it together with the lowest dimension (accuracy, 78.4%).

## 4. The issues that changed the answer

| Issue | Evidence | What was done |
|---|---|---|
| Decimal comma in amounts (critical) | 393,001 of 787,422 amounts (49.9%) | Imported with the Czech locale |
| Report cards summed ID columns (critical) | `SUM` of `IDZAMESTNANEC` and `IDUCTENKA` | Replaced by count measures; ID columns set to *Don't summarize* |
| Out-of-period transactions after the data period (high) | 4 rows dated 2023–2024 | Excluded and logged |
| Partial last month (high) | October 2022 covered 9 days | Flagged; comparisons limited to 2010–2021 |
| Leavers in the employee table (high) | 198 of 1,730 employees | Kept and flagged; only active headcount counted (13% inflation avoided) |
| Transactions dated before the employee was hired (high) | 400,559 transactions (50.9%) | Analysis kept at store level |
| Unit of the staffing plan unknown (high) | 62 vs 90 operating stores below plan, by headcount vs FTE | Assumed people; question raised |
| Region from a town-name lookup (high) | 9 stores in the wrong region (5.3% of 2021 revenue); their coordinates were correct | Override table, confirmed by a spatial join to the official region boundaries (`appendix/Geodata_Check.md`, G7); the join is recommended in production |
| Personal data in the model (high) | Names, e-mails, birth dates | Removed at import; age band kept |

The other 29 issues (formats, spelling, trailing spaces, missing values and model hygiene) are in `Quality_Tracker.xlsx`, sheet Issue log.

## 4a. Conditions that were accepted

40.3% of transactions had no customer ID (kept and labelled anonymous), 119 customers had no address, and 32 addresses had no coordinates (31 used by 43 customers, 1 by a warehouse): none of them affected a store-level result.

## 5. What remained open

- Whether the amounts are in current or constant prices: the average transaction value was flat in current prices while consumer prices rose 24.7% (2010–2021; Czech Statistical Office, see `5_Reference/CPI_Source_and_Method.md`), which changes the main finding (see `1_Results/Business_Case.pdf`).
- The unit of the planned headcount (people or FTE) and of the warehouse area.
- Why transactions predated employee hire and customer registration dates, and what the 4 out-of-period transactions were.
- Why 270 customers were registered before age 15 (E35).
- Why transactions fall on public holidays when large stores are closed by law (E36).
- Whether the extract is complete or a sample: about one transaction per store per day (E37).

## 6. Recommendations for the source system

1. Export dates and numbers in one machine-readable format (ISO dates, decimal point) and document the unit of every measure column.
2. Stamp each extract with its extraction date, so that a partial last period is visible.
3. Validate that an employee is assigned to a transaction only within the employment period, and a customer only after registration.
4. Keep leavers and closed stores in the extract with their dates, and enforce unique e-mails if they are used as identifiers.

## 7. Where the details are

`3_Data_Quality/Quality_Tracker.xlsx` (issue log, rules, validation checks, security tests, open questions) and `2_Analysis/sql/03_Data_Quality_Checks.sql`.
