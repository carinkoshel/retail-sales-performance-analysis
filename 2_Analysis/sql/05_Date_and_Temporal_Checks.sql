-- =====================================================================
-- 05_Date_and_Temporal_Checks.sql
-- Purpose : (A) control that every date is a real calendar date, not only the right format;
--           (B) temporal integrity audit: do the dates agree with each other and with business logic.
-- Input   : raw_* tables and the model views from 02_Data_Transformation.sql
-- Output  : control results (gate: run_sqlite.py stops before the analysis if any date is invalid) and audit results (not scored in the index)
-- Why     : SQLite date() silently rolls an impossible date forward (date('2021-02-31') returns 2021-03-03), and
--           the Python code parses with errors='coerce', which turns an impossible date into a blank. Neither
--           stops a bad date, so the check compares the date with its own round trip.
-- =====================================================================

-- A. Calendar validity controls (C01-C06): format dd.mm.yyyy and a real calendar date (leap years included).
-- A blank date counts as a wrong format, except the leave date (C03), where blank means still employed.
WITH d(ctl, tbl, col, val) AS (
  SELECT 'C01', 'Uctenka',     'DATUMNAKUPU',     DATUMNAKUPU     FROM raw_uctenka
  UNION ALL SELECT 'C02', 'zamestnanec', 'DATUMNASTUPU',    DATUMNASTUPU    FROM raw_zamestnanec
  UNION ALL SELECT 'C03', 'zamestnanec', 'DATUMODCHODU',    DATUMODCHODU    FROM raw_zamestnanec
  UNION ALL SELECT 'C04', 'zamestnanec', 'DATUMNAROZENI',   DATUMNAROZENI   FROM raw_zamestnanec
  UNION ALL SELECT 'C05', 'zakaznik',    'DATUMNAROZENI',   DATUMNAROZENI   FROM raw_zakaznik
  UNION ALL SELECT 'C06', 'zakaznik',    'DATUMREGISTRACE', DATUMREGISTRACE FROM raw_zakaznik)
SELECT ctl, tbl, col,
       SUM(CASE WHEN TRIM(val) <> '' OR ctl <> 'C03' THEN 1 ELSE 0 END) AS tested,
       SUM(CASE WHEN (TRIM(val) <> '' OR ctl <> 'C03') AND val NOT GLOB '[0-3][0-9].[01][0-9].[0-9][0-9][0-9][0-9]' THEN 1 ELSE 0 END) AS format_invalid,
       SUM(CASE WHEN TRIM(val) <> '' AND val GLOB '[0-3][0-9].[01][0-9].[0-9][0-9][0-9][0-9]'
                 AND COALESCE(date(SUBSTR(val, 7, 4) || '-' || SUBSTR(val, 4, 2) || '-' || SUBSTR(val, 1, 2)), '')
                     <> SUBSTR(val, 7, 4) || '-' || SUBSTR(val, 4, 2) || '-' || SUBSTR(val, 1, 2) THEN 1 ELSE 0 END) AS calendar_invalid
FROM d GROUP BY ctl, tbl, col ORDER BY ctl;

-- B. Temporal integrity audit (T01-T14). failed = rows that break the rule. The index is not changed by these checks.
WITH RECURSIVE
     cal(ym) AS (SELECT '2010-01' UNION ALL SELECT STRFTIME('%Y-%m', DATE(ym || '-01', '+1 month')) FROM cal WHERE ym < '2021-12'),
     op AS (SELECT store_id FROM stg_store WHERE is_operating = 1),
     grid AS (SELECT o.store_id, c.ym FROM op o CROSS JOIN cal c),                       -- every operating store x every month, even if it has no data
     act AS (SELECT DISTINCT store_id, STRFTIME('%Y-%m', transaction_date) AS ym FROM fact_transaction),
     base(y) AS (VALUES ('2010'), ('2021')),
     sy AS (SELECT o.store_id, b.y, (SELECT COUNT(*) FROM act a WHERE a.store_id = o.store_id AND SUBSTR(a.ym, 1, 4) = b.y) AS active_months
            FROM op o CROSS JOIN base b),                                                -- every operating store x each base year, 0 months when absent
     hire AS (SELECT employee_id, store_id, hire_date, leave_date FROM stg_employee),
     cust AS (SELECT c.customer_id, c.registration_date, MIN(f.transaction_date) AS first_tx
              FROM stg_customer c JOIN fact_transaction f ON f.customer_id = c.customer_id GROUP BY c.customer_id),
     closed(d) AS (VALUES ('2016-10-28'),('2016-12-25'),('2016-12-26'),('2017-01-01'),('2017-04-17'),('2017-05-08'),('2017-09-28'),
                          ('2017-10-28'),('2017-12-25'),('2017-12-26'),('2018-01-01'),('2018-04-02'),('2018-05-08'),('2018-09-28'),
                          ('2018-10-28'),('2018-12-25'),('2018-12-26'),('2019-01-01'),('2019-04-22'),('2019-05-08'),('2019-09-28'),
                          ('2019-10-28'),('2019-12-25'),('2019-12-26'),('2020-01-01')),   -- the 7 full closing days a year (24 December closes only from noon)
     big AS (SELECT store_id FROM stg_store WHERE area_m2 > 200 AND is_operating = 1)
SELECT 'T01' AS id, 'Employee leave date on or after hire date' AS check_name, COUNT(*) AS tested, SUM(CASE WHEN leave_date < hire_date THEN 1 ELSE 0 END) AS failed FROM hire WHERE leave_date IS NOT NULL
UNION ALL SELECT 'T02', 'Employee hired on or before the reference date', COUNT(*), SUM(CASE WHEN hire_date > (SELECT reference_date FROM v_param) THEN 1 ELSE 0 END) FROM hire
UNION ALL SELECT 'T03', 'Employee age at hire between 16 and 70 (completed years)',  COUNT(*),
       SUM(CASE WHEN (
                     (CAST(SUBSTR(DATUMNASTUPU, 7, 4) AS INTEGER) - CAST(SUBSTR(DATUMNAROZENI, 7, 4) AS INTEGER))
                     - CASE WHEN (CAST(SUBSTR(DATUMNASTUPU, 4, 2) AS INTEGER) * 100 + CAST(SUBSTR(DATUMNASTUPU, 1, 2) AS INTEGER))
                               < (CAST(SUBSTR(DATUMNAROZENI, 4, 2) AS INTEGER) * 100 + CAST(SUBSTR(DATUMNAROZENI, 1, 2) AS INTEGER))
                            THEN 1 ELSE 0 END
                     ) NOT BETWEEN 16 AND 70 THEN 1 ELSE 0 END)
       FROM raw_zamestnanec
UNION ALL SELECT 'T04', 'Transaction date on or after the date the employee was hired', COUNT(*), SUM(CASE WHEN f.transaction_date < e.hire_date THEN 1 ELSE 0 END)
       FROM fact_transaction f JOIN hire e ON e.employee_id = f.employee_id
UNION ALL SELECT 'T05', 'Transaction date on or before the employee leave date', COUNT(*), SUM(CASE WHEN f.transaction_date > e.leave_date THEN 1 ELSE 0 END)
       FROM fact_transaction f JOIN hire e ON e.employee_id = f.employee_id WHERE e.leave_date IS NOT NULL
UNION ALL SELECT 'T06', 'Transaction store equals the store of the employee', COUNT(*), SUM(CASE WHEN f.store_id <> e.store_id THEN 1 ELSE 0 END)
       FROM fact_transaction f JOIN hire e ON e.employee_id = f.employee_id
UNION ALL SELECT 'T07', 'Customer registered on or before the end of the data', COUNT(*), SUM(CASE WHEN registration_date > (SELECT data_end_date FROM v_param) THEN 1 ELSE 0 END) FROM stg_customer
UNION ALL SELECT 'T08', 'Customer registered at age 15 or older (completed years)', COUNT(*),
       SUM(CASE WHEN (
                     (CAST(SUBSTR(DATUMREGISTRACE, 7, 4) AS INTEGER) - CAST(SUBSTR(DATUMNAROZENI, 7, 4) AS INTEGER))
                     - CASE WHEN (CAST(SUBSTR(DATUMREGISTRACE, 4, 2) AS INTEGER) * 100 + CAST(SUBSTR(DATUMREGISTRACE, 1, 2) AS INTEGER))
                               < (CAST(SUBSTR(DATUMNAROZENI, 4, 2) AS INTEGER) * 100 + CAST(SUBSTR(DATUMNAROZENI, 1, 2) AS INTEGER))
                            THEN 1 ELSE 0 END
                     ) < 15 THEN 1 ELSE 0 END)
       FROM raw_zakaznik
UNION ALL SELECT 'T09', 'First transaction of a customer on or after the registration date', COUNT(*), SUM(CASE WHEN first_tx < registration_date THEN 1 ELSE 0 END) FROM cust
UNION ALL SELECT 'T10', 'Operating store has at least one transaction in every month 2010-2021 (store x month)', COUNT(*), SUM(CASE WHEN a.ym IS NULL THEN 1 ELSE 0 END)
       FROM grid g LEFT JOIN act a ON a.store_id = g.store_id AND a.ym = g.ym
UNION ALL SELECT 'T10b', 'Operating store trades in all 12 months of both base years 2010 and 2021 (store x year)', COUNT(*), SUM(CASE WHEN active_months < 12 THEN 1 ELSE 0 END) FROM sy
UNION ALL SELECT 'T14', 'Operating store has at least one employee record (missing HR records are not zero staff)', (SELECT COUNT(*) FROM stg_store WHERE is_operating = 1),
       (SELECT COUNT(*) FROM stg_store s WHERE s.is_operating = 1 AND NOT EXISTS (SELECT 1 FROM stg_employee e WHERE e.store_id = s.store_id))
UNION ALL SELECT 'T11', 'No transaction on a public holiday on which the act on retail trading hours (223/2016 Coll.) closes stores above 200 m² (28 Oct 2016 to 1 Jan 2020, 25 days)',
       (SELECT COUNT(*) FROM big) * (SELECT COUNT(*) FROM closed),
       (SELECT COUNT(*) FROM (SELECT DISTINCT f.store_id, f.transaction_date FROM fact_transaction f JOIN big b ON b.store_id = f.store_id JOIN closed c ON c.d = f.transaction_date));

-- C. Coverage and history (information)
SELECT 'T12' AS id, 'Transactions per operating store per calendar day, 2010-2021' AS check_name,
       ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM stg_store WHERE is_operating = 1) / (julianday('2021-12-31') - julianday('2010-01-01') + 1), 2) AS value
FROM fact_transaction WHERE transaction_date BETWEEN '2010-01-01' AND '2021-12-31'
UNION ALL SELECT 'T13', 'Employees hired before the earliest recorded leave date: no leavers are recorded before it', COUNT(*)
FROM stg_employee WHERE hire_date < (SELECT MIN(leave_date) FROM stg_employee)
UNION ALL SELECT 'T13b', 'Earliest recorded leave date (data starts 2010-01-01), as days since 2010-01-01', CAST(julianday((SELECT MIN(leave_date) FROM stg_employee)) - julianday('2010-01-01') AS INTEGER);
