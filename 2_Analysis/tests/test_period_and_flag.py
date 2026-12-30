"""Two model rules that cannot be run here as DAX or Power Query, written out in Python and checked on data.

A. Period completeness (DAX: Period Is Complete). The old rule accepted a period as soon as one month in it was complete.
B. Review flag: the Power Query rule must give the same stores as the SQL view v_store_performance.

Part B runs on generated test data. With `pytest --data <folder>` it runs on the source files
and also checks the main published figures.
"""

import calendar
import datetime as dt
import os
import sqlite3
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
D = dt.date


def eomonth(d, k=0):
    y, m = d.year, d.month + k
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def last_complete(data_end):
    return data_end if data_end == eomonth(data_end) else eomonth(data_end, -1)


def old_rule(first, last, lcd):
    """MAX ( IsCompleteMonth ) = 1: any complete month in the selection."""
    return any(d <= lcd for d in (first, last))


def new_rule(first, last, lcd, min_prior_supported):
    """Starts at least 12 months after the first date and ends by the last complete date."""
    return first >= min_prior_supported and last <= lcd


LAST_COMPLETE = D(2022, 9, 30)  # the data ends on 9 October 2022
MIN_PRIOR = D(2011, 1, 1)  # data starts in 2010, so 2011 is the first year to compare


@pytest.mark.parametrize(
    "data_end, expected",
    [
        (D(2022, 10, 9), D(2022, 9, 30)),
        (D(2022, 9, 30), D(2022, 9, 30)),
        (D(2022, 10, 31), D(2022, 10, 31)),
        (D(2022, 2, 15), D(2022, 1, 31)),
    ],
)
def test_last_complete_date(data_end, expected):
    assert last_complete(data_end) == expected


PERIODS = [
    ("year 2021", D(2021, 1, 1), D(2021, 12, 31), True),
    ("year 2010 (no 2009 prior)", D(2010, 1, 1), D(2010, 12, 31), False),
    (
        "all complete months 2010-2022-09 (IsCompleteMonth=1)",
        D(2010, 1, 1),
        D(2022, 9, 30),
        False,
    ),
    ("year 2022 (October is partial)", D(2022, 1, 1), D(2022, 12, 31), False),
    ("January-September 2022", D(2022, 1, 1), D(2022, 9, 30), True),
    ("quarter 3 2022", D(2022, 7, 1), D(2022, 9, 30), True),
    ("September-October 2022", D(2022, 9, 1), D(2022, 10, 31), False),
    ("October 2022", D(2022, 10, 1), D(2022, 10, 31), False),
]


@pytest.mark.parametrize(
    "name, first, last, expected", PERIODS, ids=[p[0] for p in PERIODS]
)
def test_period_is_complete(name, first, last, expected):
    assert new_rule(first, last, LAST_COMPLETE, MIN_PRIOR) == expected


def test_old_period_rule_wrongly_accepted_2022():
    assert old_rule(D(2022, 1, 1), D(2022, 12, 31), LAST_COMPLETE)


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


def percentile_inc(vals, p):  # PercentileInc in Power_Query_Import.m
    s = sorted(vals)
    n = len(s)
    rank = p * (n - 1)
    lo = int(rank)
    return s[n - 1] if lo + 1 >= n else s[lo] + (rank - lo) * (s[lo + 1] - s[lo])


def median(vals):  # List.Median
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


def test_power_query_flag_equals_sql_flag(database, data_dir):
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
    flag_pq = {sid for sid, rpm, g in scored if rpm <= q25 and g <= med}
    flag_sql = {
        r[0]
        for r in c.execute(
            "SELECT store_id FROM v_store_performance WHERE review_flag = 1"
        )
    }
    assert flag_pq
    assert flag_pq == flag_sql
    if data_dir:
        assert len(flag_pq) == 29
        # share of the decline that sits in the flagged stores
        assert group_share(rows, flag_pq) == (13, 29)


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
