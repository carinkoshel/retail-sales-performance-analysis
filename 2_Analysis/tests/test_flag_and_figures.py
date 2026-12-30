"""The review flag and the main published figures.

The rule for the review flag is written again in Python and must give the same stores as the SQL view
v_store_performance. This runs on generated test data. With `pytest --data <folder>` it runs on the
source files and also checks the main published figures.
"""

import os
import sqlite3
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def database(tmp_path_factory, data_dir):
    """Run the SQL pipeline on the source files if given, otherwise on generated test data."""
    tmp = tmp_path_factory.mktemp("pipeline")
    source = data_dir
    if source is None:
        source = str(tmp / "src")
        demo = os.path.join(HERE, "make_demo_data.py")
        subprocess.run([sys.executable, demo, "--out", source], check=True)
    db = str(tmp / "test.db")
    pipeline = os.path.join(HERE, "..", "run_sqlite.py")
    command = [sys.executable, pipeline, "--data", source, "--db", db, "--quiet"]
    subprocess.run(command, check=True)
    con = sqlite3.connect(db)
    yield con
    con.close()


def percentile_inc(vals, p):  # linear interpolation, as in Excel
    s = sorted(vals)
    n = len(s)
    rank = p * (n - 1)
    lo = int(rank)
    return s[n - 1] if lo + 1 >= n else s[lo] + (rank - lo) * (s[lo + 1] - s[lo])


def median(vals):
    s = sorted(vals)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def group_share(rows, flagged):
    """Share of the flagged stores in 2010 revenue and in the decline, in whole percent."""
    r0 = {r[0]: r[2] for r in rows}
    change = {r[0]: r[3] - r[2] for r in rows}
    return tuple(
        round(100 * sum(v[s] for s in flagged) / sum(v.values())) for v in (r0, change)
    )


def test_python_flag_equals_sql_flag(database, data_dir):
    c = database
    rows = c.execute("""SELECT s.store_id, s.area_m2,
        SUM(CASE WHEN STRFTIME('%Y', f.transaction_date) = '2010' THEN f.amount END),
        SUM(CASE WHEN STRFTIME('%Y', f.transaction_date) = '2021' THEN f.amount END)
        FROM stg_store s JOIN fact_transaction f ON f.store_id = s.store_id WHERE s.is_operating = 1 GROUP BY s.store_id, s.area_m2""").fetchall()
    scored = [
        (sid, r1 / a, r1 / r0 - 1)
        for sid, a, r0, r1 in rows
        if a and a > 0 and r0 and r0 > 0 and r1 is not None
    ]
    q25 = percentile_inc([x[1] for x in scored], 0.25)
    med = median([x[2] for x in scored])
    flag_python = {sid for sid, rpm, g in scored if rpm <= q25 and g <= med}
    flag_sql = {
        r[0]
        for r in c.execute(
            "SELECT store_id FROM v_store_performance WHERE review_flag = 1"
        )
    }
    assert flag_python
    assert flag_python == flag_sql
    if data_dir:
        assert len(flag_python) == 29
        # share of the decline that sits in the flagged stores
        assert group_share(rows, flag_python) == (13, 29)


def test_transactions_january_to_september_2022(database, data_dir):
    if data_dir is None:
        pytest.skip("needs the source files: pytest --data <folder>")
    query = (
        "SELECT COUNT(*) FROM fact_transaction WHERE transaction_date BETWEEN ? AND ?"
    )
    new = database.execute(query, ("2022-01-01", "2022-09-30")).fetchone()[0]
    old = database.execute(query, ("2021-01-01", "2021-09-30")).fetchone()[0]
    assert round(100 * (new / old - 1), 1) == -2.8


def test_main_published_figures(database, data_dir):
    if data_dir is None:
        pytest.skip("needs the source files: pytest --data <folder>")
    query = """SELECT COUNT(*), SUM(f.amount), SUM(f.amount) / MAX(c.cpi_2010) * 100,
                      1.0 * COUNT(f.customer_id) / COUNT(DISTINCT f.customer_id), COUNT(DISTINCT f.customer_id)
               FROM fact_transaction f JOIN ref_cpi c ON c.year = CAST(SUBSTR(f.transaction_date, 1, 4) AS INTEGER)
               WHERE c.year = ?"""
    first = database.execute(query, (2010,)).fetchone()
    last = database.execute(query, (2021,)).fetchone()
    change = [round(100 * (b / a - 1), 1) for a, b in zip(first, last)]
    assert (first[0], last[0]) == (63969, 57915)
    # transactions, revenue as recorded, revenue in 2010 prices, purchases per customer, buying customers
    assert change == [-9.5, -9.6, -27.5, -7.6, -2.4]
    total = database.execute("SELECT COUNT(*), SUM(amount) FROM fact_transaction")
    transactions, revenue = total.fetchone()
    assert transactions == 787418
    assert round(revenue, 1) == 2485619209.5
