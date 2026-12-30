"""Reference files, Power Query paths and the inflation index (CPI).

A. Every file the Power Query code reads exists where the documented folder structure puts it.
B. The reference files load and have the columns the code reads.
C. CPI: the SQL view, a Python copy of the Power Query logic, the CSV and analytics.py all agree.
D. The region corrections in SQL equal the CSV.

The M code itself is not run here; part C tests a re-implementation of its logic.
"""

import csv
import math
import os
import re
import sqlite3

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
REF = os.path.join(ROOT, "5_Reference")


def read_text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def read_ref(name):
    with open(os.path.join(REF, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=","))


M_CODE = "\n".join(  # code without comments
    line.split("//")[0]
    for line in read_text("4_BI_Model", "Power_Query_Import.m").splitlines()
)
SQL = read_text("2_Analysis", "sql", "02_Data_Transformation.sql")
REF_CALLS = set(re.findall(r'ReadReferenceCsv\("([^"]+)"\)', M_CODE))
SRC_CALLS = set(re.findall(r'ReadCsv\("([^"]+)"', M_CODE))
CSV_ROWS = read_ref("CPI_Czechia_2010_2021.csv")
CSV_RATES = {int(r["year"]): float(r["inflation_pct_czso"] or 0) for r in CSV_ROWS}


# ---------------------------------------------------------------- A. paths
def test_reference_files_are_read_from_the_reference_folder():
    assert len(REF_CALLS) == 3
    assert REF_CALLS <= set(os.listdir(REF))
    assert not SRC_CALLS & set(os.listdir(REF))


def test_folders_come_from_one_parameter():
    assert 'ProjectRoot & "5_Reference\\Source_Data\\"' in M_CODE
    assert 'ProjectRoot & "5_Reference\\"' in M_CODE
    assert not re.search(r'"[A-Za-z]:\\', M_CODE), "absolute path in the code"
    assert "CpiFilePath" not in M_CODE


def test_source_folder_is_documented():
    assert os.path.isfile(os.path.join(REF, "Source_Data", "README.txt"))


def test_source_files_are_present(data_dir):
    if data_dir is None:
        pytest.skip("needs the source files: pytest --data <folder>")
    # exact name, or an export prefix such as 1794154992909_Uctenka.csv
    names = {n if n in SRC_CALLS else n.split("_", 1)[-1] for n in os.listdir(data_dir)}
    assert SRC_CALLS <= names


# ---------------------------------------------------------------- B. reference files
@pytest.mark.parametrize(
    "name, columns",
    [
        ("CPI_Czechia_2010_2021.csv", {"year", "inflation_pct_czso"}),
        ("Region_Corrections.csv", {"store_id", "region_corrected"}),
        ("Address_Region_Polygon_Check.csv", {"address_id", "region_polygon"}),
    ],
)
def test_reference_file_has_the_columns_read(name, columns):
    rows = read_ref(name)
    assert rows
    assert columns <= set(rows[0])


# ---------------------------------------------------------------- C. CPI
def m_ref_cpi(rows, base_year):
    """Python port of the Ref_CPI query in Power_Query_Import.m (same steps, same errors)."""
    in_range = sorted(
        (
            (int(r["year"]), r["inflation_pct_czso"])
            for r in rows
            if int(r["year"]) >= base_year
        ),
        key=lambda x: x[0],
    )
    years = [y for y, _ in in_range]
    rates = [None if v in ("", None) else float(v) for _, v in in_range]
    if not years or years[0] != base_year:
        raise ValueError("Base year missing from the CPI file")
    if years != list(range(base_year, base_year + len(years))):
        raise ValueError("Years in the CPI file are not consecutive")
    if None in rates[1:]:
        raise ValueError("Inflation rate missing after the base year")
    cum = [100.0]
    for r in rates[1:]:
        cum.append(cum[-1] * (1.0 + r / 100.0))
    return dict(zip(years, cum))


@pytest.fixture(scope="module")
def sql_cpi():
    """{year: (index, yearly rate)} from the SQL view."""
    view = re.search(r"CREATE VIEW ref_cpi AS.*?;", SQL, re.S).group(0)
    con = sqlite3.connect(":memory:")
    con.execute(view)
    rows = con.execute("SELECT year, cpi_2010, inflation_pct FROM ref_cpi")
    return {year: (index, rate) for year, index, rate in rows}


def test_cpi_values():
    cpi = m_ref_cpi(CSV_ROWS, 2010)
    assert cpi[2010] == 100.0
    assert cpi[2021] == pytest.approx(124.7373, abs=0.001)
    assert all(math.isfinite(v) for v in cpi.values())


def test_sql_cpi_equals_power_query_cpi(sql_cpi):
    index = {year: v[0] for year, v in sql_cpi.items()}
    assert index == pytest.approx(m_ref_cpi(CSV_ROWS, 2010), abs=1e-9)


def test_inflation_rates_are_the_same_everywhere(sql_cpi):
    assert {year: v[1] for year, v in sql_cpi.items()} == CSV_RATES
    code = read_text("2_Analysis", "python", "analytics.py")
    rates = re.search(r"infl = \[([^\]]+)\]", code).group(1)
    in_python = [float(x) for x in rates.split(",")]
    assert in_python == [CSV_RATES[y] for y in sorted(CSV_RATES)]


def test_rounded_cpi_column_in_the_csv():
    cpi = m_ref_cpi(CSV_ROWS, 2010)
    for row in CSV_ROWS:
        assert abs(float(row["cpi_2010_100"]) - cpi[int(row["year"])]) <= 0.005


def test_blank_base_year_rate_changes_nothing():
    rows = [dict(r) for r in CSV_ROWS]
    rows[0]["inflation_pct_czso"] = ""
    assert m_ref_cpi(rows, 2010) == pytest.approx(m_ref_cpi(CSV_ROWS, 2010))


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda rows: rows[5].update(inflation_pct_czso=""), "missing after the base"),
        (lambda rows: rows.pop(6), "not consecutive"),
        (lambda rows: rows.pop(0), "Base year missing"),
    ],
    ids=["missing rate", "gap in the years", "no base year"],
)
def test_bad_cpi_file_stops_with_an_error(change, message):
    rows = [dict(r) for r in CSV_ROWS]
    change(rows)
    with pytest.raises(ValueError, match=message):
        m_ref_cpi(rows, 2010)


# ---------------------------------------------------------------- D. region corrections
def short(region):
    return (
        region.replace(" kraj", "")
        .replace("Hlavní město Praha", "Praha")
        .replace("Kraj Vysočina", "Vysočina")
    )


def test_region_corrections_in_sql_equal_the_csv():
    pattern = r"CREATE VIEW ref_region_override AS.*?\)\s*\)?\s*;"
    block = re.search(pattern, SQL, re.S).group(0)
    in_sql = {int(a): b for a, b in re.findall(r"\((\d+),\s*'([^']+)'\)", block)}
    in_csv = {
        int(r["store_id"]): short(r["region_corrected"])
        for r in read_ref("Region_Corrections.csv")
    }
    assert len(in_csv) == 9
    assert in_sql == in_csv
