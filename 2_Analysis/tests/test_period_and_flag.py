"""Tests for two model rules that cannot be run here as DAX or Power Query, so the rule is written out and checked on the data.

A. Period completeness (DAX: Period Is Complete = MAX ( Dim_Date[Date] ) <= Last Complete Date). The old rule
   MAX ( Dim_Date[IsCompleteMonth] ) = 1 treats a period as complete as soon as one month in it is complete.
B. Review flag (Power Query: PercentileInc and List.Median over operating stores) must give the same stores as the SQL view
   v_store_performance, which is the reference.
C. Supplementary forecast guard (analytics.trend_forecast): degenerate input (flat series, missing years, zero counts,
   an exact straight line) must produce no forecast and a stated reason; a normal declining series must produce one.

Run: python tests/test_period_and_flag.py [--data <folder with the source CSV files>]
Without --data, part B runs on generated test data (tests/make_demo_data.py, seed 42) and checks that the Power Query rule
and the SQL view flag the same stores; the expected values of the source data (29 stores, -2.8%) are checked only with --data.
"""

import argparse
import calendar
import datetime as dt
import os
import sqlite3
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
ok = True


def eomonth(d, k=0):
    y, m = d.year, d.month + k
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def last_complete(data_end):
    return data_end if data_end == eomonth(data_end) else eomonth(data_end, -1)


def old_rule(
    first, last, lcd
):  # MAX ( IsCompleteMonth ) = 1: any complete month in the selection
    return any(d <= lcd for d in (first, last))


def new_rule(
    first, last, lcd, min_prior_supported
):  # MIN(Date) >= 12m after start AND MAX(Date) <= LastCompleteDate
    return first >= min_prior_supported and last <= lcd


D = dt.date
lcd = last_complete(D(2022, 10, 9))
min_prior = D(
    2011, 1, 1
)  # Dim_Date starts 2010-01-01; first complete prior-year comparison requires >= 2011-01-01
print("last complete date for an extract ending 2022-10-09:", lcd)
ok &= lcd == D(2022, 9, 30)
for end, exp in (
    (D(2022, 9, 30), D(2022, 9, 30)),
    (D(2022, 10, 31), D(2022, 10, 31)),
    (D(2022, 2, 15), D(2022, 1, 31)),
):
    good = last_complete(end) == exp
    ok &= good
    print(
        f"extract ending {end}: last complete date {last_complete(end)} (expected {exp}) -> {'PASS' if good else 'FAIL'}"
    )

cases = [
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
for name, a, b, exp in cases:
    n, o = new_rule(a, b, lcd, min_prior), old_rule(a, b, lcd)
    good = n == exp
    ok &= good
    print(
        f"{name}: complete = {n} (expected {exp}); the old rule said {o} -> {'PASS' if good else 'FAIL'}"
    )
assert old_rule(D(2022, 1, 1), D(2022, 12, 31), lcd) is True, (
    "the old rule should wrongly accept the year 2022"
)

ap = argparse.ArgumentParser()
ap.add_argument("--data", default=None)
args = ap.parse_args()
real = bool(args.data)
LV = (
    "Verified against the original source dataset"
    if real
    else "Verified against generated test data"
)
tmp = tempfile.mkdtemp()
if not real:
    args.data = os.path.join(tmp, "src")
    subprocess.run(
        [sys.executable, os.path.join(here, "make_demo_data.py"), "--out", args.data],
        check=True,
        capture_output=True,
    )
if True:
    db = os.path.join(tmp, "t.db")
    subprocess.run(
        [
            sys.executable,
            os.path.join(here, "..", "run_sqlite.py"),
            "--data",
            args.data,
            "--db",
            db,
            "--quiet",
        ],
        check=True,
        capture_output=True,
    )
    c = sqlite3.connect(db)
    # YoY for the complete months of 2022 against the same months of 2021
    n1 = c.execute(
        "SELECT COUNT(*) FROM fact_transaction WHERE transaction_date BETWEEN '2022-01-01' AND '2022-09-30'"
    ).fetchone()[0]
    n0 = c.execute(
        "SELECT COUNT(*) FROM fact_transaction WHERE transaction_date BETWEEN '2021-01-01' AND '2021-09-30'"
    ).fetchone()[0]
    yoy = round(100 * (n1 / n0 - 1), 1) if n0 else None
    if real:
        good = yoy == -2.8
        ok &= good
        print(
            f"[{'PASS' if good else 'FAIL'}] [{LV}] YoY January-September 2022: {n1} vs {n0} = {yoy}% (expected -2.8%)"
        )
    else:
        print(
            f"[INFO] [{LV}] YoY January-September 2022: {n1} vs {n0} = {yoy}% (the expected -2.8% is checked only with --data)"
        )
    # review flag: the Power Query algorithm re-implemented on the same revenue figures
    rows = c.execute("""SELECT s.store_id, s.area_m2,
        SUM(CASE WHEN STRFTIME('%Y', f.transaction_date) = '2010' THEN f.amount END),
        SUM(CASE WHEN STRFTIME('%Y', f.transaction_date) = '2021' THEN f.amount END)
        FROM stg_store s JOIN fact_transaction f ON f.store_id = s.store_id WHERE s.is_operating = 1 GROUP BY s.store_id, s.area_m2""").fetchall()
    scored = [
        (sid, r1 / a, r1 / r0 - 1)
        for sid, a, r0, r1 in rows
        if a and a > 0 and r0 and r0 > 0 and r1 is not None
    ]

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

    q25 = percentile_inc([x[1] for x in scored], 0.25)
    med = median([x[2] for x in scored])
    flag_pq = {sid for sid, rpm, g in scored if rpm <= q25 and g <= med}
    flag_sql = {
        r[0]
        for r in c.execute(
            "SELECT store_id FROM v_store_performance WHERE review_flag = 1"
        )
    }
    good = flag_pq == flag_sql and len(flag_pq) > 0 and (len(flag_pq) == 29 or not real)
    ok &= good
    print(
        f"[{'PASS' if good else 'FAIL'}] [{LV}] review flag: Power Query rule {len(flag_pq)} stores, SQL view {len(flag_sql)} stores, identical = {flag_pq == flag_sql}"
        + (
            " (expected 29)"
            if real
            else " (count of the source data checked only with --data)"
        )
        + f"; q25 = {q25:.0f}, median growth = {med * 100:.1f}%"
    )
# C. supplementary forecast guard: degenerate input gives no forecast and a reason
sys.path.insert(0, os.path.join(here, "..", "python"))
from analytics import trend_forecast  # noqa: E402

yrs = list(range(2015, 2022))
cases = [
    ("flat series", yrs, [216] * 7, False),
    ("missing year", yrs[:-1], [60000 - 900 * i for i in range(6)], False),
    ("zero count", yrs, [100, 90, 80, 0, 60, 50, 40], False),
    ("exact straight line", yrs, [60000 - 900 * i for i in range(7)], False),
    (
        "declining with noise",
        yrs,
        [61916, 61191, 59084, 58631, 57915, 57100, 56500],
        True,
    ),
]
for name, x, v, expect_fc in cases:
    fc, why = trend_forecast(x, v, (2022, 2023, 2024))
    good = (fc is not None) == expect_fc and (expect_fc or bool(why))
    ok &= good
    shown = f"forecast 2022 = {fc['rows'][0][1]:,.0f}" if fc else f"not produced: {why}"
    print(
        f"[{'PASS' if good else 'FAIL'}] [Static/code-level validation only] forecast guard, {name}: {shown}"
    )

if not real:
    print(
        "[SKIPPED] [Not yet verified] expected values of the source data (29 stores, -2.8%): give --data"
    )
sys.exit(0 if ok else 1)
