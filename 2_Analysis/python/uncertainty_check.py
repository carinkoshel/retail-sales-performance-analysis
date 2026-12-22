"""Uncertainty and robustness checks on the SQLite database built by run_sqlite.py.

Usage: python uncertainty_check.py --db retail.db
Prints: bootstrap intervals for the headline changes, the stability of the review flag,
the noise level of store growth, and the relations between plan, headcount, area and revenue.
Stores are resampled with replacement (5,000 resamples, seed 7). The intervals describe store-to-store variability only:
stores are treated as exchangeable and the years and the price basis are fixed; they are not proof beyond these assumptions."""

import argparse
import sqlite3
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--db", required=True)
a = ap.parse_args()
c = sqlite3.connect(a.db)

rows = c.execute("""SELECT store_id, CAST(substr(transaction_date,1,4) AS INT), SUM(amount), COUNT(*)
                    FROM fact_transaction WHERE transaction_date BETWEEN '2010-01-01' AND '2021-12-31' GROUP BY 1, 2""").fetchall()
stores = sorted({r[0] for r in rows})
ix = {s: i for i, s in enumerate(stores)}
R = np.zeros((len(stores), 12))
N = np.zeros((len(stores), 12))
for s, y, rev, n in rows:
    R[ix[s], y - 2010] = rev
    N[ix[s], y - 2010] = n
cpi = np.array(
    c.execute("SELECT cpi_2010 FROM ref_cpi ORDER BY year").fetchall()
).ravel()

# 1. Bootstrap intervals (stores resampled)
rng = np.random.default_rng(7)
B = []
for _ in range(5000):
    k = rng.integers(0, len(stores), len(stores))
    r = R[k].sum(0)
    n = N[k].sum(0)
    B.append(
        [
            n[11] / n[0] - 1,
            r[11] / r[0] - 1,
            (r[11] / cpi[11]) / (r[0] / cpi[0]) - 1,
            ((r[11] / n[11]) / cpi[11]) / ((r[0] / n[0]) / cpi[0]) - 1,
            (r[11] / n[11]) / (r[0] / n[0]) - 1,
        ]
    )
B = np.array(B)
print("1. 95% bootstrap intervals, 2010 -> 2021")
for name, col in zip(
    [
        "Transactions",
        "Revenue, current prices",
        "Revenue, 2010 prices",
        "ATV, 2010 prices",
        "ATV, current prices",
    ],
    B.T,
):
    print(
        f"   {name:26s} {np.percentile(col, 2.5) * 100:6.1f}% to {np.percentile(col, 97.5) * 100:6.1f}%"
    )

# 2. Noise in store growth: year-on-year growth when nothing changes vs 2010 -> 2021 growth
g = lambda y0, y1: R[:, y1 - 2010] / R[:, y0 - 2010] - 1
print(
    "2. Standard deviation of store growth: 2010->2011 %.3f, 2011->2012 %.3f, 2020->2021 %.3f, 2010->2021 %.3f"
    % (
        g(2010, 2011).std(),
        g(2011, 2012).std(),
        g(2020, 2021).std(),
        g(2010, 2021).std(),
    )
)
avg = lambda ys: R[:, [y - 2010 for y in ys]].mean(1)
ga = avg([2016, 2017, 2018]) / avg([2010, 2011, 2012]) - 1
gb = avg([2019, 2020, 2021]) / avg([2013, 2014, 2015]) - 1
print(
    "   correlation of growth in two non-overlapping periods: %.2f"
    % np.corrcoef(ga, gb)[0, 1]
)

# 3. Stability of the review flag: endpoints (used) vs 3-year averages
st = {
    r[0]: r[1:]
    for r in c.execute(
        "SELECT store_id, area_m2, planned_headcount FROM stg_store WHERE is_operating = 1"
    )
}
keep = [i for i, s in enumerate(stores) if s in st]
area = np.array([st[stores[i]][0] for i in keep], float)
plan = np.array([st[stores[i]][1] for i in keep], float)
rpm = R[keep, 11] / area
gr = R[keep, 11] / R[keep, 0] - 1
flag = (rpm <= np.percentile(rpm, 25)) & (gr <= np.median(gr))
a3 = R[keep][:, 9:12].mean(1)
b3 = R[keep][:, 0:3].mean(1)
rpm3 = a3 / area
g3 = a3 / b3 - 1
flag3 = (rpm3 <= np.percentile(rpm3, 25)) & (g3 <= np.median(g3))
print(
    "3. Flagged stores: %d (endpoints), %d (3-year averages), %d in both"
    % (flag.sum(), flag3.sum(), (flag & flag3).sum())
)

# 4. Relations between area, revenue, plan and headcount
hc = dict(
    c.execute("SELECT store_id, active_period_end FROM v_store_staffing").fetchall()
)
H = np.array([hc.get(stores[i], np.nan) for i in keep], float)
rev21 = R[keep, 11]
print(
    "4. r(area, revenue 2021) %.2f; r(log area, log revenue per m2) %.2f; r(plan, area) %.2f; r(plan, revenue) %.2f; r(headcount, revenue) %.2f; r(headcount, plan) %.2f"
    % (
        np.corrcoef(area, rev21)[0, 1],
        np.corrcoef(np.log(area[rpm > 0]), np.log(rpm[rpm > 0]))[
            0, 1
        ],  # no logarithm of zero
        np.corrcoef(plan, area)[0, 1],
        np.corrcoef(plan, rev21)[0, 1],
        np.corrcoef(H, rev21)[0, 1],
        np.corrcoef(H, plan)[0, 1],
    )
)
print("5. Nominal ATV by year:", " ".join(f"{v:.0f}" for v in R.sum(0) / N.sum(0)))
