# How the work was checked

**Purpose** Show who did what, how the results were verified, which mistakes were found and what the checks do not cover.

**Audience** Reviewers and anyone maintaining the project.

**Status** Complete for the analysis. The Power BI monitoring report is a proposal, designed but not built.

## 1. Roles

The analyst directed the work, reviewed the proposals and decided what to use, with an AI assistant for proposals, code, document drafts and running the checks. There was no data owner: in a real company, that person would confirm the definitions. A result counted only when a test or a second method reproduced it.

| Area | Analyst | Use of the AI assistant |
|---|---|---|
| Question and scope | Chose the business question and the limits of the case; reviewed the hypotheses | Proposals for questions and hypotheses |
| KPIs, data model, rules | Reviewed the proposed definitions and decided which to use | Proposals for the definitions; SQL, Python, DAX and Power Query code |
| Conclusions | Reviewed the drafted findings and decided what to keep | Running the tests; drafts of the findings, worded as associations, not causes |
| Reviews | Asked for the audits and decided which proposed fixes to apply | Running the audits and making the fixes |

A separate AI tool also audited the code and documents. Each of its findings was checked before use: a median error in query `Q15` was corrected, while a filter proposed for `analytics.py` alone was rejected, because it would have broken the match with the SQL.

## 2. Results checked with a second method

| Result | First method | Second method | Outcome |
|---|---|---|---|
| Revenue and transactions | SQL | Python | Identical: 787,418 transactions, revenue 2,485,619,209.5 |
| Share of the decline, purchases per customer, review order | SQL (`Q16`, `Q17`, `Q19`) | Python from the source files | Identical |
| 29 flagged stores | SQL view | Power Query rule rewritten in Python | Same 29 stores |
| Inflation | Czech Statistical Office | OECD | Within 0.06 points in every year |
| Regions of stores | Town-name lookup | Coordinates against official boundaries | 9 stores corrected; all 174 then match |
| Joins | 12 checks in SQL | Tests with planted errors | No lost or multiplied rows |
| Transactions −9.5% | 2010 against 2021 | Resampling the stores 5,000 times | Interval −11.1% to −7.8% |
| Power Query and DAX of the proposed report | Code read and partly rewritten in Python | None | Logic checked only; not run in Power BI |

## 3. What the method audit changed

| Finding | What changed |
|---|---|
| The size of the real decline depends on an assumption: that amounts are in current prices | Both readings are reported: −9.6% as recorded, −27.5% under the assumption |
| All 29 flagged stores are below the staffing plan, but the plan follows floor area (r = 0.96), not revenue (r = −0.09) | Understaffing is not presented as a reason for the decline |
| Revenue per m² mostly ranks stores by area | Revenue per store is shown beside it |
| Growth of a single store is noisy | Stability is shown: 26 of 29 stores are flagged again when 3-year averages are used |
| The data holds about one transaction per store per day, with no weekday or holiday pattern | Stated as a limit: trends and shares are safer than store totals |
| The store list was shown without its share of the decline | Share added (29%), with an action for the whole chain |
| The money value of the flagged stores is about what the selection rule gives by chance | Removed from the results |
| The 29% share looked like proof that these stores stand out. With growth shuffled between stores, the same rule gives 23% to 36% | The list is presented as a place to start |
| Stores picked after a weak year tend to recover without any action | Reviewed stores are compared with similar stores not yet reviewed |

## 4. Mistakes found and fixed

| Mistake | Found by | Fix |
|---|---|---|
| The first result ignored inflation | Review of the result | Price adjustment added, with its condition |
| 9 stores were in the wrong region, although the rule "a region was found" scored 99.98% | Coordinates against the lookup | Regions corrected; two accuracy rules added |
| The date checks had not finished after 25 minutes | Running everything from start to end | Transactions saved as an indexed table; the whole run takes about 45 seconds |
| The run failed on an existing database | Running it twice | Statement removed; the automated check runs it twice |
| Inflation was empty for every year in Power Query, because the 2010 rate is blank | Reading the code | 2010 is set to 100; a test compares it with the SQL |
| Wording such as "causes" and "proves" | Wording review | Associations only |

## 5. What the checks do not cover

- The price basis and the other nine questions have no answers (`Data_Owner_Questions.md`).
- Checking with two methods does not catch an error that both share, such as a wrong business definition. A second AI tool can also have the same blind spots as the first.
- The proposed Power BI report is not built, so its code has not run in Power BI.
