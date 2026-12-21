"""Run every macro subset through the project's GARCH and downside backtests."""

from itertools import combinations

import numpy as np
import pandas as pd

from . import equity_downside as downside
from . import garch_x as garch
from .allocation_backtest import calibrate_threshold, run_backtest, threshold_targets
from .allocation_data import (
    FIRST_CALIBRATION, FIRST_TARGET, LAST_CALIBRATION, LAST_TARGET, ROOT,
    load_adjusted_opens, monthly_schedule,
)
from .model_data import PREDICTOR_COLUMNS, load_model_features


OUTPUT = ROOT / "reports" / "allocation" / "model_comparison"
TICKERS = ("SPY", "QQQ", "AAPL")
STARTING_CAPITAL = 100_000.0
SESSIONS_PER_YEAR = 252
PERCENTILE = 0.75
VOLATILITY = "forecast_annualized_volatility"
REGIME_BASELINES = {
    "TVTP six factors": "six_factor_regime_probability",
    "TVTP five factors": "five_factor_candidate_regime_probability",
    "Constant transitions": "constant_transition_regime_probability",
}


def indicator_subsets():
    for size in range(len(PREDICTOR_COLUMNS) + 1):
        yield from combinations(PREDICTOR_COLUMNS, size)


def subset_label(columns):
    return "+".join(column.split("_")[0].upper() for column in columns)


def make_orders(schedule, forecast, historical):
    first_issue = schedule["issued_at_month_end"].iloc[0]
    cutoff = calibrate_threshold(historical, PERCENTILE, first_issue)
    return threshold_targets(schedule, forecast, cutoff)


def evaluate_family(predict, variants, score_column, score, history, validation, evaluation):
    validation_orders, evaluation_orders, metrics = {}, {}, []
    for model, columns in variants.items():
        prior = predict(columns, history)
        validated = predict(columns, validation)
        evaluated = pd.concat([predict(columns, group) for _, group in evaluation.groupby(evaluation.index.year)])
        for sample, schedule, forecast, calibrators, orders in [
            ("validation", validation, validated, prior, validation_orders),
            ("evaluation", evaluation, evaluated, validated, evaluation_orders),
        ]:
            if not forecast.index.equals(schedule.index):
                raise ValueError(f"{model} forecast dates differ from the {sample} schedule.")
            orders[model] = make_orders(schedule, forecast[score_column], calibrators[score_column])
            metrics.append({
                "sample": sample,
                "strategy": model,
                "macro_inputs": ",".join(columns),
                "months": len(forecast),
                "risk_cutoff": orders[model]["stress_threshold"].iloc[0],
                "cash_months": orders[model]["target_stock_weight"].eq(0).sum(),
                **score(forecast),
            })
    return validation_orders, evaluation_orders, pd.DataFrame(metrics)


def variance_scores(forecast):
    errors = garch.variance_errors(forecast)
    return {
        "mean_qlike": errors["qlike"].mean(),
        "rmse_holding_variance": np.sqrt(errors["squared_variance_error"].mean()),
    }


def downside_scores(forecast):
    logit = next(downside.score_probabilities(forecast, ""))
    return {key: logit[key] for key in ("downside_events", "brier_score", "log_loss")}


def benchmark_orders(schedule, include_regime):
    orders = {
        "Buy and hold": schedule.iloc[:1].assign(target_stock_weight=1.0),
        "Fixed 60/40": schedule.assign(target_stock_weight=0.60),
    }
    if include_regime:
        folder = ROOT / "reports" / "forecasts"
        forecasts = pd.read_csv(folder / "allocation_signals.csv", parse_dates=["target_month", "issued_at_month_end"])
        forecasts = forecasts.loc[forecasts["horizon"].eq(1)].set_index("target_month").loc[schedule.index]
        if not forecasts["issued_at_month_end"].equals(schedule["issued_at_month_end"]):
            raise ValueError("The saved NFCI regime forecast issues differ from the evaluation schedule.")
        history = pd.read_csv(folder / "allocation_calibration.csv", parse_dates=["target_month"]).set_index("target_month")
        for strategy, column in REGIME_BASELINES.items():
            orders[strategy] = make_orders(schedule, forecasts[column], history[column])
    return orders


def comparison_backtests():
    """Yield one sample and model family at a time with daily marks and forecast scores."""
    spy_prices, returns, daily_inputs, monthly_inputs, schedule = garch.prepare_data()
    history = schedule.loc[garch.SEARCH_CALIBRATION_START:garch.SEARCH_CALIBRATION_END]
    validation = schedule.loc[FIRST_CALIBRATION:LAST_CALIBRATION]
    evaluation = schedule.loc[FIRST_TARGET:LAST_TARGET]
    validation_dates, validation_sessions = monthly_schedule(FIRST_CALIBRATION, LAST_CALIBRATION)
    evaluation_dates, evaluation_sessions = monthly_schedule(FIRST_TARGET, LAST_TARGET)
    for periods, expected in [(validation, validation_dates), (evaluation, evaluation_dates)]:
        if not periods[["issued_at_month_end", "execution_date"]].equals(
            expected.rename_axis(periods.index.name)
        ):
            raise ValueError("The forecast dates and exchange calendar disagree.")

    def variance_forecast(columns, periods):
        selected = list(columns)
        fit_at = periods["issued_at_month_end"].iloc[0]
        fit = garch.fit_garch(returns, daily_inputs[selected], monthly_inputs[selected], fit_at)
        return garch.forecast_periods(fit, periods).set_index("target_month").rename_axis(periods.index.name)

    subsets = tuple(indicator_subsets())
    variance_variants = {
        "Plain GARCH" if not columns else f"GARCH-X {subset_label(columns)}": columns
        for columns in subsets
    }
    print(f"Fitting {len(variance_variants)} GARCH specifications.", flush=True)
    garch_validation, garch_evaluation, garch_scores = evaluate_family(
        variance_forecast, variance_variants, VOLATILITY, variance_scores, history, validation, evaluation,
    )

    panel = downside.build_panel(spy_prices, load_model_features()["nfci"]).join(monthly_inputs)
    if not np.isfinite(panel[PREDICTOR_COLUMNS].to_numpy()).all():
        raise ValueError("Missing lagged macro features in the monthly SPY downside panel.")

    def downside_forecast(columns, periods):
        # The two market predictors stay fixed while the macro inputs vary.
        features = [*downside.FEATURES[:2], *columns]
        rows, _ = downside.fit_and_forecast(
            panel, periods.index, periods["issued_at_month_end"].iloc[0], features=features,
        )
        return rows.rename_axis(periods.index.name)

    downside_variants = {
        ("Logit market only" if not columns else f"Logit {subset_label(columns)}"): columns for columns in subsets
    }
    downside_variants["Logit NFCI"] = ("lagged_nfci",)
    print(f"Fitting {len(downside_variants)} logit specifications.", flush=True)
    logit_validation, logit_evaluation, logit_scores = evaluate_family(
        downside_forecast, downside_variants, downside.PROBABILITY, downside_scores,
        history, validation, evaluation,
    )

    validation_prices = {"SPY": spy_prices.loc[validation_sessions]}
    evaluation_prices = {ticker: load_adjusted_opens(ticker, evaluation_sessions) for ticker in TICKERS}
    forecast_scores = pd.concat([garch_scores, logit_scores], ignore_index=True)
    for sample, prices, orders_by_family in [
        ("validation", validation_prices, [garch_validation, logit_validation, benchmark_orders(validation_dates, False)]),
        ("evaluation", evaluation_prices, [garch_evaluation, logit_evaluation, benchmark_orders(evaluation_dates, True)]),
    ]:
        print(f"Simulating {sample} portfolios.", flush=True)
        # Run one family at a time so the daily marks never accumulate across the experiment.
        for orders in orders_by_family:
            selected = forecast_scores["sample"].eq(sample) & forecast_scores["strategy"].isin(orders)
            result = run_backtest(
                prices, orders, starting_capital=STARTING_CAPITAL, periods_per_year=SESSIONS_PER_YEAR,
            )
            yield sample, result, forecast_scores.loc[selected]


def main():
    portfolios, scores = [], []
    for sample, result, forecast_scores in comparison_backtests():
        portfolios.append(result.summary.reset_index().assign(sample=sample))
        scores.append(forecast_scores)

    forecast_scores = pd.concat(scores, ignore_index=True)
    portfolio_results = pd.concat(portfolios, ignore_index=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    forecast_scores.to_csv(OUTPUT / "forecast_scores.csv", index=False)
    portfolio_results.to_csv(OUTPUT / "portfolio_results.csv", index=False)
    print(f"Saved comparison results to {OUTPUT.relative_to(ROOT)}.")


if __name__ == "__main__":
    main()
