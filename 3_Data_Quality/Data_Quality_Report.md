# Data quality report

**Purpose** State how reliable the data was, what was wrong, what was done and what is still open.

**Audience** Quality and BI leads, and the data owner.

**Status** Completed for the nine source files; 6 issues are open and rest on working assumptions that a data owner would confirm (see `Data_Owner_Questions.md`).

## 1. Summary

The data quality index was **94.8%** (unweighted mean of the seven dimension averages, 31 rules; weighting each rule equally instead gives 94.2%; severity is not weighted, so read it together with the issue counts below: 2 critical issues, one of them open, and 6 open in total). Reference integrity, validity and key uniqueness were clean. The lowest-performing dimension was accuracy (78.4%): about half of the transactions were dated before the hire date of the employee on them, and about half of the customer transactions before the customer's registration. **28 issues** were logged: 2 critical, 9 high, 9 medium and 8 low; 13 were resolved, 6 mitigated, 3 accepted and 6 remained open.

## 2. Method

Every source table was profiled, 37 validation checks were run on keys, completeness, ranges, consistency, business logic and coverage, and 31 scored rules were derived from them (`2_Analysis/sql/03_Data_Quality_Checks.sql`). A rule's pass rate is records passed divided by records tested. Thresholds were proposed by the analyst (completeness 95%, except 90% for the customer ID rule, which makes the dimension threshold 94.2%; validity 99%, uniqueness 99.9%, integrity 100%, consistency 98%, accuracy 95%, coverage 95%) and need agreement with the data owner. Status: Green at or above the threshold, Amber up to 5 points below, Red further below. A score does not stop anything, so errors that would change a result are also tested by 23 pass/fail controls (keys, amounts, dates, excluded rows, joins): if one fails, the run stops before the analysis.

## 3. Results by dimension

| Dimension | Rules | Average pass rate | Status | Lowest-performing rule |
|---|---|---|---|---|
| Completeness | 6 | 93.2% | Amber | Customer ID populated (59.7%) |
| Validity | 7 | 100.0% | Green | none |
| Uniqueness | 3 | 99.9% | Green | E-mail unique per customer (99.7%) |
| Integrity | 5 | 100.0% | Green | none |
| Consistency | 4 | 92.4% | Red | Position labels, one diacritics convention (70.5%) |
| Accuracy | 5 | 78.4% | Red | Customer transaction on or after registration date (49.0%) |
| Coverage (every month has data) | 1 | 100.0% | Green | none |

The index is an average, so read it together with the lowest dimension (accuracy). The index does not measure how recent the data is: the extract ends on 9 October 2022.

## 4. The issues that changed the answer

| Issue | Evidence | What was done |
|---|---|---|
| Decimal comma in amounts (critical) | 393,001 of 787,422 amounts (49.9%) | Imported with the Czech locale |
| Price basis of the amounts unknown (critical, open) | Average transaction value flat while consumer prices rose 24.7% | Both readings reported; question 1 raised |
| Out-of-period transactions after the data period (high) | 4 rows dated 2023–2024 | Excluded and logged |
| Partial last month (high) | October 2022 covered 9 days | Flagged; comparisons limited to 2010–2021 |
| Dates stored as text (high) | All date columns, `dd.mm.yyyy`; an English import would swap day and month | Read with an explicit format; every date checked (section 7) |
| Coordinate columns named in reverse (high) | X held latitude, Y held longitude | Renamed |
| Leavers in the employee table (high) | 198 of 1,730 employees | Kept and flagged; only active headcount counted (13% inflation avoided) |
| Transactions dated before the employee was hired (high) | 400,559 transactions (50.9%) | Analysis kept at store level |
| Unit of the staffing plan unknown (high) | 62 vs 90 operating stores below plan, by headcount vs FTE | Assumed people; question raised |
| Region from a town-name lookup (high) | 9 stores in the wrong region (5.3% of 2021 revenue); their coordinates were correct | Override table, confirmed by a spatial join to the official region boundaries (section 6) |
| Personal data in the customer and employee files (high) | Names, e-mails, birth dates | Left out of the analysis tables; only age bands kept |

The other 17 issues, all medium or low (formats, spelling, trailing spaces, missing values and unclear definitions) are in `Quality_Tracker.xlsx`, sheet Issue log.

### Conditions that were accepted

40.3% of transactions had no customer ID (kept and labelled anonymous), 119 customers had no address, and 32 addresses had no coordinates (31 used by 43 customers, 1 by a warehouse): none of them affected a store-level result.

## 5. What remained open

- Whether the amounts are in current or constant prices: the average transaction value was flat in current prices while consumer prices rose 24.7% (2010–2021; Czech Statistical Office, see `5_Reference/CPI_Source_and_Method.md`), which changes the main finding (E28, critical).
- The unit of the planned headcount (people or FTE) and of the warehouse area.
- Why transactions predated employee hire and customer registration dates, and what the 4 out-of-period transactions were.
- Why 270 customers were registered before age 15 (E25).
- Why transactions fall on public holidays when large stores are closed by law (E26).
- Why there is only about one transaction per store per day (E27).

Section 8 gives the likely explanation for the last four.

## 6. Region check

The source gives each town name one region, but Czech town names repeat, so some addresses received the region of another town with the same name. All coordinates were compared with the official region boundaries (`2_Analysis/python/geo_region_check.py`).

| Checked | Region differs from the boundary | What was done |
|---|---|---|
| 174 operating stores | 9 (5.3% of 2021 revenue) | Corrected (`5_Reference/Region_Corrections.csv`); all 174 then match |
| 21,000 addresses with coordinates | 858 (4.09%) | Boundary region used (`5_Reference/Address_Region_Polygon_Check.csv`) |
| 18,283 customers | 734 (4.01%) live at one of these addresses | Corrected through the address |

The effect was on regional results only: growth in Pardubický changed from −14.7% to −8.0%, and in Plzeňský from −7.3% to −12.8%. Totals and the 29 flagged stores did not change. A first check against neighbouring addresses found nothing, because the neighbours carried the same wrong region: a lookup cannot be tested with data taken from the same lookup.

## 7. Date check

Every date was tested for being a real calendar date (controls C01–C06), because SQLite silently turns 31 February into 3 March. No impossible date was found. Then the dates were compared with each other (T01–T14, `2_Analysis/sql/05_Date_and_Temporal_Checks.sql`):

| Check | Failed | Consequence |
|---|---|---|
| Transaction on or after the employee's hire date | 400,559 of 787,418 (50.9%) | No analysis per employee |
| First transaction on or after the customer's registration | 16,905 of 17,549 customers (96.3%) | No analysis by length of membership |
| Customer aged 15 or more at registration | 270 of 18,283 | Registration dates are not trusted |
| No sales in stores above 200 m² on public holidays when they must close | 2,311 of 3,825 store-days (60.4%) | The dates show no real trading calendar |
| Every operating store trades in every month 2010–2021 | 0 of 25,056 | 2010 and 2021 can be compared |

Three rules follow from this check:

- Ages are completed years, not days ÷ 365.25, which is wrong on and just after a birthday.
- Staffing is compared with revenue on 31 December 2021, the last day of the period. On that date 29 of 29 flagged stores and 43 of 145 other stores were below plan.
- A store without employee records has a missing headcount, not zero.

The closing days are the 7 full days a year in Act No. 223/2016 Coll., from 28 October 2016 to 1 January 2020 (25 days). On 24 December stores close only from noon, so it is not counted: https://www.epravo.cz/top/zakony/sbirka-zakonu/zakon-ze-dne-28-cervna-2016-o-prodejni-dobe-v-maloobchode-a-velkoobchode-21163.html

## 8. Signs that the data is generated

The data is not from a real company. Several patterns also show that it was probably created by a program:

| Pattern | What real trading data would show |
|---|---|
| Amounts are spread evenly from 20 to 5,794, and from 20 to 6,794 with a customer ID: the maximum is exactly 1,000 higher | Many small purchases and few large ones |
| Half of the transactions are dated before the employee was hired, and half before the customer registered | Almost none |
| No difference between weekdays or on public holidays | Clear peaks and closed days |
| 99.7% of the customers of 2010–2012 also bought in 2019–2021 | A visible loss of customers |
| 9.9% of purchases are made in the customer's home region; chance alone gives 9.8% | Most purchases close to home |

What follows: the 17% higher transaction value with a customer ID is a property of the data, not of customers. The figures are calculated correctly, but they show how the analysis works, not how a real market behaves.

## 9. Recommendations for the source system

1. Export dates and numbers in one machine-readable format (ISO dates, decimal point) and document the unit of every measure column.
2. Stamp each extract with its extraction date, so that a partial last period is visible.
3. Validate that an employee is assigned to a transaction only within the employment period, and a customer only after registration.
4. Keep leavers and closed stores in the extract with their dates, and enforce unique e-mails if they are used as identifiers.

## 10. Where the details are

`3_Data_Quality/Quality_Tracker.xlsx` (issue log, rules, validation checks) and `2_Analysis/sql/03_Data_Quality_Checks.sql`.
