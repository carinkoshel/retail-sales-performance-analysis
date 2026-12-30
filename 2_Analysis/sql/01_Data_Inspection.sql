-- =====================================================================
-- Retail Sales Performance Analysis
-- Script  : 01_Data_Inspection.sql
-- Purpose : Understand the raw data before any transformation.
-- Input   : raw_* tables (eight of the nine CSV files, loaded as text; dates.csv is not used)
-- Dialect : SQLite; tested on version 3.45
-- =====================================================================

-- Q1 Row counts per source table (baseline for reconciliation)
SELECT 'uctenka' AS source_table, COUNT(*) AS row_count FROM raw_uctenka
UNION ALL SELECT 'zamestnanec', COUNT(*) FROM raw_zamestnanec
UNION ALL SELECT 'zakaznik', COUNT(*) FROM raw_zakaznik
UNION ALL SELECT 'adresa', COUNT(*) FROM raw_adresa
UNION ALL SELECT 'prodejna', COUNT(*) FROM raw_prodejna
UNION ALL SELECT 'sklad', COUNT(*) FROM raw_sklad
UNION ALL SELECT 'sklad_prodejna', COUNT(*) FROM raw_sklad_prodejna
UNION ALL SELECT 'obec_kraj', COUNT(*) FROM raw_obec_kraj;

-- Q2 Formats that need explicit handling on import (decimal comma, text dates)
SELECT SUM(CASE WHEN CASTKA LIKE '%,%' THEN 1 ELSE 0 END)            AS amounts_with_decimal_comma,
       COUNT(*)                                                       AS transactions,
       ROUND(100.0 * SUM(CASE WHEN CASTKA LIKE '%,%' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_with_decimal_comma,
       MIN(LENGTH(DATUMNAKUPU))                                       AS min_date_length,
       MAX(LENGTH(DATUMNAKUPU))                                       AS max_date_length
FROM raw_uctenka;

-- Q3 Time coverage: transactions per year (dates are text dd.mm.yyyy)
SELECT SUBSTR(DATUMNAKUPU, 7, 4) AS year, COUNT(*) AS transactions
FROM raw_uctenka
GROUP BY SUBSTR(DATUMNAKUPU, 7, 4)
ORDER BY year;

-- Q4 Last transactions by month: where does the continuous data end?
SELECT SUBSTR(DATUMNAKUPU, 7, 4) || '-' || SUBSTR(DATUMNAKUPU, 4, 2) AS year_month,
       COUNT(*) AS transactions,
       MAX(SUBSTR(DATUMNAKUPU, 7, 4) || '-' || SUBSTR(DATUMNAKUPU, 4, 2) || '-' || SUBSTR(DATUMNAKUPU, 1, 2)) AS last_date
FROM raw_uctenka
WHERE SUBSTR(DATUMNAKUPU, 7, 4) >= '2022'
GROUP BY 1
ORDER BY 1;

-- Q5 Transactions without a customer ID
SELECT SUM(CASE WHEN TRIM(IDZAKAZNIK) = '' THEN 1 ELSE 0 END) AS anonymous_transactions,
       COUNT(*)                                                AS transactions,
       ROUND(100.0 * SUM(CASE WHEN TRIM(IDZAKAZNIK) = '' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_anonymous
FROM raw_uctenka;

-- Q6 Employee FTE values and leavers
SELECT UVAZEK AS fte_text, COUNT(*) AS employees,
       SUM(CASE WHEN TRIM(DATUMODCHODU) <> '' THEN 1 ELSE 0 END) AS with_leave_date
FROM raw_zamestnanec
GROUP BY UVAZEK
ORDER BY UVAZEK;

-- Q7 Store opening hours and planned headcount range
SELECT OTVIRACIDOBA AS opening_hours, COUNT(*) AS stores,
       MIN(CAST(PLANZAMESTNANCU AS INTEGER)) AS min_plan, MAX(CAST(PLANZAMESTNANCU AS INTEGER)) AS max_plan
FROM raw_prodejna
GROUP BY OTVIRACIDOBA;

-- Q8 Warehouse types
SELECT TYP AS warehouse_type, COUNT(*) AS warehouses FROM raw_sklad GROUP BY TYP;
