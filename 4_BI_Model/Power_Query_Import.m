// =====================================================================
// Retail Sales Performance Analysis: Power Query import
// Purpose : Load the source CSV files with explicit settings and build the model tables.
// Use     : Power BI Desktop -> Transform data -> New source -> Blank query -> Advanced editor.
//           Create the parameter ProjectRoot, the two folder queries, the functions (ReadCsv, ReadReferenceCsv,
//           CompletedYears, PercentileInc) and the shared queries (Stg_AddressRegion, Ref_CPI, Ref_Parameters,
//           UserAccess) first, then one query per model table below.
// Status  : Static code only. This M code passed static tests, and its CPI, path and review-flag logic was re-implemented
//           and tested in Python (2_Analysis/tests); it has NOT been run in Power BI Desktop.
// Rules   : Same as 2_Analysis/sql/02_Data_Transformation.sql (the SQL views are the reference).
// =====================================================================

// ---------- Parameters (Home -> Manage parameters, type Text / Date / Number)
// ProjectRoot     = the folder that contains README.md and 5_Reference, with a trailing backslash,
//                   e.g. "C:\Projects\Retail_Sales_Performance_Analysis\" (the only machine-specific value)
// DataStartDate   = #date(2010, 1, 1)
// DataEndDate     = #date(2022, 10, 9)
// AnalysisEndDate = #date(2021, 12, 31)
// ReferenceDate   = #date(2022, 9, 30)
// BaseYear        = 2010   (first year of the growth comparison)
// AnalysisYear    = 2021   (last complete year of the comparison)

// ---------- Folder queries (disable load). Both are derived from ProjectRoot, so the documented folder structure is the contract:
//   SourceFolder    = ProjectRoot & "5_Reference\Source_Data\"   the nine source CSV files (not in the repository: personal data)
//   ReferenceFolder = ProjectRoot & "5_Reference\"                reference files kept in the repository
// Query "SourceFolder":
let Folder = ProjectRoot & "5_Reference\Source_Data\" in Folder
// Query "ReferenceFolder":
let Folder = ProjectRoot & "5_Reference\" in Folder

// ---------- Function: ReadCsv (name the query "ReadCsv") - source files in SourceFolder
(fileName as text, delimiter as text, encoding as number) as table =>
let
    Source   = Csv.Document(File.Contents(SourceFolder & fileName),
                            [Delimiter = delimiter, Encoding = encoding, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Promoted

// ---------- Function: ReadReferenceCsv (name the query "ReadReferenceCsv") - reference files in ReferenceFolder
// Used for CPI_Czechia_2010_2021.csv, Region_Corrections.csv, Address_Region_Polygon_Check.csv and UserAccess.csv.
(fileName as text) as table =>
let
    Source   = Csv.Document(File.Contents(ReferenceFolder & fileName),
                            [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Promoted

// ---------- Function: CompletedYears (null-safe exact completed calendar years; 29 Feb reached on 1 Mar in non-leap years)
(dob as nullable date, refDate as nullable date) as nullable number =>
    if dob = null or refDate = null then null
    else Date.Year(refDate) - Date.Year(dob)
         - (if Date.Month(refDate) * 100 + Date.Day(refDate) < Date.Month(dob) * 100 + Date.Day(dob) then 1 else 0)

// ---------- Function: PercentileInc (linear interpolation, the same rule as DAX PERCENTILE.INC and the SQL view v_store_performance)
(values as list, p as number) as nullable number =>
let
    sorted = List.Sort(List.RemoveNulls(values), Order.Ascending),
    n      = List.Count(sorted),
    rank   = p * (n - 1),
    lo     = Number.RoundDown(rank),
    result = if n = 0 then null else if lo + 1 >= n then sorted{n - 1} else sorted{lo} + (rank - lo) * (sorted{lo + 1} - sorted{lo})
in
    result

// ---------- Shared staging query: Stg_AddressRegion (disable load; used by Dim_Store and Dim_Customer)
let
    Address   = ReadCsv("Adresa.csv", ";", 1250),
    Regions   = ReadCsv("ObecKraj.csv", ",", 1250),
    // Town names matched case-insensitively and trimmed: 'Františkovy Lázně' vs 'Františkovy lázně' differ by case.
    // Distinct on TownKey guarantees ObecKraj can never cause join multiplication on Stg_AddressRegion -> Dim_Store / Dim_Customer.
    AddrKey   = Table.AddColumn(Address, "TownKey", each Text.Lower(Text.Trim([MESTO])), type text),
    RegKey    = Table.AddColumn(Regions, "TownKey", each Text.Lower(Text.Trim([Mesto])), type text),
    RegDedup  = Table.Distinct(Table.Sort(RegKey, {{"Mesto", Order.Ascending}}), {"TownKey"}),
    Joined    = Table.ExpandTableColumn(Table.NestedJoin(AddrKey, {"TownKey"}, RegDedup, {"TownKey"}, "R", JoinKind.LeftOuter), "R", {"Okres", "Kraj"}),
    Cleaned   = Table.TransformColumns(Joined, {
                    {"Kraj", each if _ = null then null else Text.Replace(Text.Replace(Text.Replace(_, " kraj", ""), "Hlavní město Praha", "Praha"), "Kraj Vysočina", "Vysočina"), type text},
                    {"ULICE", Text.Trim, type text}
                }),
    AddrDedup = Table.Distinct(Cleaned, {"IDADRESA"}),
    // Region from the official boundaries where the spatial join (2_Analysis/python/geo_region_check.py) found a different one than the lookup;
    // KrajLookup keeps the lookup region. The file 5_Reference/Address_Region_Polygon_Check.csv lists only the addresses whose
    // boundary region differs from the lookup (858 addresses); every other address keeps the lookup region.
    PolyRaw   = Table.TransformColumnTypes(ReadReferenceCsv("Address_Region_Polygon_Check.csv"), {{"address_id", type text}}),
    PolyDedup = Table.Distinct(PolyRaw, {"address_id"}),
    WithPoly  = Table.ExpandTableColumn(Table.NestedJoin(AddrDedup, {"IDADRESA"}, PolyDedup, {"address_id"}, "P", JoinKind.LeftOuter), "P", {"region_polygon"}),
    KrajFin   = Table.AddColumn(WithPoly, "KrajFinal", each if [region_polygon] <> null then [region_polygon] else [Kraj], type text),
    Named     = Table.RenameColumns(Table.RemoveColumns(KrajFin, {"region_polygon"}), {{"Kraj", "KrajLookup"}, {"KrajFinal", "Kraj"}}),
    Typed     = Table.TransformColumnTypes(Named, {{"SOURADNICEX", type number}, {"SOURADNICEY", type number}}, "cs-CZ")
in
    Typed

// ---------- Query: Ref_CPI (ČSÚ average annual inflation -> exact unrounded cumulative CPI2010 matching SQL ref_cpi)
// Base year handled explicitly: CPI(BaseYear) = 100 whatever the rate column holds for that year (blank or 0);
// CPI(y) = CPI(y-1) * (1 + rate(y) / 100) for every later year. A missing rate after the base year, a gap in the years
// or a missing base year stops the refresh with an error instead of silently producing null for all later years.
// Tested by 2_Analysis/tests/test_reference_and_cpi.py against the SQL view ref_cpi (Python port of this logic).
let
    Raw      = ReadReferenceCsv("CPI_Czechia_2010_2021.csv"),
    Typed    = Table.TransformColumnTypes(Raw, {{"year", Int64.Type}, {"inflation_pct_czso", type nullable number}}, "en-US"),
    InRange  = Table.Buffer(Table.Sort(Table.SelectRows(Typed, each [year] >= BaseYear), {{"year", Order.Ascending}})),
    Years    = InRange[year],
    Rates    = InRange[inflation_pct_czso],
    Checked  = if List.Count(Years) = 0 or Years{0} <> BaseYear then error Error.Record("Ref_CPI", "Base year missing from the CPI file", BaseYear)
               else if Years <> List.Numbers(BaseYear, List.Count(Years)) then error Error.Record("Ref_CPI", "Years in the CPI file are not consecutive", Years)
               else if List.Contains(List.Skip(Rates, 1), null) then error Error.Record("Ref_CPI", "Inflation rate missing after the base year", Years)
               else Rates,
    CumVals  = List.Accumulate(List.Skip(Checked, 1), {100.0}, (state, r) => state & {List.Last(state) * (1.0 + r / 100.0)}),
    Indexed  = Table.AddIndexColumn(InRange, "Idx", 0, 1, Int64.Type),
    WithCpi  = Table.AddColumn(Indexed, "CPI2010", each CumVals{[Idx]}, type number),
    Keep     = Table.SelectColumns(WithCpi, {"year", "inflation_pct_czso", "CPI2010"}),
    Renamed  = Table.RenameColumns(Keep, {{"year", "Year"}, {"inflation_pct_czso", "InflationPct"}})
in
    Renamed

// ---------- Query: Ref_Parameters (disconnected single-row table exposing M parameters to DAX measures)
let
    Tbl = #table(
        type table [AnalysisEndDate = date, ReferenceDate = date, DataStartDate = date, DataEndDate = date, BaseYear = Int64.Type, AnalysisYear = Int64.Type],
        {{AnalysisEndDate, ReferenceDate, DataStartDate, DataEndDate, BaseYear, AnalysisYear}}
    )
in
    Tbl

// ---------- Query: Fact_Transactions
// Encoding 65001 = UTF-8, 1250 = Windows-1250. Locale "cs-CZ" reads decimal comma and dd.mm.yyyy dates.
let
    Raw      = ReadCsv("Uctenka.csv", ";", 65001),
    Typed    = Table.TransformColumnTypes(Raw, {{"CASTKA", type number}, {"DATUMNAKUPU", type date}}, "cs-CZ"),
    Renamed  = Table.RenameColumns(Typed, {{"IDUCTENKA", "TransactionID"}, {"IDPRODEJNA", "StoreID"}, {"IDZAMESTNANEC", "EmployeeID"},
                                           {"IDZAKAZNIK", "CustomerID"}, {"DATUMNAKUPU", "TransactionDate"}, {"CASTKA", "Amount"},
                                           {"CISLODANDOKLADU", "DocumentNumber"}}),
    InPeriod = Table.SelectRows(Renamed, each [TransactionDate] >= DataStartDate and [TransactionDate] <= DataEndDate),  // bounded to Dim_Date; excludes 4 post-period rows
    Blank    = Table.ReplaceValue(InPeriod, "", null, Replacer.ReplaceValue, {"CustomerID"}),                          // anonymous transactions
    Ids      = Table.TransformColumnTypes(Blank, {{"TransactionID", Int64.Type}, {"StoreID", Int64.Type}, {"EmployeeID", Int64.Type}, {"CustomerID", Int64.Type}}),
    // CustomerKey carries the relationship to Dim_Customer: 0 = anonymous. CustomerID stays blank for anonymous transactions,
    // so the measures Anonymous Share and ATV Uplift (ISBLANK on CustomerID) are unchanged. A blank key would make every
    // anonymous transaction disappear for RLS users once Dim_Customer has a security filter (RLS removes the blank member).
    Key      = Table.AddColumn(Ids, "CustomerKey", each if [CustomerID] = null then 0 else [CustomerID], Int64.Type)
in
    Key

// ---------- Query: Dim_Store (store + address + region, 9 coordinate corrections applied, IsOperating computed,
//            Revenue2010, Revenue2021, RevenuePerM2_2021, Growth_2010_2021 and ReviewFlag computed over the whole network)
let
    Stores   = ReadCsv("Prodejna.csv", ",", 1250),
    Joined   = Table.ExpandTableColumn(Table.NestedJoin(Stores, {"IDADRESA"}, Stg_AddressRegion, {"IDADRESA"}, "A", JoinKind.LeftOuter), "A",
                                       {"ULICE", "CISLOPOPISNE", "MESTO", "PSC", "SOURADNICEX", "SOURADNICEY", "Okres", "Kraj", "KrajLookup"}),
    Typed    = Table.TransformColumnTypes(Joined, {{"IDPRODEJNA", Int64.Type}, {"PLOCHA", type number}, {"PLANZAMESTNANCU", Int64.Type},
                                                   {"SOURADNICEX", type number}, {"SOURADNICEY", type number}}, "cs-CZ"),
    Renamed  = Table.RenameColumns(Typed, {{"IDPRODEJNA", "StoreID"}, {"NAZEV", "StoreName"}, {"PLOCHA", "AreaM2"}, {"OTVIRACIDOBA", "OpeningHours"},
                                           {"PLANZAMESTNANCU", "PlannedHeadcount"}, {"ULICE", "Street"}, {"CISLOPOPISNE", "HouseNumber"},
                                           {"MESTO", "Town"}, {"PSC", "PostalCode"}, {"SOURADNICEX", "Latitude"},      // source named latitude X
                                           {"SOURADNICEY", "Longitude"}, {"Okres", "District"}, {"Kraj", "Region"}, {"KrajLookup", "RegionLookup"}}),
    // Region corrections: town-name lookup returned wrong homonym region for 9 stores (5_Reference/Region_Corrections.csv; deduplicated on store_id)
    FixRaw   = Table.TransformColumns(Table.TransformColumnTypes(ReadReferenceCsv("Region_Corrections.csv"), {{"store_id", Int64.Type}}),
                                      {{"region_corrected", each Text.Replace(Text.Replace(Text.Replace(_, " kraj", ""), "Hlavní město Praha", "Praha"), "Kraj Vysočina", "Vysočina"), type text}}),
    Fix      = Table.Distinct(FixRaw, {"store_id"}),
    Merged   = Table.ExpandTableColumn(Table.NestedJoin(Renamed, {"StoreID"}, Fix, {"store_id"}, "F", JoinKind.LeftOuter), "F", {"region_corrected"}),
    Source   = Table.AddColumn(Merged, "RegionSource", each if [region_corrected] <> null or [Region] <> [RegionLookup] then "coordinates" else "lookup", type text),
    Final    = Table.AddColumn(Source, "RegionFinal", each if [region_corrected] <> null then [region_corrected] else [Region], type text),
    Swap     = Table.RenameColumns(Table.RemoveColumns(Final, {"Region", "region_corrected"}), {{"RegionFinal", "Region"}}),
    // Single-pass aggregation over Fact_Transactions for IsOperating + BaseYear / AnalysisYear revenue (avoids 3 separate scans)
    StoreAgg = Table.Buffer(Table.Group(Fact_Transactions, {"StoreID"}, {
                   {"TxAll", each Table.RowCount(_), Int64.Type},
                   {"Revenue2010", each List.Sum(Table.SelectRows(_, each Date.Year([TransactionDate]) = BaseYear)[Amount]), type nullable number},
                   {"Revenue2021", each List.Sum(Table.SelectRows(_, each Date.Year([TransactionDate]) = AnalysisYear)[Amount]), type nullable number}
               })),
    WithAgg  = Table.ExpandTableColumn(Table.NestedJoin(Swap, {"StoreID"}, StoreAgg, {"StoreID"}, "Agg", JoinKind.LeftOuter), "Agg",
                                       {"TxAll", "Revenue2010", "Revenue2021"}),
    OpFlag   = Table.AddColumn(WithAgg, "IsOperating", each [TxAll] <> null and [TxAll] > 0, type logical),     // FALSE for Store 175
    // Store performance columns computed at refresh across all operating stores (RLS cannot be removed in DAX).
    RpM2     = Table.AddColumn(OpFlag, "RevenuePerM2_2021", each if [IsOperating] and [AreaM2] > 0 and [Revenue2021] <> null then [Revenue2021] / [AreaM2] else null, type number),
    Growth   = Table.AddColumn(RpM2, "Growth_2010_2021", each if [IsOperating] and [Revenue2010] <> null and [Revenue2010] > 0 and [Revenue2021] <> null then [Revenue2021] / [Revenue2010] - 1 else null, type number),
    Scored   = Table.SelectRows(Growth, each [RevenuePerM2_2021] <> null and [Growth_2010_2021] <> null),
    Q25      = PercentileInc(Scored[RevenuePerM2_2021], 0.25),
    Median   = List.Median(Scored[Growth_2010_2021]),
    Flagged  = Table.AddColumn(Growth, "ReviewFlag", each [RevenuePerM2_2021] <> null and [Growth_2010_2021] <> null and [RevenuePerM2_2021] <= Q25 and [Growth_2010_2021] <= Median, type logical),
    Keep     = Table.RemoveColumns(Flagged, {"IDADRESA", "TxAll"})
in
    Keep

// ---------- Query: Dim_Employee (AgeBand in completed years; no names or birth date)
let
    Raw      = ReadCsv("zamestnanec.csv", ";", 1250),
    Typed    = Table.TransformColumnTypes(Raw, {{"IDZAMESTNANEC", Int64.Type}, {"IDPRODEJNA", Int64.Type},
                                                {"UVAZEK", type number}, {"DATUMNASTUPU", type date},
                                                {"DATUMODCHODU", type date}, {"DATUMNAROZENI", type date}}, "cs-CZ"),
    Position = Table.ReplaceValue(Typed, "pokladni", "pokladní", Replacer.ReplaceValue, {"POZICE"}),
    Age      = Table.AddColumn(Position, "Age", each CompletedYears([DATUMNAROZENI], ReferenceDate), Int64.Type),
    Band     = Table.AddColumn(Age, "AgeBand", each if [Age] = null then "Unknown" else if [Age] < 25 then "<25" else if [Age] < 35 then "25-34" else if [Age] < 45 then "35-44"
                                                    else if [Age] < 55 then "45-54" else if [Age] < 65 then "55-64" else "65+", type text),
    Active   = Table.AddColumn(Band, "IsActive", each [DATUMNASTUPU] <= ReferenceDate and ([DATUMODCHODU] = null or [DATUMODCHODU] > ReferenceDate), type logical),
    Keep     = Table.SelectColumns(Active, {"IDZAMESTNANEC", "IDPRODEJNA", "POZICE", "UVAZEK", "DATUMNASTUPU", "DATUMODCHODU", "POHLAVI", "AgeBand", "IsActive"}),
    Renamed  = Table.RenameColumns(Keep, {{"IDZAMESTNANEC", "EmployeeID"}, {"IDPRODEJNA", "StoreID"}, {"POZICE", "Position"}, {"UVAZEK", "FTE"},
                                          {"DATUMNASTUPU", "HireDate"}, {"DATUMODCHODU", "LeaveDate"}, {"POHLAVI", "Gender"}})
in
    Renamed

// ---------- Query: Dim_Customer (AgeBand in completed years + Region from Stg_AddressRegion; no names or e-mails)
let
    Raw      = ReadCsv("zakaznik.csv", ",", 1250),
    Typed    = Table.TransformColumnTypes(Raw, {{"IDZAKAZNIK", Int64.Type}, {"DATUMNAROZENI", type date}, {"DATUMREGISTRACE", type date}}, "cs-CZ"),
    Age      = Table.AddColumn(Typed, "Age", each CompletedYears([DATUMNAROZENI], ReferenceDate), Int64.Type),
    Band     = Table.AddColumn(Age, "AgeBand", each if [Age] = null then "Unknown" else if [Age] < 25 then "<25" else if [Age] < 35 then "25-34" else if [Age] < 45 then "35-44"
                                                    else if [Age] < 55 then "45-54" else if [Age] < 65 then "55-64" else "65+", type text),
    WithReg  = Table.ExpandTableColumn(Table.NestedJoin(Band, {"IDADRESA"}, Stg_AddressRegion, {"IDADRESA"}, "A", JoinKind.LeftOuter), "A", {"Kraj"}),
    CleanReg = Table.TransformColumns(WithReg, {{"Kraj", each if _ = null or _ = "" then "Unknown" else _, type text}}),
    Keep     = Table.SelectColumns(CleanReg, {"IDZAKAZNIK", "POHLAVI", "AgeBand", "DATUMREGISTRACE", "Kraj"}),
    Renamed  = Table.RenameColumns(Keep, {{"IDZAKAZNIK", "CustomerID"}, {"POHLAVI", "Gender"}, {"DATUMREGISTRACE", "RegistrationDate"}, {"Kraj", "Region"}}),
    // RegistrationDate reduced to the year: the full date adds re-identification risk and no measure needs it.
    RegYear  = Table.TransformColumns(Renamed, {{"RegistrationDate", each if _ = null then null else Date.Year(_), Int64.Type}}),
    Named    = Table.RenameColumns(RegYear, {{"RegistrationDate", "RegistrationYear"}}),
    WithKey  = Table.AddColumn(Named, "CustomerKey", each [CustomerID], Int64.Type),
    // Explicit member for anonymous transactions (CustomerKey 0), see Fact_Transactions[CustomerKey]
    Anon     = #table(type table [CustomerID = nullable Int64.Type, Gender = text, AgeBand = text, RegistrationYear = nullable Int64.Type, Region = text, CustomerKey = Int64.Type],
                      {{null, "Unknown", "Anonymous", null, "Unknown", 0}}),
    Final    = Table.Combine({WithKey, Anon})
in
    Final

// ---------- Query: Customer_Store (security bridge; hidden; one row per customer and store with at least one transaction)
// Related Customer_Store[StoreID] -> Dim_Store[StoreID] (many-to-one, single direction), so the store filter of the role reaches it.
// The Dim_Customer role filter looks up the permitted stores in it: a customer is visible only to users who may see a store where the customer bought.
let
    Pairs    = Table.SelectColumns(Table.SelectRows(Fact_Transactions, each [CustomerKey] <> 0), {"CustomerKey", "StoreID"}),
    Distinct = Table.Distinct(Pairs)
in
    Distinct

// ---------- Query: UserAccess (security mapping table for row-level security; hide it in report view)
// Schema (5_Reference/UserAccess.csv, UTF-8, comma): UserPrincipalName (text, the sign-in name), AccessLevel (Executive | Region | Store),
// Region (required when AccessLevel = Region, model spelling, e.g. "Jihočeský"), StoreID (required when AccessLevel = Store), Note.
// One row = one grant; a user with several grants has several rows. The file in the repository holds fictional example.com users;
// in production the table would come from a governed source (for example a security group export), not from a hand-edited CSV.
// Rows that are not valid are dropped here, so a malformed grant gives no access (default deny); the test
// 2_Analysis/tests/test_rls_logic.py rejects such rows before they reach the model.
let
    Raw      = ReadReferenceCsv("UserAccess.csv"),
    Blanks   = Table.ReplaceValue(Raw, "", null, Replacer.ReplaceValue, {"Region", "StoreID"}),
    Typed    = Table.TransformColumnTypes(Blanks, {{"UserPrincipalName", type text}, {"AccessLevel", type text}, {"Region", type nullable text}, {"StoreID", Int64.Type}}),
    Clean    = Table.TransformColumns(Typed, {{"UserPrincipalName", each Text.Lower(Text.Trim(_)), type text}, {"AccessLevel", Text.Trim, type text}}),
    Valid    = Table.SelectRows(Clean, each List.Contains({"Executive", "Region", "Store"}, [AccessLevel])
                                       and ([AccessLevel] <> "Region" or [Region] <> null)
                                       and ([AccessLevel] <> "Store" or [StoreID] <> null)),
    Distinct = Table.Distinct(Table.SelectColumns(Valid, {"UserPrincipalName", "AccessLevel", "Region", "StoreID"}))
in
    Distinct
