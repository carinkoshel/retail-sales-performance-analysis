-- =====================================================================
-- Retail Sales Performance Analysis
-- Script  : 02_Data_Transformation.sql
-- Purpose : Build the cleaned staging views and the star schema
--           (one fact table, dimension and reference views). Nothing is deleted:
--           raw_* tables stay untouched; exclusions are explicit rules.
-- Input   : raw_* tables
-- Output  : v_param, ref_cpi, ref_town (table), stg_address, ref_region_override, stg_store, stg_employee, stg_customer,
--           dim_date, fact_transaction (indexed table), v_store_staffing, v_store_performance
-- Rules   : see the comments at each view. Reference date 2022-09-30;
--           the continuous data ends on 2022-10-09.
-- Dialect : SQLite
-- =====================================================================

CREATE INDEX IF NOT EXISTS ix_u_store    ON raw_uctenka(IDPRODEJNA);
CREATE INDEX IF NOT EXISTS ix_u_customer ON raw_uctenka(IDZAKAZNIK);
CREATE INDEX IF NOT EXISTS ix_u_employee ON raw_uctenka(IDZAMESTNANEC);
CREATE INDEX IF NOT EXISTS ix_e_store    ON raw_zamestnanec(IDPRODEJNA);

-- Parameters used by the views. A new period also needs the calendar (dim_date), the base years in v_store_performance
-- and the month grid in script 05. Gate I12 stops the run if rows fall outside the period without being documented here.
DROP VIEW IF EXISTS v_param;
CREATE VIEW v_param AS
SELECT '2022-09-30' AS reference_date,       -- current-state snapshot (staffing now, age bands)
       '2021-12-31' AS analysis_end_date,    -- last day of the revenue period: staffing compared with 2010-2021 revenue is taken on this date
       '2022-10-09' AS data_end_date,        -- last date of the continuous series
       '2010-01'    AS first_month,          -- first month of the extract
       '2022-09'    AS last_complete_month,  -- last complete month of the extract
       4            AS excluded_rows,        -- documented rows outside the period: 4 transactions dated 2023-2024 (issue E03)
       '2026-11-14' AS reporting_date;       -- date of the monitoring cycle: set at every refresh (used for freshness only)

-- Price deflator: average annual consumer price inflation (percent), Czech Statistical Office (CZSO/ČSÚ):
-- https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38-  (accessed 2026-11-14); cross-checked with
-- OECD MEI via FRED CPALTT01CZA657N. Method and justification: 5_Reference/CPI_Source_and_Method.md
-- cpi_2010 = cumulative CPI, 2010 = 100; real amounts = nominal amount / cpi_2010 * 100 (2010 prices).
DROP VIEW IF EXISTS ref_cpi;
CREATE VIEW ref_cpi AS
WITH r(year, inflation_pct) AS (
  VALUES (2010, 0.0), (2011, 1.9), (2012, 3.3), (2013, 1.4), (2014, 0.4), (2015, 0.3),
         (2016, 0.7), (2017, 2.5), (2018, 2.1), (2019, 2.8), (2020, 3.2), (2021, 3.8))
SELECT year, inflation_pct,
       100.0 * EXP(SUM(LN(1 + inflation_pct / 100.0)) OVER (ORDER BY year)) AS cpi_2010   -- LN/EXP: SQLite math functions
FROM r;

-- Address with region. Town names are matched case-insensitively because
-- 'Františkovy Lázně' (address) and 'Františkovy lázně' (region table) differ by one capital.
-- Deduplicating ObecKraj on LOWER(TRIM(Mesto)) prevents silent join multiplication if town names collide.
-- The region of an address is the region of the official boundaries where the spatial join (python/geo_region_check.py) found
-- a different one; the lookup region stays in region_lookup. The table is empty when the file is missing.
CREATE TABLE IF NOT EXISTS raw_address_region_polygon (address_id TEXT, town TEXT, region_lookup TEXT, region_polygon TEXT);
DROP TABLE IF EXISTS ref_address_region;
CREATE TABLE ref_address_region AS
SELECT address_id, MAX(region_polygon) AS region_polygon FROM raw_address_region_polygon GROUP BY address_id;
CREATE UNIQUE INDEX ix_ref_address_region ON ref_address_region (address_id);
-- Materialised and indexed: as a view the window function was re-evaluated for every probe and the pipeline did not finish.
DROP TABLE IF EXISTS ref_town;
CREATE TABLE ref_town AS
SELECT town_key, Okres, Kraj FROM (
  SELECT LOWER(TRIM(Mesto)) AS town_key, Okres, Kraj,
         ROW_NUMBER() OVER (PARTITION BY LOWER(TRIM(Mesto)) ORDER BY Mesto, Kraj) AS rn
  FROM raw_obec_kraj) WHERE rn = 1;
CREATE UNIQUE INDEX ix_ref_town ON ref_town (town_key);

DROP VIEW IF EXISTS stg_address;
CREATE VIEW stg_address AS
SELECT a.IDADRESA                                  AS address_id,
       TRIM(a.ULICE)                               AS street,        -- trailing spaces removed
       a.CISLOPOPISNE                              AS house_number,
       TRIM(a.MESTO)                               AS town,
       NULLIF(TRIM(a.PSC), '')                     AS postal_code,
       CAST(REPLACE(NULLIF(TRIM(a.SOURADNICEX), ''), ',', '.') AS REAL) AS latitude,   -- the source names latitude X
       CAST(REPLACE(NULLIF(TRIM(a.SOURADNICEY), ''), ',', '.') AS REAL) AS longitude,  -- and longitude Y
       ok.Okres                                    AS district,
       COALESCE(pg.region_polygon,
                REPLACE(REPLACE(REPLACE(ok.Kraj, ' kraj', ''), 'Hlavní město Praha', 'Praha'), 'Kraj Vysočina', 'Vysočina')) AS region,
       REPLACE(REPLACE(REPLACE(ok.Kraj, ' kraj', ''), 'Hlavní město Praha', 'Praha'), 'Kraj Vysočina', 'Vysočina') AS region_lookup
FROM raw_adresa a
LEFT JOIN ref_town ok ON LOWER(TRIM(a.MESTO)) = ok.town_key
LEFT JOIN ref_address_region pg ON pg.address_id = a.IDADRESA;

-- Region corrections for stores. The ObecKraj lookup holds one row per town name, but Czech town names repeat across
-- regions, so nine stores received the region of a different town with the same name. The coordinates of these stores
-- lie within 3 km of the real town. Evidence and list: 5_Reference/Region_Corrections.csv, 3_Data_Quality/Data_Quality_Report.md (section 6).
-- The spatial join to the official region boundaries confirms these nine and is applied to all addresses above.
DROP VIEW IF EXISTS ref_region_override;
CREATE VIEW ref_region_override AS
SELECT column1 AS store_id, column2 AS region_corrected FROM (VALUES
  (70,'Jihomoravský'),
  (51,'Středočeský'),
  (52,'Středočeský'),
  (140,'Plzeňský'),
  (59,'Jihomoravský'),
  (71,'Olomoucký'),
  (18,'Královéhradecký'),
  (130,'Středočeský'),
  (36,'Pardubický'));

-- Store dimension: store + address + region in one flat table
DROP VIEW IF EXISTS stg_store;
CREATE VIEW stg_store AS
SELECT p.IDPRODEJNA                                AS store_id,
       TRIM(p.NAZEV)                               AS store_name,
       CAST(p.PLOCHA AS REAL)                      AS area_m2,           -- unit assumed square metres
       p.OTVIRACIDOBA                              AS opening_hours,
       CAST(p.PLANZAMESTNANCU AS INTEGER)          AS planned_headcount, -- unit assumed people
       ad.street, ad.house_number, ad.town, ad.postal_code, ad.latitude, ad.longitude, ad.district,
       COALESCE(o.region_corrected, ad.region)     AS region,            -- corrected by coordinates where the lookup was wrong
       ad.region_lookup                            AS region_lookup,     -- region from the town-name lookup
       CASE WHEN o.store_id IS NULL AND ad.region IS ad.region_lookup THEN 'lookup' ELSE 'coordinates' END AS region_source,
       CASE WHEN EXISTS (SELECT 1 FROM raw_uctenka u WHERE u.IDPRODEJNA = p.IDPRODEJNA) THEN 1 ELSE 0 END AS is_operating
FROM raw_prodejna p
LEFT JOIN stg_address ad ON ad.address_id = p.IDADRESA
LEFT JOIN (SELECT store_id, MAX(region_corrected) AS region_corrected FROM ref_region_override GROUP BY store_id) o ON o.store_id = p.IDPRODEJNA;

-- Employee dimension: no names or birth dates (data minimisation)
DROP VIEW IF EXISTS stg_employee;
CREATE VIEW stg_employee AS
SELECT e.IDZAMESTNANEC                             AS employee_id,
       e.IDPRODEJNA                                AS store_id,
       CASE WHEN e.POZICE = 'pokladni' THEN 'pokladní' ELSE e.POZICE END AS position,   -- one diacritics convention
       CAST(REPLACE(e.UVAZEK, ',', '.') AS REAL)   AS fte,
       SUBSTR(e.DATUMNASTUPU, 7, 4) || '-' || SUBSTR(e.DATUMNASTUPU, 4, 2) || '-' || SUBSTR(e.DATUMNASTUPU, 1, 2) AS hire_date,
       CASE WHEN TRIM(e.DATUMODCHODU) = '' THEN NULL
            ELSE SUBSTR(e.DATUMODCHODU, 7, 4) || '-' || SUBSTR(e.DATUMODCHODU, 4, 2) || '-' || SUBSTR(e.DATUMODCHODU, 1, 2) END AS leave_date,
       -- active on the reference date: hired on or before it and not yet left
       CASE WHEN SUBSTR(e.DATUMNASTUPU, 7, 4) || '-' || SUBSTR(e.DATUMNASTUPU, 4, 2) || '-' || SUBSTR(e.DATUMNASTUPU, 1, 2) <= (SELECT reference_date FROM v_param)
             AND (TRIM(e.DATUMODCHODU) = ''
                  OR SUBSTR(e.DATUMODCHODU, 7, 4) || '-' || SUBSTR(e.DATUMODCHODU, 4, 2) || '-' || SUBSTR(e.DATUMODCHODU, 1, 2) > (SELECT reference_date FROM v_param))
            THEN 1 ELSE 0 END AS is_active
FROM raw_zamestnanec e;

-- Customer dimension: age band in exact completed calendar years on reference_date (29 Feb -> 1 Mar in non-leap years); no names or e-mails
DROP VIEW IF EXISTS stg_customer;
CREATE VIEW stg_customer AS
SELECT c.IDZAKAZNIK                                AS customer_id,
       c.POHLAVI                                   AS gender,
       CASE
         WHEN age_years < 25 THEN '<25' WHEN age_years < 35 THEN '25-34' WHEN age_years < 45 THEN '35-44'
         WHEN age_years < 55 THEN '45-54' WHEN age_years < 65 THEN '55-64' ELSE '65+' END AS age_band,
       SUBSTR(c.DATUMREGISTRACE, 7, 4) || '-' || SUBSTR(c.DATUMREGISTRACE, 4, 2) || '-' || SUBSTR(c.DATUMREGISTRACE, 1, 2) AS registration_date,
       COALESCE(ad.region, 'Unknown')              AS region
FROM (SELECT *,
             (CAST(SUBSTR(p.reference_date, 1, 4) AS INTEGER) - CAST(SUBSTR(DATUMNAROZENI, 7, 4) AS INTEGER))
             - CASE WHEN (CAST(SUBSTR(p.reference_date, 6, 2) AS INTEGER) * 100 + CAST(SUBSTR(p.reference_date, 9, 2) AS INTEGER))
                       < (CAST(SUBSTR(DATUMNAROZENI, 4, 2) AS INTEGER) * 100 + CAST(SUBSTR(DATUMNAROZENI, 1, 2) AS INTEGER))
                    THEN 1 ELSE 0 END AS age_years
      FROM raw_zakaznik CROSS JOIN v_param p) c
LEFT JOIN stg_address ad ON ad.address_id = NULLIF(TRIM(c.IDADRESA), '');

-- Calendar dimension (2010-01-01 to 2022-12-31)
DROP VIEW IF EXISTS dim_date;
CREATE VIEW dim_date AS
WITH RECURSIVE d(date_key) AS (
  SELECT '2010-01-01' UNION ALL SELECT DATE(date_key, '+1 day') FROM d WHERE date_key < '2022-12-31')
SELECT date_key                                     AS date_key,
       CAST(STRFTIME('%Y', date_key) AS INTEGER)    AS year,
       CAST(STRFTIME('%m', date_key) AS INTEGER)    AS month,
       CASE WHEN STRFTIME('%Y-%m', date_key) <= '2022-09' THEN 1 ELSE 0 END AS is_complete_month  -- October 2022 covers 9 days
FROM d;

-- Fact table: one row per transaction. The 4 transactions dated after the data period are excluded.
-- Materialised and indexed (a view over the 787k-row raw table made the temporal audit run for more than 25 minutes).
DROP TABLE IF EXISTS fact_transaction;
CREATE TABLE fact_transaction AS
SELECT transaction_id, store_id, employee_id, customer_id, transaction_date, amount, document_number,
       CASE WHEN customer_id IS NULL THEN 0 ELSE 1 END AS has_customer
FROM (SELECT u.IDUCTENKA                           AS transaction_id,
             u.IDPRODEJNA                          AS store_id,
             u.IDZAMESTNANEC                       AS employee_id,
             NULLIF(TRIM(u.IDZAKAZNIK), '')        AS customer_id,
             SUBSTR(u.DATUMNAKUPU, 7, 4) || '-' || SUBSTR(u.DATUMNAKUPU, 4, 2) || '-' || SUBSTR(u.DATUMNAKUPU, 1, 2) AS transaction_date,
             CAST(REPLACE(u.CASTKA, ',', '.') AS REAL) AS amount,      -- decimal comma in the source
             u.CISLODANDOKLADU                     AS document_number
      FROM raw_uctenka u) r
WHERE transaction_date BETWEEN (SELECT first_month || '-01' FROM v_param) AND (SELECT data_end_date FROM v_param);
CREATE INDEX ix_fact_store_date ON fact_transaction (store_id, transaction_date);
CREATE INDEX ix_fact_date ON fact_transaction (transaction_date);
CREATE INDEX ix_fact_customer ON fact_transaction (customer_id);
CREATE INDEX ix_fact_employee ON fact_transaction (employee_id);

-- Staffing per store on two explicit dates. A store with no employee row is NULL (missing HR record), never 0;
-- a store with employee rows but nobody active is 0 (a real zero). hr_status keeps the three cases apart.
DROP VIEW IF EXISTS v_store_staffing;
CREATE VIEW v_store_staffing AS
WITH x AS (
  SELECT s.store_id, s.planned_headcount, COALESCE(hr.n, 0) AS hr_records,
         CASE WHEN hr.n IS NULL THEN NULL ELSE (SELECT COUNT(*) FROM stg_employee e WHERE e.store_id = s.store_id
              AND e.hire_date <= p.analysis_end_date AND (e.leave_date IS NULL OR e.leave_date > p.analysis_end_date)) END AS active_period_end,
         CASE WHEN hr.n IS NULL THEN NULL ELSE (SELECT SUM(e.fte) FROM stg_employee e WHERE e.store_id = s.store_id
              AND e.hire_date <= p.analysis_end_date AND (e.leave_date IS NULL OR e.leave_date > p.analysis_end_date)) END AS fte_period_end,
         CASE WHEN hr.n IS NULL THEN NULL ELSE (SELECT COUNT(*) FROM stg_employee e WHERE e.store_id = s.store_id AND e.is_active = 1) END AS active_reference
  FROM stg_store s CROSS JOIN v_param p
  LEFT JOIN (SELECT store_id, COUNT(*) AS n FROM stg_employee GROUP BY store_id) hr ON hr.store_id = s.store_id)
SELECT *, CASE WHEN hr_records = 0 THEN 'no HR records' WHEN active_period_end = 0 THEN 'zero active' ELSE 'active' END AS hr_status FROM x;

-- Store performance view: revenue per m2, growth, quartile and median thresholds (linear interpolation),
-- review flag = bottom-quartile revenue per m2 AND growth at or below the median.
DROP VIEW IF EXISTS v_store_performance;
CREATE VIEW v_store_performance AS
WITH store_year AS (
  SELECT store_id, STRFTIME('%Y', transaction_date) AS yr, SUM(amount) AS revenue
  FROM fact_transaction WHERE transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY 1, 2),
perf AS (
  SELECT s.store_id, s.store_name, s.region, s.area_m2, s.planned_headcount,
         MAX(CASE WHEN y.yr = '2010' THEN y.revenue END) AS rev_2010,
         MAX(CASE WHEN y.yr = '2021' THEN y.revenue END) AS rev_2021
  FROM stg_store s JOIN store_year y ON y.store_id = s.store_id
  GROUP BY s.store_id, s.store_name, s.region, s.area_m2, s.planned_headcount
  HAVING rev_2010 IS NOT NULL AND rev_2021 IS NOT NULL),
KPIs AS (SELECT *, rev_2021 / area_m2 AS rev_per_m2, rev_2021 / rev_2010 - 1 AS growth FROM perf),
ranked AS (SELECT *, ROW_NUMBER() OVER (ORDER BY rev_per_m2) AS rn_rpm, ROW_NUMBER() OVER (ORDER BY growth) AS rn_g,
                  COUNT(*) OVER () AS n FROM KPIs),
pos AS (SELECT MAX(n) AS n, 1 + (MAX(n) - 1) * 0.25 AS p25, 1 + (MAX(n) - 1) * 0.5 AS p50 FROM ranked),
thr AS (
  SELECT (SELECT rev_per_m2 FROM ranked WHERE rn_rpm = CAST(p25 AS INTEGER))
         + (p25 - CAST(p25 AS INTEGER)) * ((SELECT rev_per_m2 FROM ranked WHERE rn_rpm = CAST(p25 AS INTEGER) + 1)
                                           - (SELECT rev_per_m2 FROM ranked WHERE rn_rpm = CAST(p25 AS INTEGER))) AS q25_rev_per_m2,
         (SELECT growth FROM ranked WHERE rn_g = CAST(p50 AS INTEGER))
         + (p50 - CAST(p50 AS INTEGER)) * ((SELECT growth FROM ranked WHERE rn_g = CAST(p50 AS INTEGER) + 1)
                                           - (SELECT growth FROM ranked WHERE rn_g = CAST(p50 AS INTEGER))) AS median_growth
  FROM pos)
SELECT r.store_id, r.store_name, r.region, r.area_m2, r.planned_headcount, r.rev_2010, r.rev_2021, r.rev_per_m2, r.growth,
       t.q25_rev_per_m2, t.median_growth,
       CASE WHEN r.rev_per_m2 <= t.q25_rev_per_m2 AND r.growth <= t.median_growth THEN 1 ELSE 0 END AS review_flag
FROM ranked r CROSS JOIN thr t;
