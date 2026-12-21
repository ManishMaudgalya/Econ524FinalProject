"""Tune the six-factor regime model, then issue expanding-window forecasts."""

from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from .forecast_model import ModelSpec, benchmark_forecasts, fit_benchmarks, fit_regime, regime_forecast
from .model_data import PREDICTOR_COLUMNS, load_model_features, transition_inputs


matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "forecasts"
HORIZONS = (1, 3, 6)
CONDITIONING_MONTH = "1989-12-01"
FIRST_TARGET = "2021-01-01"
LAST_TARGET = "2026-12-01"
VINTAGES = pd.to_datetime(["2020-06-01", "2020-12-01", "2021-12-01", "2022-12-01",
                           "2023-12-01", "2024-12-01", "2025-12-01"])
VALIDATION_FOLDS = (("2006-12-01", "2012-12-01"), ("2012-12-01", "2016-12-01"),
                    ("2016-12-01", "2020-06-01"))
CANDIDATES = tuple(
    ModelSpec(f"tvtp_{gap}_l2_{ridge}", gap, ridge)
    for gap in ("free", "shared", "wide")
    for ridge in (0, 1, 10)
) + tuple(
    ModelSpec(f"fixed_{gap}", gap, time_varying=False) for gap in ("free", "shared", "wide")
)


@dataclass(frozen=True)
class PreparedVintage:
    end: pd.Timestamp
    training_y: np.ndarray
    training_z: np.ndarray
    history: pd.Series
    z: pd.DataFrame
    center: pd.Series
    scale: pd.Series


def prepare_vintage(outcome, inputs, train_end, history_end):
    y = outcome.loc[CONDITIONING_MONTH:history_end]
    training_y = y.loc[:train_end].to_numpy()
    training_inputs = inputs.loc["1990-01-01":train_end]
    center = training_inputs.mean()
    scale = training_inputs.std(ddof=0)
    z = (inputs - center) / scale
    training_z = z.loc[CONDITIONING_MONTH:train_end].to_numpy()
    if (y.isna().any() or len(training_y) != len(training_z)
            or not np.isfinite(training_z[1:]).all() or not (scale > 0).all()):
        raise ValueError(f"Incomplete training data through {train_end:%Y-%m}")
    return PreparedVintage(train_end, training_y, training_z, y, z, center, scale)


def filter_history(fit, vintage):
    return pd.DataFrame(
        fit.filter(vintage.history.to_numpy(), vintage.z.loc[vintage.history.index].to_numpy()),
        index=vintage.history.index,
    )


def forecast_for_origin(fit, vintage, filtered, origin, horizon):
    last_observed = origin - pd.offsets.MonthBegin()
    if last_observed < vintage.end:
        raise ValueError("Forecast origin precedes the model's training information")
    bridge = fit.transition(vintage.z.loc[origin].to_numpy())
    future = fit.transition(vintage.z.loc[origin + pd.offsets.MonthBegin()].to_numpy())
    return regime_forecast(
        fit, vintage.history.at[last_observed], filtered.loc[last_observed].to_numpy(),
        bridge, future, horizon,
    )


def validate_candidates(outcome, inputs):
    rows = []
    for train_end, last_target in VALIDATION_FOLDS:
        train_end, last_target = map(pd.Timestamp, (train_end, last_target))
        vintage = prepare_vintage(outcome, inputs, train_end, last_target)
        # Every horizon uses the same targets, and even h=6 has a usable fit at origin.
        targets = pd.date_range(train_end + pd.offsets.MonthBegin(7), last_target, freq="MS")
        print(f"Validation: estimated through {train_end:%Y-%m}, target months {targets[0]:%Y-%m} to {targets[-1]:%Y-%m}", flush=True)
        for spec in CANDIDATES:
            fit = fit_regime(spec, vintage.training_y, vintage.training_z)
            filtered = filter_history(fit, vintage)
            for horizon in HORIZONS:
                predictions = [
                    forecast_for_origin(fit, vintage, filtered, target - pd.offsets.MonthBegin(horizon), horizon)
                    for target in targets
                ]
                actual = outcome.loc[targets].to_numpy()
                error = np.array([forecast.mean for forecast in predictions]) - actual
                rows.append({
                    "model": spec.name, "mean_gap_rule": spec.mean_gap, "ridge": spec.ridge,
                    "time_varying": spec.time_varying, "train_through": train_end,
                    "first_target": targets[0], "last_target": last_target, "horizon": horizon,
                    "n": len(targets), "squared_error_sum": np.sum(error**2),
                    "absolute_error_sum": np.sum(abs(error)),
                    "negative_log_density_sum": sum(
                        f.negative_log_density(value) for f, value in zip(predictions, actual)
                    ),
                    "estimated_mean_gap": np.diff(fit.means)[0],
                    "innovation_sd_ratio": fit.sigmas[1] / fit.sigmas[0],
                    "converged_starts": fit.converged_starts,
                })
    detail = pd.DataFrame(rows)
    totals = detail.groupby("model", as_index=False)[
        ["n", "squared_error_sum", "absolute_error_sum", "negative_log_density_sum"]
    ].sum()
    summary = totals.assign(
        rmse=np.sqrt(totals["squared_error_sum"] / totals["n"]),
        mae=totals["absolute_error_sum"] / totals["n"],
        mean_negative_log_density=totals["negative_log_density_sum"] / totals["n"],
    )[["model", "n", "mean_negative_log_density", "rmse", "mae"]]
    summary["includes_six_factors"] = summary["model"].map(
        {spec.name: spec.time_varying for spec in CANDIDATES}
    )
    summary["selection_role"] = np.where(
        summary["includes_six_factors"], "tvtp_tuning_candidate", "constant_transition_benchmark"
    )
    # The project question requires predictor-dependent transition probabilities.
    # Use NFCI predictive density to tune TVTP settings, and retain fixed transitions
    # as a baseline rather than selecting them as the project's main model.
    eligible = summary[summary["includes_six_factors"]].sort_values(
        ["mean_negative_log_density", "model"]
    )
    selected = next(spec for spec in CANDIDATES if spec.name == eligible.iloc[0]["model"])
    summary = summary.sort_values(
        ["includes_six_factors", "mean_negative_log_density", "model"],
        ascending=[False, True, True],
    ).reset_index(drop=True)
    return selected, detail, summary


def parameter_rows(label, fit, vintage, filtered):
    p = filtered.loc["1990-01-01":vintage.end, 1]
    at_average = fit.transition(np.zeros(len(PREDICTOR_COLUMNS)))
    values = {
        "mu_calm": fit.means[0], "mu_stress": fit.means[1],
        "mean_gap": np.diff(fit.means)[0], "phi": fit.phi,
        "sigma_calm": fit.sigmas[0], "sigma_stress": fit.sigmas[1],
        "innovation_sd_ratio": fit.sigmas[1] / fit.sigmas[0],
        "variance_ratio": (fit.sigmas[1] / fit.sigmas[0])**2,
        "average_predictor_p_entry": at_average[0, 1],
        "average_predictor_p_persistence": at_average[1, 1],
        "training_share_filtered_stress_over_half": (p >= 0.5).mean(),
        "training_log_likelihood": fit.log_likelihood,
        "penalized_objective": fit.objective, "converged_starts": fit.converged_starts,
        "ridge": fit.spec.ridge,
    }
    for previous, label_previous in enumerate(("entry", "persistence")):
        values[f"{label_previous}_intercept"] = fit.intercepts[previous]
        values.update({
            f"{label_previous}_{column}": coefficient
            for column, coefficient in zip(PREDICTOR_COLUMNS, fit.slopes[previous])
        })
    for column in PREDICTOR_COLUMNS:
        values[f"standardization_mean_{column}"] = vintage.center[column]
        values[f"standardization_sd_{column}"] = vintage.scale[column]
    return {"model": label, "specification": fit.spec.name, "train_through": vintage.end, **values}


def forecast_record(label, distribution, metadata):
    actual = metadata["actual_nfci"]
    lower, upper = distribution.quantile(0.05), distribution.quantile(0.95)
    return {
        **metadata, "model": label, "forecast_nfci": distribution.mean,
        "prob_stress_state": distribution.state_stress, "prob_nfci_above_zero": distribution.probability_above(0),
        "nfci_lower_90": lower, "nfci_upper_90": upper,
        "negative_log_density": distribution.negative_log_density(actual) if pd.notna(actual) else np.nan,
    }


def backtest(specs, outcome, inputs, source_month):
    parameters, results = [], []
    latest_actual = outcome.last_valid_index()
    targets = pd.date_range(FIRST_TARGET, LAST_TARGET, freq="MS")
    warm = {}
    for location, train_end in enumerate(VINTAGES):
        print(f"Forecast vintage: estimated through {train_end:%Y-%m}", flush=True)
        vintage = prepare_vintage(outcome, inputs, train_end, latest_actual)
        models = {}
        for label, spec in specs.items():
            fit = fit_regime(spec, vintage.training_y, vintage.training_z, warm.get(label))
            filtered = filter_history(fit, vintage)
            parameters.append(parameter_rows(label, fit, vintage, filtered))
            models[label] = (fit, filtered)
            warm[label] = fit.raw
        benchmarks = fit_benchmarks(vintage.training_y)
        next_train_end = VINTAGES[location + 1] if location + 1 < len(VINTAGES) else pd.Timestamp(LAST_TARGET)
        for horizon in HORIZONS:
            for target in targets:
                origin = target - pd.offsets.MonthBegin(horizon)
                last_observed = origin - pd.offsets.MonthBegin()
                if not train_end <= last_observed < next_train_end:
                    continue
                bridge_month = source_month.at[origin]
                future_month = source_month.at[origin + pd.offsets.MonthBegin()]
                if not bridge_month <= last_observed or not future_month <= last_observed:
                    raise ValueError(f"Missing or forward-dated predictors at {origin:%Y-%m}")
                metadata = {
                    "origin_month": origin, "issued_at_month_end": origin + pd.offsets.MonthEnd(),
                    "target_month": target, "horizon": horizon,
                    "train_through": train_end, "last_nfci_month": last_observed,
                    "bridge_predictor_month": bridge_month, "future_predictor_month": future_month,
                    "actual_nfci": outcome.get(target, np.nan),
                }
                for label, (fit, filtered) in models.items():
                    distribution = forecast_for_origin(fit, vintage, filtered, origin, horizon)
                    results.append(forecast_record(label, distribution, metadata))
                for label, distribution in benchmark_forecasts(
                    benchmarks, vintage.history.at[last_observed], horizon
                ).items():
                    results.append(forecast_record(label, distribution, metadata))
    results = pd.DataFrame(results).sort_values(["target_month", "horizon", "model"])
    return results, pd.DataFrame(parameters)


def evaluate(results):
    scored = results.dropna(subset=["actual_nfci"]).copy()
    scored["absolute_error"] = abs(scored["actual_nfci"] - scored["forecast_nfci"])
    scored["squared_error"] = scored["absolute_error"]**2
    scored["in_interval"] = scored["actual_nfci"].between(scored["nfci_lower_90"], scored["nfci_upper_90"])
    scored["interval_width"] = scored["nfci_upper_90"] - scored["nfci_lower_90"]
    metrics = scored.groupby(["horizon", "model"], as_index=False).agg(
        n=("actual_nfci", "size"), mse=("squared_error", "mean"), mae=("absolute_error", "mean"),
        mean_negative_log_density=("negative_log_density", "mean"),
        coverage_90=("in_interval", "mean"), mean_width_90=("interval_width", "mean"),
    )
    return metrics.assign(rmse=np.sqrt(metrics.pop("mse")))[[
        "horizon", "model", "n", "rmse", "mae", "mean_negative_log_density", "coverage_90", "mean_width_90",
    ]]


def plot_forecasts(results, selected):
    fig, axes = plt.subplots(3, 2, figsize=(13, 8.8), sharex=True)
    latest_actual = results.loc[results["actual_nfci"].notna(), "target_month"].max()
    selected_predictions = results[results["model"] == "selected"]
    probability_max = selected_predictions[["prob_stress_state", "prob_nfci_above_zero"]].max().max()
    probability_axis_top = min(1.0, max(0.1, np.ceil(1.08 * probability_max * 20) / 20))
    outcome_low = min(selected_predictions["nfci_lower_90"].min(), selected_predictions["actual_nfci"].min())
    outcome_high = max(selected_predictions["nfci_upper_90"].max(), selected_predictions["actual_nfci"].max())
    for row, horizon in enumerate(HORIZONS):
        prediction = selected_predictions[selected_predictions["horizon"] == horizon]
        months = prediction["target_month"]
        outcome_ax, state_ax = axes[row]
        outcome_ax.fill_between(months, prediction["nfci_lower_90"], prediction["nfci_upper_90"],
                                color="#b3d5e4", alpha=0.62, label="90% predictive interval")
        outcome_ax.plot(months, prediction["forecast_nfci"], color="#17688b", label="Mean forecast")
        outcome_ax.plot(months, prediction["actual_nfci"], color="#222222", lw=1, label="Observed NFCI")
        outcome_ax.set_ylabel(f"{horizon} month\nNFCI")
        outcome_ax.set_ylim(outcome_low - 0.04, outcome_high + 0.04)
        state_ax.plot(months, prediction["prob_stress_state"], color="#a84437", label="High volatility regime")
        state_ax.plot(months, prediction["prob_nfci_above_zero"], color="#5e567c", ls="--", label="NFCI above zero")
        state_ax.set_ylim(0, probability_axis_top)
        state_ax.yaxis.set_major_formatter(PercentFormatter(1.0))
        state_ax.set_ylabel("Forecast probability")
        for axis in axes[row]:
            axis.axvspan(latest_actual + pd.offsets.MonthBegin(), months.max() + pd.offsets.MonthEnd(),
                         color="#eeeeee", zorder=0)
            axis.grid(alpha=0.22)
    axes[0, 0].set_title("Monthly NFCI forecasts")
    axes[0, 1].set_title("Forecast probabilities")
    axes[0, 0].legend(loc="upper left", fontsize=8)
    axes[0, 1].legend(loc="upper left", fontsize=8)
    for axis in axes[-1]:
        axis.set_xlabel("Target month")
    transitions = "Time-varying transitions" if selected.time_varying else "Constant transitions"
    fig.suptitle(f"Financial conditions forecasts | {transitions}")
    fig.text(0.5, 0.01, "Gray shading marks targets without observed NFCI in the cached data.",
             ha="center", color="#4c4c4c", fontsize=9)
    fig.tight_layout(rect=(0.0, 0.03, 1.0, 1.0))
    fig.savefig(OUTPUT / "forecast_chart.png", dpi=180)
    plt.close(fig)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true", help="Also save the forecast comparison chart.")
    args = parser.parse_args()
    features = load_model_features()
    outcome = features["nfci"]
    inputs, source_month = transition_inputs(features, end=LAST_TARGET)
    selected, detail, summary = validate_candidates(outcome, inputs)
    print(summary.to_string(index=False), flush=True)
    candidates_by_name = {spec.name: spec for spec in CANDIDATES}
    ranked = [candidates_by_name[name] for name in summary["model"]]
    comparison = next(spec for spec in ranked if spec.mean_gap == selected.mean_gap
                      and spec.time_varying != selected.time_varying)
    comparison_label = "tvtp_variant" if comparison.time_varying else "constant_transition_baseline"
    specs = {"selected": selected, comparison_label: comparison}
    if selected.mean_gap == "wide":
        # Change the mean restriction while holding the transition structure and ridge fixed.
        specs["free_gap_sensitivity"] = next(spec for spec in ranked if spec.mean_gap == "free"
                                            and spec.time_varying == selected.time_varying
                                            and spec.ridge == selected.ridge)
    results, parameters = backtest(specs, outcome, inputs, source_month)
    selected_forecasts = results[results["model"] == "selected"]
    expected = len(HORIZONS) * len(pd.date_range(FIRST_TARGET, LAST_TARGET, freq="MS"))
    if len(selected_forecasts) != expected or selected_forecasts.duplicated(["target_month", "horizon"]).any():
        raise RuntimeError("Expected one selected forecast for every target and horizon")
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for name, frame in {
        "validation_by_fold": detail, "validation_rankings": summary, "parameter_vintages": parameters,
        "forecasts": selected_forecasts,
        "forecasts_with_benchmarks": results,
    }.items():
        frame.to_csv(OUTPUT / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    if args.plot:
        plot_forecasts(results, selected)
    print(f"Selected {selected.name}. Saved forecasts to {OUTPUT.relative_to(ROOT)}.", flush=True)


if __name__ == "__main__":
    main()
