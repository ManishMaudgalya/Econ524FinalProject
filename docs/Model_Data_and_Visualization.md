# Model Results: Data and Visualization Guide

This guide describes the output of `notebooks/03_tvtp_markov_switching_ar1.ipynb` and the visualization notebook `notebooks/04_understanding_model_results.ipynb`.

For the separate model comparison, expanding estimation schedule, and forward forecasts,
see the [forecast methods and results](Forecast_Methods_and_Results.md).

The main forward forecasts use the six-factor TVTP specification. The
constant-transition version and single-regime AR(1) are benchmarks.

## Run the visualization notebook

1. Run the estimation notebook first. It writes four CSV files under `reports/model/`.
2. Open `notebooks/04_understanding_model_results.ipynb` and run its cells from the project root or `notebooks/` folder.
3. The notebook reads the generated CSVs, checks the probability data, creates four figures, and saves them under `reports/model/figures/`.

The notebook does not refit the model. If the estimation outputs are missing, rerun the estimation notebook first.

## What the model output represents

The estimation notebook fits the two-state TVTP Markov-switching AR(1) on January 1990–December 2020 and keeps those parameter estimates fixed for the later evaluation period. The filtered output begins in January 1990 and currently ends in October 2026. The optimizer reports convergence in the saved fit summary.

`prob_stress` is the filtered probability of state 1, the state constrained to have a higher NFCI mean than state 0. It uses the observed NFCI through the month being plotted. It describes the model's state assessment after seeing that month's outcome; it is **not a forecast made before that month's outcome**. The evaluation-period probabilities are therefore sequential filtered estimates with fixed coefficients, not a standalone forecast-performance measure.

In the current fit, the estimated means are approximately -0.631 for state 0 and -0.548 for state 1. State 1 is higher relative to state 0, but its mean is still below zero. The fitted state label therefore means “higher NFCI regime,” not necessarily “NFCI is positive.” Across the 70 evaluation months, the largest filtered stress probability is about 0.252 in March 2023; none reaches 0.5. This says the fitted filter assigned relatively little probability to state 1 in this period, not that no stressful conditions occurred. These point estimates have no standard errors in the current outputs.

## Generated data files

| File | Contents | How to use it |
| --- | --- | --- |
| `reports/model/tvtp_ms_ar1_filtered_probabilities.csv` | Monthly NFCI (`nfci`) and filtered probabilities for calm (`prob_calm`) and higher-NFCI/stress (`prob_stress`). The two probabilities sum to one. | Main time-series input for the results plots and later regime analysis. Keep the probabilities continuous; do not threshold them unless the next analysis specifies a threshold rule. |
| `reports/model/tvtp_ms_ar1_transition_parameters.csv` | Two rows of transition coefficients: stress entry after state 0 and stress persistence after state 1. Each row has an intercept and six predictor slopes. | Inspect which predictors are associated with stress entry versus persistence. Slopes are on the log-odds scale and predictors were standardized using the training window. |
| `reports/model/tvtp_ms_ar1_observation_parameters.csv` | Estimated NFCI means for the two regimes, AR coefficient `phi`, and regime-specific innovation standard deviations. | Describe the observation equation and compare the regime means and residual scales. |
| `reports/model/tvtp_ms_ar1_fit_summary.csv` | Training dates, number of training likelihood months, optimizer status/message, iterations, and training log likelihood. | Record the estimation window and convergence metadata alongside any later model comparisons. |
| `reports/model/tvtp_ms_ar1_evaluation_period.csv` | Evaluation-period subset of the filtered file, with NFCI and both state probabilities. Created by the visualization notebook. | Convenience extract for subsequent evaluation work; it contains no new estimates. |

The CSVs written by notebook 03 contain point estimates and filtered probabilities
only. Forward forecasts and benchmark comparisons are generated separately under
`reports/forecasts/`.

## Visualizations

The visualization notebook saves the following PNG files under `reports/model/figures/`:

### Full sample: NFCI and filtered probability

![Full-sample NFCI and filtered stress probability](../reports/model/figures/tvtp_ms_ar1_full_sample.png)

The upper panel is monthly NFCI. The lower panel is `prob_stress`; values near one indicate the filter assigns more probability to the higher-NFCI state, while values near zero favor the lower-NFCI state. The shaded region starts after December 2020, when the model transitions from training to the evaluation period. A probability of 0.5 is a visual reference only, not a prescribed classification threshold.

### Evaluation period

![Evaluation-period NFCI and filtered stress probability](../reports/model/figures/tvtp_ms_ar1_evaluation_period.png)

This zoom shows January 2021 onward. Parameters remain fixed at their training estimates, but the filtered probability is updated as each month's NFCI is observed. The probability axis is zoomed to show smaller movements; the annotation states the full 0–1 scale. It should not be described as a pre-month forecast.

### Transition coefficients

![Transition coefficient charts](../reports/model/figures/tvtp_ms_ar1_transition_coefficients.png)

The left panel shows coefficients for entering state 1 from state 0. The right panel shows coefficients for remaining in state 1 after state 1. Since predictors are standardized, each slope represents a one-training-standard-deviation predictor increase. Positive and negative coefficients move the transition log-odds in opposite directions. These plots do not show marginal changes in probability; the probability effect also depends on the intercept, other predictors, and current predictor values.

### Observation regimes

![Observation means and innovation scales](../reports/model/figures/tvtp_ms_ar1_observation_regimes.png)

Each point is an estimated regime-specific NFCI mean. The horizontal bar spans plus or minus one innovation standard deviation. It shows the model's residual scale and is not an estimate-uncertainty interval.

## Forecast interpretation

The checklist below records the original plan for the estimation notebook. The
separate forecasting workflow now handles predictor release timing, 1-, 3-, and
6-month forecasts, and benchmark evaluation as described in the forecast guide.

1. **Separate filtering from forecasting.** For a true one-step-ahead stress probability, calculate `Pr(S_t = 1 | information through t−1)` before using NFCI at month t. The current `prob_stress` is updated with NFCI at t.
2. **Define forecast timing.** Decide when each predictor would actually have been published, then lag it to match the information set available at the forecast date. The current notebook uses a one-calendar-month lag and revised historical FRED data; it is not a real-time vintage backtest.
3. **Choose evaluation targets and benchmarks.** Specify whether the target is future NFCI, a future filtered state, or an external stress event, then compare against clear benchmark forecasts using the 2021–2026 evaluation period.
4. **Assess estimation uncertainty and stability.** The current files do not report standard errors or uncertainty bands. Check sensitivity to initialization, sample dates, predictor selection, and the one-month carry-forward rule for isolated UNRATE/CPILFESL gaps before interpreting coefficient magnitudes as reliable effects.
5. **Preserve probability outputs.** Keep continuous state probabilities for scoring and downstream analysis; introduce hard regime labels or decision thresholds only when the next analysis defines and justifies them.

See the [project model](Forecast_Methods_and_Results.md#project-model) for the baseline equations and scope.
