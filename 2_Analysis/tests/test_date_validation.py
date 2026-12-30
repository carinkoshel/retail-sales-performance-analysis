"""Date checks: impossible dates, completed ages, missing months, headcount.

The tests build small raw tables, run the control queries from the SQL scripts and compare the counts.
"""

import os
import re
import sqlite3

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SQL_DIR = os.path.join(HERE, "..", "sql")
SQL_02 = os.path.join(SQL_DIR, "02_Data_Transformation.sql")
SQL_05 = os.path.join(SQL_DIR, "05_Date_and_Temporal_Checks.sql")

VALID = [
    "29.02.2020",
    "31.12.2021",
    "01.01.2010",
    "28.02.2021",
]  # leap day 2020 is real
CALENDAR_INVALID = [
    "31.02.2021",
    "29.02.2021",
    "31.04.2021",
    "00.01.2021",
    "15.13.2021",
    "32.01.2021",
]  # right format, impossible date
BAD_FORMAT = ["1.1.2021", "2021-01-01", "01/01/2021", "01.01.21"]  # wrong format


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_impossible_and_badly_formatted_dates_are_counted():
    """SQLite turns 31 February into 3 March silently, so the control compares a round trip."""
    sql = read_text(SQL_05)
    control = [s for s in sql.split(";") if "calendar_invalid" in s][0]
    control = re.sub(r"^(\s*--.*\n)+", "", control.strip())

    con = sqlite3.connect(":memory:")
    values = VALID + CALENDAR_INVALID + BAD_FORMAT + [""]
    con.execute("CREATE TABLE raw_uctenka (DATUMNAKUPU TEXT)")
    con.execute(
        "CREATE TABLE raw_zamestnanec (DATUMNASTUPU TEXT, DATUMODCHODU TEXT, DATUMNAROZENI TEXT)"
    )
    con.execute("CREATE TABLE raw_zakaznik (DATUMNAROZENI TEXT, DATUMREGISTRACE TEXT)")
    con.executemany("INSERT INTO raw_uctenka VALUES (?)", [(v,) for v in values])
    con.executemany(
        "INSERT INTO raw_zamestnanec VALUES (?, ?, ?)", [(v, v, v) for v in values]
    )
    con.executemany("INSERT INTO raw_zakaznik VALUES (?, ?)", [(v, v) for v in values])

    results = con.execute(control).fetchall()
    assert results
    for name, table, column, tested, wrong_format, invalid in results:
        found = (tested, wrong_format, invalid)
        # a blank date is an error, except the leave date (C03): blank = still employed
        blank = 0 if name == "C03" else 1
        expected = (
            len(values) - 1 + blank,
            len(BAD_FORMAT) + blank,
            len(CALENDAR_INVALID),
        )
        assert found == expected, f"{name} {table}.{column}"


def test_ages_and_missing_months():
    """T03/T08: ages are completed years. T10/T10b: gaps are found even for a store with no rows."""
    sql = read_text(SQL_05)
    audit = [s for s in sql.split(";") if "'T10b'" in s][0]
    audit = re.sub(r"^(\s*--.*\n)+", "", audit.strip())
    c2 = sqlite3.connect(":memory:")
    c2.executescript("""
    CREATE TABLE stg_store (store_id INT, area_m2 REAL, is_operating INT);
    CREATE TABLE stg_employee (employee_id INT, store_id INT, hire_date TEXT, leave_date TEXT);
    CREATE TABLE stg_customer (customer_id INT, registration_date TEXT);
    CREATE TABLE fact_transaction (store_id INT, employee_id INT, customer_id INT, transaction_date TEXT);
    CREATE TABLE raw_zamestnanec (DATUMNASTUPU TEXT, DATUMNAROZENI TEXT);
    CREATE TABLE raw_zakaznik (DATUMREGISTRACE TEXT, DATUMNAROZENI TEXT);
    CREATE TABLE v_param (reference_date TEXT, data_end_date TEXT);
    INSERT INTO v_param VALUES ('2022-09-30', '2022-10-09');
    INSERT INTO stg_store VALUES (1, 300, 1), (2, 300, 1), (3, 300, 1), (4, 300, 1);""")
    months = [f"{y}-{m:02d}" for y in range(2010, 2022) for m in range(1, 13)]
    rows = []
    for ym in months:
        rows.append((1, ym))  # store 1: every month -> pass
        if not ym.startswith("2010"):
            rows.append((2, ym))  # store 2: nothing in 2010 -> a whole year missing
        if ym not in ("2021-03", "2021-07"):
            rows.append((3, ym))  # store 3: two months missing in 2021
            # store 4: operating but no transaction at all
    c2.executemany(
        "INSERT INTO fact_transaction VALUES (?, 1, NULL, ?)",
        [(s, ym + "-15") for s, ym in rows],
    )
    # T03 / T08: ages are completed years; boundary days and leap-day birthdays must be classified exactly
    EMP = [
        (
            "01.03.2008",
            "28.02.2024",
        ),  # 15 completed years, one day short of 16  -> fails
        (
            "01.03.2008",
            "01.03.2024",
        ),  # exactly 16                                -> passes
        (
            "01.01.1950",
            "31.12.2019",
        ),  # 69                                         -> passes
        (
            "01.03.1950",
            "01.03.2020",
        ),  # exactly 70                                 -> passes
        ("01.03.1950", "01.03.2021"),
    ]  # 71                                         -> fails
    CUS = [
        (
            "15.03.2007",
            "14.03.2022",
        ),  # 14, the day before the 15th birthday      -> fails
        (
            "15.03.2007",
            "15.03.2022",
        ),  # exactly 15                                 -> passes
        (
            "29.02.2008",
            "28.02.2023",
        ),  # leap-day birth, 14 on 28 Feb               -> fails
        (
            "29.02.2008",
            "01.03.2023",
        ),  # reached on 1 March in a non-leap year      -> passes
        (
            "29.02.2008",
            "29.02.2024",
        ),  # 16                                         -> passes
        ("01.03.2008", "01.03.2023"),
    ]  # exactly 15, but only 14.998 as days / 365.25 -> must pass
    c2.executemany(
        "INSERT INTO raw_zamestnanec VALUES (?, ?)",
        [(hire, birth) for birth, hire in EMP],
    )
    c2.executemany(
        "INSERT INTO raw_zakaznik VALUES (?, ?)", [(reg, birth) for birth, reg in CUS]
    )
    res = {
        r[0]: (r[2], r[3])
        for r in c2.execute(audit)
        if r[0] in ("T03", "T08", "T10", "T10b")
    }
    # control -> (tested, failed)
    assert res["T03"] == (5, 2)
    assert res["T08"] == (6, 2)
    assert res["T10"] == (4 * 144, 0 + 12 + 2 + 144)
    assert res["T10b"] == (8, 0 + 1 + 1 + 2)


def test_store_without_employee_records_has_missing_headcount_not_zero():
    view = [
        s for s in read_text(SQL_02).split(";") if "CREATE VIEW v_store_staffing" in s
    ][0]
    view = view[view.index("CREATE VIEW") :]
    c3 = sqlite3.connect(":memory:")
    c3.executescript("""
    CREATE TABLE stg_store (store_id INT, planned_headcount INT);
    CREATE TABLE stg_employee (employee_id INT, store_id INT, hire_date TEXT, leave_date TEXT, fte REAL, is_active INT);
    CREATE TABLE v_param (reference_date TEXT, analysis_end_date TEXT);
    INSERT INTO v_param VALUES ('2022-09-30', '2021-12-31');
    INSERT INTO stg_store VALUES (1, 5), (2, 5), (3, 5);
    INSERT INTO stg_employee VALUES (1, 1, '2015-01-01', NULL, 1.0, 1), (2, 2, '2012-01-01', '2020-06-30', 1.0, 0), (3, 1, '2022-03-01', NULL, 1.0, 1);""")
    c3.execute(view)
    got = {
        r[0]: (r[1], r[2], r[3])
        for r in c3.execute(
            "SELECT store_id, hr_status, active_period_end, active_reference FROM v_store_staffing"
        )
    }
    want = {
        1: ("active", 1, 2),
        2: ("zero active", 0, 0),
        3: ("no HR records", None, None),
    }  # store 1: the employee hired in 2022 is not counted at 2021-12-31
    assert got == want


@pytest.mark.parametrize("path", [SQL_02, SQL_05], ids=os.path.basename)
def test_no_age_is_calculated_as_days_divided_by_365_25(path):
    code = re.sub(r"(--|//)[^\n]*", "", read_text(path))
    assert "365.25" not in code
