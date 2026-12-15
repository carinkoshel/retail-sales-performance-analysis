"""Row-level security: the access file and the access logic, tested outside Power BI.

Run:  python tests/test_rls_logic.py                 (generated test data: built here, deterministic, seed 42)
      python tests/test_rls_logic.py --data <folder>  (original source files: also checks the expected values T1-T7)
      python tests/test_rls_logic.py --db <sqlite db built by run_sqlite.py>   (reuse a database; treated as source data)

What this proves and what it does not:
  A. 5_Reference/UserAccess.csv has the schema the M query UserAccess expects, valid levels, the required
     field for each level, no duplicates, and grants that point to existing regions and stores.
     The validity rules of the M query are re-implemented and tested on invalid rows.
  B. The filter rules of RLS_Design_and_Testing.md (Dim_Store, Dim_Customer with the anonymous member and the
     Customer_Store bridge) are re-implemented in Python and applied to the data: which stores, customers and
     transactions each user would see.
  It does NOT test Power BI: role membership, USERPRINCIPALNAME(), filter propagation by the engine, export,
  drill-through, Analyze in Excel and workspace roles stay "Not yet verified" until run in Power BI.
"""

import argparse
import csv
import os
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
ACCESS = os.path.join(ROOT, "5_Reference", "UserAccess.csv")
LEVELS = {"Executive", "Region", "Store"}
ok = True


def report(name, passed, level, detail=""):
    global ok
    ok &= passed
    print(
        f"[{'PASS' if passed else 'FAIL'}] [{level}] {name}"
        + (f": {detail}" if detail else "")
    )


# ---------------------------------------------------------------- the rules (ports of the M query and the DAX filters)


def clean_access(rows):
    """Port of the M query UserAccess: blanks to null, lower-case UPN, keep valid rows, distinct."""
    out = set()
    for r in rows:
        upn = (r.get("UserPrincipalName") or "").strip().lower()
        level = (r.get("AccessLevel") or "").strip()
        region = (r.get("Region") or "").strip() or None
        store = (r.get("StoreID") or "").strip() or None
        if not upn or level not in LEVELS:
            continue
        if level == "Region" and region is None:
            continue
        if level == "Store" and store is None:
            continue
        out.add((upn, level, region, int(store) if store else None))
    return out


def visible(grants, upn, stores, fact, cust_ids):
    """DAX filters of the role 'Store access' applied in Python.
    stores: {store_id: region}; fact: [(store_id, customer_id or None, amount, year)]; returns (stores, customers, fact rows)."""
    g = [
        x for x in grants if x[0] == upn.strip().lower()
    ]  # UserAccess[UserPrincipalName] = LOWER(USERPRINCIPALNAME())
    executive = any(x[1] == "Executive" for x in g)
    regions = {x[2] for x in g if x[1] == "Region"}
    ids = {x[3] for x in g if x[1] == "Store"}
    vs = {s for s, reg in stores.items() if executive or reg in regions or s in ids}
    bridge = {
        c for s, c, _, _ in fact if c is not None and s in vs
    }  # Customer_Store filtered by Dim_Store
    vc = {0} | (
        set(cust_ids) if executive else (bridge & set(cust_ids))
    )  # CustomerKey 0 = anonymous member
    vf = [r for r in fact if r[0] in vs and (r[1] if r[1] is not None else 0) in vc]
    return vs, vc, vf


# ---------------------------------------------------------------- A. access file
with open(ACCESS, encoding="utf-8", newline="") as f:
    raw = list(csv.DictReader(f))
header = list(raw[0].keys())
L = "Static/code-level validation only"
report(
    "UserAccess.csv header",
    header == ["UserPrincipalName", "AccessLevel", "Region", "StoreID", "Note"],
    L,
    ",".join(header),
)
grants = clean_access(raw)
report(
    "every row of UserAccess.csv is valid (none dropped by the M rules)",
    len(grants) == len(raw),
    L,
    f"{len(raw)} rows, {len(grants)} valid",
)
report(
    "no duplicate grants",
    len(
        {
            (
                r["UserPrincipalName"].lower(),
                r["AccessLevel"],
                r["Region"],
                r["StoreID"],
            )
            for r in raw
        }
    )
    == len(raw),
    L,
)
report(
    "example accounts only (example.com)",
    all(r["UserPrincipalName"].endswith("@example.com") for r in raw),
    L,
)
bad = [
    {
        "UserPrincipalName": "a@example.com",
        "AccessLevel": "Admin",
        "Region": "",
        "StoreID": "",
    },
    {
        "UserPrincipalName": "b@example.com",
        "AccessLevel": "Region",
        "Region": "",
        "StoreID": "",
    },
    {
        "UserPrincipalName": "c@example.com",
        "AccessLevel": "Store",
        "Region": "Praha",
        "StoreID": "",
    },
    {"UserPrincipalName": "", "AccessLevel": "Executive", "Region": "", "StoreID": ""},
]
report(
    "invalid rows grant nothing (unknown level, Region without region, Store without store, no user)",
    clean_access(bad) == set(),
    L,
)
dup = clean_access(
    [
        {
            "UserPrincipalName": " Store.AS1@Example.com ",
            "AccessLevel": "Store",
            "Region": "",
            "StoreID": "1",
        }
    ]
    * 2
)
report(
    "user names are matched case-insensitively and duplicates collapse",
    dup == {("store.as1@example.com", "Store", None, 1)},
    L,
)

# ---------------------------------------------------------------- B. access logic on data
ap = argparse.ArgumentParser()
ap.add_argument(
    "--data", default=None, help="folder with the original source CSV files"
)
ap.add_argument(
    "--db",
    default=None,
    help="SQLite database already built by run_sqlite.py from the source files",
)
args = ap.parse_args()
real = bool(args.data or args.db)
if args.db:
    db = args.db
else:
    tmp = tempfile.mkdtemp()
    data = args.data
    if not data:
        data = os.path.join(tmp, "src")
        subprocess.run(
            [sys.executable, os.path.join(HERE, "make_demo_data.py"), "--out", data],
            check=True,
            capture_output=True,
        )
    db = os.path.join(tmp, "t.db")
    subprocess.run(
        [
            sys.executable,
            os.path.join(HERE, "..", "run_sqlite.py"),
            "--data",
            data,
            "--db",
            db,
            "--quiet",
        ],
        check=True,
        capture_output=True,
    )
LV = (
    "Verified against the original source dataset"
    if real
    else "Verified against generated test data"
)
c = sqlite3.connect(db)
stores = dict(c.execute("SELECT CAST(store_id AS INT), region FROM stg_store"))
operating = {
    s
    for (s,) in c.execute(
        "SELECT CAST(store_id AS INT) FROM stg_store WHERE is_operating = 1"
    )
}
names = dict(c.execute("SELECT CAST(store_id AS INT), store_name FROM stg_store"))
cust_ids = [
    r[0] for r in c.execute("SELECT CAST(customer_id AS INT) FROM stg_customer")
]
fact = c.execute(
    "SELECT CAST(store_id AS INT), CAST(customer_id AS INT), amount, CAST(STRFTIME('%Y', transaction_date) AS INT) FROM fact_transaction"
).fetchall()
anon_share = sum(1 for r in fact if r[1] is None) / len(fact)

if not real:
    # generated test data: grants built from the data itself, structural assertions only
    regs = sorted(set(stores.values()))
    sids = sorted(operating)
    grants = {
        ("exec@example.com", "Executive", None, None),
        ("one@example.com", "Region", regs[0], None),
        ("two@example.com", "Region", regs[0], None),
        ("two@example.com", "Region", regs[1], None),
        ("store@example.com", "Store", None, sids[0]),
        ("store@example.com", "Store", None, sids[1]),
        ("ghost@example.com", "Store", None, 99999),
    }

ex = visible(
    grants,
    "executive.one@example.com" if real else "exec@example.com",
    stores,
    fact,
    cust_ids,
)
report(
    "Executive grant: every store, every customer and every transaction",
    ex[0] == set(stores)
    and len(ex[2]) == len(fact)
    and len(ex[1]) == len(cust_ids) + 1,
    LV,
    f"{len(ex[0])} stores, {len(ex[1]) - 1} customers + anonymous",
)
nobody = visible(grants, "not.in.file@example.com", stores, fact, cust_ids)
report(
    "no access record: no store, no customer except the empty anonymous member, no transaction",
    not nobody[0] and nobody[1] == {0} and not nobody[2],
    LV,
)

u1 = "manager.south@example.com" if real else "one@example.com"
u2 = "manager.tworegions@example.com" if real else "two@example.com"
u3 = "store.as1@example.com" if real else "store@example.com"
r1 = visible(grants, u1, stores, fact, cust_ids)
reg1 = {x[2] for x in grants if x[0] == u1}
report(
    "region grant: only stores of the granted region",
    r1[0] and all(stores[s] in reg1 for s in r1[0]),
    LV,
    f"{sorted(reg1)}: {len(r1[0])} stores",
)
report(
    "region grant: no transaction of another store",
    all(f[0] in r1[0] for f in r1[2]),
    LV,
)
cust_other = {f[1] for f in fact if f[1] is not None and f[0] in r1[0]}
report(
    "region grant: customers = registered customers with a transaction in a permitted store, plus anonymous",
    r1[1] == {0} | cust_other,
    LV,
    f"{len(r1[1]) - 1} of {len(cust_ids)} customers",
)
anon_kept = sum(1 for f in r1[2] if f[1] is None) == sum(
    1 for f in fact if f[1] is None and f[0] in r1[0]
)
report(
    "anonymous transactions of permitted stores are kept (CustomerKey 0)",
    anon_kept and any(f[1] is None for f in r1[2]),
    LV,
)
r2 = visible(grants, u2, stores, fact, cust_ids)
report(
    "several grants: union of the grants",
    r2[0]
    == {s for s, reg in stores.items() if reg in {x[2] for x in grants if x[0] == u2}}
    and r1[0] < r2[0],
    LV,
    f"{len(r2[0])} stores",
)
r3 = visible(grants, u3, stores, fact, cust_ids)
report(
    "store grants: only the granted stores",
    r3[0] == {x[3] for x in grants if x[0] == u3},
    LV,
    ", ".join(names[s] for s in sorted(r3[0])),
)
upper = visible(grants, u3.upper(), stores, fact, cust_ids)
report("sign-in name in another case gives the same rows", upper[0] == r3[0], LV)
other_store_customers_leak = any(f[0] not in r3[0] for f in r3[2])
report(
    "store grant: no transaction of another store, even of the same customers",
    not other_store_customers_leak,
    LV,
)
if not real:
    report(
        "grant to a store that does not exist gives nothing",
        not visible(grants, "ghost@example.com", stores, fact, cust_ids)[0],
        LV,
    )


def rev(rows, year=2021):
    return sum(a for s, _, a, y in rows if y == year)


print(
    f"[INFO] anonymous share of all transactions: {anon_share:.1%}; seen by {u1}: {sum(1 for f in r1[2] if f[1] is None) / len(r1[2]):.1%}"
)
if real:
    # expected values of the test plan (RLS_Design_and_Testing.md, section 7)
    t1 = (len(operating & ex[0]), round(rev(ex[2]) / 1e6, 1), len(ex[1]) - 1)
    report(
        "T1 executive: 174 operating stores, 2021 revenue 182.8M, 18,283 customers",
        t1 == (174, 182.8, 18283),
        LV,
        str(t1),
    )
    t2 = (len(r1[0] & operating), round(rev(r1[2]) / 1e6, 1))
    report("T2 Jihočeský: 10 stores, 2021 revenue 11.8M", t2 == (10, 11.8), LV, str(t2))
    plz = {s for s, reg in stores.items() if reg == "Plzeňský"}
    report(
        "T4 Jihočeský manager filtering to a Plzeňský store: no rows",
        not (r1[0] & plz) and not [f for f in r1[2] if f[0] in plz],
        LV,
    )
    t5 = (len(r2[0] & operating), round(rev(r2[2]) / 1e6, 1))
    report(
        "T5 two regions: 19 stores, 2021 revenue 20.9M", t5 == (19, 20.9), LV, str(t5)
    )
    cnt = {
        s: sum(1 for f in r3[2] if f[0] == s and f[3] <= 2021) for s in sorted(r3[0])
    }
    report(
        "T6 stores 1 and 22: 3,409 and 3,119 transactions in 2010-2021",
        cnt == {1: 3409, 22: 3119},
        LV,
        str(cnt),
    )
    report(
        "T7 no access record: no store and no transaction; only the anonymous dimension member remains",
        not nobody[2],
        LV,
    )
else:
    print(
        "[SKIPPED] [Not yet verified] expected values T1-T7 on the original source dataset: give --data or --db"
    )
print(
    "[SKIPPED] [Not yet verified] Power BI enforcement (T1-T12 in Desktop and Service): no .pbix exists"
)
print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
