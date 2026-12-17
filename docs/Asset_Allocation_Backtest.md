# Regime-based stock and cash backtest

The [simulator notebook](../notebooks/05_regime_allocation_backtest.ipynb) tests
whether one-month NFCI regime forecasts improve stock allocation after trading
costs. Each selected ticker is a separate portfolio. The example compares SPY,
QQQ, and AAPL using the six-factor TVTP model, five-factor TVTP model, and constant
transitions. Each asset also has a buy-and-hold benchmark and a monthly fixed mix
of 60% stock and 40% cash. [Asset allocation handoff](Asset_Allocation_Handoff.md)

## Run the notebook

Install the dependencies from the project root and open the notebook in Jupyter.

```sh
python -m pip install -r requirements.txt
python -m jupyterlab notebooks/05_regime_allocation_backtest.ipynb
```

Edit `TICKERS` to test different U.S.-listed stocks or ETFs. Set `FIRST_MONTH`
and `LAST_MONTH` to choose the common window. The remaining settings control
initial capital, cost per trade, the threshold percentile, and the fixed stock
weight. The default run uses $100,000 per portfolio, a 5 basis point fee per dollar
of equity traded, and forecasts from January 2021 through November 2026. It ends
at the December 1, 2026 open. The December forecast can be included once its
holding period has a January 2027 opening price.

The notebook fetches daily adjusted opens from Yahoo Finance through yfinance
and caches them in `data/raw/market/`. To use a local dataset, set
`DOWNLOAD_PRICES = False` and supply one file per symbol, such as
`data/raw/market/SPY.csv`. Use `date,adjusted_open` as the header, ISO session
dates, and positive opens adjusted for splits and distributions. Include every
regular trading session from the first execution through the terminal open. For
a ticker listed after the first execution, move the start forward for all
selected tickers. Preserve the local price files to reproduce a particular run.
[yfinance history parameters](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html)

## Threshold and trade timing

1. For each model, take the 75th percentile of its 36 one-month validation
   probabilities for July 2017 through June 2020. The same percentile allows
   the probability levels to differ across models. Keep those thresholds fixed
   for all assets and evaluation months. This produces cutoffs near 3.59% for
   six-factor TVTP, 3.59% for five-factor TVTP, and 3.65% for constant transitions.
   No asset returns enter the calibration. [Calibration forecasts](../reports/forecasts/allocation_calibration.csv) · [Forecast methods](Forecast_Methods_and_Results.md)
2. Read the forecast at the previous calendar month end. At the next regular
   session's open, target 100% stock if the high-volatility probability is below
   the cutoff and 100% cash if it reaches or exceeds the cutoff. The January
   2021 forecast was issued on December 31, 2020 and the first possible trade is
   January 4, 2021. The existing position earns the open-to-open return up to
   the moment the new target is applied. [NYSE trading calendar](https://www.nyse.com/trade/hours-calendars) · [CFA Institute on backtesting](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/backtesting-and-simulation)
3. Charge 5 basis points by default on the absolute stock dollars bought or sold.
   At each trade, size the stock position as a fraction of portfolio value after
   fees. This keeps purchases within available capital. Cash earns zero and the
   simulator allows fractional exposure. Adjusted prices approximate reinvested
   distributions through return ratios. Opening price fills and the flat cost
   are modeling assumptions. Taxes, market impact beyond the fee assumption,
   and intraday execution differences are outside the simulation. [Boyd et al. on portfolio trading costs](https://web.stanford.edu/~boyd/papers/cvx_portfolio.html)

To regenerate the probabilities, follow the three forecast commands in the
[handoff](Asset_Allocation_Handoff.md). `compare_indicators.py` exports the model
probabilities for threshold calibration from its latest validation fold.

## Read the outputs

The notebook plots daily portfolio value and drawdown, and writes these files to
`reports/allocation/` each time it runs.

| File | Contents |
| --- | --- |
| `performance_summary.csv` | Net return, CAGR, annualized volatility, maximum drawdown, average stock weight, turnover, trading costs, and counts of buys and sells. |
| `rebalance_ledger.csv` | Issue and execution dates, probabilities, thresholds, stock targets, signed trades, fees, and balances. A row with `HOLD` indicates a rebalance decision with no order. |
| `daily_portfolio.csv` | Daily open marks, stock weights, and drawdowns. The terminal mark values the portfolio before any new trade. |
| `thresholds.csv` | Model cutoffs, calibration percentile, and calibration dates. |

The six-factor rule returned 33.2% on SPY after costs in the example run, with a
maximum drawdown of 24.2%. Buy and hold returned 111.5% with a 26.3% drawdown,
and the fixed mix returned 59.1% with a 16.3% drawdown. The constant-transition
rule returned 85.4% with a 19.8% drawdown. The fixed mix averaged 60.1% in SPY
and the six-factor strategy averaged 57.5%, making the fixed mix an exposure
reference for this run. The six-factor model also trailed buy and hold on total
return for QQQ and AAPL.

The 75th percentile and example tickers are research choices. Treat changes
made after inspecting these results as exploratory. Stock and ETF results
share the same regime signals, and equity prices across the tickers are related.
The regime forecasts inherit the project's modeled release lags and historical
FRED revisions. A point-in-time replication would require macroeconomic
vintages and release dates as they were known at each issue.
[Time-series cross-validation](https://otexts.com/fpp3/toolbox.html#time-series-cross-validation) · [ALFRED economic data vintages](https://alfred.stlouisfed.org/help)
