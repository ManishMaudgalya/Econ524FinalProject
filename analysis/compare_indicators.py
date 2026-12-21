"""Refit the TVTP model with one indicator omitted and score matched forecasts."""

from dataclasses import replace

import numpy as np
import pandas as pd

from .forecast_model import ModelSpec, fit_regime
from .model_data import PREDICTOR_COLUMNS, load_model_features, transition_inputs
from .run_forecasts import (
    CANDIDATES, HORIZONS, LAST_TARGET, OUTPUT, VALIDATION_FOLDS, VINTAGES,
    backtest, filter_history, forecast_for_origin, prepare_vintage,
)


def validation_forecasts(specs, outcome, inputs):
    records = []
    for training_end, evaluation_end in VALIDATION_FOLDS:
        training_end, evaluation_end = map(pd.Timestamp, (training_end, evaluation_end))
        vintage = prepare_vintage(outcome, inputs, training_end, evaluation_end)
        targets = pd.date_range(training_end + pd.offsets.MonthBegin(7), evaluation_end, freq="MS")
        print(f"Indicator validation with training through {training_end:%Y-%m}", flush=True)
        for label, spec in specs.items():
            fit = fit_regime(spec, vintage.training_y, vintage.training_z)
            filtered = filter_history(fit, vintage)
            for horizon in HORIZONS:
                for target in targets:
                    origin = target - pd.offsets.MonthBegin(horizon)
                    prediction = forecast_for_origin(fit, vintage, filtered, origin, horizon)
                    actual = outcome.at[target]
                    records.append({
                        "model": label, "fold": training_end, "target_month": target, "horizon": horizon,
                        "actual_nfci": actual, "forecast_nfci": prediction.mean,
                        "prob_stress_state": prediction.state_stress,
                        "negative_log_density": prediction.negative_log_density(actual),
                    })
    return pd.DataFrame(records)


def score_by_fold(forecasts, moves):
    forecasts = forecasts.dropna(subset=["actual_nfci", "prob_stress_state"]).copy()
    forecasts["move"] = forecasts["target_month"].map(moves)
    rows = []
    for (fold, horizon, model), group in forecasts.groupby(["fold", "horizon", "model"]):
        cutoff = moves.loc["1990-01-01":fold].quantile(0.90)
        events = group["move"] > cutoff
        probability = group["prob_stress_state"]
        event_count = int(events.sum())
        pairs = event_count * (len(group) - event_count)
        # Rank sum gives the AUC with half credit for ties.
        concordant = probability.rank()[events].sum() - event_count * (event_count + 1) / 2
        rows.append({
            "fold": fold, "horizon": horizon, "model": model, "months": len(group),
            "large_moves": event_count, "cutoff": cutoff, "event_nonevent_pairs": pairs,
            "auc": concordant / pairs if pairs else np.nan,
            "move_rank_correlation": probability.rank().corr(group["move"].rank()),
            "sum_squared_error": ((group["forecast_nfci"] - group["actual_nfci"]) ** 2).sum(),
            "sum_negative_log_density": group["negative_log_density"].sum(),
        })
    return pd.DataFrame(rows)


def summarize(details):
    details = details.assign(
        concordant=details["auc"] * details["event_nonevent_pairs"],
        weighted_correlation=details["move_rank_correlation"] * details["months"],
    )
    summary = details.groupby(["horizon", "model"], as_index=False).sum(numeric_only=True)
    summary["large_move_auc"] = summary["concordant"] / summary["event_nonevent_pairs"].replace(0, np.nan)
    summary["move_rank_correlation"] = summary["weighted_correlation"] / summary["months"]
    summary["nfci_rmse"] = np.sqrt(summary["sum_squared_error"] / summary["months"])
    summary["nfci_negative_log_density"] = summary["sum_negative_log_density"] / summary["months"]
    return summary[[
        "horizon", "model", "months", "large_moves", "large_move_auc",
        "move_rank_correlation", "nfci_rmse", "nfci_negative_log_density",
    ]]


def best_omission(validation):
    one_month = validation.loc[validation["horizon"] == 1].set_index("model")
    omissions = one_month.loc[one_month.index.str.startswith("omit_"), "large_move_auc"]
    reference_auc = one_month.loc[["selected", "constant_transition"], "large_move_auc"].max()
    return omissions.idxmax() if omissions.max() > reference_auc else None


def save_candidate(forecasts, candidate):
    path = OUTPUT / "indicator_ablation_candidate_forecasts.csv"
    forecasts.loc[forecasts["model"] == candidate].to_csv(path, index=False, date_format="%Y-%m-%d")


def save_allocation_calibration(forecasts, candidate):
    names = {
        "selected": "six_factor_regime_probability",
        "constant_transition": "constant_transition_regime_probability",
    }
    if candidate is not None:
        names[candidate] = "five_factor_candidate_regime_probability"

    # Use the most recent pre-holdout validation fold to calibrate the stock/cash rule.
    recent = forecasts.loc[
        (forecasts["fold"] == forecasts["fold"].max()) & (forecasts["horizon"] == 1)
        & forecasts["model"].isin(names)
    ]
    probabilities = recent.pivot(index="target_month", columns="model", values="prob_stress_state")
    probabilities.rename(columns=names)[list(names.values())].to_csv(
        OUTPUT / "allocation_calibration.csv", date_format="%Y-%m-%d"
    )


def main():
    rankings = pd.read_csv(OUTPUT / "validation_rankings.csv")
    chosen = rankings.loc[rankings["includes_six_factors"]].iloc[0]["model"]
    primary = next(spec for spec in CANDIDATES if spec.name == chosen)
    specs = {"selected": primary, "constant_transition": ModelSpec(
        "constant_transition", primary.mean_gap, time_varying=False
    )}
    specs.update({
        f"omit_{factor}": replace(primary, name=f"omit_{factor}", omitted_predictor=index)
        for index, factor in enumerate(PREDICTOR_COLUMNS)
    })
    features = load_model_features()
    outcome = features["nfci"]
    inputs, source_month = transition_inputs(features, end=LAST_TARGET)
    moves = outcome.diff().abs()
    corr = inputs.loc["1990-01-01":VINTAGES[0]].corr()
    corr.to_csv(OUTPUT / "indicator_correlations.csv", index_label="indicator")

    historical = validation_forecasts(specs, outcome, inputs)
    validation = score_by_fold(historical, moves)
    validation.to_csv(OUTPUT / "indicator_ablation_validation_folds.csv", index=False, date_format="%Y-%m-%d")
    validation_summary = summarize(validation)
    validation_summary.to_csv(OUTPUT / "indicator_ablation_validation.csv", index=False)
    print(validation_summary.loc[validation_summary["horizon"] == 1].to_string(index=False), flush=True)
    candidate = best_omission(validation_summary)
    save_allocation_calibration(historical, candidate)

    holdout, _ = backtest(specs, outcome, inputs, source_month)
    holdout_scores = score_by_fold(holdout.assign(fold=VINTAGES[0]), moves)
    holdout_summary = summarize(holdout_scores)
    holdout_summary.to_csv(OUTPUT / "indicator_ablation_holdout.csv", index=False)
    save_candidate(holdout, candidate)
    print(holdout_summary.loc[holdout_summary["horizon"] == 1].to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
