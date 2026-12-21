-- =====================================================================
-- Retail Sales Performance Analysis
-- Script  : 04_Analytical_Queries.sql
-- Purpose : The analytical line of the project, in SQL:
--           decomposition of the decline -> store level -> diagnostics.
-- Input   : fact_transaction, stg_store, stg_employee, stg_customer (02_Data_Transformation.sql)
-- Basis   : full years 2010-2021, current prices unless stated (Q2b is in 2010 prices); staffing period-matched at 2021-12-31 (Q5) and snapshot on 2022-09-30 (Q5b, Q8)
-- =====================================================================

-- Q1 Yearly trend: transactions, revenue, average transaction value and transactions year on year (2022 is partial)
SELECT year, transactions, ROUND(revenue, 0) AS revenue, ROUND(revenue / transactions, 0) AS average_transaction,
       ROUND(100.0 * (transactions - LAG(transactions) OVER (ORDER BY year)) / LAG(transactions) OVER (ORDER BY year), 1) AS transactions_yoy_pct
FROM (SELECT CAST(STRFTIME('%Y', transaction_date) AS INTEGER) AS year, COUNT(*) AS transactions, SUM(amount) AS revenue
      FROM fact_transaction GROUP BY 1)
ORDER BY year;

-- Q1b Year on year for a period of complete months only: January to the last complete month of the extract (September 2022),
--     compared with the same months of 2021. The whole of 2022 is not comparable because October is partial (see Transactions YoY in DAX).
WITH p AS (SELECT SUBSTR(last_complete_month, 1, 4) || '-01-01' AS d0, DATE(last_complete_month || '-01', '+1 month', '-1 day') AS d1 FROM v_param)
SELECT p.d0 || ' to ' || p.d1 AS period,
       (SELECT COUNT(*) FROM fact_transaction WHERE transaction_date BETWEEN p.d0 AND p.d1) AS transactions,
       (SELECT COUNT(*) FROM fact_transaction WHERE transaction_date BETWEEN DATE(p.d0, '-1 year') AND DATE(p.d1, '-1 year')) AS same_months_previous_year,
       ROUND(100.0 * ((SELECT COUNT(*) FROM fact_transaction WHERE transaction_date BETWEEN p.d0 AND p.d1)
                    / (SELECT COUNT(*) * 1.0 FROM fact_transaction WHERE transaction_date BETWEEN DATE(p.d0, '-1 year') AND DATE(p.d1, '-1 year')) - 1), 1) AS yoy_pct
FROM p;

-- Q2 Decomposition 2010 vs 2021: revenue = transactions x average transaction value
WITH y AS (SELECT CAST(STRFTIME('%Y', transaction_date) AS INTEGER) AS year, COUNT(*) AS transactions, SUM(amount) AS revenue
           FROM fact_transaction WHERE transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY 1)
SELECT ROUND(100.0 * (b.transactions / a.transactions - 1), 2)                              AS transactions_change_pct,
       ROUND(100.0 * ((b.revenue / b.transactions) / (a.revenue / a.transactions) - 1), 2)  AS average_transaction_change_pct,
       ROUND(100.0 * (b.revenue / a.revenue - 1), 2)                                AS revenue_change_pct
FROM (SELECT transactions * 1.0 AS transactions, revenue FROM y WHERE year = 2010) a,
     (SELECT transactions * 1.0 AS transactions, revenue FROM y WHERE year = 2021) b;

-- Q2b Decomposition in 2010 prices: the same decline after removing the rise in the CPI
WITH y AS (SELECT CAST(STRFTIME('%Y', f.transaction_date) AS INTEGER) AS year, COUNT(*) AS transactions, SUM(f.amount) AS revenue
           FROM fact_transaction f WHERE f.transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY 1),
real AS (SELECT y.year, y.transactions, y.revenue, c.cpi_2010,
                y.revenue / (c.cpi_2010 / 100.0) AS real_revenue,
                (y.revenue / y.transactions) / (c.cpi_2010 / 100.0) AS real_average_transaction
         FROM y JOIN ref_cpi c ON c.year = y.year)
SELECT ROUND(100 * (b.cpi_2010 / a.cpi_2010 - 1), 1)                       AS cpi_change_pct,
       ROUND(100.0 * (b.transactions * 1.0 / a.transactions - 1), 1)               AS transactions_change_pct,
       ROUND(100 * (b.revenue / a.revenue - 1), 1)                         AS nominal_revenue_change_pct,
       ROUND(100 * (b.real_revenue / a.real_revenue - 1), 1)               AS real_revenue_change_pct,
       ROUND(100 * (b.real_average_transaction / a.real_average_transaction - 1), 1) AS real_average_transaction_change_pct,
       ROUND(100 * LN(b.transactions * 1.0 / a.transactions) / LN(b.real_revenue / a.real_revenue), 0) AS share_from_fewer_transactions_pct
FROM (SELECT * FROM real WHERE year = 2010) a, (SELECT * FROM real WHERE year = 2021) b;

-- (the view v_store_performance is defined at the end of 02_Data_Transformation.sql, because the integrity gates in 03 use it)

-- Q3 Store performance spread and the review group
SELECT COUNT(*)                                     AS operating_stores,
       ROUND(MIN(rev_per_m2), 0)                    AS min_rev_per_m2,
       ROUND(MAX(rev_per_m2), 0)                    AS max_rev_per_m2,
       ROUND(MAX(rev_per_m2) / MIN(rev_per_m2), 1)  AS spread_times,
       SUM(CASE WHEN growth < 0 THEN 1 ELSE 0 END)  AS stores_below_2010_level,
       SUM(review_flag)                             AS flagged_stores
FROM v_store_performance;

-- Q4 The ten stores with the lowest revenue per m2
SELECT store_name, region, ROUND(area_m2, 0) AS area_m2, ROUND(rev_2021, 0) AS revenue_2021,
       ROUND(rev_per_m2, 0) AS rev_per_m2, ROUND(100 * growth, 1) AS growth_pct, review_flag
FROM v_store_performance ORDER BY rev_per_m2 LIMIT 10;

-- Q5 Staffing, matched to the period: flagged vs other stores, active headcount on the last day of the revenue period (31 Dec 2021).
--    Stores without HR records are NULL and counted separately, not treated as zero. Association only.
SELECT p.review_flag, COUNT(*) AS stores, SUM(CASE WHEN w.active_period_end IS NULL THEN 1 ELSE 0 END) AS stores_without_hr_records,
       SUM(CASE WHEN w.active_period_end < p.planned_headcount THEN 1 ELSE 0 END) AS stores_below_plan,
       SUM(p.planned_headcount - w.active_period_end)                              AS total_gap,
       ROUND(AVG(p.planned_headcount - w.active_period_end), 1)                    AS average_gap
FROM v_store_performance p JOIN v_store_staffing w ON w.store_id = p.store_id
GROUP BY p.review_flag;

-- Q5b Staffing now: the same on the reference date (30 Sep 2022). Current state for the action list, not an explanation of 2010-2021.
SELECT p.review_flag, COUNT(*) AS stores, SUM(CASE WHEN w.active_reference IS NULL THEN 1 ELSE 0 END) AS stores_without_hr_records,
       SUM(CASE WHEN w.active_reference < p.planned_headcount THEN 1 ELSE 0 END) AS stores_below_plan,
       SUM(p.planned_headcount - w.active_reference)                              AS total_gap
FROM v_store_performance p JOIN v_store_staffing w ON w.store_id = p.store_id
GROUP BY p.review_flag;

-- Q5c Headcount history check: total active headcount on three dates, and operating stores with HR rows but nobody active on 2014-01-01
SELECT 'active headcount on 2014-01-01' AS item,
       (SELECT COUNT(*) FROM stg_employee WHERE hire_date <= '2014-01-01' AND (leave_date IS NULL OR leave_date > '2014-01-01')) AS value
UNION ALL SELECT 'active headcount on 2021-12-31', (SELECT COUNT(*) FROM stg_employee WHERE hire_date <= '2021-12-31' AND (leave_date IS NULL OR leave_date > '2021-12-31'))
UNION ALL SELECT 'active headcount on 2022-09-30', (SELECT COUNT(*) FROM stg_employee WHERE is_active = 1)
UNION ALL SELECT 'operating stores with HR rows and nobody active on 2014-01-01',
       (SELECT COUNT(*) FROM stg_store s WHERE s.is_operating = 1 AND EXISTS (SELECT 1 FROM stg_employee e WHERE e.store_id = s.store_id)
          AND NOT EXISTS (SELECT 1 FROM stg_employee e WHERE e.store_id = s.store_id AND e.hire_date <= '2014-01-01' AND (e.leave_date IS NULL OR e.leave_date > '2014-01-01')));

-- Q6 Regions: revenue per store 2021 and growth 2010-2021
SELECT region, COUNT(*) AS stores, ROUND(SUM(rev_2021) / COUNT(*), 0) AS revenue_per_store_2021,
       ROUND(100 * (SUM(rev_2021) / SUM(rev_2010) - 1), 1) AS growth_pct
FROM v_store_performance GROUP BY region ORDER BY revenue_per_store_2021 DESC;

-- Q7 Customers: transactions with and without a customer ID, 2010-2021 (selection bias possible)
SELECT CASE has_customer WHEN 1 THEN 'with customer ID' ELSE 'anonymous' END AS transaction_type,
       COUNT(*) AS transactions, ROUND(SUM(amount) / COUNT(*), 0) AS average_transaction,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM fact_transaction WHERE transaction_date BETWEEN '2010-01-01' AND '2021-12-31'
GROUP BY has_customer;

-- Q7b Customers by year (2010-2021, real 2010 prices): check whether anonymous share shifted across years or biased the pooled uplift
WITH y AS (
  SELECT CAST(STRFTIME('%Y', f.transaction_date) AS INTEGER) AS year,
         f.has_customer,
         COUNT(*) AS tx,
         SUM(f.amount) / (c.cpi_2010 / 100.0) AS real_rev
  FROM fact_transaction f
  JOIN ref_cpi c ON c.year = CAST(STRFTIME('%Y', f.transaction_date) AS INTEGER)
  WHERE f.transaction_date BETWEEN '2010-01-01' AND '2021-12-31'
  GROUP BY 1, 2
)
SELECT year,
       SUM(CASE WHEN has_customer = 0 THEN tx ELSE 0 END) AS anonymous_tx,
       SUM(tx) AS total_tx,
       ROUND(100.0 * SUM(CASE WHEN has_customer = 0 THEN tx ELSE 0 END) / SUM(tx), 1) AS anonymous_share_pct,
       ROUND(SUM(CASE WHEN has_customer = 1 THEN real_rev ELSE 0 END) / SUM(CASE WHEN has_customer = 1 THEN tx ELSE 0 END), 0) AS real_atv_with_id,
       ROUND(SUM(CASE WHEN has_customer = 0 THEN real_rev ELSE 0 END) / SUM(CASE WHEN has_customer = 0 THEN tx ELSE 0 END), 0) AS real_atv_anonymous,
       ROUND(100.0 * ((SUM(CASE WHEN has_customer = 1 THEN real_rev ELSE 0 END) / SUM(CASE WHEN has_customer = 1 THEN tx ELSE 0 END))
                    / (SUM(CASE WHEN has_customer = 0 THEN real_rev ELSE 0 END) / SUM(CASE WHEN has_customer = 0 THEN tx ELSE 0 END)) - 1), 1) AS real_uplift_pct
FROM y
GROUP BY year
ORDER BY year;

-- Q8 Staffing snapshot on the reference date (174 operating stores; store 175 never opened and excluded from plan total)
SELECT (SELECT SUM(planned_headcount) FROM stg_store WHERE is_operating = 1) AS planned_headcount,
       (SELECT COUNT(*) FROM stg_employee WHERE is_active = 1)              AS active_headcount,
       (SELECT ROUND(SUM(fte), 1) FROM stg_employee WHERE is_active = 1)    AS active_fte,
       (SELECT COUNT(*) FROM stg_employee)                                  AS employees_in_file,
       (SELECT ROUND(SUM(fte), 1) FROM stg_employee)                        AS fte_in_file;

-- Q9 Reconciliation figures for the Power BI model
SELECT COUNT(*) AS transactions_in_model, ROUND(SUM(amount), 2) AS revenue_in_model FROM fact_transaction;

-- ---------------------------------------------------------------------
-- Drivers considered: tests of alternative explanations (see Hypotheses in Analysis_Evidence.xlsx)
-- ---------------------------------------------------------------------

-- Q10 Seasonality: revenue index by calendar month, 2010-2021 (raw monthly total and per calendar day; 1.00 = average month)
-- The per-day index divides by the number of calendar days of that month in the period (dim_date), so February (28/29 days) is not understated.
WITH m AS (
  SELECT CAST(STRFTIME('%m', f.transaction_date) AS INTEGER) AS month, SUM(f.amount) AS rev
  FROM fact_transaction f WHERE f.transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY 1),
dd AS (
  SELECT month, COUNT(*) AS cal_days FROM dim_date WHERE date_key BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY month)
SELECT m.month,
       ROUND(m.rev / AVG(m.rev) OVER (), 2) AS revenue_index,
       ROUND((m.rev / dd.cal_days) / AVG(m.rev / dd.cal_days) OVER (), 2) AS daily_revenue_index
FROM m JOIN dd ON dd.month = m.month
ORDER BY m.month;

-- Q11 Weekday pattern: revenue index by weekday, 2010-2021 (0 = Sunday)
SELECT CAST(STRFTIME('%w', transaction_date) AS INTEGER) AS weekday, ROUND(SUM(amount) / AVG(SUM(amount)) OVER (), 2) AS revenue_index
FROM fact_transaction WHERE transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY 1 ORDER BY 1;

-- Q12 Opening hours: do longer-opening stores perform differently?
SELECT s.opening_hours, COUNT(*) AS stores, ROUND(AVG(p.rev_2021), 0) AS avg_revenue_2021,
       ROUND(100 * AVG(p.growth), 1) AS avg_growth_pct, ROUND(100.0 * SUM(p.review_flag) / COUNT(*), 1) AS review_flag_rate_pct
FROM v_store_performance p JOIN stg_store s ON s.store_id = p.store_id GROUP BY s.opening_hours ORDER BY 1;

-- Q13 Customer segments: average transaction value by age band and by gender (transactions with a customer ID, 2010-2021)
SELECT c.age_band AS segment, COUNT(*) AS transactions, ROUND(SUM(f.amount) / COUNT(*), 0) AS average_transaction
FROM fact_transaction f JOIN stg_customer c ON c.customer_id = f.customer_id
WHERE f.transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY c.age_band
UNION ALL
SELECT c.gender, COUNT(*), ROUND(SUM(f.amount) / COUNT(*), 0)
FROM fact_transaction f JOIN stg_customer c ON c.customer_id = f.customer_id
WHERE f.transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY c.gender;

-- Q14 Catchment: share of customer transactions made in the customer's home region (2010-2021 full years)
SELECT ROUND(100.0 * SUM(CASE WHEN c.region = s.region THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_in_home_region, COUNT(*) AS transactions
FROM fact_transaction f JOIN stg_customer c ON c.customer_id = f.customer_id JOIN stg_store s ON s.store_id = f.store_id
WHERE c.region <> 'Unknown' AND f.transaction_date BETWEEN '2010-01-01' AND '2021-12-31';

-- Q15 Opportunity size: the 29 flagged stores' 2021 revenue if they closed part of the gap to the chain's median
-- revenue per m2. Scenario only, not a forecast: it assumes the gap is closable and says nothing about why it
-- exists (staffing is an association, not a cause - see H6/H7 in Analysis_Evidence.xlsx, sheet Hypotheses).
-- low = a quarter of the gap closed, base = half, high = the full gap closed (all three are assumptions, not estimates
-- fit to data). Affected population: the 29 flagged stores only, at their own area_m2 (not the whole chain).
-- Read as an upper bound, not an expectation: revenue per m2 largely mirrors store area (log r = -0.77), so most of the
-- gap is a size effect. On the source data: 21.8M full gap; 5.4M / 10.9M / 21.8M for the three scenarios.
WITH flagged AS (
  SELECT store_id, area_m2, rev_2021, rev_per_m2 FROM v_store_performance WHERE review_flag = 1),
median_rpm AS (
  SELECT AVG(rev_per_m2) AS m
  FROM (SELECT rev_per_m2, ROW_NUMBER() OVER (ORDER BY rev_per_m2) AS rn, COUNT(*) OVER () AS n
        FROM v_store_performance)
  WHERE rn IN ((n + 1) / 2, (n + 2) / 2))
SELECT COUNT(*) AS flagged_stores,
       ROUND(SUM(f.rev_2021), 0) AS flagged_current_revenue_2021,
       ROUND(SUM(CASE WHEN (SELECT m FROM median_rpm) > f.rev_per_m2 THEN (SELECT m FROM median_rpm) - f.rev_per_m2 ELSE 0 END * f.area_m2), 0) AS full_gap_to_chain_median,
       ROUND(0.25 * SUM(CASE WHEN (SELECT m FROM median_rpm) > f.rev_per_m2 THEN (SELECT m FROM median_rpm) - f.rev_per_m2 ELSE 0 END * f.area_m2), 0) AS low_quarter_gap_closed,
       ROUND(0.50 * SUM(CASE WHEN (SELECT m FROM median_rpm) > f.rev_per_m2 THEN (SELECT m FROM median_rpm) - f.rev_per_m2 ELSE 0 END * f.area_m2), 0) AS base_half_gap_closed,
       ROUND(1.00 * SUM(CASE WHEN (SELECT m FROM median_rpm) > f.rev_per_m2 THEN (SELECT m FROM median_rpm) - f.rev_per_m2 ELSE 0 END * f.area_m2), 0) AS high_full_gap_closed
FROM flagged f;
