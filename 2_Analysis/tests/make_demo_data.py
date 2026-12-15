"""Generate a small, zero-PII demo dataset matching the schema, encodings, and
edge-case structure of the nine source files so reviewers and CI can run
run_sqlite.py and python/analytics.py out of the box.

Usage:  python tests/make_demo_data.py --out /tmp/demo_source_data
"""

import argparse
import csv
import os
import random

BASE = os.path.dirname(os.path.abspath(__file__))


def write_csv(path, delimiter, encoding, headers, rows):
    with open(path, "w", newline="", encoding=encoding) as f:
        w = csv.writer(f, delimiter=delimiter)
        w.writerow(headers)
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rng = random.Random(42)

    # 1. ObecKraj.csv (comma, cp1250) — includes case difference 'Františkovy lázně'
    obec_rows = [
        ["Praha", "Hlavní město Praha", "Hlavní město Praha"],
        ["Brno", "Brno-město", "Jihomoravský kraj"],
        ["Plzeň", "Plzeň-město", "Plzeňský kraj"],
        ["Kladno", "Kladno", "Středočeský kraj"],
        [
            "Ústí nad Labem",
            "Ústí nad Labem",
            "Ústecký kraj",
        ],  # lookup mismatch example for Store 70 (Mikulov homonym test)
        ["Mikulov", "Teplice", "Ústecký kraj"],
        ["Františkovy lázně", "Cheb", "Karlovarský kraj"],
    ]
    write_csv(
        os.path.join(args.out, "ObecKraj.csv"),
        ",",
        "cp1250",
        ["Mesto", "Okres", "Kraj"],
        obec_rows,
    )

    # 2. Adresa.csv (semicolon, cp1250) — comma decimal coordinates inside Czechia
    towns = [
        ("Praha", "110 00", "50,0755", "14,4378"),
        ("Brno", "602 00", "49,1951", "16,6068"),
        ("Plzeň", "301 00", "49,7384", "13,3736"),
        ("Kladno", "272 01", "50,1473", "14,1028"),
        ("Mikulov", "692 01", "48,8056", "16,6378"),
        ("Františkovy Lázně", "351 01", "50,1204", "12,3523"),
    ]
    addr_rows = []
    for i in range(1, 31):
        mesto, psc, lat, lon = towns[(i - 1) % len(towns)]
        addr_rows.append([str(i), f"Demo ulice {i}", str(10 + i), mesto, psc, lat, lon])
    write_csv(
        os.path.join(args.out, "Adresa.csv"),
        ";",
        "cp1250",
        [
            "IDADRESA",
            "ULICE",
            "CISLOPOPISNE",
            "MESTO",
            "PSC",
            "SOURADNICEX",
            "SOURADNICEY",
        ],
        addr_rows,
    )

    # 3. Prodejna.csv (comma, cp1250) — 12 operating stores (incl. Store 70 from Region_Corrections.csv) + non-operating Store 175
    store_specs = [
        (1, "ZDA Demo Praha 1", 220, "7 - 20h", 6, 1),
        (2, "ZDA Demo Brno 1", 310, "7 - 21h", 8, 2),
        (3, "ZDA Demo Plzeň 1", 180, "7 - 20h", 5, 3),
        (4, "ZDA Demo Kladno 1", 490, "8 - 20h", 11, 4),
        (70, "ZDA Demo Mikulov 1", 530, "7 - 20h", 12, 5),
        (6, "ZDA Demo Františkovy Lázně 1", 260, "7 - 20h", 6, 6),
        (7, "ZDA Demo Praha 2", 420, "8 - 20h", 9, 7),
        (8, "ZDA Demo Brno 2", 610, "7 - 21h", 13, 8),
        (9, "ZDA Demo Plzeň 2", 340, "7 - 20h", 7, 9),
        (10, "ZDA Demo Kladno 2", 150, "7 - 20h", 4, 10),
        (11, "ZDA Demo Praha 3", 380, "8 - 20h", 8, 13),
        (12, "ZDA Demo Brno 3", 560, "7 - 21h", 12, 14),
        (175, "ZDA Demo Unopened 175", 450, "8 - 20h", 14, 15),
    ]
    store_rows = [
        [str(sid), name, str(area), hrs, str(plan), str(aid)]
        for sid, name, area, hrs, plan, aid in store_specs
    ]
    write_csv(
        os.path.join(args.out, "Prodejna.csv"),
        ",",
        "cp1250",
        [
            "IDPRODEJNA",
            "NAZEV",
            "PLOCHA",
            "OTVIRACIDOBA",
            "PLANZAMESTNANCU",
            "IDADRESA",
        ],
        store_rows,
    )

    # 4. zamestnanec.csv (semicolon, cp1250) — active + leavers, 'pokladni' vs 'pokladní', decimal comma FTE
    emp_rows = []
    store_emp = {}
    eid = 100
    for idx, (sid, _, _, _, plan, _) in enumerate(store_specs[:-1]):  # skip Store 175
        n_active = max(2, plan - (idx % 4))
        store_emp[sid] = []
        for k in range(n_active):
            eid += 1
            pos = "pokladni" if k == 0 else "pokladní"
            fte = ["0,5", "0,8", "1"][k % 3]
            gender = "žena" if k % 2 == 0 else "muž"
            emp_rows.append(
                [str(eid), str(sid), pos, fte, "01.03.2015", "", gender, "15.05.1988"]
            )
            store_emp[sid].append(str(eid))
        # One leaver per store so MIN(leave_date) is populated for T13
        eid += 1
        emp_rows.append(
            [
                str(eid),
                str(sid),
                "pokladní",
                "1",
                "01.01.2012",
                "17.01.2014",
                "žena",
                "20.06.1984",
            ]
        )
    write_csv(
        os.path.join(args.out, "zamestnanec.csv"),
        ";",
        "cp1250",
        [
            "IDZAMESTNANEC",
            "IDPRODEJNA",
            "POZICE",
            "UVAZEK",
            "DATUMNASTUPU",
            "DATUMODCHODU",
            "POHLAVI",
            "DATUMNAROZENI",
        ],
        emp_rows,
    )

    # 5. zakaznik.csv (comma, cp1250) — demo labels (zero PII)
    cust_rows = []
    for cid in range(1, 25):
        gender = "žena" if cid % 2 else "muž"
        dob = (
            "29.02.2008" if cid == 1 else f"{(cid % 20) + 1:02d}.04.{1970 + (cid % 25)}"
        )
        reg = f"15.{(cid % 9) + 1:02d}.2015"
        aid = "" if cid == 24 else str(((cid - 1) % 24) + 1)
        cust_rows.append(
            [str(1000 + cid), gender, dob, reg, aid, f"demo{cid}@example.invalid"]
        )
    write_csv(
        os.path.join(args.out, "zakaznik.csv"),
        ",",
        "cp1250",
        [
            "IDZAKAZNIK",
            "POHLAVI",
            "DATUMNAROZENI",
            "DATUMREGISTRACE",
            "IDADRESA",
            "EMAIL",
        ],
        cust_rows,
    )

    # 6. Sklad.csv & SkladProdejna.csv
    write_csv(
        os.path.join(args.out, "Sklad.csv"),
        ",",
        "cp1250",
        ["IDSKLAD", "TYP", "IDADRESA"],
        [["1", "centrální", "1"], ["2", "regionální", "2"]],
    )
    write_csv(
        os.path.join(args.out, "SkladProdejna.csv"),
        ",",
        "utf-8-sig",
        ["IDSKLAD", "IDPRODEJNA"],
        [[str((i % 2) + 1), str(s[0])] for i, s in enumerate(store_specs[:-1])],
    )

    # 7. Uctenka.csv (semicolon, utf-8-sig) — full monthly grid 2010..2021 + Jan..Oct 2022 + 4 post-period 2023 rows
    tx_rows = []
    tid = 1
    for s_idx, (sid, _, _, _, _, _) in enumerate(store_specs[:-1]):
        e_id = store_emp[sid][0]
        for yr in range(2010, 2023):
            max_m = 10 if yr == 2022 else 12
            for m in range(1, max_m + 1):
                day = 5 if (yr == 2022 and m == 10) else ((m + s_idx) % 27 + 1)
                date_str = f"{day:02d}.{m:02d}.{yr}"
                # Decline slightly over years; varied by store so growth & rpm spread are realistic
                scale = max(0.55, 1.15 - (yr - 2010) * (0.015 + 0.004 * (s_idx % 5)))
                n_tx = 2 if yr < 2015 else (2 if m % 2 == 0 else 1)
                for _ in range(n_tx):
                    amt_val = round(rng.uniform(1800, 4600) * scale, 2)
                    amt_str = (
                        f"{amt_val:.2f}".replace(".", ",")
                        if tid % 2 == 0
                        else f"{amt_val:.2f}"
                    )
                    cid = "" if tid % 5 in (0, 3) else str(1001 + (tid % 23))
                    tx_rows.append(
                        [
                            str(tid),
                            str(sid),
                            e_id,
                            cid,
                            date_str,
                            amt_str,
                            f"DOC-{tid:06d}",
                        ]
                    )
                    tid += 1
    # 4 out-of-period rows (2023) to verify exclusion rule
    for k in range(4):
        tx_rows.append(
            [
                str(tid),
                "1",
                store_emp[1][0],
                "",
                f"1{k + 1}.03.2023",
                "2500,00",
                f"DOC-{tid:06d}",
            ]
        )
        tid += 1

    write_csv(
        os.path.join(args.out, "Uctenka.csv"),
        ";",
        "utf-8-sig",
        [
            "IDUCTENKA",
            "IDPRODEJNA",
            "IDZAMESTNANEC",
            "IDZAKAZNIK",
            "DATUMNAKUPU",
            "CASTKA",
            "CISLODANDOKLADU",
        ],
        tx_rows,
    )
    print(f"Wrote demo CSV set ({len(tx_rows)} transactions) to {args.out}")


if __name__ == "__main__":
    main()
