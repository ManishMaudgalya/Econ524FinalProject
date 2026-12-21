# Macro-Financial Drivers of Market Stress Regimes

Read the [ECON 524 final project report](reports/final/Final_Project_Report.pdf)
or see the [LaTeX build instructions](reports/final/README.md).

Start with the [asset allocation handoff](docs/Asset_Allocation_Handoff.md) for the
forecast comparison, ready-to-use regime probabilities, and reproduction commands.
Run the [regime allocation notebook](notebooks/05_regime_allocation_backtest.ipynb)
to test those probabilities against historical prices for the stocks and ETFs you select.
Use the [model selection notebook](notebooks/06_model_selection_backtest.ipynb)
to pick individual strategies, compare them with benchmarks, and export the results.
The [backtest guide](docs/Asset_Allocation_Backtest.md) shows how to search
GARCH-X indicator subsets and run the same simulator with custom model weights.

## Repository layout

| Folder | Contents |
| --- | --- |
| [`analysis/`](analysis/) | Python models and commands. Run commands such as `python -m analysis.run_forecasts` from the project root. |
| [`data/`](data/) | Raw inputs, intermediate series, and processed monthly data. |
| [`docs/`](docs/) | Methods, results, and reproduction guides. |
| [`notebooks/`](notebooks/) | Numbered workflow from data downloads through portfolio comparisons. |
| [`reports/`](reports/) | EDA, model and forecast outputs, local allocation results, and the final report. |

## Project Overview

This project studies how US financial markets switch between **calm** and **stressed** regimes. We investigate whether macroeconomic and financial indicators can help predict when market stress begins, how long it persists, and whether these forecasts can improve investment decisions.

Our main approach is a **two-state Time-Varying Transition Probability (TVTP) Markov-Switching AR model**. Unlike a standard Markov-Switching model with fixed transition probabilities, this model lets the probability of entering or remaining in a stressed regime change with economic conditions.

## Data and Variables

The forecast implementation uses six factors as predictors of regime entry and
persistence. Data transformations follow notebook 03.

We use monthly US data from **January 1990 through October 2026**, subject to each series' availability. Data come primarily from [FRED](https://fred.stlouisfed.org/).

**Observed outcome:** Monthly average of the Chicago Fed National Financial Conditions Index (`NFCI`). The regime is a hidden state inferred from NFCI's level, persistence, and volatility.

**Explanatory variables:**

| Variable | FRED series | Monthly measure |
| --- | --- | --- |
| Z1: Yield curve | `T10Y2Y` | Monthly average of the 10-year minus 2-year Treasury spread |
| Z2: Credit spread | `BAA10YM`, `AAA10YM` | Baa spread minus Aaa spread |
| Z3: Labor market | `UNRATE` | Monthly change in unemployment rate |
| Z4: Economic activity | `INDPRO` | Month-over-month industrial production growth |
| Z5: Inflation | `CPILFESL` | Year-over-year core CPI inflation |
| Z6: Monetary policy | `DFF` | Month-end effective federal funds rate |

The six explanatory variables are standardized using the training period and lagged before entering transition equations. Forecast inputs use a release-timing lag. Historical revisions mean this is not a vintage-by-vintage real-time backtest.

## Current implementation

1. Prepare and explore monthly FRED inputs.
2. Estimate a two-state TVTP Markov-switching AR(1). Six macro-financial factors enter the probabilities of entering or remaining in the high-volatility regime.
3. Generate expanding-window 1-, 3-, and 6-month NFCI and regime-probability forecasts for 2021–2026.
4. Compare the primary six-factor model with constant-transition and single-regime AR(1) benchmarks.
5. Evaluate NFCI forecast errors and density scores. The regime is hidden, so NFCI scores assess model forecasts indirectly rather than directly measuring regime-classification accuracy.

## Sample Split and Team Responsibilities

- **Training:** January 1990 - December 2020
- **Out-of-sample evaluation:** January 2021 - October 2026
- **Team member 1:** Z1 (yield curve), Z2 (credit spread), Z3 (unemployment change)
- **Team member 2:** Z4 (industrial production), Z5 (core inflation), Z6 (monetary policy)

## Forecast results

The saved forecasts already cover every monthly target in 2021–2026 at 1, 3, and
6 months ahead. Actual NFCI is available through October 2026 in the cached data.
See the handoff for the trading signal, file definitions, and reproduction commands.

- [Forecast versus actual chart](reports/forecasts/actual_vs_forecast.png), [monthly values](reports/forecasts/actual_vs_forecast.csv), and [scores by horizon](reports/forecasts/actual_vs_forecast_summary.csv)
- [Allocation signal inputs](reports/forecasts/allocation_signals.csv)
- [Forecast methods and results](docs/Forecast_Methods_and_Results.md)

The original notebooks document data preparation and TVTP estimation. The forecast
program tunes variants within the six-factor model, then compares it with the
constant-transition and AR(1) benchmarks. The [backtest guide](docs/Asset_Allocation_Backtest.md)
describes the threshold rule, market data, and investment results produced by the simulator.
