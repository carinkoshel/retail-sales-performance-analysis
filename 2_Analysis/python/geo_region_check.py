"""Spatial join of address and store coordinates to the official region (kraj) boundaries.

Tests the region taken from the ObecKraj town-name lookup against the region polygon that contains the point.
Needs the optional packages pyshp, shapely and pyproj, and the region layer VUSC_P (shapefile, S-JTSK Krovak, EPSG:5514)
from the territorial structure of the Czech Office for Surveying, Mapping and Cadastre (RUIAN). The boundary files
are not part of this folder (about 585 MB for the whole set; only VUSC_P is used).

Usage:  python python/geo_region_check.py --data ../5_Reference/Source_Data --boundaries /path/to/VUSC_P
        [--out ../5_Reference/Address_Region_Polygon_Check.csv]
"""

import argparse
import contextlib
import io
import os
import sqlite3
import sys
import warnings
import pandas as pd

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, CODE)


def region_name(n):
    return (
        n.replace("Hlavní město Praha", "Praha")
        .replace(" kraj", "")
        .replace("Kraj Vysočina", "Vysočina")
    )


def pick_region(hit, names):
    """Return (region, status) for the polygon indices a point intersects.

    status is "inside" (one polygon), "border" (on a shared border: the alphabetically first region is taken,
    so the result does not depend on the order of the boundary file) or "outside" (no polygon).
    """
    if len(hit) == 0:
        return None, "outside"
    if len(hit) == 1:
        return names[hit[0]], "inside"
    return sorted(names[i] for i in hit)[0], "border"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument(
        "--boundaries",
        required=True,
        help="path of the VUSC_P shapefile, with or without .shp",
    )
    ap.add_argument(
        "--out",
        default=os.path.join(
            CODE, "..", "5_Reference", "Address_Region_Polygon_Check.csv"
        ),
    )
    a = ap.parse_args()
    import shapefile
    from pyproj import Transformer
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    import run_sqlite as rs

    con = sqlite3.connect(":memory:")
    with contextlib.redirect_stdout(io.StringIO()):
        rs.load(con, a.data)
    with open(
        os.path.join(CODE, "sql", "02_Data_Transformation.sql"), encoding="utf-8"
    ) as f:
        for st in rs.statements(f.read()):
            con.execute(st)

    shp = shapefile.Reader(a.boundaries, encoding="cp1250")
    geoms = [shape(s.__geo_interface__) for s in shp.shapes()]
    names = [region_name(r[1]) for r in shp.records()]
    tree = STRtree(geoms)
    to_krovak = Transformer.from_crs(4326, 5514, always_xy=True)

    status_count = {"no coordinates": 0, "inside": 0, "border": 0, "outside": 0}

    def locate(lat, lon):
        if pd.isna(lat) or pd.isna(lon):
            status_count["no coordinates"] += 1
            return None
        x, y = to_krovak.transform(lon, lat)
        region, status = pick_region(
            tree.query(Point(x, y), predicate="intersects"), names
        )
        status_count[status] += 1
        return region

    addr = pd.read_sql(
        "SELECT address_id, town, latitude, longitude, region_lookup FROM stg_address",
        con,
    )
    addr["region_polygon"] = [
        locate(la, lo) for la, lo in zip(addr.latitude, addr.longitude)
    ]
    tested = addr.dropna(subset=["region_polygon"])
    diff = tested[tested.region_lookup != tested.region_polygon]
    print(
        f"addresses tested: {len(tested):,} (without coordinates: {status_count['no coordinates']}; "
        f"outside every region polygon: {status_count['outside']}; on a shared border: {status_count['border']})"
    )
    print(
        f"lookup region differs from the polygon region: {len(diff):,} ({100 * len(diff) / len(tested):.2f}%)"
    )

    stores = pd.read_sql(
        """SELECT s.store_id, s.store_name, s.region, s.region_lookup, s.is_operating, ad.latitude, ad.longitude
                            FROM stg_store s JOIN raw_prodejna p ON p.IDPRODEJNA = s.store_id
                            JOIN stg_address ad ON ad.address_id = p.IDADRESA""",
        con,
    )
    stores["region_polygon"] = [
        locate(la, lo) for la, lo in zip(stores.latitude, stores.longitude)
    ]
    op = stores[stores.is_operating == 1]
    print(
        f"operating stores: {len(op)}; lookup region differs from polygon: {(op.region_lookup != op.region_polygon).sum()}; "
        f"corrected region differs from polygon: {(op.region != op.region_polygon).sum()}"
    )

    cust = pd.read_sql(
        "SELECT IDZAKAZNIK AS customer_id, TRIM(IDADRESA) AS address_id FROM raw_zakaznik",
        con,
    )
    cust = cust.merge(
        addr[["address_id", "region_lookup", "region_polygon"]],
        on="address_id",
        how="left",
    )
    cmis = cust[
        cust.region_polygon.notna() & (cust.region_lookup != cust.region_polygon)
    ]
    print(
        f"customers: {len(cust):,}; region differs from the polygon: {len(cmis):,} ({100 * len(cmis) / len(cust):.2f}%)"
    )

    fact = pd.read_sql(
        """SELECT customer_id, store_id FROM fact_transaction WHERE customer_id IS NOT NULL
                          AND transaction_date BETWEEN '2010-01-01' AND '2021-12-31'""",
        con,
    )
    sreg = stores.set_index("store_id").region
    cust["region_best"] = cust.region_polygon.fillna(cust.region_lookup)
    d = fact.merge(
        cust[["customer_id", "region_lookup", "region_best"]], on="customer_id"
    )
    d["store_region"] = d.store_id.map(sreg)
    for col, lab in (
        ("region_lookup", "lookup region"),
        ("region_best", "polygon region"),
    ):
        e = d[d[col].notna()]
        print(
            f"share of customer transactions in the customer's home region ({lab}): {100 * (e[col] == e.store_region).mean():.2f}% of {len(e):,}"
        )

    out = diff[["address_id", "town", "region_lookup", "region_polygon"]].sort_values(
        ["region_lookup", "region_polygon", "town"]
    )
    out.to_csv(a.out, index=False, encoding="utf-8")
    print(f"wrote {len(out)} rows to {os.path.normpath(a.out)}")


if __name__ == "__main__":
    main()
