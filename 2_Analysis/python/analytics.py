"""Analytics that SQL does not express well: robust outliers, correlations, a simple forecast.

Usage:  python analytics.py --data ../../5_Reference/Source_Data

Inputs are the original CSV files. Results reproduce the figures in the report and the
Store Performance sheet of Analysis_Evidence.xlsx.
"""

import argparse
import glob
import os
import numpy as np
import pandas as pd

# Source files used by this script: file name -> (CSV delimiter, text encoding).
# The files differ: the transactions file is UTF-8 with ";", the others are Windows-1250 (Czech).
FILES = {  # name -> (delimiter, encoding)
    "Uctenka": (";", "utf-8-sig"),
    "zamestnanec": (";", "cp1250"),
    "Adresa": (";", "cp1250"),
    "Prodejna": (",", "cp1250"),
    "ObecKraj": (",", "cp1250"),
}


# Load one source file. The exported file names carry a prefix (e.g. "1794154992909_Uctenka.csv"),
# so the file is found by its ending. Every column is read as text; numbers and dates are
# converted explicitly below, because the files use decimal commas and dd.mm.yyyy dates.
def read(data_dir, name):
    sep, enc = FILES[name]
    path = next(
        p
        for p in glob.glob(os.path.join(data_dir, f"*{name}.csv"))
        if os.path.basename(p).split("_")[-1] == f"{name}.csv"
    )
    return pd.read_csv(path, sep=sep, encoding=enc, dtype=str, keep_default_na=False)


# Text -> number with a decimal comma ("1234,56" -> 1234.56); empty text becomes missing.
num = lambda s: pd.to_numeric(
    s.str.replace(",", ".").str.strip().replace("", np.nan), errors="coerce"
)
# Text -> date in the format dd.mm.yyyy; empty text becomes missing.
dte = lambda s: pd.to_datetime(
    s.replace("", np.nan), format="%d.%m.%Y", errors="coerce"
)


def robust_z(x):
    """(x - median) / (1.4826 * MAD): not distorted by extreme values."""
    # MAD = median absolute deviation; the factor 1.4826 puts it on the scale of a standard deviation.
    m = x.median()
    return (x - m) / ((x - m).abs().median() * 1.4826)


def trend_forecast(years, counts, horizon, t80=1.476, first=2015, last=2021):
    """Supplementary straight-line forecast with an 80% prediction interval, or a reason why none is produced.

    Exploratory only: 7 yearly points, no drivers, no seasonality; the interval assumes the trend simply continues.
    Degenerate input returns (None, reason) instead of a misleading flat or exact forecast.
    t80 = 1.476 is the two-sided 80% Student t value for 5 degrees of freedom (7 points - 2 parameters).
    """
    x = np.asarray(years, dtype=float)
    v = np.asarray(counts, dtype=float)
    expected = list(range(first, last + 1))
    if sorted(int(y) for y in x) != expected:
        return (
            None,
            f"the window {first}-{last} is not complete (years present: {len(x)} of {len(expected)})",
        )
    if not np.all(np.isfinite(v)) or np.any(v <= 0):
        return None, "missing, zero or negative yearly counts in the window"
    if np.ptp(v) == 0:
        return (
            None,
            "no year-to-year variance in the window (flat series, typical of generated test data)",
        )
    b, a0 = np.polyfit(x, v, 1)
    resid = v - (a0 + b * x)
    sd = np.sqrt((resid**2).sum() / (len(x) - 2))
    if sd <= 1e-9 * np.abs(v).mean():  # zero up to floating-point rounding
        return (
            None,
            "the counts lie exactly on a straight line, so no prediction interval can be estimated",
        )
    r2 = 1 - (resid**2).sum() / ((v - v.mean()) ** 2).sum()
    rows = []
    for yr in horizon:
        # standard error of a new observation at year yr (widens further from the fitted years)
        se = sd * np.sqrt(
            1 + 1 / len(x) + (yr - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum()
        )
        fc = a0 + b * yr
        rows.append((yr, fc, fc - t80 * se, fc + t80 * se))
    return {"slope": b, "r2": r2, "rows": rows}, None


def main():
    # Command line: --data is the folder with the source CSV files.
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    a = ap.parse_args()
    # u = transactions, e = employees, p = stores
    u, e, p = (
        read(a.data, "Uctenka"),
        read(a.data, "zamestnanec"),
        read(a.data, "Prodejna"),
    )
    # d = transaction date, c = transaction amount
    u["d"], u["c"] = dte(u.DATUMNAKUPU), num(u.CASTKA)
    # Keep the full years 2010-2021 only: 2022 is a partial year and the file holds
    # 4 anomalous rows dated 2023-2024. Every section below uses this subset.
    u = u[(u.d >= "2010-01-01") & (u.d <= "2021-12-31")]
    # y = revenue per store (rows) and year (columns)
    y = u.groupby([u.d.dt.year, "IDPRODEJNA"]).c.sum().unstack(0)

    # Headcount is taken on an explicit date. The revenue period ends on 31 Dec 2021, so staffing that is compared with 2021
    # revenue is measured on that date (period-matched). The reference date (30 Sep 2022) shows the current state only.
    END, REF = pd.Timestamp("2021-12-31"), pd.Timestamp("2022-09-30")
    e["hire"], e["leave"] = dte(e.DATUMNASTUPU), dte(e.DATUMODCHODU)
    # Number of employee rows per store (any status); used to tell "no HR data" apart from "nobody active".
    hr_records = e.groupby(
        "IDPRODEJNA"
    ).size()  # stores with no employee row are absent here

    def active_on(day):
        """Active headcount on a date; a store with employee rows but nobody active is 0, a store with no rows is missing (NaN)."""
        # Active = hired on or before the date and not yet left (no leave date, or a leave date after it).
        n = (
            e[(e.hire <= day) & (e.leave.isna() | (e.leave > day))]
            .groupby("IDPRODEJNA")
            .size()
        )
        return hr_records.index.to_series().map(n).fillna(0).reindex(hr_records.index)

    hc_end, hc_ref = active_on(END), active_on(REF)

    # s = one row per store: floor area, planned headcount, revenue in 2010 and 2021
    s = p.assign(area=num(p.PLOCHA), plan=num(p.PLANZAMESTNANCU))
    s["rev10"], s["rev21"] = (
        s.IDPRODEJNA.map(y.get(2010)),
        s.IDPRODEJNA.map(y.get(2021)),
    )
    # Match SQL v_store_performance & Power Query Dim_Store: score only stores with positive area and both base/end-year revenue
    s = s[
        (s.area > 0) & s.rev10.notna() & (s.rev10 > 0) & s.rev21.notna()
    ].copy()  # 174 operating stores
    s["hr_records"] = s.IDPRODEJNA.map(
        hr_records
    )  # NaN = no HR records (not the same as zero active)
    s["hc"], s["hc_ref"] = (
        s.IDPRODEJNA.map(hc_end),
        s.IDPRODEJNA.map(hc_ref),
    )  # no fillna(0): missing stays missing
    # rpm = revenue per m2 in 2021; growth = revenue 2021 vs 2010 (as recorded)
    s["rpm"], s["growth"] = s.rev21 / s.area, s.rev21 / s.rev10 - 1

    # review flag: bottom-quartile revenue per m2 AND growth at or below the median
    s["review"] = (s.rpm <= s.rpm.quantile(0.25)) & (s.growth <= s.growth.median())
    # statistical outliers: robust z-score above 2.5 in absolute value (growth, or log revenue per m2)
    # a store with zero revenue in 2021 stays in the scoring (same rule as SQL), but has no logarithm, so its z_rpm is missing
    s["z_growth"], s["z_rpm"] = (
        robust_z(s.growth),
        robust_z(np.log(s.rpm.where(s.rpm > 0))),
    )
    s["outlier"] = (s.z_growth.abs() > 2.5) | (s.z_rpm.abs() > 2.5)

    # Report 1: review flag, outliers and staffing against plan (flagged vs other stores, on both dates).
    print(
        f"operating stores: {len(s)}; flagged for review: {int(s.review.sum())}; outliers: {int(s.outlier.sum())} "
        f"(of which flagged: {int((s.review & s.outlier).sum())})"
    )
    print("outliers:", ", ".join(s[s.outlier].NAZEV.str.strip()))
    print(
        f"stores without HR records (excluded from the staffing figures, not counted as zero): {int(s.hr_records.isna().sum())}"
    )
    for label, col in (
        ("headcount on 31 Dec 2021 (period-matched)", "hc"),
        ("headcount on 30 Sep 2022 (current state)", "hc_ref"),
    ):
        # f = flagged stores, o = other stores; gap = planned minus active headcount
        f, o = s[s.review], s[~s.review]
        print(
            f"{label}: flagged stores below plan: {int((f[col] < f.plan).sum())} of {int(f[col].notna().sum())} (gap {(f.plan - f[col]).sum():.0f}); "
            f"other stores below plan: {int((o[col] < o.plan).sum())} of {int(o[col].notna().sum())} (gap {(o.plan - o[col]).sum():.0f})"
        )

    # real terms: revenue and average transaction value in 2010 prices.
    # Source: Czech Statistical Office (ČSÚ), average annual consumer price inflation, %:
    # https://csu.gov.cz/pak/prumerna-rocni-mira-inflace-v-cr-v-roce-2021-byla-38-  (see 5_Reference/CPI_Source_and_Method.md)
    # Valid only if the recorded amounts are in current prices (a working assumption).
    infl = [0.0, 1.9, 3.3, 1.4, 0.4, 0.3, 0.7, 2.5, 2.1, 2.8, 3.2, 3.8]  # 2010..2021
    # CPI with 2010 = 100, cumulated from the yearly rates
    cpi = np.cumprod([1 + i / 100 for i in infl]) * 100
    # rev_y = revenue per year, rec_y = number of transactions per year
    rev_y, rec_y = u.groupby(u.d.dt.year).c.sum(), u.groupby(u.d.dt.year).size()
    real_rev, real_avg = (
        rev_y.values / (cpi / 100),
        (rev_y.values / rec_y.values) / (cpi / 100),
    )
    # Revenue = transactions x average transaction value, so on a log scale the real decline
    # splits exactly into the two parts; share = part that comes from fewer transactions.
    share = np.log(rec_y.values[-1] / rec_y.values[0]) / np.log(
        real_rev[-1] / real_rev[0]
    )
    print(
        f"prices +{cpi[-1] - 100:.1f}%; transactions {rec_y.values[-1] / rec_y.values[0] - 1:+.1%}; revenue {rev_y.values[-1] / rev_y.values[0] - 1:+.1%} nominal, "
        f"{real_rev[-1] / real_rev[0] - 1:+.1%} real; average transaction value {real_avg[-1] / real_avg[0] - 1:+.1%} real; "
        f"share of the real decline from fewer transactions: {share:.0%}"
    )

    # where the decline sits: share of the net revenue change in the flagged stores (SQL Q16) and the scenario of Q15
    # (the gap is printed as a check of the query only; it is not reported as a result)
    f, change = s[s.review], (s.rev21 - s.rev10).sum()
    print(
        f"flagged stores: {(f.rev21 - f.rev10).sum() / change:.0%} of the revenue decline, {f.rev10.sum() / s.rev10.sum():.0%} of 2010 revenue; "
        f"growth {f.rev21.sum() / f.rev10.sum() - 1:+.1%} against {s[~s.review].rev21.sum() / s[~s.review].rev10.sum() - 1:+.1%} in the other stores; "
        f"gap to median growth {(f.rev10 * (1 + s.growth.median()) - f.rev21).sum():,.0f}"
    )
    start = f[f.rev21 <= s.rev21.quantile(0.25)]
    print(
        f"review order: {len(start)} of {len(f)} flagged stores are also in the lowest quarter by total revenue (SQL Q19)"
    )

    # fewer customers or fewer purchases? transactions with a customer ID only (SQL Q17)
    known = u[u.IDZAKAZNIK.str.strip() != ""]
    by_year = known.groupby(known.d.dt.year).IDZAKAZNIK.agg(["size", "nunique"])
    by_year["per_customer"] = by_year["size"] / by_year["nunique"]
    ratio = by_year.loc[2021] / by_year.loc[2010] - 1
    print(
        f"customers with an ID: buying customers {ratio['nunique']:+.1%}, purchases per customer {ratio['per_customer']:+.1%} "
        f"({by_year.per_customer[2010]:.2f} to {by_year.per_customer[2021]:.2f})"
    )

    # extract density check (~0.98 transactions/store/day over 2010-2021)
    # A low rate suggests the extract may be a sample; levels per store are read with care.
    u_full = u[u.d.between("2010-01-01", "2021-12-31")]
    n_days = (pd.Timestamp("2021-12-31") - pd.Timestamp("2010-01-01")).days + 1
    tx_per_store_day = len(u_full) / (len(s) * n_days)
    print(
        f"extract coverage (2010-2021): {len(u_full):,} transactions across {len(s)} stores / {n_days:,} days = {tx_per_store_day:.2f} tx/store/day"
    )

    # associations across stores (not drivers or causes)
    print(
        f"r(area, revenue 2021) = {s.area.corr(s.rev21):.2f}; r(plan, area) = {s.plan.corr(s.area):.2f}; r(plan, revenue) = {s.plan.corr(s.rev21):.2f}; r(headcount on 31 Dec 2021, revenue) = {s.hc.corr(s.rev21):.2f}; r(headcount on 30 Sep 2022, revenue) = {s.hc_ref.corr(s.rev21):.2f}"
    )

    # Exploratory cross-sectional regressions (NOT causal):
    # Note 1: hc on 31 Dec 2021 scales strongly with rev21 (r = +0.95), so gap = plan - hc(2021) suffers simultaneity
    #         with growth = rev21 / rev10 - 1 (stores that contracted shed staff, widening the end-of-period gap).
    # Note 2: rpm10 = rev10 / area shares rev10 with growth (denominator vs numerator ratio coupling), while rpm = rev21 / area
    #         shares rev21 with growth. Report both strictly as descriptive associations.
    s_ols = s.dropna(
        subset=["hc", "plan", "area", "rev10", "rev21", "growth", "rpm"]
    ).copy()
    s_ols["gap"], s_ols["rpm10"] = s_ols.plan - s_ols.hc, s_ols.rev10 / s_ols.area

    # Ordinary least squares of growth on the given columns plus an intercept.
    # Returns each coefficient with its t-statistic, then R2 and n, as one line of text.
    def ols(cols):
        X = np.column_stack([np.ones(len(s_ols))] + [s_ols[c] for c in cols])
        y = s_ols.growth.values
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ beta
        # standard errors from the residual variance and (X'X)^-1
        se = np.sqrt(
            np.diag((res @ res) / (len(y) - X.shape[1]) * np.linalg.inv(X.T @ X))
        )
        r2 = 1 - (res**2).sum() / ((y - y.mean()) ** 2).sum()
        return (
            " | ".join(
                f"{n}: {b_:+.4f} (t = {b_ / s_:+.1f})"
                for n, b_, s_ in zip(["const"] + cols, beta, se)
            )
            + f" | R2 = {r2:.3f}, n = {len(y)}"
        )

    print(
        "OLS (descriptive only; simultaneity + rev10 coupling) growth ~ gap + area + rpm10:",
        ols(["gap", "area", "rpm10"]),
    )
    print(
        "OLS (descriptive only; NOT a valid control: rev/m2 2021 contains the outcome year) growth ~ gap + area + rpm21:",
        ols(["gap", "area", "rpm"]),
    )
    print(
        f"r(plan, area) = {s.plan.corr(s.area):.2f}: the plan follows floor area, so the staffing gap is larger in larger stores"
    )

    # supplementary forecast of transactions: exploratory only, not a business forecast
    # r = transactions per year 2015-2021; trend_forecast() refuses degenerate input instead of printing a flat forecast
    r = u.groupby(u.d.dt.year).size().loc[2015:2021]
    print(
        "supplementary forecast (exploratory, not a business forecast): straight-line trend on 2015-2021, "
        "7 yearly points, no drivers; the 80% interval assumes the trend continues"
    )
    fc, why = trend_forecast(r.index.values, r.values, (2022, 2023, 2024))
    if fc is None:
        print(f"forecast not produced: {why}")
    else:
        print(f"trend: {fc['slope']:,.0f} transactions per year, R2 = {fc['r2']:.3f}")
        for yr, mid, lo, hi in fc["rows"]:
            print(f"forecast {yr}: {mid:,.0f}  (80% interval {lo:,.0f} to {hi:,.0f})")


if __name__ == "__main__":
    main()
