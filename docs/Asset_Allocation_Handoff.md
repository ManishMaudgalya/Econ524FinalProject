# Asset allocation handoff

The forecasting stage is complete. The primary model uses six economic and
financial indicators to forecast the probability that the NFCI is in a high
volatility regime. The next stage is to test whether allocating assets using
those probabilities improves portfolio results.

Run the [regime allocation notebook](../notebooks/05_regime_allocation_backtest.ipynb)
to test the monthly stock-or-cash rule on the assets you choose. The
[backtest guide](Asset_Allocation_Backtest.md) covers setup, calibration, and outputs.

## Start with these files

| File | Use |
| --- | --- |
| [Allocation signals](../reports/forecasts/allocation_signals.csv) | Backtest input. Each row gives the same issue date, target month, and forecast horizon for the three regime models. The file contains dates and probabilities only. |
| [Threshold calibration forecasts](../reports/forecasts/allocation_calibration.csv) | One-month regime probabilities from the last pre-2021 validation fold. The simulator uses these to set the stock-or-cash thresholds. |
| [Forecast versus actual](../reports/forecasts/actual_vs_forecast.csv) | Evaluation worksheet. Compare each model's forecast with realized NFCI in its target month. |
| [Forecast versus actual chart](../reports/forecasts/actual_vs_forecast.png) | Compare observed NFCI with the six-factor model, the five-factor model without credit spread, and the constant-transition benchmark at all three horizons. |
| [Five-factor chart](../reports/forecasts/five_factor_vs_actual.png) | View the five-factor forecast against actual NFCI without overlapping forecast lines. |
| [Forecast scores](../reports/forecasts/actual_vs_forecast_summary.csv) | Compare errors, interval coverage, and the relationship between predicted regime probability and observed NFCI movements. |
| [Methods and results](Forecast_Methods_and_Results.md) | Model assumptions, dates, benchmarks, and the evidence for dropping one factor. |
| [Math summary](model_math/financial_stress_model.pdf) | One-page model reference. |

The signal file has 216 rows across 1-, 3-, and 6-month horizons. Each horizon
contains 72 targets from January 2021 through December 2026. The evaluation
worksheet has actual NFCI through October 2026 in the cached data. The last two
target months have forecast probabilities with blank actuals.

## How to use the probabilities

- Start with `horizon = 1` for a monthly rebalance. The first forecast was
  formed at the December 2020 month end for January 2021. Use
  `issued_at_month_end` as the information cutoff and execute at the next
  feasible trading session. Align portfolio returns with that execution
  convention. `target_month` identifies the month being forecast, and
  `last_nfci_month` records the last complete NFCI month used.
- Run the same allocation rule separately on `six_factor_regime_probability`,
  `constant_transition_regime_probability`, and
  `five_factor_candidate_regime_probability`. The benchmark uses NFCI history
  with constant switching probabilities. The five-factor model drops credit
  spread. Comparing the same rule across signals isolates the effect of the
  forecasts from the effect of changing the strategy.
- One-month regime probabilities ran roughly from 3% to 9%. The simulator sets
  each model's threshold from its pre-2021 one-month forecasts and holds that
  threshold fixed throughout the evaluation. Realized NFCI belongs in the
  forecast evaluation worksheet.
- Compare against a fixed allocation as well. Specify the asset universe,
  total return data, execution timing, and trading costs. Report risk and
  return, drawdown, and turnover on the same dates for all strategies.

The six-factor and constant-transition models had similar NFCI forecast errors.
Historical validation favored the five-factor candidate for ranking unusually
large NFCI moves, mainly in the window covering the 2008 crisis. The later
sample contained no moves above the chosen training cutoff. Portfolio results
will show whether differences in the forecast probabilities matter after
costs. The forecasts use revised FRED data with modeled release lags, and the
high volatility regime is a model estimate. These limits apply to the portfolio
backtest that uses the forecasts.

## Reproduce the saved outputs

Run from the project root using Python 3.10 or later. The forecast scripts use
NumPy, pandas, SciPy, and Matplotlib. They read the included cached data and can
run without a data download.

```text
python -m pip install numpy pandas scipy matplotlib
python run_forecasts.py
python compare_indicators.py
python compare_forecasts.py
```

Add `--plot` to `python run_forecasts.py` to recreate the forecast comparison
image locally. The original notebooks and figures remain in their original
folders.
