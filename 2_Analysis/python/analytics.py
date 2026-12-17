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

# Source file name -> (CSV delimiter, encoding). Keys match the suffix of each CSV's
# filename (e.g. "..._Uctenka.csv"), not the whole name, since the extract prefixes
# each file with an export timestamp.
FILES = {
    "Uctenka": (";", "utf-8-sig"),
    "zamestnanec": (";", "cp1250"),
    "Adresa": (";", "cp1250"),
    "Prodejna": (",", "cp1250"),
    "ObecKraj": (",", "cp1250"),
}

# Outlier/segmentation thresholds used when building store_performance (see there for context).
OUTLIER_Z_THRESHOLD = (
    2.5  # |robust z-score| above this is flagged as a statistical outlier
)
REVIEW_BOTTOM_QUARTILE = (
    0.25  # revenue-per-m2 percentile below which a store enters the review group
)

# Headcount is taken on an explicit date. The revenue period ends on 31 Dec 2021, so staffing
# compared with 2021 revenue is measured on that date (period-matched). The reference date
# (30 Sep 2022) shows the current state only.
HEADCOUNT_PERIOD_END = pd.Timestamp("2021-12-31")
HEADCOUNT_REFERENCE_DATE = pd.Timestamp("2022-09-30")

# Source: Czech Statistical Office (CSU), average annual consumer price inflation, %, 2010-2021.
# See 5_Reference/CPI_Source_and_Method.md.
ANNUAL_INFLATION_PCT = [0.0, 1.9, 3.3, 1.4, 0.4, 0.3, 0.7, 2.5, 2.1, 2.8, 3.2, 3.8]

# Supplementary transaction forecast: fit window and prediction-interval t-value.
FORECAST_FIT_YEARS = (2015, 2021)
FORECAST_T_80PCT_5DF = (
    1.476  # t(0.90, df=5): 80% two-sided prediction interval, 5 degrees of freedom
)
FORECAST_YEARS = (2022, 2023, 2024)


def read_source_csv(data_dir, name):
    """Load one source CSV (by its FILES key) with the delimiter/encoding it needs.
    Columns are read as strings throughout; numeric/date columns are parsed explicitly
    later with to_numeric()/to_datetime(), since the raw files use comma decimals and
    dd.mm.yyyy dates that pandas would otherwise mis-infer."""
    sep, encoding = FILES[name]
    path = next(
        p
        for p in glob.glob(os.path.join(data_dir, f"*{name}.csv"))
        if os.path.basename(p).split("_")[-1] == f"{name}.csv"
    )
    return pd.read_csv(
        path, sep=sep, encoding=encoding, dtype=str, keep_default_na=False
    )


def to_numeric_cz(s):
    """Parse a comma-decimal numeric column (e.g. "1234,56") to float; blanks become NaN."""
    return pd.to_numeric(
        s.str.replace(",", ".").str.strip().replace("", np.nan), errors="coerce"
    )


def to_date_cz(s):
    """Parse a dd.mm.yyyy date column to a Timestamp; blanks become NaT."""
    return pd.to_datetime(s.replace("", np.nan), format="%d.%m.%Y", errors="coerce")


def robust_z(x):
    """(x - median) / (1.4826 * MAD): not distorted by extreme values."""
    median = x.median()
    mad = (x - median).abs().median()
    return (x - median) / (mad * 1.4826)


def build_store_performance(transactions, employees, stores):
    """Join yearly revenue, headcount and store attributes into one row per operating
    store, with the review/outlier flags used throughout the rest of the analysis.
    Returns (store_performance, hr_record_counts, active_headcount_period_end,
    active_headcount_reference) so callers can also report on stores with no HR rows."""
    transactions["purchase_date"] = to_date_cz(transactions.DATUMNAKUPU)
    transactions["amount"] = to_numeric_cz(transactions.CASTKA)
    transactions_full_years = transactions[
        (transactions.purchase_date >= "2010-01-01")
        & (transactions.purchase_date <= "2021-12-31")
    ]
    revenue_by_year_and_store = (
        transactions_full_years.groupby(
            [transactions_full_years.purchase_date.dt.year, "IDPRODEJNA"]
        )
        .amount.sum()
        .unstack(0)
    )

    employees["hire_date"] = to_date_cz(employees.DATUMNASTUPU)
    employees["leave_date"] = to_date_cz(employees.DATUMODCHODU)
    # Stores with no employee row at all are absent from this index (not the same as zero active).
    hr_record_counts = employees.groupby("IDPRODEJNA").size()

    def active_headcount_on(day):
        """Active headcount per store on a given date; a store with employee rows but
        nobody active that day is 0, a store with no rows at all is missing (NaN)."""
        active = (
            employees[
                (employees.hire_date <= day)
                & (employees.leave_date.isna() | (employees.leave_date > day))
            ]
            .groupby("IDPRODEJNA")
            .size()
        )
        return (
            hr_record_counts.index.to_series()
            .map(active)
            .fillna(0)
            .reindex(hr_record_counts.index)
        )

    active_headcount_period_end = active_headcount_on(HEADCOUNT_PERIOD_END)
    active_headcount_reference = active_headcount_on(HEADCOUNT_REFERENCE_DATE)

    store_performance = stores.assign(
        area=to_numeric_cz(stores.PLOCHA), plan=to_numeric_cz(stores.PLANZAMESTNANCU)
    )
    store_performance["rev10"] = store_performance.IDPRODEJNA.map(
        revenue_by_year_and_store.get(2010)
    )
    store_performance["rev21"] = store_performance.IDPRODEJNA.map(
        revenue_by_year_and_store.get(2021)
    )
    # Match SQL v_store_performance & Power Query Dim_Store: score only stores with positive
    # area and both base/end-year revenue present (174 operating stores).
    store_performance = store_performance[
        (store_performance.area > 0)
        & store_performance.rev10.notna()
        & (store_performance.rev10 > 0)
        & store_performance.rev21.notna()
    ].copy()
    store_performance["hr_records"] = store_performance.IDPRODEJNA.map(
        hr_record_counts
    )  # NaN = no HR records
    store_performance["hc"] = store_performance.IDPRODEJNA.map(
        active_headcount_period_end
    )
    store_performance["hc_ref"] = store_performance.IDPRODEJNA.map(
        active_headcount_reference
    )  # no fillna(0): missing stays missing
    store_performance["rpm"] = store_performance.rev21 / store_performance.area
    store_performance["growth"] = store_performance.rev21 / store_performance.rev10 - 1

    # review flag: bottom-quartile revenue per m2 AND growth below the median
    store_performance["review"] = (
        store_performance.rpm <= store_performance.rpm.quantile(REVIEW_BOTTOM_QUARTILE)
    ) & (store_performance.growth <= store_performance.growth.median())
    # statistical outliers: robust z-score above the threshold in absolute value (growth, or log revenue per m2)
    store_performance["z_growth"] = robust_z(store_performance.growth)
    store_performance["z_rpm"] = robust_z(np.log(store_performance.rpm))
    store_performance["outlier"] = (
        store_performance.z_growth.abs() > OUTLIER_Z_THRESHOLD
    ) | (store_performance.z_rpm.abs() > OUTLIER_Z_THRESHOLD)

    return (
        store_performance,
        hr_record_counts,
        active_headcount_period_end,
        active_headcount_reference,
    )


def report_store_performance(store_performance):
    """Print the review/outlier counts and the staffing-gap comparison between
    flagged and other stores, on both the period-matched and reference dates."""
    print(
        f"operating stores: {len(store_performance)}; flagged for review: {int(store_performance.review.sum())}; "
        f"outliers: {int(store_performance.outlier.sum())} "
        f"(of which flagged: {int((store_performance.review & store_performance.outlier).sum())})"
    )
    print(
        "outliers:",
        ", ".join(store_performance[store_performance.outlier].NAZEV.str.strip()),
    )
    print(
        "stores without HR records (excluded from the staffing figures, not counted as zero): "
        f"{int(store_performance.hr_records.isna().sum())}"
    )
    for label, col in (
        ("headcount on 31 Dec 2021 (period-matched)", "hc"),
        ("headcount on 30 Sep 2022 (current state)", "hc_ref"),
    ):
        flagged, other = (
            store_performance[store_performance.review],
            store_performance[~store_performance.review],
        )
        print(
            f"{label}: flagged stores below plan: {int((flagged[col] < flagged.plan).sum())} of {int(flagged[col].notna().sum())} "
            f"(gap {(flagged.plan - flagged[col]).sum():.0f}); "
            f"other stores below plan: {int((other[col] < other.plan).sum())} of {int(other[col].notna().sum())} "
            f"(gap {(other.plan - other[col]).sum():.0f})"
        )


def report_real_terms(transactions):
    """Print revenue and average-transaction-value growth in 2010 prices (CPI-adjusted),
    and the share of the real decline attributable to fewer transactions rather than a
    lower average transaction value."""
    cpi_index = (
        np.cumprod([1 + pct / 100 for pct in ANNUAL_INFLATION_PCT]) * 100
    )  # 2010..2021, 2010 = 100
    annual_revenue = transactions.groupby(
        transactions.purchase_date.dt.year
    ).amount.sum()
    annual_transactions = transactions.groupby(
        transactions.purchase_date.dt.year
    ).size()
    real_revenue = annual_revenue.values / (cpi_index / 100)
    real_avg_transaction = (annual_revenue.values / annual_transactions.values) / (
        cpi_index / 100
    )
    share_from_fewer_transactions = np.log(
        annual_transactions.values[-1] / annual_transactions.values[0]
    ) / np.log(real_revenue[-1] / real_revenue[0])
    print(
        f"prices +{cpi_index[-1] - 100:.1f}%; "
        f"transactions {annual_transactions.values[-1] / annual_transactions.values[0] - 1:+.1%}; "
        f"revenue {annual_revenue.values[-1] / annual_revenue.values[0] - 1:+.1%} nominal, "
        f"{real_revenue[-1] / real_revenue[0] - 1:+.1%} real; "
        f"average transaction value {real_avg_transaction[-1] / real_avg_transaction[0] - 1:+.1%} real; "
        f"share of the real decline from fewer transactions: {share_from_fewer_transactions:.0%}"
    )


def report_extract_density(transactions, store_performance):
    """Print the sanity-check transactions-per-store-per-day rate for the 2010-2021 extract."""
    transactions_full_years = transactions[
        transactions.purchase_date.between("2010-01-01", "2021-12-31")
    ]
    n_days = (pd.Timestamp("2021-12-31") - pd.Timestamp("2010-01-01")).days + 1
    tx_per_store_day = len(transactions_full_years) / (len(store_performance) * n_days)
    print(
        f"extract coverage (2010-2021): {len(transactions_full_years):,} transactions across "
        f"{len(store_performance)} stores / {n_days:,} days = {tx_per_store_day:.2f} tx/store/day"
    )


def report_associations(store_performance):
    """Print simple pairwise correlations across stores. These are associations, not
    drivers or causes."""
    print(
        f"r(area, revenue 2021) = {store_performance.area.corr(store_performance.rev21):.2f}; "
        f"r(plan, area) = {store_performance.plan.corr(store_performance.area):.2f}; "
        f"r(plan, revenue) = {store_performance.plan.corr(store_performance.rev21):.2f}; "
        f"r(headcount on 31 Dec 2021, revenue) = {store_performance.hc.corr(store_performance.rev21):.2f}; "
        f"r(headcount on 30 Sep 2022, revenue) = {store_performance.hc_ref.corr(store_performance.rev21):.2f}"
    )


def fit_ols(data, outcome_col, predictor_cols):
    """Plain OLS of outcome_col on predictor_cols (plus an intercept), via least squares.
    Returns a one-line summary string with each coefficient's t-statistic and the R2."""
    design_matrix = np.column_stack(
        [np.ones(len(data))] + [data[c] for c in predictor_cols]
    )
    outcome = data[outcome_col].values
    coefficients, *_ = np.linalg.lstsq(design_matrix, outcome, rcond=None)
    residuals = outcome - design_matrix @ coefficients
    dof = len(outcome) - design_matrix.shape[1]
    coef_se = np.sqrt(
        np.diag(
            (residuals @ residuals)
            / dof
            * np.linalg.inv(design_matrix.T @ design_matrix)
        )
    )
    r_squared = 1 - (residuals**2).sum() / ((outcome - outcome.mean()) ** 2).sum()
    terms = " | ".join(
        f"{name}: {coef:+.4f} (t = {coef / se:+.1f})"
        for name, coef, se in zip(["const"] + predictor_cols, coefficients, coef_se)
    )
    return f"{terms} | R2 = {r_squared:.3f}, n = {len(outcome)}"


def report_exploratory_regressions(store_performance):
    """Print two descriptive (NOT causal) cross-sectional regressions of growth on the
    staffing gap, store area and revenue-per-m2 in each base year.

    Note 1: hc on 31 Dec 2021 scales strongly with rev21 (r = +0.95), so gap = plan - hc(2021)
            suffers simultaneity with growth = rev21 / rev10 - 1 (stores that contracted shed
            staff, widening the end-of-period gap).
    Note 2: rpm10 = rev10 / area shares rev10 with growth (denominator vs numerator ratio
            coupling), while rpm = rev21 / area shares rev21 with growth. Report both strictly
            as descriptive associations.
    """
    ols_data = store_performance.dropna(
        subset=["hc", "plan", "area", "rev10", "rev21", "growth", "rpm"]
    ).copy()
    ols_data["gap"] = ols_data.plan - ols_data.hc
    ols_data["rpm10"] = ols_data.rev10 / ols_data.area

    print(
        "OLS (descriptive only; simultaneity + rev10 coupling) growth ~ gap + area + rpm10:",
        fit_ols(ols_data, "growth", ["gap", "area", "rpm10"]),
    )
    print(
        "OLS (descriptive only; NOT a valid control: rev/m2 2021 contains the outcome year) growth ~ gap + area + rpm21:",
        fit_ols(ols_data, "growth", ["gap", "area", "rpm"]),
    )
    print(
        f"r(plan, area) = {store_performance.plan.corr(store_performance.area):.2f}: "
        "the plan follows floor area, so the staffing gap is larger in larger stores"
    )


def report_transaction_forecast(transactions):
    """Print the supplementary transaction-count forecast: OLS trend fit on
    FORECAST_FIT_YEARS, projected forward with an 80% prediction interval."""
    fit_start, fit_end = FORECAST_FIT_YEARS
    yearly_tx = (
        transactions.groupby(transactions.purchase_date.dt.year)
        .size()
        .loc[fit_start:fit_end]
    )
    fit_years = yearly_tx.index.values.astype(float)
    fit_tx = yearly_tx.values.astype(float)
    slope, intercept = np.polyfit(fit_years, fit_tx, 1)
    residuals = fit_tx - (intercept + slope * fit_years)
    residual_sd = np.sqrt((residuals**2).sum() / (len(fit_years) - 2))
    total_variance = ((fit_tx - fit_tx.mean()) ** 2).sum()
    r_squared_str = (
        f"{1 - (residuals**2).sum() / total_variance:.3f}"
        if total_variance > 0
        else "undefined (no year-to-year variance in the window)"
    )
    print(f"trend: {slope:,.0f} transactions per year, R2 = {r_squared_str}")
    for year in FORECAST_YEARS:
        forecast_se = residual_sd * np.sqrt(
            1
            + 1 / len(fit_years)
            + (year - fit_years.mean()) ** 2
            / ((fit_years - fit_years.mean()) ** 2).sum()
        )
        point = intercept + slope * year
        margin = FORECAST_T_80PCT_5DF * forecast_se
        print(
            f"forecast {year}: {point:,.0f}  (80% interval {point - margin:,.0f} to {point + margin:,.0f})"
        )


def main():
    """Run the full supplementary analysis: load the three source files, build the
    store-performance table, and print every report section in turn."""
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument("--data", required=True)
    args = arg_parser.parse_args()

    transactions = read_source_csv(args.data, "Uctenka")
    employees = read_source_csv(args.data, "zamestnanec")
    stores = read_source_csv(args.data, "Prodejna")

    store_performance, _, _, _ = build_store_performance(
        transactions, employees, stores
    )
    # Every report section below works on the full years 2010-2021 only: 2022 is a partial
    # year and the file holds 4 anomalous rows dated 2023-2024 (the CPI series ends in 2021).
    transactions = transactions[
        transactions.purchase_date.between("2010-01-01", "2021-12-31")
    ]

    report_store_performance(store_performance)
    report_real_terms(transactions)
    report_extract_density(transactions, store_performance)
    report_associations(store_performance)
    report_exploratory_regressions(store_performance)
    report_transaction_forecast(transactions)


if __name__ == "__main__":
    main()
