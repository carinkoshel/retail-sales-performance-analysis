"""Integrity gates (I01-I12), join multiplication (J01-J05) and guards on the Power BI code.

The clean fixture holds a town that appears twice with different capitals, to prove that
the address table is deduplicated before the join. The dirty fixture holds orphan keys, a date out of range,
a town missing from the lookup and transactions with a repeated ID, an unknown store and an invalid amount.
Every gate is shown to fail at least once.
"""

import os
import sqlite3
import subprocess
import sys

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


def build_base_db(con, dirty=False, polygon=False, extra=(), sql=sql_02):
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
            # after the data period: the four documented rows that fact_transaction leaves out
            ("T6", "1", "E1", "", "15.10.2023", "D6"),
            ("T7", "1", "E1", "", "16.10.2023", "D7"),
            ("T8", "1", "E1", "", "17.10.2023", "D8"),
            ("T9", "1", "E1", "", "18.10.2023", "D9"),
        ],
    )
    if dirty:
        con.executemany(
            "INSERT INTO raw_uctenka VALUES (?, ?, ?, ?, '15.05.2015', ?, 'D')",
            [
                ("T4", "2", "E2", "", "1000,0"),  # repeated transaction ID
                ("T10", "999", "E1", "", "1000,0"),  # unknown store
                ("T11", "1", "E999", "", "1000,0"),  # unknown employee
                ("T12", "1", "E1", "C999", "1000,0"),  # unknown customer
                ("T13", "1", "E1", "", "abc"),  # not a number
                ("T14", "1", "E1", "", "-50,0"),  # not positive
            ],
        )
    for statement in extra:  # one more planted error
        con.execute(statement)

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
    for stmt in statements(sql):
        con.execute(stmt)


CONTROLS = [f"I{i:02d}" for i in range(1, 13)] + [f"J0{i}" for i in range(1, 6)]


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
    expected = dict.fromkeys(CONTROLS, 0) | {
        "I01": 1,
        "I02": 1,
        "I03": 1,
        "I06": 2,
        "I08": 1,
        "I09": 1,
        "I10": 2,
        "I11": 2,
        "I12": 1,
    }
    assert failed_rows(build(dirty=True)) == expected


# Each planted error and the gates that must catch it
PLANTED = {
    "duplicate address": (
        "INSERT INTO raw_adresa SELECT * FROM raw_adresa WHERE IDADRESA = 'A1'",
        {"J02", "J04", "J05"},
    ),
    "duplicate store": (
        "INSERT INTO raw_prodejna SELECT * FROM raw_prodejna WHERE IDPRODEJNA = '1'",
        {"J04", "J05"},
    ),
    "duplicate customer": (
        "INSERT INTO raw_zakaznik SELECT * FROM raw_zakaznik WHERE IDZAKAZNIK = 'C1'",
        {"J04"},
    ),
    "duplicate address of a customer": (
        "INSERT INTO raw_adresa SELECT * FROM raw_adresa WHERE IDADRESA = 'A3'",
        {"J03"},
    ),
    "impossible date": (
        "INSERT INTO raw_uctenka VALUES ('T20', '1', 'E1', '', '31.02.2015', '10,0', 'D')",
        {"I05"},
    ),
    "amount with a thousands separator": (
        "INSERT INTO raw_uctenka VALUES ('T20', '1', 'E1', '', '15.05.2015', '1.234,50', 'D')",
        {"I11"},
    ),
}


@pytest.mark.parametrize("name", PLANTED)
def test_planted_error_is_caught(name):
    statement, gates = PLANTED[name]
    found = failed_rows(build(extra=[statement]))
    assert gates <= {gate for gate, rows in found.items() if rows}


# Two gates guard the SQL itself, so the error is planted in the code
def test_gate_catches_a_town_table_that_is_not_deduplicated():
    broken = sql_02.replace(") WHERE rn = 1;", ");").replace(
        "CREATE UNIQUE INDEX ix_ref_town", "CREATE INDEX ix_ref_town"
    )
    assert broken != sql_02
    assert failed_rows(build(sql=broken))["J01"] > 0


def test_gate_catches_a_store_listed_twice_in_the_corrections():
    broken = sql_02.replace(
        "(36,'Pardubický'))", "(36,'Pardubický'), (36,'Pardubický'))"
    )
    assert broken != sql_02
    assert failed_rows(build(sql=broken))["I04"] == 1


def test_run_stops_before_the_analysis_when_a_gate_fails(tmp_path):
    source = tmp_path / "source"
    scripts = os.path.join(here, "..")
    demo = [sys.executable, os.path.join(here, "make_demo_data.py")]
    subprocess.run([*demo, "--out", str(source)], check=True)
    with open(source / "Uctenka.csv", encoding="utf-8-sig") as f:
        first_row = f.readlines()[1]
    with open(source / "Uctenka.csv", "a", encoding="utf-8") as f:
        f.write(first_row)
    pipeline = [sys.executable, os.path.join(scripts, "run_sqlite.py")]
    run = subprocess.run(
        [*pipeline, "--data", str(source), "--quiet"], capture_output=True, text=True
    )
    assert run.returncode == 1
    assert "I08" in run.stderr
    assert "04_Analytical_Queries.sql" not in run.stdout


def test_region_rule_reads_the_boundary_file():
    query = [s for s in statements(sql_03) if "'DQ32'" in s][0]
    rules = {r[0]: r[3:5] for r in build(polygon=True).execute(query)}
    assert rules["DQ32"] == (
        2,
        1,
    )  # store 2 stands in Vysočina, the lookup says Jihomoravský


def test_region_override_is_applied_once_per_address():
    con = build(polygon=True)
    region = con.execute(
        "SELECT region, region_lookup FROM stg_address WHERE address_id = 'A2'"
    ).fetchall()
    assert region == [("Vysočina", "Jihomoravský")]
    found = failed_rows(con)
    assert (found["I07"], found["J01"], found["J03"]) == (1, 0, 0)


def test_transactions_outside_the_analysis_period_are_excluded():
    # T5 (2009) and T6 (2023) are outside the period, T1-T3 stay
    count = build(dirty=True).execute(
        "SELECT COUNT(*) FROM fact_transaction WHERE transaction_id IN ('T1', 'T2', 'T3', 'T5', 'T6')"
    )
    assert count.fetchone()[0] == 3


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
