# Row-level security: design and test plan

**Purpose** Define who may see which stores and customers in the proposed Power BI monitoring report, how the rules are built, and how they must be tested.

**Audience** BI administrators and developers.

**Status** **Designed, not implemented in Power BI, not tested in Power BI Service.** No `.pbix` exists. The access rule itself (which stores, customers and transactions a given `UserAccess` grant should reveal) was re-implemented in Python and run on the original source data and on generated test data (`2_Analysis/tests/test_rls_logic.py`); that checks the logic of the design, not Power BI's enforcement of it. In Power BI, tests T1–T12 below are **Not yet verified**.

## 1. Requirement

| Audience | May see | Must not see |
|---|---|---|
| Executives | All 174 operating stores | — |
| Regional managers | The stores of their assigned region(s) | Any store or customer of another region |
| Store managers | Their assigned store(s) | Any other store, its staff or its customers |
| Anyone without a grant | Nothing | Everything |

No direct identifiers are loaded (names, e-mails and birth dates are excluded in Power Query; registration is kept as a year only). Customer attributes (gender, age band, region) are still quasi-identifiers and are protected by the same rules as stores.

## 2. Model objects used by security

| Object | Rows | Key / schema | Relationship | Visible in report |
|---|---|---|---|---|
| `UserAccess` | One row per grant (`5_Reference/UserAccess.csv`, loaded by the M query `UserAccess`) | `UserPrincipalName` (text, lower case), `AccessLevel` (`Executive`, `Region`, `Store`), `Region` (required for `Region`), `StoreID` (required for `Store`); unique on all four | None (disconnected) | Hidden; has its own filter (section 3) |
| `Customer_Store` | One row per customer and store with at least one transaction (built in Power Query from `Fact_Transactions`) | `CustomerKey`, `StoreID` | `Customer_Store[StoreID]` → `Dim_Store[StoreID]`, many-to-one; cross-filter direction single, so filters flow from `Dim_Store` to `Customer_Store` (one to many) and never back | Hidden |
| `Fact_Transactions[CustomerKey]` | — | `CustomerID`, or 0 for anonymous transactions | `Fact_Transactions[CustomerKey]` → `Dim_Customer[CustomerKey]` | Hidden |
| `Dim_Customer` row with `CustomerKey` = 0 | One | "Anonymous" member | — | Visible as "Anonymous" |

How customer-level data is restricted: the `Dim_Store` security filter flows to `Customer_Store` through that relationship, so `Customer_Store` holds only the pairs of permitted stores. The `Dim_Customer` filter works out the permitted stores from the user's own grants and keeps a customer only if one of their pairs belongs to such a store (or for the anonymous member and executive grants). `Fact_Transactions` is then filtered by both `Dim_Store` and `Dim_Customer`, so a visible customer shows only their transactions in permitted stores. The `Dim_Customer` filter does not rely on `Customer_Store` already being reduced by the `Dim_Store` filter: a role filter may be evaluated without the role filters of other tables, and every customer would then be visible. Test T3 checks the result in Power BI.

`UserAccess` format: UTF-8, comma-separated, header `UserPrincipalName,AccessLevel,Region,StoreID,Note`. The repository file holds six fictional `example.com` grants for testing only. In production the table should be fed from a governed source (for example an export of security groups), owned by the BI administrator and reviewed quarterly (`KPI_Monitoring_Guide.md`). Invalid rows (unknown level, `Region` grant without a region, `Store` grant without a store) are dropped in Power Query, so they grant nothing, and are rejected earlier by `test_rls_logic.py`.

## 3. Role and filters

One role, **Store access**, is used for every audience. All report consumers are added to it. There is no role without a filter.

| Table | Filter expression (DAX) |
|---|---|
| `UserAccess` | `UserAccess[UserPrincipalName] = LOWER ( USERPRINCIPALNAME () )` |
| `Dim_Store` | see below |
| `Dim_Customer` | see below |

```dax
-- Dim_Store
VAR g = FILTER ( UserAccess, UserAccess[UserPrincipalName] = LOWER ( USERPRINCIPALNAME () ) )
RETURN
    NOT ISEMPTY ( FILTER ( g, UserAccess[AccessLevel] = "Executive" ) )
        || Dim_Store[Region]  IN SELECTCOLUMNS ( FILTER ( g, UserAccess[AccessLevel] = "Region" ), "Region", UserAccess[Region] )
        || Dim_Store[StoreID] IN SELECTCOLUMNS ( FILTER ( g, UserAccess[AccessLevel] = "Store" ),  "StoreID", UserAccess[StoreID] )

-- Dim_Customer
VAR g = FILTER ( UserAccess, UserAccess[UserPrincipalName] = LOWER ( USERPRINCIPALNAME () ) )
VAR GrantedRegions = SELECTCOLUMNS ( FILTER ( g, UserAccess[AccessLevel] = "Region" ), "Region", UserAccess[Region] )
VAR GrantedStores = SELECTCOLUMNS ( FILTER ( g, UserAccess[AccessLevel] = "Store" ), "StoreID", UserAccess[StoreID] )
VAR AllowedStores =
    SELECTCOLUMNS (
        FILTER ( Dim_Store, Dim_Store[Region] IN GrantedRegions || Dim_Store[StoreID] IN GrantedStores ),
        "StoreID", Dim_Store[StoreID]
    )
VAR AllowedCustomers =
    SELECTCOLUMNS (
        FILTER ( Customer_Store, Customer_Store[StoreID] IN AllowedStores ),
        "CustomerKey", Customer_Store[CustomerKey]
    )
RETURN
    Dim_Customer[CustomerKey] = 0
        || NOT ISEMPTY ( FILTER ( g, UserAccess[AccessLevel] = "Executive" ) )
        || Dim_Customer[CustomerKey] IN AllowedCustomers
```

How the filters reach the other tables:

| Table | Protected by | Note |
|---|---|---|
| `Fact_Transactions` | `Dim_Store` and `Dim_Customer` filters through their relationships | Anonymous transactions point to `CustomerKey` 0, which every grant keeps, so they are not lost |
| `Dim_Employee` | `Dim_Store` filter through `Dim_Employee[StoreID]` | Staff of other stores are not visible |
| `Customer_Store` | `Dim_Store` filter through its relationship | The `Dim_Customer` filter does not depend on this; it selects the pairs of permitted stores itself |
| `Dim_Date`, `Ref_CPI`, `Ref_Parameters` | Not filtered | Contain no business or personal data |
| `UserAccess` | Its own filter | A user sees only their own grants, even through *Analyze in Excel* or a DAX query |

## 4. Design decisions

| Decision | Reason |
|---|---|
| Default deny for every audience, including executives | Executive access is a row in `UserAccess` like any other grant; nobody sees data because of role membership alone. A user in the role with no row sees nothing; a user not in the role cannot open the dataset |
| One role instead of three | Power BI combines several roles as a union (the most permissive wins). With one role and grants as data, a second, wider role cannot be added by mistake; multiple grants of one user are combined deliberately as a union of their rows |
| Customer filter through `Customer_Store`, not a visual filter | A visual-level filter such as `[Transactions] > 0` is a display setting, not security: it does not apply to exports of other visuals, *Analyze in Excel*, DAX queries or new reports built on the dataset |
| Anonymous member (`CustomerKey` 0) | A security filter on `Dim_Customer` removes the blank member; without an explicit key, the 40.3% anonymous transactions would vanish for every user |
| Registration kept as a year only | Reduces re-identification risk; no measure needs the date |
| A customer is visible to every store where they shopped | Customers are not assigned to one store: the regional manager of Jihočeský sees 14,337 of 18,283 customers (78%), because most customers also bought in that region. Only their transactions in permitted stores are visible. If customer attributes must be restricted further (for example to a home store), that is a business decision and needs a different bridge |
| Review flag and growth computed at refresh in `Dim_Store` | A DAX measure under RLS cannot see the whole network; the refresh-time column ranks each store against all stores and shows only the permitted rows |
| Network benchmarks (for example the chain median) | Not part of the model yet. Showing chain-wide aggregates to a store manager discloses information about other stores; it needs an explicit business decision (clarification question 10, `3_Data_Quality/Data_Owner_Questions.md`) and, if approved, a separate one-row aggregate table |
| Consumers get the workspace Viewer role | Admin, Member and Contributor bypass RLS. Build permission lets Viewers query the dataset, but RLS still applies to them |

## 5. Behaviour to expect

| Situation | Expected behaviour |
|---|---|
| Export of summarized or underlying data | Contains only permitted rows (RLS is applied in the dataset, not in the visual) |
| Drill-through, tooltips, Q&A, other report pages, new reports on the same dataset | Same rows as the report page; RLS does not depend on the page |
| Hidden tables and columns | Hidden is not secure: they can still be queried by users with Build permission, so every table with business data has a filter or is reached by one |
| User with several grants (two regions, two stores, or a region and a store) | Sees the union of the grants |
| User with an `Executive` grant and any other grant | Sees the whole chain |
| Grant for a store or region that does not exist | Grants nothing |

## 6. Set-up steps

1. Load `UserAccess`, `Customer_Store` and the new `CustomerKey` columns with `Power_Query_Import.m`; create the relationships in `Data_Model_Description.md`, section 2.
2. *Modeling → Manage roles*: create the role **Store access** with the three filters in section 3; hide `UserAccess`, `Customer_Store` and both `CustomerKey` columns.
3. *View as* → *Other user* with each fictional user of `UserAccess.csv`, and run T1–T11.
4. Publish; in the Service open the semantic model → *Security* → add the report consumers (or a security group) to **Store access**; give them the Viewer role in the workspace.
5. Run T1–T12 in the Service with real test accounts and record the outcome below.

## 7. Test plan

Expected values come from the SQL views and `2_Analysis/Analysis_Evidence.xlsx` (2021 revenue, current prices). The column *Logic check* shows what `test_rls_logic.py` verified outside Power BI.

| Test | User (`UserAccess.csv`) | Action | Expected result | Logic check | Power BI Service |
|---|---|---|---|---|---|
| T1 | Executive: `executive.one@example.com` | Open the report | 174 stores; 2021 revenue 182.8M; 18,283 customers plus the anonymous member | Verified against the original source dataset (logic only) | Not yet verified |
| T2 | Authorised regional manager: `manager.south@example.com` | Open map, tables and slicers | 10 stores of Jihočeský; 2021 revenue 11.8M; no store of another region listed or plotted | Verified against the original source dataset (logic only) | Not yet verified |
| T3 | Same user | Customer slicer and customer table | Only customers with a transaction in a Jihočeský store, plus "Anonymous": 14,338 rows in `Dim_Customer`, not 18,284 | Verified against the original source dataset (logic only) | Not yet verified |
| T4 | Unauthorised regional manager (same user) | Filter the report to a Plzeňský store by URL filter or slicer | No rows | Verified against the original source dataset (logic only) | Not yet verified |
| T5 | User with several grants: `manager.tworegions@example.com` | Open the report | 19 stores (Jihočeský and Plzeňský); 2021 revenue 20.9M | Verified against the original source dataset (logic only) | Not yet verified |
| T6 | Store manager with two grants: `store.as1@example.com` | Open the report | ZDA Aš 1 and ZDA Cheb 1 only; 3,409 and 3,119 transactions in 2010–2021 | Verified against the original source dataset (logic only) | Not yet verified |
| T7 | User with no access record (any address not in the file) | Open the report | No store, no transaction and no registered customer. The anonymous member row of `Dim_Customer` (`CustomerKey` 0) may still exist as a dimension row with no transactions. No error reveals other users | Verified against the original source dataset (logic only) | Not yet verified |
| T8 | Any user | *Analyze in Excel* or a DAX query on `UserAccess` | Only the user's own grants | Not yet verified (not testable outside Power BI) | Not yet verified |
| T9 | Regional manager | Export underlying data from a store table | Only permitted stores and their transactions | Not yet verified (not testable outside Power BI) | Not yet verified |
| T10 | Regional manager | Drill through to the store detail page; open page 4 | Only permitted stores; anonymous transactions still counted (share about 40%) | Partly: anonymous share kept (40.4% for Jihočeský) in the simulation on the original source dataset; drill-through not testable | Not yet verified |
| T11 | Any role | Inspect `Dim_Customer` and `Dim_Employee` columns | No name, e-mail or birth date; registration as a year | Static/code-level validation only (M code) | Not yet verified |
| T12 | Viewer vs Contributor | Compare the same report | Viewer filtered; Contributor not (expected, by Power BI design) | Not yet verified (not testable outside Power BI) | Not yet verified |

The HTML dashboard (`1_Results/Dashboard_Interactive_Demo.html`) shows the intended scopes with its *View as* selector. It is a demonstration of the design, not a security control.
