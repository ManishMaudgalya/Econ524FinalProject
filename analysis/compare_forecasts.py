"""Compare saved forecasts with the realized monthly NFCI in the project data."""

import numpy as np
import pandas as pd

from .model_data import load_model_features
from .run_forecasts import OUTPUT, evaluate
from matplotlib import pyplot as plt


MODEL_NAMES = {
    "selected": "six_factor_tvtp",
    "constant_transition_baseline": "constant_transition",
    "ar1": "ar1",
}


def plot_actual_vs_forecast(paired, five_factor_only=False):
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, sharey=True, layout="constrained")
    for horizon, axis in zip(sorted(paired["horizon"].unique()), axes):
        rows = paired.loc[paired["horizon"] == horizon].sort_values("target_month")
        months = rows["target_month"]
        if five_factor_only:
            axis.plot(months, rows["five_factor_candidate_nfci"], color="#843b83",
                      linewidth=2, label="Five-factor forecast (no credit spread)")
            axis.plot(months, rows["actual_nfci"], color="#232323", linewidth=1.8, label="Actual NFCI")
            axis.set_title(f"{horizon}-month-ahead forecast", loc="left")
            axis.set_ylabel("NFCI")
            axis.grid(axis="y", alpha=0.23)
            continue
        axis.fill_between(months, rows["nfci_lower_90"], rows["nfci_upper_90"],
                          color="#6aaed6", alpha=0.25, label="Six-factor 90% interval")
        axis.plot(months, rows["constant_transition_nfci"], color="#a6530c",
                  linestyle="--", linewidth=1.1, label="Constant-transition benchmark")
        axis.plot(months, rows["six_factor_nfci"], color="#176a9c", linewidth=1.7, label="Six-factor forecast")
        if "five_factor_candidate_nfci" in rows:
            axis.plot(months, rows["five_factor_candidate_nfci"], color="#843b83",
                      linestyle=":", linewidth=1.6, label="Five-factor forecast (no credit spread)")
        axis.plot(months, rows["actual_nfci"], color="#232323", linewidth=1.8, label="Actual NFCI")
        missing = months[rows["actual_nfci"].isna()]
        if not missing.empty:
            axis.axvspan(missing.min(), missing.max() + pd.offsets.MonthEnd(),
                         color="#737373", alpha=0.13, label="Actuals unavailable")
        axis.set_title(f"{horizon}-month-ahead forecast", loc="left", fontsize=11, weight="bold")
        axis.set_ylabel("NFCI")
        axis.grid(axis="y", alpha=0.23)
    axes[0].legend(loc="upper left", ncol=3, frameon=False, fontsize=8)
    axes[-1].set_xlabel("Target month")
    title = "Five-factor NFCI forecast versus actual" if five_factor_only else "NFCI forecasts versus actual observations"
    filename = "five_factor_vs_actual.png" if five_factor_only else "actual_vs_forecast.png"
    fig.suptitle(title, fontsize=16, weight="bold")
    fig.savefig(OUTPUT / filename, dpi=170)
    plt.close(fig)


def main():
    date_columns = ["target_month", "issued_at_month_end", "train_through", "last_nfci_month"]
    forecasts = pd.read_csv(
        OUTPUT / "forecasts_with_benchmarks.csv", parse_dates=date_columns,
    )
    forecasts["model"] = forecasts["model"].replace(MODEL_NAMES)
    candidate_path = OUTPUT / "indicator_ablation_candidate_forecasts.csv"
    candidate = pd.read_csv(candidate_path, parse_dates=date_columns)
    if not candidate.empty:
        candidate["model"] = "five_factor_candidate"
        forecasts = pd.concat([forecasts, candidate], ignore_index=True)

    outcome = load_model_features()["nfci"]
    actual = forecasts["target_month"].map(outcome)
    if not np.allclose(forecasts["actual_nfci"], actual, rtol=0, atol=1e-12, equal_nan=True):
        raise ValueError("Saved actuals and the cached NFCI series differ. Check the data snapshot.")
    forecasts["actual_nfci"] = actual
    forecasts["error"] = forecasts["forecast_nfci"] - actual

    absolute_move = outcome.diff().abs()
    first_fit_end = forecasts["train_through"].min()
    cutoff = absolute_move.loc["1990-01-01":first_fit_end].quantile(0.90)
    forecasts["actual_absolute_monthly_change"] = forecasts["target_month"].map(absolute_move)
    forecasts["large_move_cutoff"] = cutoff
    observed_move = forecasts["actual_absolute_monthly_change"].astype("Float64")
    forecasts["actual_large_move"] = observed_move.gt(cutoff)

    keys = ["target_month", "horizon", "issued_at_month_end", "last_nfci_month"]
    paired = forecasts.loc[forecasts["model"] == "six_factor_tvtp", [
        *keys, "actual_nfci", "forecast_nfci", "error",
        "nfci_lower_90", "nfci_upper_90", "prob_stress_state",
        "actual_absolute_monthly_change", "large_move_cutoff", "actual_large_move",
    ]].rename(columns={
        "forecast_nfci": "six_factor_nfci", "error": "six_factor_error",
        "prob_stress_state": "six_factor_regime_probability",
    })
    comparison_models = ["constant_transition", "ar1"]
    if not candidate.empty:
        comparison_models.append("five_factor_candidate")
    for model in comparison_models:
        columns = {"forecast_nfci": f"{model}_nfci", "error": f"{model}_error"}
        if model != "ar1":
            columns["prob_stress_state"] = f"{model}_regime_probability"
        paired = paired.merge(
            forecasts.loc[forecasts["model"] == model, [*keys, *columns]].rename(columns=columns),
            on=keys, how="left", validate="one_to_one",
        )
        if paired[f"{model}_nfci"].isna().any():
            raise ValueError(f"{model} is missing forecasts for some target months or horizons.")

    diagnostics = []
    for (horizon, model), rows in forecasts.dropna(subset=["actual_nfci"]).groupby(["horizon", "model"]):
        probabilities = rows["prob_stress_state"]
        # The correlation concerns ranking of realized moves, not regime calibration.
        rank_correlation = np.nan
        if probabilities.notna().any():
            rank_correlation = probabilities.rank().corr(rows["actual_absolute_monthly_change"].rank())
        diagnostics.append({
            "horizon": horizon, "model": model, "mean_error": rows["error"].mean(),
            "large_move_events": rows["actual_large_move"].sum(),
            "large_move_cutoff": cutoff,
            "spearman_probability_vs_absolute_move": rank_correlation,
        })
    summary = evaluate(forecasts).merge(pd.DataFrame(diagnostics), on=["horizon", "model"], validate="one_to_one")
    paired.sort_values(keys).to_csv(OUTPUT / "actual_vs_forecast.csv", index=False, date_format="%Y-%m-%d")
    probability_columns = [name for name in paired if name.endswith("_regime_probability")]
    signals = paired[["issued_at_month_end", "target_month", "horizon", "last_nfci_month", *probability_columns]]
    signals.sort_values(["issued_at_month_end", "horizon"]).to_csv(
        OUTPUT / "allocation_signals.csv", index=False, date_format="%Y-%m-%d"
    )
    summary.to_csv(OUTPUT / "actual_vs_forecast_summary.csv", index=False)
    plot_actual_vs_forecast(paired)
    if "five_factor_candidate_nfci" in paired:
        plot_actual_vs_forecast(paired, five_factor_only=True)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
