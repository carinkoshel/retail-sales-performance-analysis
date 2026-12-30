"""Reference files and the inflation index (CPI).

A. The reference files load and have the columns the code reads.
B. CPI: the SQL view, the CSV and analytics.py all agree.
C. The region corrections in SQL equal the CSV.
"""

import csv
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


SQL = read_text("2_Analysis", "sql", "02_Data_Transformation.sql")
CSV_ROWS = read_ref("CPI_Czechia_2010_2021.csv")
CSV_RATES = {int(r["year"]): float(r["inflation_pct_czso"] or 0) for r in CSV_ROWS}


# ---------------------------------------------------------------- A. files
def test_source_folder_is_documented():
    assert os.path.isfile(os.path.join(REF, "Source_Data", "README.txt"))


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


# ---------------------------------------------------------------- B. CPI
def cpi_from_csv():
    """The index calculated again from the yearly rates: 2010 = 100."""
    index = {2010: 100.0}
    for year in range(2011, 2022):
        index[year] = index[year - 1] * (1 + CSV_RATES[year] / 100)
    return index


@pytest.fixture(scope="module")
def sql_cpi():
    """{year: (index, yearly rate)} from the SQL view."""
    view = re.search(r"CREATE VIEW ref_cpi AS.*?;", SQL, re.S).group(0)
    con = sqlite3.connect(":memory:")
    con.execute(view)
    rows = con.execute("SELECT year, cpi_2010, inflation_pct FROM ref_cpi")
    return {year: (index, rate) for year, index, rate in rows}


def test_sql_cpi_equals_the_index_from_the_csv(sql_cpi):
    index = {year: v[0] for year, v in sql_cpi.items()}
    assert index == pytest.approx(cpi_from_csv(), abs=1e-9)
    assert index[2021] == pytest.approx(124.7373, abs=0.001)


def test_inflation_rates_are_the_same_everywhere(sql_cpi):
    assert {year: v[1] for year, v in sql_cpi.items()} == CSV_RATES
    code = read_text("2_Analysis", "python", "analytics.py")
    rates = re.search(r"infl = \[([^\]]+)\]", code).group(1)
    in_python = [float(x) for x in rates.split(",")]
    assert in_python == [CSV_RATES[y] for y in sorted(CSV_RATES)]


def test_rounded_cpi_column_in_the_csv():
    cpi = cpi_from_csv()
    for row in CSV_ROWS:
        assert abs(float(row["cpi_2010_100"]) - cpi[int(row["year"])]) <= 0.005


# ---------------------------------------------------------------- C. region corrections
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
