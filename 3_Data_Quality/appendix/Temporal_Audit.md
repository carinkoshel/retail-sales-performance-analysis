# Date validation and temporal integrity audit

**Purpose** Check that every date is a real calendar date, and that the dates agree with each other and with business logic.

**Audience** BI lead, data owner, reviewers.

**Status** Controls and audit checks run on the extract (`2_Analysis/sql/05_Date_and_Temporal_Checks.sql`); the control logic is covered by a test (`2_Analysis/tests/test_date_validation.py`).

## 1. The gap that was found

The date rules checked the format (`dd.mm.yyyy`) and the period, not whether the date exists. Two parts of the pipeline would also have hidden an impossible date: SQLite `date()` rolls it forward (`date('2021-02-31')` returns `2021-03-03`), and the Python code parsed with `errors="coerce"`, which turns it into a blank. In both cases a transaction would have moved to the wrong day without a warning.

## 2. Calendar validity (controls C01–C06)

A date passes when it has the right format and equals its own round trip through `date()`, which also covers leap years (29.02.2020 passes, 29.02.2021 fails). A failure blocks the refresh.

| Control | Column | Dates tested | Wrong format | Impossible date |
|---|---|---|---|---|
| C01 | Uctenka.DATUMNAKUPU | 787,422 | 0 | 0 |
| C02 | zamestnanec.DATUMNASTUPU | 1,730 | 0 | 0 |
| C03 | zamestnanec.DATUMODCHODU | 198 | 0 | 0 |
| C04 | zamestnanec.DATUMNAROZENI | 1,730 | 0 | 0 |
| C05 | zakaznik.DATUMNAROZENI | 18,283 | 0 | 0 |
| C06 | zakaznik.DATUMREGISTRACE | 18,283 | 0 | 0 |

The extract contains no impossible date, so this is a control gap and not a data defect. The test builds 6 impossible dates, 4 wrongly formatted dates and 4 valid dates (one a leap day) and confirms the control finds exactly 6 and 4.

## 3. Temporal integrity audit (T01–T14, not scored in the index)

| Check | Tested | Failed | Result |
|---|---|---|---|
| T01 Employee leave date on or after hire date | 198 | 0 | Passed |
| T02 Employee hired on or before the reference date | 1,730 | 0 | Passed |
| T03 Employee age at hire is 16 to 70 completed years (actual range 18–65) | 1,730 | 0 | Passed |
| T04 Transaction on or after the hire date of the employee | 787,418 | 400,559 (50.9%) | **Failed** |
| T05 Transaction on or before the leave date of the employee | 65,033 | 0 | Passed |
| T06 Transaction store equals the store of the employee | 787,418 | 0 | Passed |
| T07 Customer registered on or before the end of the data | 18,283 | 0 | Passed |
| T08 Customer registered at 15 or more completed years of age | 18,283 | 270 (youngest 6.8 years; 578 under 18) | **Failed** |
| T09 First transaction of a customer on or after the registration date | 17,549 | 16,905 (96.3%) | **Failed** |
| T10 Operating store has a transaction in every month 2010–2021 (store × month) | 25,056 | 0 | Passed |
| T10b Operating store trades in all 12 months of 2010 and 2021 (store × year) | 348 | 0 | Passed |
| T11 No transaction on closed public holidays in stores above 200 m² (store × day) | 1,989 | 1,192 (59.9%) | **Failed** |
| T12 Transactions per operating store per day, 2010–2021 | | 0.98 | Information |
| T13 Employees hired before the first recorded leave date (2014-01-17) | | 546 | Information |
| T14 Operating store has at least one employee record | 174 | 0 | Passed |

## 4. What the audit shows

- **Employee and customer dates contradict each other.** Transactions are dated before the employee was hired (50.9%) and, for 96.3% of customers, before the customer registered; the median gap is about six years. No transaction is dated after an employee left. Hire and registration dates therefore cannot be used for tenure, cohort or revenue-per-employee analysis.
- **Registration ages are implausible for 270 customers** (registered before age 15, the youngest at 6.8 years).
- **The base-year comparison is safe:** every operating store trades in every month of the period, so 2010 and 2021 are full years for all stores.
- **Transaction dates show no trading calendar.** On the 13 public holidays tested, stores above 200 m² recorded 1,961 transactions on 1,192 store-days, about 151 per day against 146 on ordinary days; weekdays are flat (index 0.99–1.01). Real stores would show closures and weekday patterns. Whether the area column is the sales area and whether the stores are exempt is unconfirmed, so this is a question for the data owner, not a finding against the stores.
- **Volume is about one transaction per store per day** (0.98), so the extract does not look like complete trading data; levels per store should be read with care, trends and shares less so.
- **No leaver is recorded before 2014-01-17**, 1,477 days after the data begins, so headcount before 2014 is understated (history is survivor-only).

## 5. Ages are completed years

T03, T08 and the customer age bands first used days ÷ 365.25, which is not an exact age and misclassifies people on or just after a birthday: a customer on their 15th birthday (1 March 2008 to 1 March 2023) comes out at 14.998 and would count as under 15. Ages are now completed years from year, month and day (year difference, minus one if the birthday has not yet occurred), in `02_Data_Transformation.sql`, `05_Date_and_Temporal_Checks.sql` and Power Query. A birthday on 29 February is reached on 1 March in a non-leap year (7 customers and 1 employee). The effect on this extract was small: no person crossed the 15, 16, 18 or 70 boundaries, and 4 customers moved to another age band at the reference date; the test covers the day before and the day of each boundary and the leap-day case.

## 6. Staffing on the right date

The staffing comparison used the headcount active on 30 September 2022 against revenue growth for 2010–2021 and revenue per m² for 2021: a snapshot taken after the period, which includes 86 employees hired after 31 December 2021. Headcount compared with period revenue is now taken on the last day of the period (31 December 2021), and the snapshot is kept for the current state only (`Q5`, `Q5b`; parameter `analysis_end_date`).

| Basis | Flagged stores below plan | Other stores below plan | r (headcount, revenue 2021) |
|---|---|---|---|
| 31 Dec 2021 (period-matched, used) | 29 of 29 (gap 144) | 43 of 145 (gap −190) | 0.95 |
| 30 Sep 2022 (current state) | 29 of 29 (gap 140) | 33 of 145 (gap −251) | 0.97 |

The finding survives (all 29 flagged stores below plan) but the contrast with other stores is weaker than the snapshot suggested. An exploratory OLS of store growth on the staffing gap, floor area and baseline (2010) revenue per m² gives a negative gap coefficient (t = −5.7, R² 0.17), whereas controlling on 2021 revenue per m² collapses it (t = −0.8) because 2021 revenue is inside the outcome (`growth = rev21 / rev10 − 1`). Neither regression can establish causality: `hc` on 31 Dec 2021 scales strongly with `rev21` (r = +0.95, creating simultaneity inside `gap`), while baseline `rpm10` shares noisy `rev10` with `growth` (ratio coupling). The plan follows floor area (r = 0.96), so the gap is larger in larger stores. All of this is association.

Two limits remain. The plan has no date, so "below plan" assumes it did not change. And the reconstructed history is not reliable for trends: active headcount is 544 on 1 January 2014 and 1,467 on 31 December 2021, a near tripling while transactions fell 9.5%, and 7 operating stores show nobody active in 2014. Within-store change cannot therefore be used to explain the trajectory.

Missing HR records are no longer treated as zero staff: a store with no employee row is blank (`NULL`/`NaN`) and counted separately, a store with rows but nobody active is zero, and the view `v_store_staffing` carries a three-state `hr_status`. On this extract all 174 operating stores have employee rows, so the old zero-fill changed nothing; it was a latent risk, not an observed error. T14 and a test (`tests/test_date_validation.py`) guard it.

## 7. A flaw in the first version of T10, and its correction

T10 first counted store-years only for stores that had transactions, so a store with no transactions in a month, a year or at all could not fail, and the count was by store, not by store-year. It now builds every store × month and store × year first and counts the empty ones. The test proves the difference: with one store missing a whole year, one missing two months and one with no data, the corrected check finds 158 of 576 store-months and 4 of 8 store-years.

## 8. Sources for T11

Act No. 223/2016 Coll. on retail and wholesale trading hours, in force from 1 October 2016, bans retail sales in stores above 200 m² on selected public holidays: https://www.epravo.cz/top/zakony/sbirka-zakonu/sb/2016/223 ; overview of the days: https://www.businessinfo.cz/cs/clanky/prodejni-doba-v-maloobchode-a-velkoobchode-84594.html ; rules in practice: https://www.podnikatel.cz/clanky/moznost-nakupu-o-statnim-svatku-jaka-pravidla-plati-pro-28-rijna/ . The days tested are 1 January, Easter Monday, 8 May and 28 September in 2017–2019, and 1 January 2020. Years 2020–2021 are otherwise excluded because the ban was suspended during the emergency states. The act lists further days that were not tested.

## 9. Recommendations

1. Keep C01–C06 as a gate in every refresh and run the test after any change to the checks.
2. Keep the questions added to `3_Data_Quality/Data_Owner_Questions.md` (registration dates and ages, store area and holiday trading, completeness of the extract) as documented working assumptions.
3. Compare staffing with a period only on the last day of that period, and report missing HR records as missing, not as zero.
4. Do not use hire dates, registration dates or holiday and weekday patterns for analysis while their meaning is an unconfirmed assumption.
