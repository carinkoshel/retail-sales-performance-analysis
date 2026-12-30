"""Referential integrity (I01-I07), join multiplication (J01-J05) and guards on the Power BI code.

The clean fixture holds a town that appears twice with different capitals, to prove that
the address table is deduplicated before the join. The dirty fixture holds orphan keys, a date out of range,
a town missing from the lookup and duplicate override rows.
"""

import os
import sqlite3

import pytest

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


CONTROLS = [f"I0{i}" for i in range(1, 8)] + [f"J0{i}" for i in range(1, 6)]


def build(**kwargs):
    con = sqlite3.connect(":memory:")
    build_base_db(con, **kwargs)
    return con


def failed_rows(con):
    """Run the integrity query and return {control: number of failed rows}."""
    query = [s for s in statements(sql_03) if "'I01'" in s][0]
    return {r[0]: r[2] for r in con.execute(query)}


def test_clean_data_reports_only_the_duplicate_town():
    expected = dict.fromkeys(CONTROLS, 0) | {"I03": 1}
    assert failed_rows(build()) == expected


def test_dirty_data_reports_every_planted_error():
    expected = dict.fromkeys(CONTROLS, 0) | {"I01": 1, "I02": 1, "I03": 1, "I06": 2}
    assert failed_rows(build(dirty=True)) == expected


def test_region_override_is_applied_once_per_address():
    con = build(polygon=True)
    region = con.execute(
        "SELECT region, region_lookup FROM stg_address WHERE address_id = 'A2'"
    ).fetchall()
    assert region == [("Vysočina", "Jihomoravský")]
    found = failed_rows(con)
    assert (found["I07"], found["J01"], found["J03"]) == (1, 0, 0)


def test_transactions_outside_the_analysis_period_are_excluded():
    # T5 (2009) and T6 (2023) are outside the period, T1-T4 stay
    count = build(dirty=True).execute("SELECT COUNT(*) FROM fact_transaction")
    assert count.fetchone()[0] == 4


# Text checks: the M and DAX code cannot be run here, so only the presence of each rule is tested
STATIC_CHECKS = [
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


@pytest.mark.parametrize(
    "label, found", STATIC_CHECKS, ids=[c[0] for c in STATIC_CHECKS]
)
def test_power_bi_code_contains(label, found):
    assert found, label
