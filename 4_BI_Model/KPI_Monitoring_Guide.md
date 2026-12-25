# KPI monitoring and roadmap

**Purpose** Define how the findings are monitored after the analysis, and schedule the next steps (section 6).

**Audience** Head of retail, regional managers, BI lead, data owner.

**Status** Designed, not running. Baseline values are real (2010–2021 analysis); targets are proposals to be agreed.

## 1. Proposed report pages

| Page | Content |
|---|---|
| Scorecard | Eight KPIs with first reading (baseline), proposed target, status, trend and owner |
| Priority Review List | The 29 stores meeting the review criteria (nine with the lowest revenue per m² shown), entry and exit rules, and a review record per store |
| Data health | Data quality index, checks, and a refresh and reconciliation log |
| Cadence and owners | Weekly, monthly, quarterly and annual routines, roles (RACI) and escalation |

## 2. The KPI set

| KPI | Question | Baseline | Target (proposed) |
|---|---|---|---|
| Transactions, year on year | Is the number of transactions recovering? | 57,915 (−1.2%) | ≥ 0% |
| Real average transaction value vs 2010 (if the amounts are in current prices) | Is it keeping pace with prices? | 2,530 (−19.9%) | ≥ −10% |
| Real revenue vs 2010 (if the amounts are in current prices) | How is real revenue performing? | 146.5M (−27.5%) | ≥ −20% |
| Purchases per customer (customers with an ID) | Do regular customers buy as often as before? | 2.28 a year (2.47 in 2010) | ≥ 2.28: stop the fall first |
| Stores flagged for review | How many stores meet the review criteria, measured against the baseline thresholds (2,139 per m², −9.7%)? | 29 of 174 | ≤ 20. The thresholds stay fixed: if they were recalculated each time, some stores would always be flagged |
| Stores below staffing plan | Is staffing in line with the plan? | 72 of 174 (41.4%) on 31 Dec 2021 (period-matched; 62 / 35.6% on 30 Sep 2022) | Monitored, no target: the plan follows floor area, so a target would wait for the workload review (action 4) |
| Anonymous transactions | How much is unlinked to a customer? | 40.3% | Monitored, no target: a benefit of a higher ID share is not shown |
| Data quality index | Can the numbers be trusted? | 94.8% (lowest dimension: accuracy 78.4%) | ≥ 95% |

Status rule: Green meets the target; Amber misses by at most 10% of the target (2 points for rates); Red misses by more. Every target in this table is an illustrative proposal by the analyst, not an approved business target; the owners agree them before use. Set them from the baseline, the gap to the best quartile and what is feasible, and review them once a year. Definitions: `4_BI_Model/DAX_Measures.md` and `4_BI_Model/Data_Catalogue.xlsx`.

## 3. Monthly cycle (runbook)

1. Receive the extract with its extraction date and row counts (in this case study: the provided files plus public sources).
2. Load it with explicit settings (`2_Analysis/run_sqlite.py` or `4_BI_Model/Power_Query_Import.m`); raw tables stay untouched.
3. Run `2_Analysis/sql/03_Data_Quality_Checks.sql` and `2_Analysis/sql/05_Date_and_Temporal_Checks.sql`; any impossible or wrongly formatted date (controls C01–C06) blocks the refresh. If the data quality index falls by more than 2 points, or any integrity rule is below 100%, stop and raise it with the data owner.
4. Reconcile row counts and revenue with the source; accept the refresh only if the difference is 0.
5. Refresh the model and compare a fixed past period with the expected values (`DAX_Measures.md`, section 4).
6. Once a year, add the latest published annual inflation to the CPI (`5_Reference/CPI_Source_and_Method.md`).
7. Publish; update the scorecard, apply the Priority Review List entry and exit rules, and add a line to the refresh log.
8. Hold the review; record each action with an owner and a date; archive the definitions and the data version used.

## 4. Alert and escalation rules (proposed)

- A store enters the Priority Review List when revenue per m² is at or below the bottom-quartile threshold (2,139 at baseline) and growth is at or below the median (−9.7%) in two consecutive readings; it leaves after three readings off the flag.
- No staffing alert on the plan alone: the plan follows floor area, so a store's gap is reviewed against workload once workload data exist (action 4). Watch a store whose anonymous transactions exceed 45% (an illustrative threshold).
- A KPI red for two consecutive readings needs an action plan within 10 working days; red for four readings goes to the head of retail, who decides whether to change the target, the action or the owner.

## 5. Technical guidance

- **Automate the checks:** schedule the 32 rules, including the geodata rules (region confirmed by coordinates, distance to the town centre) and store each run with its date, so the data quality trend is a KPI in its own right.
- **One place for definitions:** keep them in the KPI dictionary, version them, and change the model, the dashboard and the dictionary together.
- **Code in version control:** SQL, DAX and the Power Query code in Git (Power BI project format); separate development, test and production workspaces.
- **Security:** keep the `UserAccess` table current, review it quarterly, and repeat tests T1–T12 after any change (`4_BI_Model/RLS_Design_and_Testing.md`).
- **Data contract with the owner:** dates in ISO format, decimal point, units documented, extraction date stamped, leavers and closed stores kept with their dates.
- **Staffing dates:** measure staffing on an explicit date (the period end for comparison with period revenue, the reference date for the current gap) and keep a missing HR record blank, never zero.
- **Alerts:** data-driven alerts in the Power BI Service for the status changes that matter, sent to the KPI owner.

## 6. Roadmap

The business actions 1–5 are defined in `1_Results/Business_Case.pdf` (page 4) and the dashboard; this roadmap schedules them together with the monitoring work. Each item appears once.

| Period | Item | Why | Needs |
|---|---|---|---|
| Days 1–14 | Action 1: confirm the price basis | It decides whether the headline is −9.6% or −27.5% | `3_Data_Quality/Data_Owner_Questions.md`, question 1 |
| Days 1–30 | Agree KPIs, targets and owners; first scorecard | Targets in section 2 are proposals | Head of retail, BI lead |
| Days 1–30 | Build the proposed Power BI monitoring report and reconcile it with the SQL totals | Recurring use needs a refreshable report; the HTML dashboard is a one-time demonstration | A workspace; `4_BI_Model/README.md` |
| Days 1–60 | Action 2: review the 29 flagged stores, 20 first | They are low on both level and growth, so they are a place to start; their 29% of the decline is about what the rule itself produces | Regional managers, a checklist |
| Days 1–60 | Action 3: find out why regular customers buy less often | 71% of the decline is outside the flagged stores | Purchase history per customer; a customer survey |
| Days 31–60 | Run the monthly cycle twice and test the escalation path | Proves the runbook (sections 3–4) | Report owner |
| Days 31–60 | Run the row-level security tests T1–T12 | Access must be proven before wider rollout | Power BI Service |
| Days 30–90 | Action 4: check the staffing plan against workload | The plan follows area, not revenue or transactions; whether it should is untested | Workload data: transactions, opening hours, format, service time, footfall (questions 2 and 11) |
| Days 60–90 | Action 5: explain the average transaction value, only if action 1 confirms current prices | About 69% of the real decline would then be unexplained | Item-level price and mix data; not in this extract |
| Later | Customer identification experiment (section 7) | The +17% is probably selection bias, so it does not justify an investment now | Test and matched control stores, 8–12 weeks |
| Later | Monthly instead of yearly readings; public data on competitors and local income | Timing, seasonality and differences between stores | Transactions data; public statistics |

## 7. Designing the customer identification experiment

1. **Unit and groups:** the store. Choose test stores and matched controls (same region, similar revenue per m² and growth before the test).
2. **Baseline:** at least 12 months of history before the start; one fixed start date.
3. **Run:** 8 to 12 weeks, with no other change in the test and control stores.
4. **Measures:** primary: real average transaction value and share of transactions with a customer ID; guardrails: number of transactions and queue time.
5. **Analysis:** difference in differences (test minus control, after minus before).
6. **Sample size:** calculate it from the month-to-month variation of the average transaction value per store (a query on `fact_transaction`), not from a rule of thumb.
7. **Decision rule:** written before the start. Watch for contamination between neighbouring stores and for customers choosing to identify themselves.

## 8. Pitfalls

- Comparing amounts across years without the price adjustment.
- Changing a definition silently; treating a correlation as a cause.
- Using the review flag as a rating of managers: it is a screening rule, not a conclusion.
- Reading a recovery of the flagged stores as the effect of a review. Stores picked after a weak year tend to look better the next year without any action, so compare reviewed stores with similar flagged stores that have not been reviewed yet, on averages of several years.
- Treating proposed targets as facts, or leaving an assumption undocumented.
- Treating absolute `Revenue per m²` (`527–11,058`) as full physical store turnover without confirming sample coverage (`0.98` transactions/store/day in this extract).
- Computing ages by dividing day differences by `365.25`; use completed calendar years so `29 Feb` birthdays increment on `1 Mar` in non-leap years.
