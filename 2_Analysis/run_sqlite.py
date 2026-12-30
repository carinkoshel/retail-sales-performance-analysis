"""Load the source CSV files into SQLite and run the SQL scripts.

Usage:  python run_sqlite.py --data ../5_Reference/Source_Data [--db retail.db] [--quiet]

The CSV files are loaded as text into raw_* tables (nothing is converted on load);
all cleaning happens in 02_Data_Transformation.sql.

The run stops after the first script with a failed gate, so no analysis is made from bad data.

A database saved with --db holds the source tables, including names, e-mails and birth dates:
delete it after use and never share it.
"""

import argparse
import glob
import os
import sqlite3
import sys
import pandas as pd

# file name suffix -> (raw table, delimiter, encoding)
SOURCES = {
    "Uctenka": ("raw_uctenka", ";", "utf-8-sig"),
    "zamestnanec": ("raw_zamestnanec", ";", "cp1250"),
    "zakaznik": ("raw_zakaznik", ",", "cp1250"),
    "Adresa": ("raw_adresa", ";", "cp1250"),
    "Prodejna": ("raw_prodejna", ",", "cp1250"),
    "Sklad": ("raw_sklad", ",", "cp1250"),
    "SkladProdejna": ("raw_sklad_prodejna", ",", "utf-8-sig"),
    "ObecKraj": ("raw_obec_kraj", ",", "cp1250"),
}
SCRIPTS = [
    "01_Data_Inspection.sql",
    "02_Data_Transformation.sql",
    "03_Data_Quality_Checks.sql",
    "05_Date_and_Temporal_Checks.sql",  # before the analysis, because its gates can stop the run
    "04_Analytical_Queries.sql",
]


def load(con, data_dir):
    for key, (table, sep, enc) in SOURCES.items():
        matches = [
            p
            for p in glob.glob(os.path.join(data_dir, f"*{key}.csv"))
            if os.path.basename(p).endswith(f"{key}.csv")
        ]
        # exact file name wins over longer names that end with the same text (e.g. Sklad vs SkladProdejna)
        exact = [
            p
            for p in matches
            if os.path.basename(p) in (f"{key}.csv",)
            or os.path.basename(p).split("_", 1)[-1] == f"{key}.csv"
        ]
        if not matches:
            sys.exit(f"Source file not found: *{key}.csv in {data_dir}")
        path = (exact or matches)[0]
        df = pd.read_csv(path, sep=sep, encoding=enc, dtype=str, keep_default_na=False)
        df.to_sql(table, con, if_exists="replace", index=False)
        print(f"loaded {table}: {len(df):,} rows")
    # Region of each address from the spatial join to the official region boundaries (5_Reference; optional, see geo_region_check.py)
    poly = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
        "5_Reference",
        "Address_Region_Polygon_Check.csv",
    )
    if os.path.exists(poly):
        df = pd.read_csv(poly, encoding="utf-8", dtype=str, keep_default_na=False)
        # The file belongs to the source addresses. For other data (the generated test data) most IDs are unknown:
        # leave it out. A few unknown IDs are a real defect and are still reported by gate I07.
        known = {r[0] for r in con.execute("SELECT IDADRESA FROM raw_adresa")}
        if df["address_id"].isin(known).mean() < 0.5:
            con.execute("DROP TABLE IF EXISTS raw_address_region_polygon")
            print("skipped Address_Region_Polygon_Check.csv: it is for other data")
        else:
            df.to_sql(
                "raw_address_region_polygon", con, if_exists="replace", index=False
            )
            print(f"loaded raw_address_region_polygon: {len(df):,} rows")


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


def label(stmt):
    for line in stmt.splitlines():
        if line.startswith("-- Q"):
            return line[3:].strip()
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--db", default=":memory:")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    con = sqlite3.connect(a.db)
    load(con, a.data)
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sql")
    for name in SCRIPTS:
        failed = []
        print(f"\n=== {name}")
        with open(os.path.join(here, name), encoding="utf-8") as f:
            text = f.read()
        for stmt in statements(text):
            first = (
                next(
                    line
                    for line in stmt.splitlines()
                    if line.strip() and not line.strip().startswith("--")
                )
                .strip()
                .upper()
            )
            cur = con.execute(stmt)
            if first.startswith(("SELECT", "WITH")):
                rows = cur.fetchall()
                columns = [d[0] for d in cur.description]
                # gates: I01-I12 / J01-J05 (failures) and C01-C06 (invalid dates)
                checks = [
                    i
                    for i, c in enumerate(columns)
                    if c in ("failures", "format_invalid", "calendar_invalid")
                ]
                failed += [str(r[0]) for r in rows if any(r[i] for i in checks)]
                if not a.quiet:
                    print(f"\n-- {label(stmt) or 'result'}")
                    print(" | ".join(d[0] for d in cur.description))
                    for r in rows[:15]:
                        print(" | ".join("" if v is None else str(v) for v in r))
                    if len(rows) > 15:
                        print(f"... {len(rows)} rows")
        con.commit()
        if failed:
            print(
                f"\nGATE FAILED in {name}: {', '.join(failed)}. The run stopped before the next script.",
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
