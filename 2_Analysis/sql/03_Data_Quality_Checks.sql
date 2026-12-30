-- =====================================================================
-- Retail Sales Performance Analysis
-- Script  : 03_Data_Quality_Checks.sql
-- Purpose : Calculate the 31 data quality rules (records tested and passed)
--           that feed the DQ scorecard in 3_Data_Quality/Quality_Tracker.xlsx,
--           plus un-scored referential integrity and join-multiplication gates (Q3).
-- Input   : raw_* tables and v_param (run 02_Data_Transformation.sql first)
-- IDs     : DQ30 is not used (it repeated DQ29)
-- Output  : one row per rule: rule_id, dimension, rule, tested, passed (pass rate = passed / tested, calculated in the workbook)
-- =====================================================================

-- Q1 Completeness (DQ01-DQ06)
SELECT 'DQ01' AS rule_id, 'Completeness' AS dimension, 'Key fields populated (amount, date, store, transaction ID)' AS rule,
       COUNT(*) AS tested,
       SUM(CASE WHEN TRIM(CASTKA) <> '' AND TRIM(DATUMNAKUPU) <> '' AND TRIM(IDPRODEJNA) <> '' AND TRIM(IDUCTENKA) <> '' THEN 1 ELSE 0 END) AS passed
FROM raw_uctenka
UNION ALL SELECT 'DQ02', 'Completeness', 'Customer ID populated', COUNT(*), SUM(CASE WHEN TRIM(IDZAKAZNIK) <> '' THEN 1 ELSE 0 END) FROM raw_uctenka
UNION ALL SELECT 'DQ03', 'Completeness', 'Store, hire date and FTE populated', COUNT(*),
       SUM(CASE WHEN TRIM(IDPRODEJNA) <> '' AND TRIM(DATUMNASTUPU) <> '' AND TRIM(UVAZEK) <> '' THEN 1 ELSE 0 END) FROM raw_zamestnanec
UNION ALL SELECT 'DQ04', 'Completeness', 'Address populated (customers)', COUNT(*), SUM(CASE WHEN TRIM(IDADRESA) <> '' THEN 1 ELSE 0 END) FROM raw_zakaznik
UNION ALL SELECT 'DQ05', 'Completeness', 'Coordinates populated (addresses)', COUNT(*),
       SUM(CASE WHEN TRIM(SOURADNICEX) <> '' AND TRIM(SOURADNICEY) <> '' THEN 1 ELSE 0 END) FROM raw_adresa
UNION ALL SELECT 'DQ06', 'Completeness', 'Plan and area populated (stores)', COUNT(*),
       SUM(CASE WHEN TRIM(PLANZAMESTNANCU) <> '' AND TRIM(PLOCHA) <> '' THEN 1 ELSE 0 END) FROM raw_prodejna

-- Q1 Validity (DQ07-DQ13)
UNION ALL SELECT 'DQ07', 'Validity', 'Dates parse as dd.mm.yyyy', COUNT(*),
       SUM(CASE WHEN DATUMNAKUPU GLOB '[0-3][0-9].[0-1][0-9].[1-2][0-9][0-9][0-9]' THEN 1 ELSE 0 END) FROM raw_uctenka
UNION ALL SELECT 'DQ08', 'Validity', 'Transaction date within the data period', COUNT(*),
       SUM(CASE WHEN SUBSTR(DATUMNAKUPU, 7, 4) || '-' || SUBSTR(DATUMNAKUPU, 4, 2) || '-' || SUBSTR(DATUMNAKUPU, 1, 2) <= (SELECT data_end_date FROM v_param) THEN 1 ELSE 0 END) FROM raw_uctenka
UNION ALL SELECT 'DQ09', 'Validity', 'Amount greater than 0', COUNT(*), SUM(CASE WHEN CAST(REPLACE(CASTKA, ',', '.') AS REAL) > 0 THEN 1 ELSE 0 END) FROM raw_uctenka
UNION ALL SELECT 'DQ10', 'Validity', 'FTE in {0.5, 0.8, 1.0}', COUNT(*), SUM(CASE WHEN UVAZEK IN ('0,5', '0,8', '1') THEN 1 ELSE 0 END) FROM raw_zamestnanec
UNION ALL SELECT 'DQ11', 'Validity', 'Coordinates inside Czechia', COUNT(*),
       SUM(CASE WHEN CAST(REPLACE(SOURADNICEX, ',', '.') AS REAL) BETWEEN 48.5 AND 51.1
                 AND CAST(REPLACE(SOURADNICEY, ',', '.') AS REAL) BETWEEN 12.0 AND 18.9 THEN 1 ELSE 0 END)
FROM raw_adresa WHERE TRIM(SOURADNICEX) <> '' AND TRIM(SOURADNICEY) <> ''
UNION ALL SELECT 'DQ12', 'Validity', 'Leave date not before hire date', COUNT(*),
       SUM(CASE WHEN SUBSTR(DATUMODCHODU, 7, 4) || SUBSTR(DATUMODCHODU, 4, 2) || SUBSTR(DATUMODCHODU, 1, 2)
                    >= SUBSTR(DATUMNASTUPU, 7, 4) || SUBSTR(DATUMNASTUPU, 4, 2) || SUBSTR(DATUMNASTUPU, 1, 2) THEN 1 ELSE 0 END)
FROM raw_zamestnanec WHERE TRIM(DATUMODCHODU) <> ''
UNION ALL SELECT 'DQ13', 'Validity', 'Postal code in format NNN NN', COUNT(*), SUM(CASE WHEN PSC GLOB '[0-9][0-9][0-9] [0-9][0-9]' THEN 1 ELSE 0 END)
FROM raw_adresa WHERE TRIM(PSC) <> ''

-- Q1 Uniqueness (DQ14-DQ16)
UNION ALL SELECT 'DQ14', 'Uniqueness', 'Primary keys unique (6 tables)',
       (SELECT COUNT(*) FROM raw_uctenka) + (SELECT COUNT(*) FROM raw_zamestnanec) + (SELECT COUNT(*) FROM raw_zakaznik)
     + (SELECT COUNT(*) FROM raw_prodejna) + (SELECT COUNT(*) FROM raw_adresa) + (SELECT COUNT(*) FROM raw_sklad),
       (SELECT COUNT(DISTINCT IDUCTENKA) FROM raw_uctenka) + (SELECT COUNT(DISTINCT IDZAMESTNANEC) FROM raw_zamestnanec)
     + (SELECT COUNT(DISTINCT IDZAKAZNIK) FROM raw_zakaznik) + (SELECT COUNT(DISTINCT IDPRODEJNA) FROM raw_prodejna)
     + (SELECT COUNT(DISTINCT IDADRESA) FROM raw_adresa) + (SELECT COUNT(DISTINCT IDSKLAD) FROM raw_sklad)
UNION ALL SELECT 'DQ15', 'Uniqueness', 'E-mail unique per customer', COUNT(*), COUNT(DISTINCT EMAIL) FROM raw_zakaznik
UNION ALL SELECT 'DQ16', 'Uniqueness', 'Document number unique', COUNT(*), COUNT(DISTINCT CISLODANDOKLADU) FROM raw_uctenka

-- Q1 Integrity (DQ17-DQ21)
UNION ALL SELECT 'DQ17', 'Integrity', 'Store exists in Prodejna', COUNT(*),
       SUM(CASE WHEN IDPRODEJNA IN (SELECT IDPRODEJNA FROM raw_prodejna) THEN 1 ELSE 0 END) FROM raw_uctenka
UNION ALL SELECT 'DQ18', 'Integrity', 'Customer exists in zakaznik', COUNT(*),
       SUM(CASE WHEN IDZAKAZNIK IN (SELECT IDZAKAZNIK FROM raw_zakaznik) THEN 1 ELSE 0 END) FROM raw_uctenka WHERE TRIM(IDZAKAZNIK) <> ''
UNION ALL SELECT 'DQ19', 'Integrity', 'Employee exists in zamestnanec', COUNT(*),
       SUM(CASE WHEN IDZAMESTNANEC IN (SELECT IDZAMESTNANEC FROM raw_zamestnanec) THEN 1 ELSE 0 END) FROM raw_uctenka
UNION ALL SELECT 'DQ20', 'Integrity', 'Store exists in Prodejna (employees)', COUNT(*),
       SUM(CASE WHEN IDPRODEJNA IN (SELECT IDPRODEJNA FROM raw_prodejna) THEN 1 ELSE 0 END) FROM raw_zamestnanec
UNION ALL SELECT 'DQ21', 'Integrity', 'Address exists in Adresa (stores)', COUNT(*),
       SUM(CASE WHEN IDADRESA IN (SELECT IDADRESA FROM raw_adresa) THEN 1 ELSE 0 END) FROM raw_prodejna

-- Q1 Consistency (DQ22-DQ25)
UNION ALL SELECT 'DQ22', 'Consistency', 'Town spelling matches ObecKraj (case-sensitive)', COUNT(*),
       SUM(CASE WHEN TRIM(MESTO) IN (SELECT Mesto FROM raw_obec_kraj) THEN 1 ELSE 0 END) FROM raw_adresa
UNION ALL SELECT 'DQ23', 'Consistency', 'Street without leading or trailing spaces', COUNT(*), SUM(CASE WHEN ULICE = TRIM(ULICE) THEN 1 ELSE 0 END) FROM raw_adresa
UNION ALL SELECT 'DQ24', 'Consistency', 'Position labels use one diacritics convention', COUNT(*), SUM(CASE WHEN POZICE <> 'pokladni' THEN 1 ELSE 0 END) FROM raw_zamestnanec
UNION ALL SELECT 'DQ25', 'Consistency', 'Transaction store equals employee store', COUNT(*),
       SUM(CASE WHEN u.IDPRODEJNA = e.IDPRODEJNA THEN 1 ELSE 0 END)
FROM raw_uctenka u JOIN raw_zamestnanec e ON e.IDZAMESTNANEC = u.IDZAMESTNANEC

-- Q1 Accuracy / plausibility (DQ26-DQ28)
UNION ALL SELECT 'DQ26', 'Accuracy', 'Transaction date on or after employee hire date', COUNT(*),
       SUM(CASE WHEN SUBSTR(u.DATUMNAKUPU, 7, 4) || SUBSTR(u.DATUMNAKUPU, 4, 2) || SUBSTR(u.DATUMNAKUPU, 1, 2)
                    >= SUBSTR(e.DATUMNASTUPU, 7, 4) || SUBSTR(e.DATUMNASTUPU, 4, 2) || SUBSTR(e.DATUMNASTUPU, 1, 2) THEN 1 ELSE 0 END)
FROM raw_uctenka u JOIN raw_zamestnanec e ON e.IDZAMESTNANEC = u.IDZAMESTNANEC
UNION ALL SELECT 'DQ27', 'Accuracy', 'Customer transaction on or after registration date', COUNT(*),
       SUM(CASE WHEN SUBSTR(u.DATUMNAKUPU, 7, 4) || SUBSTR(u.DATUMNAKUPU, 4, 2) || SUBSTR(u.DATUMNAKUPU, 1, 2)
                    >= SUBSTR(c.DATUMREGISTRACE, 7, 4) || SUBSTR(c.DATUMREGISTRACE, 4, 2) || SUBSTR(c.DATUMREGISTRACE, 1, 2) THEN 1 ELSE 0 END)
FROM raw_uctenka u JOIN raw_zakaznik c ON c.IDZAKAZNIK = u.IDZAKAZNIK
UNION ALL SELECT 'DQ28', 'Accuracy', 'Store has employees and transactions', COUNT(*),
       SUM(CASE WHEN EXISTS (SELECT 1 FROM raw_zamestnanec e WHERE e.IDPRODEJNA = p.IDPRODEJNA)
                 AND EXISTS (SELECT 1 FROM raw_uctenka u WHERE u.IDPRODEJNA = p.IDPRODEJNA) THEN 1 ELSE 0 END)
FROM raw_prodejna p

-- Q1 Accuracy against geography (DQ31-DQ32). DQ11 only shows that the coordinates are readable and lie in the country;
-- these two rules test whether they agree with the town and the region.
UNION ALL SELECT 'DQ31', 'Accuracy', 'Address within 30 km of the mean position of its town name', COUNT(*),
       SUM(CASE WHEN 111.2 * SQRT(POWER(lat - mlat, 2) + POWER(COS(RADIANS(lat)) * (lon - mlon), 2)) <= 30 THEN 1 ELSE 0 END)
FROM (SELECT CAST(REPLACE(SOURADNICEX, ',', '.') AS REAL) AS lat, CAST(REPLACE(SOURADNICEY, ',', '.') AS REAL) AS lon,
             AVG(CAST(REPLACE(SOURADNICEX, ',', '.') AS REAL)) OVER (PARTITION BY LOWER(TRIM(MESTO))) AS mlat,
             AVG(CAST(REPLACE(SOURADNICEY, ',', '.') AS REAL)) OVER (PARTITION BY LOWER(TRIM(MESTO))) AS mlon
      FROM raw_adresa WHERE TRIM(SOURADNICEX) <> '')
UNION ALL SELECT 'DQ32', 'Accuracy', 'Store region from the town-name lookup equals the region of the official boundaries', COUNT(*),
       COALESCE(SUM(CASE WHEN pg.region_polygon IS NULL OR pg.region_polygon = ad.region_lookup THEN 1 ELSE 0 END), 0)
FROM raw_prodejna p
LEFT JOIN stg_address ad ON ad.address_id = p.IDADRESA
LEFT JOIN ref_address_region pg ON pg.address_id = p.IDADRESA   -- lists only the addresses whose region differs; rerun geo_region_check.py for new addresses
WHERE EXISTS (SELECT 1 FROM ref_address_region)                 -- not tested when the boundary file is missing

-- Q1 Coverage (DQ29): months of the extract period with data; the period comes from the parameters (v_param).
-- It does not say how recent the data is: the age of the extract is reported in Q2 and is not part of the index.
UNION ALL SELECT 'DQ29', 'Coverage', 'Months with data within the extract period (first to last complete month)',
       (SELECT (CAST(SUBSTR(last_complete_month, 1, 4) AS INTEGER) - CAST(SUBSTR(first_month, 1, 4) AS INTEGER)) * 12
               + CAST(SUBSTR(last_complete_month, 6, 2) AS INTEGER) - CAST(SUBSTR(first_month, 6, 2) AS INTEGER) + 1 FROM v_param),
       (SELECT COUNT(DISTINCT SUBSTR(DATUMNAKUPU, 7, 4) || '-' || SUBSTR(DATUMNAKUPU, 4, 2)) FROM raw_uctenka
        WHERE SUBSTR(DATUMNAKUPU, 7, 4) || '-' || SUBSTR(DATUMNAKUPU, 4, 2) BETWEEN (SELECT first_month FROM v_param) AND (SELECT last_complete_month FROM v_param));

-- Q2 Freshness (information, not scored): age of the extract at the reporting date
SELECT 'Freshness' AS item, (SELECT reporting_date FROM v_param) AS reporting_date, (SELECT data_end_date FROM v_param) AS last_date_in_extract,
       CAST(julianday((SELECT reporting_date FROM v_param)) - julianday((SELECT data_end_date FROM v_param)) AS INTEGER) AS extract_age_days;

-- Q3 Referential integrity & join-multiplication gates (not scored in DQI; run_sqlite.py stops before the analysis if any failure is not 0)
SELECT 'I01' AS control_id, 'Orphan customer addresses (zakaznik.IDADRESA not in Adresa)' AS control,
       COUNT(*) AS failures
FROM raw_zakaznik z
WHERE TRIM(z.IDADRESA) <> ''
  AND NOT EXISTS (SELECT 1 FROM raw_adresa a WHERE a.IDADRESA = z.IDADRESA)
UNION ALL SELECT 'I02', 'Addresses with no case-insensitive town match in ObecKraj',
       COUNT(*)
FROM raw_adresa a
WHERE TRIM(a.MESTO) <> ''
  AND LOWER(TRIM(a.MESTO)) NOT IN (SELECT town_key FROM ref_town)
UNION ALL SELECT 'I03', 'Duplicate case-folded town keys in ObecKraj (join fan-out risk)',
       (SELECT COUNT(*) FROM raw_obec_kraj) - (SELECT COUNT(DISTINCT LOWER(TRIM(Mesto))) FROM raw_obec_kraj)
UNION ALL SELECT 'I04', 'Duplicate store IDs in ref_region_override (join fan-out risk)',
       (SELECT COUNT(*) FROM ref_region_override) - (SELECT COUNT(DISTINCT store_id) FROM ref_region_override)
UNION ALL SELECT 'I05', 'Fact transactions outside dim_date calendar bounds',
       COUNT(*)
FROM fact_transaction f
WHERE NOT EXISTS (SELECT 1 FROM dim_date d WHERE d.date_key = f.transaction_date)
UNION ALL SELECT 'I06', 'Orphan warehouse keys (raw_sklad_prodejna / raw_sklad)',
       (SELECT COUNT(*) FROM raw_sklad_prodejna sp WHERE NOT EXISTS (SELECT 1 FROM raw_sklad s WHERE s.IDSKLAD = sp.IDSKLAD))
     + (SELECT COUNT(*) FROM raw_sklad_prodejna sp WHERE NOT EXISTS (SELECT 1 FROM raw_prodejna p WHERE p.IDPRODEJNA = sp.IDPRODEJNA))
     + (SELECT COUNT(*) FROM raw_sklad s WHERE TRIM(s.IDADRESA) <> '' AND NOT EXISTS (SELECT 1 FROM raw_adresa a WHERE a.IDADRESA = s.IDADRESA))
UNION ALL SELECT 'I07', 'Boundary-region file: duplicate address IDs or addresses missing from Adresa (join fan-out / orphan risk)',
       ((SELECT COUNT(*) FROM raw_address_region_polygon) - (SELECT COUNT(*) FROM ref_address_region))
     + (SELECT COUNT(*) FROM raw_address_region_polygon p WHERE NOT EXISTS (SELECT 1 FROM raw_adresa a WHERE a.IDADRESA = p.address_id))
UNION ALL SELECT 'I08', 'Duplicate transaction IDs (revenue counted twice)',
       (SELECT COUNT(*) FROM raw_uctenka) - (SELECT COUNT(DISTINCT IDUCTENKA) FROM raw_uctenka)
UNION ALL SELECT 'I09', 'Transactions of a store that does not exist',
       COUNT(*)
FROM raw_uctenka WHERE IDPRODEJNA NOT IN (SELECT IDPRODEJNA FROM raw_prodejna)
UNION ALL SELECT 'I10', 'Transactions of an employee or a customer that does not exist (blank customer = anonymous)',
       COUNT(*)
FROM raw_uctenka
WHERE IDZAMESTNANEC NOT IN (SELECT IDZAMESTNANEC FROM raw_zamestnanec)
   OR (TRIM(IDZAKAZNIK) <> '' AND IDZAKAZNIK NOT IN (SELECT IDZAKAZNIK FROM raw_zakaznik))
UNION ALL SELECT 'I11', 'Amounts that are not a positive number',
       COUNT(*)
FROM raw_uctenka
WHERE TRIM(CASTKA) = '' OR TRIM(CASTKA) GLOB '*[^0-9.,]*' OR CAST(REPLACE(CASTKA, ',', '.') AS REAL) <= 0
   OR LENGTH(CASTKA) - LENGTH(REPLACE(REPLACE(CASTKA, ',', ''), '.', '')) > 1   -- 1.234,50 would be read as 1.234
UNION ALL SELECT 'I12', 'Rows left out of the fact table: difference from the documented number (v_param)',
       ABS((SELECT COUNT(*) FROM raw_uctenka) - (SELECT COUNT(*) FROM fact_transaction) - (SELECT excluded_rows FROM v_param))
UNION ALL SELECT 'J01', 'Join row drift: stg_address vs raw_adresa',
       ABS((SELECT COUNT(*) FROM stg_address) - (SELECT COUNT(*) FROM raw_adresa))
UNION ALL SELECT 'J02', 'Join row drift: stg_store vs raw_prodejna',
       ABS((SELECT COUNT(*) FROM stg_store) - (SELECT COUNT(*) FROM raw_prodejna))
UNION ALL SELECT 'J03', 'Join row drift: stg_customer vs raw_zakaznik',
       ABS((SELECT COUNT(*) FROM stg_customer) - (SELECT COUNT(*) FROM raw_zakaznik))
UNION ALL SELECT 'J04', 'Fact join multiplication across all model dimensions (expected 0)',
       ABS((SELECT COUNT(*) FROM fact_transaction f
            LEFT JOIN stg_store s    ON s.store_id    = f.store_id
            LEFT JOIN stg_employee e ON e.employee_id = f.employee_id
            LEFT JOIN stg_customer c ON c.customer_id = f.customer_id
            LEFT JOIN dim_date d     ON d.date_key    = f.transaction_date)
           - (SELECT COUNT(*) FROM fact_transaction))
UNION ALL SELECT 'J05', 'Store performance join drift vs staffing view (expected 0)',
       ABS((SELECT COUNT(*) FROM v_store_performance p JOIN v_store_staffing w ON w.store_id = p.store_id)
           - (SELECT COUNT(*) FROM v_store_performance));
