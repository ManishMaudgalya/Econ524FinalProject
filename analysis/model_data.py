"""Build the forecast panel from the repository's cached FRED data."""

from pathlib import Path

import pandas as pd


SERIES_CODES = ("T10Y2Y", "BAA10YM", "AAA10YM", "UNRATE", "INDPRO", "CPILFESL", "DFF", "NFCI")
PREDICTOR_COLUMNS = [
    "z1_yield_curve",
    "z2_credit_spread",
    "z3_unemployment_change",
    "z4_ip_growth",
    "z5_core_inflation",
    "z6_fed_funds",
]
SAMPLE_END = "2026-10-01"

# The September and October 2025 vectors were incomplete through November.
# The final required series, industrial production, first arrived December 3
# and December 23, respectively. The first eligible target is January 2026.
# https://www.federalreserve.gov/Releases/G17/g17_technical_qa.htm
DELAYED_TARGET_MONTHS = {"2025-09-01": "2026-01-01", "2025-10-01": "2026-01-01"}


def _read_fred_series(raw_dir, code):
    path = raw_dir / f"{code}.csv"
    frame = pd.read_csv(path, na_values=["."])
    date_column = next((name for name in ("date", "observation_date", "DATE") if name in frame), None)
    if date_column is None or code not in frame:
        raise ValueError(f"Expected a date column and {code} in {path}")

    dates = pd.DatetimeIndex(pd.to_datetime(frame[date_column]), name="date")
    if dates.hasnans or dates.has_duplicates:
        raise ValueError(f"Missing or duplicate observation dates in {path}")
    values = pd.Series(pd.to_numeric(frame[code]).to_numpy(), index=dates, name=code)
    if values.notna().sum() == 0:
        raise ValueError(f"No usable observations in {path}")
    return values.sort_index()


def load_model_features(root=None, end=SAMPLE_END):
    """Return monthly NFCI and unscaled predictors indexed by observation month.

    The transformations match notebook 03. October and November 1989 provide
    the predictor history needed at the start of the filter and training sample.
    """
    project_root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    raw_dir = project_root / "data" / "raw" / "fred"
    months = pd.date_range("1988-01-01", end, freq="MS", name="date")
    monthly = pd.DataFrame(index=months)
    for code in SERIES_CODES:
        values = _read_fred_series(raw_dir, code)
        if code == "DFF":
            monthly[code] = values.dropna().resample("MS").last()
        else:
            monthly[code] = values.resample("MS").mean()

    # October 2025 unemployment and core CPI were never released. Carry those
    # September levels forward for one month as in notebook 03. This makes the
    # November unemployment change a September-to-November change and uses
    # September 2025 as the base for the October 2026 inflation calculation.
    # https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm
    monthly[["UNRATE", "CPILFESL"]] = monthly[["UNRATE", "CPILFESL"]].ffill(limit=1)
    features = pd.DataFrame(
        {
            "nfci": monthly["NFCI"],
            "z1_yield_curve": monthly["T10Y2Y"],
            "z2_credit_spread": monthly["BAA10YM"] - monthly["AAA10YM"],
            "z3_unemployment_change": monthly["UNRATE"].diff(),
            "z4_ip_growth": 100 * monthly["INDPRO"].pct_change(fill_method=None),
            "z5_core_inflation": 100 * monthly["CPILFESL"].pct_change(periods=12, fill_method=None),
            "z6_fed_funds": monthly["DFF"],
        },
        index=months,
    )
    return features.loc["1989-10-01":]


def transition_inputs(features, reporting_lag=2, end=None):
    """Return the predictors and their reference month for each target month.

    Under the default clock, a forecast made at the end of month t-1 for
    month t can use a typical vector from t-2. A delayed or incomplete vector
    uses the latest earlier complete vector available by that deadline. Values
    come from the cached revised series, with the stated publication timing
    assumption and the 2025 shutdown exception. A lag of one reproduces the
    old observation-month shift for comparisons, including its availability
    assumption. An extended end date carries inputs forward if necessary.
    """
    if reporting_lag not in (1, 2):
        raise ValueError("reporting_lag must be one or two calendar months")
    end = features.index[-1] if end is None else end
    months = pd.date_range(features.index[0], end, freq="MS", name=features.index.name)
    complete = features[PREDICTOR_COLUMNS].dropna()

    available = pd.Series(complete.index + pd.offsets.MonthBegin(reporting_lag), index=complete.index)
    if reporting_lag == 2:
        for source, first_target in DELAYED_TARGET_MONTHS.items():
            if pd.Timestamp(source) in available.index:
                available.loc[source] = pd.Timestamp(first_target)

    # If multiple old releases arrive together, keep the newest source month.
    eligible = pd.Series(complete.index, index=pd.DatetimeIndex(available))
    latest = eligible.groupby(level=0, sort=True).max().cummax()
    source_month = latest.reindex(months, method="ffill").rename("predictor_month")
    return complete.reindex(source_month).set_axis(months), source_month
