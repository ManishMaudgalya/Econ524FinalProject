# Six-factor regime forecasts

## Project model

The main model is a two-regime Markov-switching AR(1) in monthly NFCI. It estimates
the probability that financial conditions are in a calm regime or a high-volatility
regime. Six standardized macro-financial factors enter the probabilities of moving
between those regimes. We use NFCI both as the observed outcome and as the series
whose unobserved regime is being estimated.

```text
P(S[m] = high volatility | S[m−1] = i, z[m])
    = 1 / (1 + exp(−(a[i] + b[i]′z[m])))

y[m] = μ[S[m]] + φ × (y[m−1] − μ[S[m−1]]) + σ[S[m]] × ε[m]
ε[m] is standard normal
```

Here *z[m]* contains the yield curve, credit spread, unemployment change,
industrial production growth, core inflation, and federal funds rate. The first
transition row describes entering high volatility after a calm month. The second
describes remaining in high volatility after a high-volatility month. The factors
have separate effects on entry and persistence.

NFCI is the measured financial conditions series. The regime is a hidden state
that the model infers from NFCI's level, persistence, and volatility. The original
fit had close regime means (−0.631 and −0.548), but their shock standard deviations
were 0.046 and 0.301. This suggests that the states differ mainly in volatility.
The regime labels are estimates, not observed ground truth.

The professor's threshold sketch corresponds to rewriting a moving threshold
`w > τ − b′z` as a fixed threshold on an adjusted score `w + b′z > τ`.
The TVTP logistic formula is the probability version of this idea. A logistic
random draw is the unobserved part of the score. The six factors shift the
effective threshold. The earlier proposal added a continuously persistent latent
fragility score, which is a larger model extension and is not part of this fit.

## What is tuned

We compare equal regime means, freely estimated ordered means, and a sensitivity
fit requiring a minimum gap of 0.25 NFCI points. We also compare ridge penalties
of λ = 0, 1, and 10 on the transition-factor slopes. A positive ridge penalty
shrinks unstable slopes toward zero. The intercepts, state means, AR coefficient,
and regime-specific shock scales are fitted by likelihood. We require the
high-volatility state to have at least as large an innovation standard deviation
as the calm state to identify its label.

The 0.25 gap is not required to have two regimes. It is a sensitivity setting,
and the unconstrained fit estimates whatever mean difference the data support.
The distinction in shock size already gives the states different dynamics.
Because the sketch and proposal emphasize the six factors, selection is performed
among the TVTP specifications only. The constant-transition model is retained as
a benchmark and is not allowed to replace the project's central six-factor model.

Validation uses three chronological fits ending in December 2006, December 2012,
and December 2016. Their forecast targets start the following July and end in
December 2012, December 2016, and June 2020. This gives six-month forecasts enough
time for inputs to be released and keeps target months comparable across horizons.
Among TVTP variants, we use average NFCI negative log predictive density to tune
the mean-gap and ridge settings. This tests their ability to predict the observed
NFCI distribution. It is only indirect evidence about regime forecasting, because
the true hidden regime is not observed.

The previous comparison across all specifications favored constant transitions
by a small validation margin. That result means six-factor switching did not
improve the NFCI density score in those validation folds. It does not establish
that the factors are useless for predicting the hidden regime. We now keep the
six-factor version as the primary forecast and report the constant-transition
result beside it as a benchmark.

## Forecast timing and probabilities

For an issue at the end of month *o*, the filter uses monthly NFCI through *o−1*.
Predictors usually enter the transition for month *m* with a two-month observation
lag to approximate release timing. The six-factor forecast advances the regime
probabilities using the available factor vector held constant over the forecast
period. Each output row records the origin, last observed NFCI month, and predictor
reference month. The 2025 delayed industrial production releases use the most
recent complete predictor vector. Historical FRED data revisions are present,
so this is a release-lag-aware backtest using revised values rather than a full
real-time vintage study. Sources include the [Chicago Fed NFCI release information](https://www.chicagofed.org/research/data/nfci/current-data),
[Federal Reserve G.17 release notes](https://www.federalreserve.gov/Releases/G17/g17_technical_qa.htm),
and [BLS revised release dates](https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm).

Let *f* be the filtered probabilities through month *o−1*, *P[o]* the transition
matrix for the unseen bridge month, and *P* the transition matrix at the
origin's latest available factor vector. For an *h*-month-ahead target:

```text
q[h] = f × P[o] × P^(h)
Forecast probability of high volatility = q[h][1]
Forecast NFCI = q[h]·μ + φ^(h+1) × (y[o−1] − f·μ)
```

The forecast distribution averages the possible state paths. Its 5th and 95th
percentiles form a 90% NFCI prediction interval. The reported chance NFCI exceeds
zero is computed from that distribution. The regime probability is a different
quantity and comes from the six-factor transition model.

The first January 2021 six-month forecast is issued at the end of July 2020, so
its initial fit ends in June 2020. We refit on an expanding sample at each
December through 2025. Each vintage issues its forecasts from the following
January onward. All 72 target months from January 2021 to December 2026 have
1-, 3-, and 6-month forecasts. Cached actual NFCI ends in October 2026, leaving
70 scored target months per horizon.

## Results

In TVTP-only validation, the selected configuration used a 0.25 minimum mean gap
and λ = 10 slope shrinkage. Its mean negative log predictive density was 0.976,
compared with 2.819 for the unrestricted-gap model with the same shrinkage.
This difference was driven mainly by the validation fold including the 2008
financial crisis. Since all selected mean gaps hit the imposed 0.25 minimum,
the result supports testing a wider gap during crisis episodes, not a data-estimated
minimum gap. The unconstrained model provides an essential sensitivity check.

The 2021–October 2026 comparison is more modest. The TVTP model had RMSE 0.066,
0.098, and 0.137 at 1, 3, and 6 months. The constant-transition benchmark had
RMSE 0.066, 0.097, and 0.135. The single-regime AR(1) had RMSE 0.065, 0.095,
and 0.135. Thus six-factor regime probabilities do not improve NFCI point
accuracy in this holdout. This score does not evaluate which regime the model identified.
The TVTP model's purpose is to let the six factors shift the probability of
regime entry and persistence. Its predicted probabilities and coefficients
show those model-implied relationships; they are not proof of observed regime
accuracy.

At the December 2025 vintage, the selected model's regime means were −0.611
and −0.361, the AR coefficient was 0.952, and the innovation standard deviations
were 0.049 and 0.302. The six transition-factor slopes are in the parameter
vintage export. Because the selected model has heavy shrinkage and the gap
restriction hits a boundary, describe the slopes as regularized associations
and treat the 0.25 gap as a modeling assumption. Do not interpret either as a
causal effect.

| File | Contents |
| --- | --- |
| [Primary forecasts](../reports/forecasts/forecasts.csv) | Six-factor regime and NFCI forecasts, with target, horizon, and information dates |
| [Forecast comparison](../reports/forecasts/forecasts_with_benchmarks.csv) | Primary model, constant-transition and other benchmarks, and mean-gap sensitivity forecasts |
| [Allocation signals](../reports/forecasts/allocation_signals.csv) | Matched issue dates and regime probabilities for the primary, baseline, and five-factor models |
| [Actual vs. forecast](../reports/forecasts/actual_vs_forecast.csv) | Realized NFCI, forecast NFCI, errors, and regime probabilities side by side for each target and horizon |
| [Actual vs. forecast chart](../reports/forecasts/actual_vs_forecast.png) | Observed NFCI and both main comparison forecasts at 1, 3, and 6 months |
| [Actual vs. forecast summary](../reports/forecasts/actual_vs_forecast_summary.csv) | Error, interval coverage, and observed volatility comparison by horizon |
| [TVTP validation ranking](../reports/forecasts/validation_rankings.csv) | Candidate ranking, including which models contain the six factors |
| [Parameters by refit](../reports/forecasts/parameter_vintages.csv) | Regime and transition coefficients at each estimation date |
| [Final project report](../reports/final/Final_Project_Report.pdf) | Model equations and results from the forecast and portfolio experiments |

Run `python -m analysis.compare_forecasts` after the main forecasts and the indicator comparison to rebuild the
paired comparison and summary. Error is forecast minus actual NFCI. The comparison
leaves November and December 2026 actuals blank because the cached series ends in
October 2026. To generate the optional chart, run `python -m analysis.run_forecasts --plot`.

As a check against observable volatility, we define a large move as an absolute
monthly NFCI change above the 90th percentile of the initial training sample,
January 1990 through June 2020. That cutoff is 0.1394 NFCI points. None of the 70
evaluation months meets it, so this period cannot measure how well either model
flags such events. The rank correlation between the forecast regime probability
and the size of the observed move is positive at one month (0.28 for the six-factor
model and 0.26 for the constant-transition benchmark). At three and six months
the six-factor correlations are −0.03 and −0.15, versus 0.23 and 0.16 for the
benchmark. These are descriptive comparisons with observed moves. The underlying
state remains unobserved.

## Do any indicators hurt the forecast?

Run `python -m analysis.compare_indicators` after generating the main forecasts. It
calculates Pearson correlations on the lagged training inputs through June 2020
and refits the model six times per training window, leaving out each factor in
turn. Every omission fixes the factor's entry and persistence slopes to zero
and re-estimates the remaining parameters. To isolate the effect of removing
one factor, the mean-gap and ridge settings stay the same.

The strongest training correlations are unemployment change with industrial
production growth (−0.78), core inflation with the federal funds rate (+0.68),
and the yield curve with the federal funds rate (−0.67). Removing one of these
factors did not give the largest improvement in historical event ranking.

We rank the leave-one-out fits by their one-month ability to assign higher
regime probabilities to large observed NFCI moves. A large move exceeds the
90th percentile of absolute monthly changes in each fold's training data.
AUC measures how often an event month receives a higher score than a non-event
month. We compare months within each validation window and weight by the number
of event/non-event pairs. This is an observable proxy for abnormal movement.

Omitting credit spread had the highest one-month validation AUC (0.708), ahead
of all six factors (0.664) and constant transitions (0.647). It improved AUC
at the other two horizons as well. The improvement came from the first
validation window, which covered the 2008 crisis and contained 32 of the 36
large moves. The middle window had no events and the last window tied the
six-factor model at one month. In 2021–October 2026, none of the months crossed
the pre-2021 large-move cutoff, and the credit-spread omission barely changed
the one-month rank correlation with move size (0.278 versus 0.277). Omitting
the federal funds rate led on that particular holdout diagnostic (0.406), but
ranked worse than the full model on historical one-month event AUC (0.632).
The credit-spread omission is saved as a five-factor candidate alongside the
original model.

- [Training correlations](../reports/forecasts/indicator_correlations.csv)
- [Historical validation](../reports/forecasts/indicator_ablation_validation.csv)
  and [results by validation window](../reports/forecasts/indicator_ablation_validation_folds.csv)
- [2021–2026 comparison](../reports/forecasts/indicator_ablation_holdout.csv)
- [Five-factor candidate forecasts](../reports/forecasts/indicator_ablation_candidate_forecasts.csv)
