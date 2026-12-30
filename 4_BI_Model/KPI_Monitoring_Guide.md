# Proposed KPI monitoring

**Purpose** Propose how the findings could be monitored every month after the analysis.

**Audience** Head of retail, regional managers, BI lead, data owner.

**Status** Proposal: no Power BI report has been built and nothing is running. Baseline values come from the finished analysis (2010–2021).

The finished analysis needs only the HTML dashboard. A Power BI report would make sense for KPIs that must be refreshed regularly. It would use the star schema below: one table of transactions with stores, customers, employees and dates around it. Tables, columns and KPI definitions are in `Data_Catalogue.xlsx`.

![Proposed star schema](Data_Model.png)

## 1. The KPI set

| KPI | Question | Baseline | Target (proposed) |
|---|---|---|---|
| Transactions, year on year | Is the number of transactions recovering? | 57,915 (−1.2%) | ≥ 0% |
| Real average transaction value vs 2010* | Is it keeping pace with prices? | 2,530 (−19.9%) | ≥ −10% |
| Real revenue vs 2010* | How is real revenue performing? | 146.5M (−27.5%) | ≥ −20% |
| Purchases per customer (customers with an ID) | Do regular customers buy as often as before? | 2.28 a year (2.47 in 2010) | ≥ 2.28: stop the fall first |
| Stores flagged for review | How many stores meet the review criteria? | 29 of 174 | ≤ 20 |
| Stores below staffing plan | Is staffing in line with the plan? | 72 of 174 (41.4%) on 31 Dec 2021 | Monitored only: the plan follows floor area, not workload |
| Anonymous transactions | How much is unlinked to a customer? | 40.3% | Monitored only: a benefit of a higher ID share is not shown |
| Data quality index | Can the numbers be trusted? | 94.8% (lowest dimension: accuracy 78.4%) | ≥ 95% |

\* Only if the recorded amounts are in current prices.

The targets are illustrative proposals by the analyst; the KPI owners would agree them before use. The status is green when the target is met, amber when it is missed by at most 10% of the target (2 points for rates), and red otherwise.

## 2. Monthly cycle

Before first use, set the period dates and fix the review thresholds at the baseline values (2,139 per m² and −9.7% growth). If the thresholds were recalculated each time, some stores would always be flagged.

1. Receive the extract with its extraction date and row counts.
2. Load it and run the data quality checks; any failed control stops the refresh. If the quality index falls by more than 2 points, raise it with the data owner.
3. Reconcile row counts and revenue with the source. The difference must equal the documented exclusions (for this extract: 4 rows, 5,554.94).
4. Refresh the report, compare a fixed past period with the known values, and publish.
5. Review the KPIs and record each action with an owner and a date.

Once a year, add the latest published inflation rate (`5_Reference/Data_README.md`).

## 3. Rules

- **Review list:** a store enters when it is at or below both thresholds in two consecutive readings, and leaves after three readings off the flag.
- **Escalation:** a KPI that is red for two readings needs an action plan within 10 working days; after four readings, the head of retail decides what to change.
- **Fair comparison:** flagged stores tend to look better the next year without any action, so reviewed stores are compared with similar stores not yet reviewed.
- **The flag is a screening rule,** not a rating of a store or its manager.
- **Definitions** change in the report and the KPI dictionary together, never silently.

## 4. First steps

Actions 1–5 for the business are in `1_Results/Business_Case.pdf`, page 4. For monitoring:

| Period | Step | Needs |
|---|---|---|
| Days 1–30 | Agree KPIs, targets and owners | Head of retail, BI lead |
| Days 1–30 | Build the report and reconcile it with the SQL totals | A Power BI workspace |
| Days 31–60 | Run the monthly cycle twice and test the escalation | Report owner |
