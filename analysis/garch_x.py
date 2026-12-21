"""Compare daily SPY GARCH forecasts with and without lagged macro indicators."""

from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.signal import lfilter

from .allocation_backtest import calibrate_threshold, run_backtest, threshold_targets
from .allocation_data import (
    FIRST_CALIBRATION, FIRST_TARGET, LAST_CALIBRATION, LAST_TARGET, ROOT,
    load_spy_opens, spy_market_sessions,
)
from .model_data import PREDICTOR_COLUMNS, load_model_features, transition_inputs


OUTPUT = ROOT / "reports" / "allocation"
INDICATOR_ALIASES = {name.split("_")[0]: name for name in PREDICTOR_COLUMNS}
DEFAULT_INDICATORS = tuple(PREDICTOR_COLUMNS[:3])
MACRO_Z_CAP = 3.0
SEARCH_CALIBRATION_START = "2014-01-01"
SEARCH_CALIBRATION_END = "2017-06-01"
SEARCH_METRICS = {"qlike": "mean_qlike", "return": "total_return", "drawdown": "max_drawdown"}


def variance_intercept(params, x):
    return np.exp(params[0] + x @ params[3:])


def filter_variance(params, shocks_squared, x, initial_variance):
    persistence, shock_share = params[1:3]
    alpha = persistence * shock_share
    beta = persistence * (1 - shock_share)
    previous_shock = np.r_[initial_variance, shocks_squared[:-1]]
    forcing = variance_intercept(params, x) + alpha * previous_shock
    variance, _ = lfilter([1.0], [1.0, -beta], forcing, zi=[beta * initial_variance])
    return variance


def fit_garch(returns, daily_inputs, monthly_inputs, fit_at):
    train = returns.loc[:fit_at]
    train_mean = train.mean()
    shocks_squared = (returns - train_mean).pow(2)
    train_shocks = shocks_squared.loc[:fit_at].to_numpy()
    initial_variance = train_shocks.mean()

    # Standardize one observation per available month within this vintage.
    training_months = monthly_inputs.loc[:fit_at]
    center, scale = training_months.mean(), training_months.std(ddof=0)
    if not scale.gt(0).all():
        raise ValueError("Macro predictors must vary within each training vintage.")
    daily_x = ((daily_inputs - center) / scale).clip(-MACRO_Z_CAP, MACRO_Z_CAP)
    x_train = daily_x.loc[train.index].to_numpy()

    def loss(params):
        variance = filter_variance(params, train_shocks, x_train, initial_variance)
        return 0.5 * np.mean(np.log(variance) + train_shocks / variance)

    bounds = [(-12, 4), (0.05, 0.999), (0.001, 0.999)] + [(-2, 2)] * len(center)
    fits = []
    for persistence, alpha in ((0.95, 0.08), (0.985, 0.12)):
        start = [np.log(initial_variance * (1 - persistence)), persistence, alpha / persistence]
        result = minimize(loss, [*start, *np.zeros(len(center))], method="L-BFGS-B",
                          bounds=bounds, options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 500})
        if result.success and np.isfinite(result.fun):
            fits.append(result)
    if not fits:
        raise RuntimeError(f"No GARCH fit converged at {fit_at:%Y-%m-%d}.")

    fit = min(fits, key=lambda result: result.fun)
    params = fit.x
    persistence, shock_share = params[1:3]
    monthly_x = ((monthly_inputs - center) / scale).clip(-MACRO_Z_CAP, MACRO_Z_CAP)
    filtered = pd.Series(
        filter_variance(params, shocks_squared.to_numpy(), daily_x.to_numpy(), initial_variance),
        index=returns.index,
    )
    monthly_base = pd.Series(
        variance_intercept(params, monthly_x.to_numpy()),
        index=monthly_inputs.index,
    )
    archive = {
        "fit_at": fit_at,
        "first_training_return": train.index.min(),
        "last_training_return": train.index.max(),
        "daily_returns": len(train),
        "daily_mean_log_return_pct": train_mean,
        "initial_daily_variance_pct_squared": initial_variance,
        "omega_at_average_indicators": np.exp(params[0]),
        "alpha": persistence * shock_share,
        "beta": persistence * (1 - shock_share),
        "alpha_plus_beta": persistence,
        "mean_gaussian_quasi_loss": fit.fun,
        "converged_starts": len(fits),
        "macro_z_cap": MACRO_Z_CAP if len(center) else np.nan,
        **{f"coefficient_{name}": value for name, value in zip(center.index, params[3:])},
        **{f"training_mean_{name}": center[name] for name in center.index},
        **{f"training_sd_{name}": scale[name] for name in center.index},
    }
    return archive, shocks_squared, filtered, monthly_base


def forecast_periods(fit, schedule):
    fit_params, shocks_squared, filtered, base = fit
    alpha, beta = fit_params["alpha"], fit_params["beta"]
    if not schedule["issued_at_month_end"].ge(fit_params["fit_at"]).all():
        raise ValueError("A forecast issue precedes its GARCH fit.")

    rows = []
    for target, period in schedule.iterrows():
        last_open = period["last_price_date"]
        issue_month = target - pd.offsets.MonthBegin()
        # Bridge return ends at the execution open, before the position is set.
        variance = base.at[issue_month] + alpha * shocks_squared.at[last_open] + beta * filtered.at[last_open]
        forecast = 0.0
        for _ in range(period["holding_sessions"]):
            variance = base.at[target] + (alpha + beta) * variance
            forecast += variance

        realized = shocks_squared.loc[period["execution_date"]:period["outcome_known_at"]].iloc[1:].sum()
        rows.append({
            "target_month": target,
            "fit_at": fit_params["fit_at"],
            **period.to_dict(),
            "forecast_holding_variance": forecast / 10_000,
            "realized_holding_variance": realized / 10_000,
            "forecast_annualized_volatility": np.sqrt(forecast * 252 / period["holding_sessions"]) / 100,
        })
    return pd.DataFrame(rows)


def prepare_data():
    prices, sessions = spy_market_sessions(load_spy_opens())
    returns = np.log(prices).diff().iloc[1:] * 100
    previous_open_month = sessions[:-1].to_period("M").to_timestamp()
    inputs, source_months = transition_inputs(load_model_features(), end=LAST_TARGET)
    daily_inputs = inputs.reindex(previous_open_month).set_axis(returns.index)
    if not np.isfinite(daily_inputs.to_numpy()).all():
        raise ValueError("Missing lagged indicators in the SPY daily fitting sample.")

    dates = prices.index.to_series().resample("MS")
    first, last, counts = dates.first(), dates.last(), dates.count()
    schedule = pd.DataFrame({
        "issued_at_month_end": first.index - pd.DateOffset(days=1),
        "last_price_date": last.shift(),
        "execution_date": first,
        "outcome_known_at": first.shift(-1),
        "holding_sessions": counts,
        "predictor_month": source_months,
    }, index=first.index).loc[SEARCH_CALIBRATION_START:LAST_TARGET]
    if not (schedule["predictor_month"].le(schedule.index - pd.offsets.MonthBegin(2)).all()
            and schedule["last_price_date"].le(schedule["issued_at_month_end"]).all()
            and schedule["issued_at_month_end"].lt(schedule["execution_date"]).all()
            and schedule["outcome_known_at"].notna().all()):
        raise ValueError("GARCH forecasts require eligible predictor months and complete holding periods.")

    return prices, returns, daily_inputs, inputs.loc["1993-01-01":], schedule


def variance_errors(forecasts):
    predicted = forecasts["forecast_holding_variance"]
    realized = forecasts["realized_holding_variance"]
    ratio = realized / predicted
    return forecasts.assign(
        qlike=ratio - np.log(ratio) - 1,
        squared_variance_error=(predicted - realized)**2,
    )


def compare_subsets(prices, returns, daily_inputs, inputs, schedule, pool, max_size, rank_by):
    """Rank predictor subsets using two nonoverlapping windows before 2021."""
    calibration = schedule.loc[SEARCH_CALIBRATION_START:SEARCH_CALIBRATION_END]
    validation = schedule.loc[FIRST_CALIBRATION:LAST_CALIBRATION]
    first_issue = validation["issued_at_month_end"].iloc[0]
    last_open = validation["outcome_known_at"].iloc[-1]
    returns = returns.loc[:last_open]
    daily_inputs = daily_inputs.loc[:last_open]
    inputs = inputs.loc[:validation.index[-1]]
    validation_prices = prices.loc[validation["execution_date"].iloc[0]:last_open]
    dates = validation[["issued_at_month_end", "execution_date"]]
    size_limit = min(max_size or len(pool), len(pool))
    candidates = [()]
    for size in range(1, size_limit + 1):
        candidates.extend(combinations(pool, size))
    strategies, results = {}, []
    for columns in candidates:
        label = "+".join(name.split("_")[0] for name in columns) or "plain_garch"
        x_daily, x_monthly = daily_inputs[list(columns)], inputs[list(columns)]
        calibration_fit = fit_garch(returns, x_daily, x_monthly, calibration["issued_at_month_end"].iloc[0])
        validation_fit = fit_garch(returns, x_daily, x_monthly, first_issue)
        history = forecast_periods(calibration_fit, calibration).set_index("target_month")
        forecast = variance_errors(forecast_periods(validation_fit, validation)).set_index("target_month")
        threshold = calibrate_threshold(history["forecast_annualized_volatility"], 0.75, first_issue)
        strategies[label] = threshold_targets(dates, forecast["forecast_annualized_volatility"], threshold)
        results.append({
            "strategy": label,
            "indicators": ",".join(columns),
            "indicator_count": len(columns),
            "mean_qlike": forecast["qlike"].mean(),
            "rmse_holding_variance": np.sqrt(forecast["squared_variance_error"].mean()),
            "validation_volatility_cutoff": threshold,
            "cash_months": int(strategies[label]["target_stock_weight"].eq(0).sum()),
        })

    portfolio = run_backtest({"SPY": validation_prices}, strategies).summary.droplevel("ticker")
    ranking = pd.DataFrame(results).set_index("strategy").join(
        portfolio[["total_return", "cagr", "max_drawdown", "annualized_volatility", "trading_cost"]]
    )
    metric = SEARCH_METRICS[rank_by]
    sort_columns = list(dict.fromkeys([metric, "mean_qlike", "indicator_count", "indicators"]))
    ranking = ranking.sort_values(sort_columns, ascending=[column not in {"total_return", "max_drawdown"}
                                                            for column in sort_columns])
    chosen = ranking.loc[ranking["indicator_count"].gt(0)].iloc[0]
    ranking["selected_garch_x"] = ranking.index == chosen.name
    ranking["rank_by"] = rank_by
    ranking["threshold_first_month"] = calibration.index[0]
    ranking["threshold_last_month"] = calibration.index[-1]
    ranking["validation_first_month"] = validation.index[0]
    ranking["validation_last_month"] = validation.index[-1]
    return tuple(chosen["indicators"].split(",")), ranking


def run_models(returns, daily_inputs, inputs, schedule, indicators, output):
    evaluation = schedule.loc[FIRST_TARGET:LAST_TARGET]
    periods = [("calibration", schedule.loc[FIRST_CALIBRATION:LAST_CALIBRATION])]
    periods.extend(("evaluation", group) for _, group in evaluation.groupby(evaluation.index.year))
    results, parameters = [], []
    for sample, target_periods in periods:
        fit_at = target_periods["issued_at_month_end"].iloc[0]
        for model, columns in (("garch", []), ("garch_x", list(indicators))):
            fit = fit_garch(returns, daily_inputs[columns], inputs[columns], fit_at)
            parameters.append({"model": model, "indicators": ",".join(columns), **fit[0]})
            forecasts = forecast_periods(fit, target_periods).assign(sample=sample, model=model)
            if not columns:
                forecasts["predictor_month"] = pd.NaT
            results.append(forecasts)

    forecasts = variance_errors(pd.concat(results, ignore_index=True))
    scores = forecasts.groupby(["sample", "model"], as_index=False).agg(
        months=("target_month", "size"),
        mean_qlike=("qlike", "mean"),
        mse_holding_variance=("squared_variance_error", "mean"),
    )
    scores["rmse_holding_variance"] = np.sqrt(scores.pop("mse_holding_variance"))
    output.mkdir(parents=True, exist_ok=True)
    for sample, rows in forecasts.groupby("sample"):
        scores_wide = rows.pivot(index=["target_month", "issued_at_month_end"], columns="model",
                                 values="forecast_annualized_volatility").add_suffix("_volatility")
        filename = "forecasts.csv" if sample == "evaluation" else "calibration.csv"
        scores_wide.to_csv(output / filename, date_format="%Y-%m-%d")
    forecasts.to_csv(output / "variance_forecasts.csv", index=False, date_format="%Y-%m-%d")
    pd.DataFrame(parameters).to_csv(output / "parameter_vintages.csv", index=False, date_format="%Y-%m-%d")
    scores.to_csv(output / "forecast_scores.csv", index=False)
    print(scores.to_string(index=False))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--indicators", nargs="+", metavar="Z",
                        help="Pick indicators or restrict the search pool. Use z1–z6 or full column names.")
    parser.add_argument("--search", action="store_true",
                        help="Compare nonempty subsets and plain GARCH on pre-2021 SPY validation.")
    parser.add_argument("--max-subset-size", type=int, choices=range(1, len(PREDICTOR_COLUMNS) + 1),
                        help="Limit search to subsets up to this size. Default searches every size.")
    parser.add_argument("--rank-by", choices=SEARCH_METRICS, default="qlike",
                        help="Select by variance QLIKE, net SPY return or shallowest SPY drawdown.")
    parser.add_argument("--output-dir", type=Path, help="Override the default model report folder.")
    args = parser.parse_args()

    if not args.search and (args.max_subset_size is not None or args.rank_by != "qlike"):
        parser.error("--max-subset-size and --rank-by apply to --search.")
    defaults = PREDICTOR_COLUMNS if args.search else DEFAULT_INDICATORS
    selected = [INDICATOR_ALIASES.get(name.lower(), name) for name in (args.indicators or defaults)]
    if not set(selected).issubset(PREDICTOR_COLUMNS) or len(set(selected)) != len(selected):
        parser.error(f"Use distinct indicators from: {', '.join(PREDICTOR_COLUMNS)}")
    indicators = tuple(name for name in PREDICTOR_COLUMNS if name in selected)
    default_folder = "garch_custom" if args.indicators else "garch"
    if args.search:
        default_folder = "garch_search"
    output = args.output_dir or OUTPUT / default_folder

    prices, returns, daily_inputs, inputs, schedule = prepare_data()
    if args.search:
        indicators, ranking = compare_subsets(
            prices, returns, daily_inputs, inputs, schedule, indicators, args.max_subset_size, args.rank_by,
        )
        output.mkdir(parents=True, exist_ok=True)
        ranking.to_csv(output / "indicator_rankings.csv")
        print(ranking[["mean_qlike", "total_return", "max_drawdown", "selected_garch_x"]].head(10))
    print(f"GARCH-X indicators: {', '.join(indicators)}")
    run_models(returns, daily_inputs, inputs, schedule, indicators, output)


if __name__ == "__main__":
    main()
