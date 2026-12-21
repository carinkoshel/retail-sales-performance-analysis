# CPI: source, method and justification

**Purpose** Document where the inflation adjustment comes from, why it was applied and how far it can be trusted.

**Audience** Analysts, reviewers and the data owner.

**Status** Source values checked directly on the publisher's page and against an independent series (accessed 14 November 2026).

## 1. Why the amounts were adjusted

The transactions are assumed to be recorded in current prices (a working assumption, not confirmed: clarification question 1), and consumer prices rose by about a quarter between 2010 and 2021. Comparing a 2010 amount with a 2021 amount without adjustment mixes a change in what was sold with a change in prices. The adjusted ("real") view answers a different question: what was sold in constant purchasing power. Under that assumption it changes the main finding: revenue fell 9.6% as recorded and 27.5% in 2010 prices (see `1_Results/Business_Case.pdf`).

| Choice | Reason |
|---|---|
| Consumer price index (CPI) | The source files contain no CPI and no sector CPI was available; the CPI is the standard deflator for consumer spending |
| Annual average inflation | Transactions were summed by calendar year, so the average CPI of the year is the matching deflator; the publisher describes this measure as suited to adjusting averages and calculating real wages and pensions |
| Base year 2010 | First year of the comparison (2010 = 100) |
| Same index for every store | Store rankings, flags and outliers are unaffected; only the level of revenue changes |

## 2. Source

| Role | Reference |
|---|---|
| **Primary** (the page checked) | Czech Statistical Office (ČSÚ). *Průměrná roční míra inflace v ČR v roce 2021 byla 3,8 %* (table of average annual inflation 2000–2021; updated 12 January 2022). https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38- |
| Same publisher, time series | ČSÚ. *Inflace – druhy, definice, tabulky* (series from 1997), linked from the page above. https://csu.gov.cz/mira_inflace |
| Second reading of the same series | ČSÚ. *Statistical Yearbook of the Czech Republic 2023*, inflation rate chart. https://www.czso.cz/documents/10180/227723252/32019823gr08.pdf |
| **Independent cross-check** | OECD, Main Economic Indicators: Consumer Price Index, all items, Czech Republic, annual growth rate, via FRED series CPALTT01CZA657N. https://fred.stlouisfed.org/data/CPALTT01CZA657N |

The ČSÚ measure is the percentage change of the average CPI of the last 12 months against the average of the previous 12 months, based on a basket of about 700 products and services weighted by household consumption.

## 3. Values used

| Year | Inflation, ČSÚ (%) | OECD, unrounded (%) | CPI (2010 = 100) |
|---|---|---|---|
| 2010 | 1.5 (base year) | not used | 100.0 |
| 2011 | 1.9 | 1.917 | 101.9 |
| 2012 | 3.3 | 3.288 | 105.3 |
| 2013 | 1.4 | 1.438 | 106.7 |
| 2014 | 0.4 | 0.344 | 107.2 |
| 2015 | 0.3 | 0.309 | 107.5 |
| 2016 | 0.7 | 0.684 | 108.2 |
| 2017 | 2.5 | 2.451 | 110.9 |
| 2018 | 2.1 | 2.149 | 113.3 |
| 2019 | 2.8 | 2.848 | 116.4 |
| 2020 | 3.2 | 3.161 | 120.2 |
| 2021 | 3.8 | 3.840 | 124.7 |

## 4. Method

`CPI(year) = CPI(year − 1) × (1 + inflation(year) / 100)`, starting with 100 in 2010. Real amount = nominal amount ÷ (CPI ÷ 100). The calculation is in `2_Analysis/sql/02_Data_Transformation.sql` (view `ref_cpi`), in `2_Analysis/python/analytics.py` and in the DAX measures.

## 5. Cross-check and sensitivity

| Series | CPI 2021 | Real revenue 2010–2021 | Real average transaction value | Share of the real decline from fewer transactions |
|---|---|---|---|---|
| ČSÚ, one decimal (used) | 124.74 | −27.51% | −19.93% | 31% |
| OECD, unrounded | 124.77 | −27.53% | −19.95% | 31% |

The two series agree within 0.06 percentage points in every year; the largest difference is 2014 (ČSÚ 0.4, OECD 0.34). The conclusion does not depend on the choice.

## 6. Two scenarios for the price basis

The price basis of the amounts is question 1 in `3_Data_Quality/Data_Owner_Questions.md`. In an engagement the data owner would confirm it; here both readings are reported side by side.

| | Scenario A: amounts in current prices (used) | Scenario B: amounts already in constant prices |
|---|---|---|
| Adjustment | Divide by the CPI (2010 = 100) | None |
| Revenue 2010 → 2021 | −27.5% (interval −28.9% to −26.2%) | −9.6% (interval −11.3% to −7.9%) |
| Average transaction value | −19.9% in real terms | −0.1% (flat) |
| Transactions | −9.5% | −9.5% |
| Share of the decline from fewer transactions | 31% | Nearly all |
| Reading | The decline is mostly lower spending per transaction | The decline is fewer transactions; spending per transaction held |
| Store flags, rankings, outliers | Unchanged | Unchanged |

The headline in every document states −9.6% as recorded and −27.5% as conditional on Scenario A.

| Status | Item |
|---|---|
| Confirmed | Recorded amounts and their totals (787,418 transactions in the model); CPI values published by ČSÚ, cross-checked with OECD |
| Working assumption | The amounts are in current prices and in CZK (Scenario A) |
| Signal against Scenario A | The size of transactions did not change between 2010 and 2021 in any decile (at most 0.8%; query Q18), although consumer prices rose 24.7%. This is unusual for amounts in current prices and does not settle the question |
| Conditional result | Real revenue −27.5%, real average transaction value −19.9%, split 31% / 69%: valid only under the working assumption |
| Open question | Price basis and currency (clarification questions 1 and 7); not answerable in this case study |

The deflator in Scenario A is the all-items CPI; a food and goods index from ČSÚ would give a somewhat different level, but not a different direction, and it is not used.

## 7. Limitations

- The CPI is a general consumer CPI, not the chain's own prices, which may have moved differently.
- Annual averages ignore price changes inside a year.
- The amounts were assumed to be in CZK and in current prices; this is question 1 for the data owner (`3_Data_Quality/Data_Owner_Questions.md`).
