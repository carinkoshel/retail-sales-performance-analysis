"""Reference files, Power Query paths and the CPI: regression tests.

Run:  python tests/test_reference_and_cpi.py [--data <folder with the nine source CSV files>]

What is tested, and at what level:
  A. Paths (static, code-level): every file the Power Query code reads exists where the documented
     folder structure puts it. Reference files are read with ReadReferenceCsv from 5_Reference;
     source files with ReadCsv from 5_Reference/Source_Data. Source files are checked only with --data.
  B. Reference files load with the settings the M code uses and have the columns it reads.
  C. CPI: the SQL view ref_cpi, a Python port of the Power Query Ref_CPI logic run on the CSV file,
     the CSV's own rounded column and the rates hard-coded in analytics.py all agree; 2010 = 100;
     the base year is handled explicitly, and a missing rate after the base year is an error.
  D. Region corrections: the SQL override list equals 5_Reference/Region_Corrections.csv.
The M code itself has not been run in Power BI; part C tests a re-implementation of its logic.
"""

import argparse
import csv
import math
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
REF = os.path.join(ROOT, "5_Reference")
SRC = os.path.join(REF, "Source_Data")
M_FILE = os.path.join(ROOT, "4_BI_Model", "Power_Query_Import.m")
SQL02 = os.path.join(ROOT, "2_Analysis", "sql", "02_Data_Transformation.sql")
ANALYTICS = os.path.join(ROOT, "2_Analysis", "python", "analytics.py")

ok = True


def report(name, passed, level, detail=""):
    global ok
    ok &= passed
    print(
        f"[{'PASS' if passed else 'FAIL'}] [{level}] {name}"
        + (f": {detail}" if detail else "")
    )


def skip(name, reason):
    print(f"[SKIPPED] [Not yet verified] {name}: {reason}")


ap = argparse.ArgumentParser()
ap.add_argument("--data", default=None, help="folder with the nine source CSV files")
args = ap.parse_args()
m = open(M_FILE, encoding="utf-8").read()
m_code = "\n".join(
    line.split("//")[0] for line in m.splitlines()
)  # code without comments

# ---------------------------------------------------------------- A. paths
ref_calls = sorted(set(re.findall(r'ReadReferenceCsv\("([^"]+)"\)', m_code)))
src_calls = sorted(set(re.findall(r'ReadCsv\("([^"]+)"', m_code)))
report(
    "M code reads reference files only through ReadReferenceCsv",
    not (set(src_calls) & set(os.listdir(REF))) and len(ref_calls) == 4,
    "Static/code-level validation only",
    f"reference files {ref_calls}",
)
missing = [f for f in ref_calls if not os.path.isfile(os.path.join(REF, f))]
report(
    "every reference file read by the M code exists in 5_Reference",
    not missing,
    "Static/code-level validation only",
    "missing: " + ", ".join(missing) if missing else f"{len(ref_calls)} files found",
)
report(
    "folders are derived from the single parameter ProjectRoot (no absolute path in code)",
    'ProjectRoot & "5_Reference\\Source_Data\\"' in m_code
    and 'ProjectRoot & "5_Reference\\"' in m_code
    and not re.search(r'"[A-Za-z]:\\', m_code)
    and "CpiFilePath" not in m_code,
    "Static/code-level validation only",
)
report(
    "documented source folder exists (5_Reference/Source_Data with its README)",
    os.path.isfile(os.path.join(SRC, "README.txt")),
    "Static/code-level validation only",
)
if args.data:
    # same matching as run_sqlite.py: exact name, or an upload prefix such as 1794154992909_Uctenka.csv
    names = {
        n if n in src_calls else n.split("_", 1)[-1] for n in os.listdir(args.data)
    }
    absent = [f for f in src_calls if f not in names]
    report(
        "every source file read by the M code is present in the data folder",
        not absent,
        "Verified against the original source dataset",
        "missing: " + ", ".join(absent)
        if absent
        else f"{len(src_calls)} files: {src_calls}",
    )
else:
    skip("source files read by the M code", "give --data with the original files")

# ---------------------------------------------------------------- B. reference files load


def read_ref(name):
    with open(os.path.join(REF, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=","))


needed = {
    "CPI_Czechia_2010_2021.csv": {"year", "inflation_pct_czso"},
    "Region_Corrections.csv": {"store_id", "region_corrected"},
    "Address_Region_Polygon_Check.csv": {"address_id", "region_polygon"},
    "UserAccess.csv": {"UserPrincipalName", "AccessLevel", "Region", "StoreID"},
}
for name, cols in needed.items():
    rows = read_ref(name)
    have = set(rows[0].keys()) if rows else set()
    report(
        f"{name} loads as UTF-8 comma CSV with the columns the M code reads",
        bool(rows) and cols <= have,
        "Static/code-level validation only",
        f"{len(rows)} rows",
    )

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


csv_rows = read_ref("CPI_Czechia_2010_2021.csv")
m_cpi = m_ref_cpi(csv_rows, 2010)

sql = open(SQL02, encoding="utf-8").read()
view = re.search(r"CREATE VIEW ref_cpi AS.*?;", sql, re.S).group(0)
con = sqlite3.connect(":memory:")
con.execute(view)
sql_cpi = dict(con.execute("SELECT year, cpi_2010 FROM ref_cpi").fetchall())
sql_rates = dict(con.execute("SELECT year, inflation_pct FROM ref_cpi").fetchall())

report(
    "CPI 2010 = 100 (SQL and Power Query logic)",
    sql_cpi[2010] == 100.0 and m_cpi[2010] == 100.0,
    "Static/code-level validation only",
)
report(
    "CPI 2021 is about 124.74 (computed from the source rates, not hard-coded)",
    abs(m_cpi[2021] - 124.7373) < 0.001,
    "Static/code-level validation only",
    f"{m_cpi[2021]:.4f}",
)
diff = max(abs(sql_cpi[y] - m_cpi[y]) for y in sql_cpi)
report(
    "SQL ref_cpi and the Power Query Ref_CPI logic give the same CPI for every year",
    set(sql_cpi) == set(m_cpi) and diff < 1e-9,
    "Static/code-level validation only",
    f"{len(sql_cpi)} years, largest difference {diff:.1e}",
)
csv_rates = {int(r["year"]): float(r["inflation_pct_czso"] or 0) for r in csv_rows}
report(
    "inflation rates in the CSV equal the rates in the SQL view",
    csv_rates == sql_rates,
    "Static/code-level validation only",
)
rounded = max(abs(float(r["cpi_2010_100"]) - m_cpi[int(r["year"])]) for r in csv_rows)
report(
    "the CSV's rounded CPI column agrees to 0.005",
    rounded <= 0.005,
    "Static/code-level validation only",
    f"{rounded:.4f}",
)
a_rates = re.search(
    r"ANNUAL_INFLATION_PCT = \[([^\]]+)\]", open(ANALYTICS, encoding="utf-8").read()
).group(1)
a_rates = [float(x) for x in a_rates.split(",")]
report(
    "rates hard-coded in analytics.py equal the CSV",
    a_rates == [csv_rates[y] for y in sorted(csv_rates)],
    "Static/code-level validation only",
)

# edge cases of the base-year handling


def variant(change):
    rows = [dict(r) for r in csv_rows]
    change(rows)
    return rows


blank_base = m_ref_cpi(variant(lambda rs: rs[0].update(inflation_pct_czso="")), 2010)
report(
    "blank base-year rate: CPI 2010 still 100 and later years unchanged (no null propagation)",
    blank_base[2010] == 100.0 and abs(blank_base[2021] - m_cpi[2021]) < 1e-12,
    "Static/code-level validation only",
)
for label, change, expected in (
    (
        "missing rate after the base year",
        lambda rs: rs[5].update(inflation_pct_czso=""),
        "missing after the base year",
    ),
    ("gap in the years", lambda rs: rs.pop(6), "not consecutive"),
    ("base year absent", lambda rs: rs.pop(0), "Base year missing"),
):
    try:
        m_ref_cpi(variant(change), 2010)
        passed = False
    except ValueError as e:
        passed = expected.lower() in str(e).lower()
    report(f"{label} stops with an error", passed, "Static/code-level validation only")
report(
    "no CPI value is NaN or null",
    all(math.isfinite(v) for v in m_cpi.values()),
    "Static/code-level validation only",
)

# ---------------------------------------------------------------- D. region corrections
block = re.search(
    r"CREATE VIEW ref_region_override AS.*?\)\s*\)?\s*;", sql, re.S
).group(0)
sql_fix = {int(a): b for a, b in re.findall(r"\((\d+),\s*'([^']+)'\)", block)}


def short(region):
    return (
        region.replace(" kraj", "")
        .replace("Hlavní město Praha", "Praha")
        .replace("Kraj Vysočina", "Vysočina")
    )


csv_fix = {
    int(r["store_id"]): short(r["region_corrected"])
    for r in read_ref("Region_Corrections.csv")
}
report(
    "SQL region overrides equal Region_Corrections.csv (the file Power Query reads)",
    sql_fix == csv_fix and len(csv_fix) == 9,
    "Static/code-level validation only",
    f"{len(csv_fix)} stores",
)

print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
