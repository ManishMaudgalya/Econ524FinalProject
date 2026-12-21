"""Fit a one-month SPY downside signal for the stock/cash allocation notebook."""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

from .allocation_data import (
    FIRST_CALIBRATION, FIRST_TARGET, LAST_CALIBRATION, LAST_TARGET, ROOT,
    load_spy_opens, spy_market_sessions,
)
from .model_data import load_model_features


OUTPUT = ROOT / "reports" / "allocation" / "equity_downside"
FEATURES = ["spy_trailing_12m_return", "spy_21d_volatility", "lagged_nfci"]
PROBABILITY = "spy_downside_probability"
BASELINE = "historical_downside_frequency"
LOSS_CUTOFF = -0.05
RIDGE = 10.0


def build_panel(prices, nfci):
    prices, _ = spy_market_sessions(prices)
    first_open = prices.resample("MS").first()
    last_open = prices.resample("MS").last()
    daily_vol = prices.pct_change(fill_method=None).rolling(21).std() * np.sqrt(252)
    dates = prices.index.to_series().resample("MS")
    months = first_open.index
    # Index t is the holding month. Predictors at t use the previous month's
    # last market open and NFCI from the calendar month before that.
    panel = pd.DataFrame({
        "issued_at_month_end": months - pd.DateOffset(days=1),
        "last_price_date": dates.last().shift(),
        "last_nfci_month": months - pd.offsets.MonthBegin(2),
        "execution_date": dates.first(),
        "outcome_known_at": dates.first().shift(-1),
        "spy_trailing_12m_return": last_open.pct_change(12, fill_method=None).shift(),
        "spy_21d_volatility": daily_vol.resample("MS").last().shift(),
        "spy_holding_return": first_open.shift(-1) / first_open - 1,
    }, index=months).rename_axis("target_month")
    panel["lagged_nfci"] = panel["last_nfci_month"].map(nfci)
    panel = panel.loc[:LAST_TARGET].dropna()
    panel["spy_downside_event"] = panel["spy_holding_return"].le(LOSS_CUTOFF).astype(int)
    return panel


def fit_and_forecast(panel, targets, fit_at, *, features=FEATURES):
    train = panel.loc[panel["outcome_known_at"].le(fit_at)]
    rows = panel.loc[targets].rename_axis("target_month").copy()
    if (not rows["issued_at_month_end"].ge(fit_at).all()
            or rows["last_price_date"].gt(rows["issued_at_month_end"]).any()
            or rows["last_nfci_month"].ge(rows["issued_at_month_end"]).any()
            or train["spy_downside_event"].nunique() != 2):
        raise ValueError(f"Invalid training or issue dates for the {fit_at:%Y-%m-%d} fit.")

    center = train[features].mean()
    scale = train[features].std(ddof=0)
    if not scale.gt(0).all():
        raise ValueError("SPY model training features must all vary.")
    x = ((train[features] - center) / scale).to_numpy()
    y = train["spy_downside_event"].to_numpy()

    def loss(params):
        slopes = params[1:]
        logit = params[0] + x @ slopes
        value = np.sum(np.logaddexp(0, logit) - y * logit) + RIDGE * (slopes @ slopes) / 2
        residual = expit(logit) - y
        gradient = np.r_[residual.sum(), x.T @ residual + RIDGE * slopes]
        return value, gradient

    fit = minimize(loss, np.zeros(len(features) + 1), method="L-BFGS-B", jac=True,
                   options={"gtol": 1e-8, "ftol": 1e-12})
    if not fit.success:
        raise RuntimeError(f"SPY downside fit on {fit_at:%Y-%m-%d} failed: {fit.message}")

    rows[PROBABILITY] = expit(fit.x[0] + ((rows[features] - center) / scale) @ fit.x[1:])
    rows[BASELINE] = y.mean()
    rows["fit_at"] = fit_at
    parameters = {
        "fit_at": fit_at,
        "first_training_target": train.index.min(),
        "last_training_target": train.index.max(),
        "last_training_outcome_known_at": train["outcome_known_at"].max(),
        "n": len(train),
        "downside_events": y.sum(),
        "intercept": fit.x[0],
        "ridge": RIDGE,
        "loss_cutoff": LOSS_CUTOFF,
        **{f"coefficient_{name}": value for name, value in zip(features, fit.x[1:])},
        **{f"training_mean_{name}": center[name] for name in features},
        **{f"training_sd_{name}": scale[name] for name in features},
    }
    return rows, parameters


def score_probabilities(rows, sample):
    y = rows["spy_downside_event"].to_numpy()
    for column in (PROBABILITY, BASELINE):
        p = rows[column].to_numpy()
        p_for_log = np.clip(p, 1e-15, 1 - 1e-15)
        yield {
            "sample": sample,
            "model": column,
            "months": len(y),
            "downside_events": y.sum(),
            "mean_probability": p.mean(),
            "brier_score": np.mean((p - y)**2),
            "log_loss": -np.mean(np.where(y, np.log(p_for_log), np.log1p(-p_for_log))),
        }


def main():
    panel = build_panel(load_spy_opens(), load_model_features()["nfci"])
    calibration_dates = pd.date_range(FIRST_CALIBRATION, LAST_CALIBRATION, freq="MS")
    calibration, parameters = fit_and_forecast(
        panel, calibration_dates, calibration_dates[0] - pd.DateOffset(days=1)
    )
    fits = [parameters]
    forecast_frames = []
    targets = pd.date_range(FIRST_TARGET, LAST_TARGET, freq="MS")
    for year in targets.year.unique():
        months = targets[targets.year == year]
        forecasts, parameters = fit_and_forecast(panel, months, months[0] - pd.DateOffset(days=1))
        fits.append(parameters)
        forecast_frames.append(forecasts)
    forecasts = pd.concat(forecast_frames)
    scores = pd.DataFrame([
        *score_probabilities(calibration, "calibration"),
        *score_probabilities(forecasts, "2021–2026 evaluation"),
    ])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    calibration.to_csv(OUTPUT / "calibration.csv", date_format="%Y-%m-%d")
    forecasts.to_csv(OUTPUT / "forecasts.csv", date_format="%Y-%m-%d")
    pd.DataFrame(fits).to_csv(OUTPUT / "parameter_vintages.csv", index=False, date_format="%Y-%m-%d")
    scores.to_csv(OUTPUT / "forecast_scores.csv", index=False)
    print(scores.to_string(index=False))


if __name__ == "__main__":
    main()
