"""Uncertainty and robustness checks on the SQLite database built by run_sqlite.py.

Usage: python uncertainty_check.py --db retail.db
Prints: bootstrap intervals for the headline changes, the stability of the review flag,
the noise level of store growth, the relations between plan, headcount, area and revenue,
and what the customer and regional results look like when the data is shuffled at random.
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

# 6. How much of the flagged stores' share of the decline comes from the rule itself? Low growth is part of the rule, so the
#    group must fall faster. Growth is shuffled between stores 5,000 times and the same rule is applied to the shuffled values.
base, area_all = R[keep, 0], area


def review_rule(revenue, growth):
    """The review flag: bottom-quartile revenue per m2 and growth at or below the median."""
    density = revenue / area_all
    return (density <= np.percentile(density, 25)) & (growth <= np.median(growth))


def share_of_change(revenue, flagged):
    """Share of the chain's net revenue change that sits in the flagged stores."""
    return (revenue - base)[flagged].sum() / (revenue - base).sum()


rng = np.random.default_rng(7)
shuffled = []
for _ in range(5000):
    g_random = rng.permutation(gr)
    rev_random = base * (1 + g_random)
    shuffled.append(share_of_change(rev_random, review_rule(rev_random, g_random)))
print(
    "6. Share of the decline in the flagged stores: %.0f%%; same rule on shuffled growth: median %.0f%%, 95%% range %.0f%% to %.0f%%"
    % (
        100 * share_of_change(rev21, review_rule(rev21, gr)),
        *(100 * np.percentile(shuffled, [50, 2.5, 97.5])),
    )
)

# 7. Does the flag say anything about later growth? The rule is applied to 2010-2012 -> 2013-2015 and the stores are followed
#    over years that the rule has not seen (2016-2018 -> 2019-2021). The interval resamples stores.
RK = R[keep]
mid, start = RK[:, 3:6].mean(1), RK[:, 0:3].mean(1)
early = review_rule(mid, mid / start - 1)
before, after = RK[:, 6:9].sum(1), RK[:, 9:12].sum(1)


def later_growth(rows):
    """Growth of the pooled revenue of the given stores after the rule was applied."""
    return after[rows].sum() / before[rows].sum() - 1


differences = []
for _ in range(5000):
    k = rng.integers(0, len(keep), len(keep))
    if early[k].all() or not early[k].any():
        continue  # a resample without both groups has no difference (possible on small test data)
    differences.append(later_growth(k[early[k]]) - later_growth(k[~early[k]]))
print(
    "7. Stores flagged on 2010-2015 (%d): later growth %.1f%% against %.1f%% in the others; difference %.1f points (95%% interval %.1f to %.1f)"
    % (
        early.sum(),
        100 * later_growth(early),
        100 * later_growth(~early),
        100 * (later_growth(early) - later_growth(~early)),
        *(100 * np.percentile(differences, [2.5, 97.5])),
    )
)

# 8. Is "customers stayed but bought less often" a separate finding? The years are shuffled between the transactions (60 times),
#    which keeps the number of transactions in every year but removes any customer behaviour.
known = np.array(
    c.execute("""SELECT CAST(customer_id AS INT), CAST(substr(transaction_date,1,4) AS INT) - 2010 FROM fact_transaction
                 WHERE customer_id IS NOT NULL AND transaction_date BETWEEN '2010-01-01' AND '2021-12-31'
                 ORDER BY transaction_date, rowid""").fetchall()  # fixed order, so that every run shuffles the same way
)
customer = np.unique(known[:, 0], return_inverse=True)[1]
year = known[:, 1]


def customer_changes(y):
    """Change 2010-2021 in buying customers and in purchases per customer; share of 2010-2012 buyers who bought in 2019-2021."""
    bought = np.zeros((customer.max() + 1, 12), dtype=bool)
    bought[customer, y] = True
    buyers, tx = bought.sum(0), np.bincount(y, minlength=12)
    early_buyers, late_buyers = bought[:, :3].any(1), bought[:, 9:].any(1)
    return (
        buyers[11] / buyers[0] - 1,
        (tx[11] / buyers[11]) / (tx[0] / buyers[0]) - 1,
        (early_buyers & late_buyers).sum() / early_buyers.sum(),
    )


observed = customer_changes(year)
by_chance = np.array([customer_changes(rng.permutation(year)) for _ in range(60)])
for name, value, sample in zip(
    ("buying customers", "purchases per customer", "bought again 2019-2021"),
    observed,
    by_chance.T,
):
    print(
        "8. %s: %.2f%%; with the years shuffled between transactions %.2f%% (%.2f to %.2f)"
        % (
            name,
            100 * value,
            100 * sample.mean(),
            100 * sample.min(),
            100 * sample.max(),
        )
    )

# 9. Do regions differ more than chance? Growth is recalculated after shuffling the stores between the regions (5,000 times).
region_of = dict(c.execute("SELECT store_id, region FROM v_store_performance"))
region = np.unique([region_of[stores[i]] for i in keep], return_inverse=True)[1]


def region_spread(r):
    """Highest minus lowest regional growth 2010-2021."""
    growth = np.bincount(r, RK[:, 11]) / np.bincount(r, RK[:, 0]) - 1
    return growth.max() - growth.min()


spread = region_spread(region)
random_spread = np.array([region_spread(rng.permutation(region)) for _ in range(5000)])
print(
    "9. Regional growth: spread %.1f points; as large or larger in %.0f%% of random groupings"
    % (100 * spread, 100 * np.mean(random_spread >= spread))
)
