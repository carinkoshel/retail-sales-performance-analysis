# Questions for the data owner

**Purpose** Confirm the assumptions the analysis relied on.

**Audience** The owner of the retail source data.

**Status** Practice case: the data is not from a real company, so the questions show the step a real project would take. Stakeholder clarification step, documented as a method: 11 questions, each with the working assumption used and the effect if it differs. No answers exist; in an engagement the questions go to the data owner.

Context: nine source files (787,422 rows in the transactions file, of which 4 dated 2023–2024 were excluded, leaving 787,418 transactions; amounts in CZK; continuous data 1 January 2010 to 9 October 2022; last complete month September 2022; comparison period 2010–2021) were analysed to find out why revenue declined. Where information was missing, a working assumption was made and used consistently. The order is by impact.

| # | Question | Why it matters | Assumption used meanwhile |
|---|---|---|---|
| 1 | Are the amounts in current prices, or already in constant prices? The average transaction value was flat (3,159 in 2010; 3,156 in 2021) while consumer prices rose 24.7% (ČSÚ, see `5_Reference/CPI_Source_and_Method.md`, which reports both readings in section 6) | In 2010 prices the average transaction value fell 19.9% and revenue fell 27.5%, instead of 0.1% and 9.6%: it changes the main finding | Current prices; real terms calculated with the CZSO consumer CPI |
| 2 | Is `PLANZAMESTNANCU` (planned employees) expressed in people or in FTE? | The staffing gap depends on it: on 30 Sep 2022, 62 operating stores were below plan by headcount, 90 by FTE (72 by headcount on 31 Dec 2021) | People |
| 3 | Why does the continuous data end on 9 October 2022, and is a more recent extract available? Is the extract complete or a sample (about one transaction per store per day)? | The findings describe the data provided, not the current business; revenue per store may understate real trading | The extract is treated as the full set; September 2022 is the last complete month and comparisons use 2010–2021 |
| 4 | Why are 50.9% of transactions dated before the hire date of the employee on them? | Revenue per employee could not be analysed | Employee IDs on transactions were not reliable over time; analysis at store level |
| 5 | Why are 50.9% of transactions with a customer dated before the customer's registration date, why does the first transaction of 96.3% of customers precede their registration, and why were 270 customers registered before age 15 (578 before 18)? | Customer tenure and loyalty effects could not be analysed; some registrations are implausible by age | Registration dates are not reliable |
| 6 | What are the 4 transactions dated 2023–2024 (store 33, employee 923, document numbers repeated)? | They stretched the date axis to 2024 and add 5,554.94 to revenue | Test rows; excluded |
| 7 | Are transactions without a customer ID expected (no loyalty card) or missing data? | It sizes the customer identification opportunity (40.3% of transactions) | Anonymous transactions |
| 8 | In what unit are store and warehouse areas recorded, is the store area the sales area, and do the stores trade on the public holidays on which stores above 200 m² must be closed (transactions occurred on 1,192 of 1,989 store-days)? | Store warehouses were a median 12 times the store area; holiday trading contradicts the act on trading hours unless stores are exempt | Warehouse tables excluded; holiday pattern not used |
| 9 | Why are employees who left before 2014 missing, and was store 175 ever opened? | Staffing history and the store count depend on it | Staffing compared with 2010–2021 revenue on 2021-12-31 (period-matched), with 2022-09-30 shown as the current-state snapshot; store 175 excluded from rankings |
| 10 | Should store and regional managers see network benchmarks, for example the chain median revenue per m²? | A chain-wide figure discloses information about other stores to a user restricted by row-level security (`4_BI_Model/RLS_Design_and_Testing.md`) | Not shown; the proposed model has no benchmark table |
| 11 | How is the planned headcount set, and which workload data exist: transactions by hour, opening hours by day, service time per transaction, footfall? | The plan tracks floor area (r = 0.96 with area) and not revenue (r = −0.09); whether that is right depends on workload, which the extract does not record (`1_Results/Business_Case.pdf`, action 4) | The plan is evaluated, not changed; no staffing figure is recommended |

Details and evidence for each question: `Quality_Tracker.xlsx`, sheets Issue log and Open questions.
