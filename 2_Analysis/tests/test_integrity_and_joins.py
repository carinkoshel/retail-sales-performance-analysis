"""Tests for referential integrity gates (I01-I07), join-multiplication invariants (J01-J05),
and static BI/M structural guards.

Exercises both a clean fixture (including a duplicate case-colliding ObecKraj town key to prove
stg_address deduplication prevents join multiplication) and a dirty fixture (orphan FKs, out-of-range
transaction dates, missing town lookup, and duplicate override keys).

Run: python tests/test_integrity_and_joins.py   (exit code 1 on any failed check)
"""

import os
import sqlite3
import sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(os.path.join(here, "..", ".."))
sql_02 = open(
    os.path.join(here, "..", "sql", "02_Data_Transformation.sql"), encoding="utf-8"
).read()
sql_03 = open(
    os.path.join(here, "..", "sql", "03_Data_Quality_Checks.sql"), encoding="utf-8"
).read()
pq_m = open(
    os.path.join(root, "4_BI_Model", "Power_Query_Import.m"), encoding="utf-8"
).read()
dax_md = open(
    os.path.join(root, "4_BI_Model", "DAX_Measures.md"), encoding="utf-8"
).read()


def statements(text):
    buf = []
    for line in text.splitlines():
        buf.append(line)
        if sqlite3.complete_statement("\n".join(buf)):
            stmt = "\n".join(buf).strip()
            buf = []
            if any(
                line.strip() and not line.strip().startswith("--")
                for line in stmt.splitlines()
            ):
                yield stmt


def build_base_db(con, dirty=False, polygon=False):
    con.executescript("""
    CREATE TABLE raw_uctenka (IDUCTENKA TEXT, IDPRODEJNA TEXT, IDZAMESTNANEC TEXT, IDZAKAZNIK TEXT, DATUMNAKUPU TEXT, CASTKA TEXT, CISLODANDOKLADU TEXT);
    CREATE TABLE raw_zamestnanec (IDZAMESTNANEC TEXT, IDPRODEJNA TEXT, POZICE TEXT, UVAZEK TEXT, DATUMNASTUPU TEXT, DATUMODCHODU TEXT, DATUMNAROZENI TEXT);
    CREATE TABLE raw_zakaznik (IDZAKAZNIK TEXT, POHLAVI TEXT, DATUMNAROZENI TEXT, DATUMREGISTRACE TEXT, IDADRESA TEXT, EMAIL TEXT);
    CREATE TABLE raw_adresa (IDADRESA TEXT, ULICE TEXT, CISLOPOPISNE TEXT, MESTO TEXT, PSC TEXT, SOURADNICEX TEXT, SOURADNICEY TEXT);
    CREATE TABLE raw_prodejna (IDPRODEJNA TEXT, NAZEV TEXT, PLOCHA TEXT, OTVIRACIDOBA TEXT, PLANZAMESTNANCU TEXT, IDADRESA TEXT);
    CREATE TABLE raw_sklad (IDSKLAD TEXT, TYP TEXT, IDADRESA TEXT);
    CREATE TABLE raw_sklad_prodejna (IDSKLAD TEXT, IDPRODEJNA TEXT);
    CREATE TABLE raw_obec_kraj (Mesto TEXT, Okres TEXT, Kraj TEXT);
    """)
    con.executemany(
        "INSERT INTO raw_adresa VALUES (?, ?, '1', ?, '110 00', '50,0', '14,4')",
        [
            ("A1", "Ulice 1", "Kladno"),
            ("A2", "Ulice 2", "Brno"),
            ("A3", "Ulice 3", "NoSuchTown" if dirty else "Kladno"),
        ],
    )
    con.executemany(
        "INSERT INTO raw_obec_kraj VALUES (?, ?, ?)",
        [
            ("Kladno", "Kladno", "Středočeský kraj"),
            (
                "kladno",
                "Kladno",
                "DupeCaseRegion",
            ),  # case-colliding duplicate town key!
            ("Brno", "Brno-město", "Jihomoravský kraj"),
        ],
    )
    con.executemany(
        "INSERT INTO raw_prodejna VALUES (?, ?, '400', '8-20h', '8', ?)",
        [("1", "Store 1", "A1"), ("2", "Store 2", "A2")],
    )
    con.executemany(
        "INSERT INTO raw_zamestnanec VALUES (?, ?, 'pokladní', '1', '01.01.2010', '', '01.01.1985')",
        [("E1", "1"), ("E2", "2")],
    )
    con.executemany(
        "INSERT INTO raw_zakaznik VALUES (?, 'žena', '01.01.1990', '01.01.2015', ?, 'a@b.cz')",
        [("C1", "A3"), ("C2", "MISSING_ADDR" if dirty else "A2")],
    )
    con.executemany(
        "INSERT INTO raw_sklad VALUES ('W1', 'centrální', ?)",
        [("A_ORPHAN" if dirty else "A1",)],
    )
    con.executemany(
        "INSERT INTO raw_sklad_prodejna VALUES (?, ?)",
        [("W_ORPHAN" if dirty else "W1", "1")],
    )
    con.executemany(
        "INSERT INTO raw_uctenka VALUES (?, ?, ?, ?, ?, '1000,0', ?)",
        [
            ("T1", "1", "E1", "C1", "15.05.2010", "D1"),
            ("T2", "1", "E1", "", "15.05.2021", "D2"),
            ("T3", "2", "E2", "C2", "15.05.2010", "D3"),
            ("T4", "2", "E2", "", "15.05.2021", "D4"),
            ("T5", "1", "E1", "C1", "01.01.2009" if dirty else "01.06.2022", "D5"),
            ("T6", "1", "E1", "", "15.10.2023", "D6"),
        ],
    )  # post-period, filtered out by fact_transaction

    if polygon:  # region of address A2 from the boundary join differs from the lookup (Brno -> Jihomoravský kraj)
        con.execute(
            "CREATE TABLE raw_address_region_polygon (address_id TEXT, town TEXT, region_lookup TEXT, region_polygon TEXT)"
        )
        con.executemany(
            "INSERT INTO raw_address_region_polygon VALUES (?, ?, ?, ?)",
            [
                ("A2", "Brno", "Jihomoravský", "Vysočina"),
                ("A2", "Brno", "Jihomoravský", "Vysočina"),
            ],
        )  # duplicate row on purpose
    for stmt in statements(sql_02):
        con.execute(stmt)


ok = True
q3_stmt = [s for s in statements(sql_03) if "'I01'" in s][0]

# 1. Clean path (with duplicate case-colliding ObecKraj row: stg_address must STILL preserve raw_adresa row count)
c_clean = sqlite3.connect(":memory:")
build_base_db(c_clean, dirty=False)
got_clean = {r[0]: r[2] for r in c_clean.execute(q3_stmt).fetchall()}
# I03 must report 1 duplicate case-folded key in ObecKraj, while J01..J05 MUST ALL BE 0 thanks to stg_address deduplication!
expected_clean = {
    "I01": 0,
    "I02": 0,
    "I03": 1,
    "I04": 0,
    "I05": 0,
    "I06": 0,
    "I07": 0,
    "J01": 0,
    "J02": 0,
    "J03": 0,
    "J04": 0,
    "J05": 0,
}
for k, exp in expected_clean.items():
    good = got_clean.get(k) == exp
    ok &= good
    print(
        f"clean {k}: got {got_clean.get(k)} (expected {exp}) -> {'PASS' if good else 'FAIL'}"
    )

# 2. Dirty path: orphan customer address (I01=1), missing town lookup (I02=1), duplicate ObecKraj (I03=1), orphan warehouse FK (I06=2)
c_dirty = sqlite3.connect(":memory:")
build_base_db(c_dirty, dirty=True)
got_dirty = {r[0]: r[2] for r in c_dirty.execute(q3_stmt).fetchall()}
expected_dirty = {
    "I01": 1,
    "I02": 1,
    "I03": 1,
    "I04": 0,
    "I05": 0,
    "I06": 2,
    "I07": 0,
    "J01": 0,
    "J02": 0,
    "J03": 0,
    "J04": 0,
    "J05": 0,
}
for k, exp in expected_dirty.items():
    good = got_dirty.get(k) == exp
    ok &= good
    print(
        f"dirty {k}: got {got_dirty.get(k)} (expected {exp}) -> {'PASS' if good else 'FAIL'}"
    )

# 2b. Boundary-region override: applied once per address (duplicate rows must not multiply), lookup region kept, I07 reports the duplicate
c_poly = sqlite3.connect(":memory:")
build_base_db(c_poly, polygon=True)
reg = c_poly.execute(
    "SELECT region, region_lookup FROM stg_address WHERE address_id = 'A2'"
).fetchall()
good_poly = reg == [("Vysočina", "Jihomoravský")]
ok &= good_poly
print(
    f"polygon override: A2 region/lookup = {reg} (expected [('Vysočina', 'Jihomoravský')]) -> {'PASS' if good_poly else 'FAIL'}"
)
got_poly = {r[0]: r[2] for r in c_poly.execute(q3_stmt).fetchall()}
good_i07 = (
    got_poly.get("I07") == 1 and got_poly.get("J01") == 0 and got_poly.get("J03") == 0
)
ok &= good_i07
print(
    f"polygon override duplicate: I07 = {got_poly.get('I07')} (expected 1), J01 = {got_poly.get('J01')}, J03 = {got_poly.get('J03')} (expected 0) -> {'PASS' if good_i07 else 'FAIL'}"
)

# Assert pre-2010 date was filtered out by fact_transaction lower bound (5 rows expected in dirty fact_transaction? Wait: T5 was 2009 -> excluded, so T1..T4 kept = 4)
n_dirty_fact = c_dirty.execute("SELECT COUNT(*) FROM fact_transaction").fetchone()[0]
good_lb = n_dirty_fact == 4
ok &= good_lb
print(
    f"fact_transaction lower/upper date bounds in dirty fixture: {n_dirty_fact} rows (expected 4) -> {'PASS' if good_lb else 'FAIL'}"
)

# 3. Static guards on Power Query M & DAX
checks = [
    ("Ref_CPI query present in Power_Query_Import.m", "Query: Ref_CPI" in pq_m),
    (
        "Ref_Parameters table present in Power_Query_Import.m",
        "Query: Ref_Parameters" in pq_m,
    ),
    (
        "Active Headcount at Period End reads Ref_Parameters",
        "Ref_Parameters[AnalysisEndDate]" in dax_md,
    ),
    (
        "Stg_AddressRegion deduplicates TownKey in M",
        "Table.Distinct(Table.Sort(RegKey" in pq_m,
    ),
    (
        "Dim_Store deduplicates Region_Corrections store_id in M",
        'Table.Distinct(FixRaw, {"store_id"})' in pq_m,
    ),
    (
        "CompletedYears null-guarded in M",
        "if dob = null or refDate = null then null" in pq_m,
    ),
    (
        "Revenue per m2 filters IsOperating in DAX",
        "CALCULATE ( MAX ( Dim_Store[IsOperating] ) ) = TRUE ()" in dax_md,
    ),
    (
        "Active Headcount filters IsOperating in DAX",
        "Dim_Employee[IsActive] = TRUE (), Dim_Store[IsOperating] = TRUE ()" in dax_md,
    ),
    (
        "Staffing Gap guards ISBLANK in DAX",
        "IF ( ISBLANK ( [Active Headcount] ), BLANK ()" in dax_md,
    ),
    (
        "Period Is Complete checks both lower and upper date bounds in DAX",
        "MinPriorSupported" in dax_md,
    ),
]
for label, cond in checks:
    ok &= cond
    print(f"static {label}: {'PASS' if cond else 'FAIL'}")

sys.exit(0 if ok else 1)
