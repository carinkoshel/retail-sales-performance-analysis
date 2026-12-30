# Data notes

**Purpose** Describe the source data, its formats and its limits.

**Audience** Anyone who loads or reuses the data.

**Status** Complete.

## 1. Source files

| File | Rows | Delimiter | Encoding | Content |
|---|---|---|---|---|
| `Uctenka.csv` | 787,422 | `;` | UTF-8 with BOM | One row per transaction, amounts in CZK |
| `zamestnanec.csv` | 1,730 | `;` | Windows-1250 | Employees |
| `zakaznik.csv` | 18,283 | `,` | Windows-1250 | Customers |
| `Adresa.csv` | 21,032 | `;` | Windows-1250 | Addresses with coordinates |
| `Prodejna.csv` | 175 | `,` | Windows-1250 | Stores |
| `Sklad.csv` | 180 | `,` | Windows-1250 | Warehouses |
| `SkladProdejna.csv` | 458 | `,` | UTF-8 with BOM | Warehouse–store link |
| `ObecKraj.csv` | 1,291 | `,` | Windows-1250 | Town, district, region |
| `dates.csv` | 3 | none | UTF-8 with BOM | Only 1–3 January 2022; not used |

Formats: decimal comma, dates as text `dd.mm.yyyy`, Czech characters. A default import misreads half of the amounts; use explicit delimiter, encoding and the Czech locale (see `2_Analysis/run_sqlite.py`).

## 1a. Reference data added to the project

**Inflation:** `CPI_Czechia_2010_2021.csv` holds the average annual consumer price inflation of the Czech Republic and the price index (CPI) calculated from it.

- **Source:** Czech Statistical Office (ČSÚ), *Průměrná roční míra inflace v ČR v roce 2021 byla 3,8 %* (updated 12 January 2022), https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38- . Cross-checked with OECD data (FRED series CPALTT01CZA657N): within 0.06 percentage points in every year. Accessed 14 November 2026.
- **Formula:** `CPI(year) = CPI(year − 1) × (1 + inflation(year) / 100)`, with 2010 = 100, which gives 124.7 for 2021. Real amount = recorded amount ÷ (CPI ÷ 100).
- **Condition:** the adjustment is valid only if the recorded amounts are in current prices, which is not confirmed (question 1, issue E28). Then revenue fell 27.5% in real terms; if the amounts are already in constant prices, it fell 9.6%. Both readings are reported. The choice does not change which stores are flagged.
- **Limit:** this is the general index for all consumer goods and services, not the chain's own prices.

**Regions:** `Region_Corrections.csv` lists nine stores whose region from the town-name lookup contradicted their coordinates (see `3_Data_Quality/Data_Quality_Report.md`, section 6); the SQL view `ref_region_override` applies it. `Address_Region_Polygon_Check.csv` lists the 858 addresses (21,000 tested) whose lookup region differs from the region of the official boundaries; the model uses the boundary region for these addresses (it holds address IDs and town names only).

## 2. Why the raw files are not in this folder

This is practice data, not data from a real company, but `zakaznik.csv` and `zamestnanec.csv` hold names, e-mails and birth dates, so they are treated like real personal data and not published. The scripts read them from a local `5_Reference/Source_Data/` folder that each user fills from the original source. The model holds no names, e-mails or birth dates.

## 3. Limits of the data

- `Uctenka.csv` holds 787,422 rows. Four rows dated 2023–2024 are anomalous and excluded from the model, which keeps 787,418 transactions. The continuous data runs from 1 January 2010 to 9 October 2022; September 2022 is the last complete month and October 2022 is partial. Comparisons use the full years 2010–2021.
- The extract is closed, so findings describe the data provided and not the current business.
- No product, cost or margin data exists. All amounts are in CZK. They are assumed to be in current prices, which is not confirmed; the real-terms view uses the CZSO consumer CPI.
- The data dictionary (every model column with its Czech source name, description and sensitivity) is in `4_BI_Model/Data_Catalogue.xlsx`, sheet Data Dictionary.
