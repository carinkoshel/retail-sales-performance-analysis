# Geodata check: coordinates and regions

**Purpose** Test whether the coordinates and the region assigned to each address agree with real geography, and size the effect on quality scores, the map and aggregation.

**Audience** BI lead, data owner, reviewers.

**Status** Stores and customer addresses checked against the official region boundaries (spatial join): the 9 store corrections were confirmed, 858 addresses have a lookup region that differs from the boundary region, and 734 customers (4.0%) live at one of them; the customer regions are corrected in the model from the boundary file. Units and denominators: section 1a.

## 1. What was tested

| # | Test | Result |
|---|---|---|
| G1 | Coordinates numeric and inside the extreme points of Czechia (lat 48.55–51.06, lon 12.09–18.86) | 0 failures; 32 addresses without coordinates (known) |
| G2 | Latitude and longitude not swapped | 0 failures (source columns are named X and Y, reversed) |
| G3 | Each store's coordinates against the real centre of its town | All 175 stores sit within 3 km of their town; **the coordinates are correct** |
| G4 | Region from the `ObecKraj` town-name lookup against the real region of the coordinates | **9 operating stores in the wrong region** (section 2) |
| G5 | Address coordinates against the mean position of the addresses of the same town name (scored as DQ31) | 141 of 21,000 addresses are more than 30 km from the mean position of their town name (homonym towns merged under one name) |
| G6 | Region of each address against the 20 nearest addresses with a different town name | 938 non-Prague addresses (795 customers, 4.3%) contradict their surroundings: a screening result, superseded by G7 (border towns give false positives) |
| G7 | Region of each address and store against the official region boundaries (layer of regions, S-JTSK Krovak EPSG:5514; `2_Analysis/python/geo_region_check.py`) | 858 of 21,000 addresses with coordinates (4.09%) have a lookup region that differs from the boundary region; 734 of 18,283 customers (4.01%) live at one of them (section 1a); **the lookup region differs for exactly the 9 operating stores that were corrected, and the corrected region matches the boundary region for all 174 operating stores**; 32 addresses have no coordinates |

## 1a. Units and denominators of G7

Traced from the source tables (`Adresa`, `zakaznik`, `Prodejna`) and `Address_Region_Polygon_Check.csv`; counts reproduced with SQL on the loaded database.

| Unit | Count | Denominator | Note |
|---|---|---|---|
| Addresses in `Adresa` | 21,032 | — | One row per address ID |
| Addresses with coordinates (tested in the spatial join) | 21,000 | 21,032 | 32 have no coordinates |
| Addresses whose lookup region differs from the boundary region | 858 | 21,000 (4.09%) | The file `Address_Region_Polygon_Check.csv` holds **only these discrepancies**: 858 rows, 858 distinct IDs, lookup ≠ boundary on every row |
| … of which are customer addresses | 494 | 858 | |
| … of which are store addresses | 9 | 858 | The 9 corrected stores |
| … of which no customer or store uses | 355 | 858 | `Adresa` holds addresses that nothing references |
| Customers living at a discrepant address | 734 | 18,283 customers (4.01%) | |

Why 734 customers but 494 addresses: each customer has exactly one address, but an address can be shared (7,432 addresses have one customer, 4,557 have two to six). 119 customers have no address ID and 43 more have an address without coordinates, so 162 customers could not be tested. No address is shared by a store and a customer.

A first version of G4 used neighbouring addresses as the reference and found nothing, because those neighbours carry the same wrong label as the store. A test that compares a lookup with data derived from the same lookup cannot detect the error.

## 2. Stores in the wrong region

`ObecKraj` holds one row per town name (1,291 names), but Czech town names repeat across regions, so the lookup returned the region of another town with the same name. Full list: `5_Reference/Region_Corrections.csv`.

| Store | Region in the lookup | Region of the coordinates |
|---|---|---|
| ZDA Mikulov 1 | Ústecký | Jihomoravský |
| ZDA Kladno 1, ZDA Kladno 2 | Pardubický | Středočeský |
| ZDA Sušice 1 | Zlínský | Plzeňský |
| ZDA Kyjov 1 | Vysočina | Jihomoravský |
| ZDA Mohelnice 1 | Plzeňský | Olomoucký |
| ZDA Broumov 1 | Plzeňský | Královéhradecký |
| ZDA Rudná 1 | Pardubický | Středočeský |
| ZDA Hlinsko 1 | Olomoucký | Pardubický |

The first six stores were named in the review draft; Broumov, Rudná and Hlinsko were found in this check. Candidates produced by the method but rejected after checking: Prague (an enclave inside Středočeský), Brno 4 and 9, Dačice, Hodonín, Veselí nad Moravou, Vrchlabí, Česká Kamenice (border or polluted neighbours; the lookup is correct).

## 3. Effect

| Measure | With the lookup | With corrected regions |
|---|---|---|
| Stores moved between regions | | 9 of 174 (5.3% of 2021 revenue, 9.7M) |
| Regions with a changed store count | | 8 of 14 |
| Revenue growth 2010–2021 by region (current prices) | −17.3% to −1.9% | −18.6% to −1.8% |
| Revenue per store by region, 2021 | 0.93M to 1.27M | 0.96M to 1.23M |
| Pardubický growth | −14.7% | −8.0% |
| Plzeňský growth | −7.3% | −12.8% |
| Zlínský growth | −15.5% | −12.7% |
| Středočeský growth | −17.3% | −18.6% |
| Network totals, store flags, outliers | unchanged | unchanged |

Row-level security is affected too: a regional manager's scope follows `Region`, so nine stores were visible to the wrong region. The map points themselves were correct; the regional colours, panels and tests were not.

## 4. Quality scores

The scorecard passed a "town matches region lookup" rule at 99.98% (DQ22). That rule tested whether the join found a row, not whether the row was right. Two rules were added to Accuracy and are scored in `2_Analysis/sql/03_Data_Quality_Checks.sql`: **DQ31**, address within 30 km of the mean position of its town name (141 of 21,000 fail), and **DQ32**, store region from the lookup confirmed by its coordinates (9 of 175 fail). A bounding-box test (G1) passes for every address and is reported here but not scored. Accuracy is now 78.4% over five rules and the data quality index is 94.8% over 32 rules; see `3_Data_Quality/Data_Quality_Report.md` for why the index rose.

## 5. Recommended fix

1. Assign the region by a spatial join of the coordinates to the official region boundaries (open data of the Czech Office for Surveying, Mapping and Cadastre), with the postal code as a second check; keep `ObecKraj` only for the district.
2. Until then, `5_Reference/Region_Corrections.csv` is applied as an override in the SQL view (`ref_region_override`) and in Power Query, and the issue is logged as E33 (high, mitigated).
3. Recompute the regional figures, the map legend, the security test expectations and every document that quotes them.
4. The region of the 734 customers is corrected in the model from the boundary join: `5_Reference/Address_Region_Polygon_Check.csv` (the 858 discrepant addresses only, with both regions; addresses not in the file keep the lookup region, which agreed with the boundaries) is loaded into `raw_address_region_polygon` (SQL) and `Stg_AddressRegion` (Power Query), and the boundary region overrides the lookup region; the lookup region is kept as `region_lookup`; gate I07 checks the file for duplicates and orphans. The home-region share of customer transactions is 9.9% (9.8% with the lookup region; 9.6% before the nine store regions were corrected), so the conclusion that customers rarely shop in the home region does not change. In production the file should be replaced by a join to the boundary layer.
