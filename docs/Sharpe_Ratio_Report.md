# Sharpe ratio comparison for the allocation models

**GARCH-X produced the highest Sharpe ratios in the later backtest on all three assets.** Z2+Z4+Z5 (credit spread, industrial production growth, and core inflation) led on SPY and AAPL. Z1+Z4+Z5 (yield curve, industrial production growth, and core inflation) tied with the same model plus Z3 (unemployment change) on QQQ. These leaders come from comparing results on the later window.

For a specification chosen using only pre-2021 performance, report **GARCH-X Z1+Z2+Z3+Z4+Z6** alongside plain GARCH and buy and hold. Four GARCH-X subsets tied for first on validation Sharpe at **1.046**. The five-indicator fit had the lowest validation QLIKE among those four, and Z1+Z2+Z6 is the smallest of the tied subsets. The five-indicator fit later led plain GARCH on SPY Sharpe (0.932 versus 0.903), while plain GARCH led on QQQ (0.692 versus 0.664) and AAPL (0.900 versus 0.884). If the research question is accuracy of variance forecasts, the separate pre-2021 QLIKE winner remains **GARCH-X Z1+Z2+Z4**.

## Later-window leaders

| Asset | Best Sharpe strategy | Sharpe at 0% | Sharpe at 3% | Net return | Max drawdown | Buy-and-hold Sharpe at 0% |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| SPY | GARCH-X Z2+Z4+Z5 | 1.170 | 0.899 | 104.91% | 10.76% | 0.841 |
| QQQ | GARCH-X Z1+Z4+Z5 (tied) | 0.841 | 0.663 | 109.95% | 19.33% | 0.694 |
| AAPL | GARCH-X Z2+Z4+Z5 | 0.979 | 0.838 | 194.11% | 18.09% | 0.734 |

The same models led under the flat 3% reference. Buy and hold earned the highest total return on SPY (111.48%) and QQQ (116.91%). The GARCH-X leaders on those assets earned lower total returns and had lower annualized volatility and smaller drawdowns. The AAPL Sharpe leader returned 194.11%, while the highest-return GARCH-X variants earned 199.43% with Sharpe of 0.967.

The best validation logit used core CPI (Z5) and had Sharpe of **0.688**. The best later logit depended on the asset. Z2+Z4+Z5 led SPY (1.024), Z2+Z3+Z4 led QQQ (0.698), and Z5+Z6 tied with Z3+Z5+Z6 on AAPL (0.930). GARCH-X led each of those later comparisons. Constant transitions was a close competitor on QQQ at **0.831**. The original TVTP rules and the original NFCI logit were weaker on all three tickers than the respective later leaders.

## Comparison for the project report

The table uses the 0% reference. A dash means no comparable pre-2021 allocation run was available for that strategy. The [model specifications](Sharpe_Leading_Model_Specifications.md) describe the inputs, equations, fitting and trading rule.

| Strategy | Validation SPY | Later SPY | Later QQQ | Later AAPL |
| --- | ---: | ---: | ---: | ---: |
| GARCH-X Z1+Z2+Z3+Z4+Z6 | 1.046 | 0.932 | 0.664 | 0.884 |
| GARCH-X Z1+Z2+Z6 | 1.046 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z1+Z2+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z2+Z4+Z5 | 0.951 | 1.170 | 0.806 | 0.979 |
| GARCH-X Z1+Z4+Z5 | 0.678 | 1.144 | 0.841 | 0.967 |
| Plain GARCH | 0.951 | 0.903 | 0.692 | 0.900 |
| Logit Z5 | 0.688 | 0.831 | 0.574 | 0.898 |
| Logit Z2+Z4+Z5 | -0.267 | 1.024 | 0.695 | 0.829 |
| Logit Z2+Z3+Z4 | 0.483 | 0.867 | 0.698 | 0.770 |
| Logit Z5+Z6 | 0.600 | 0.794 | 0.552 | 0.930 |
| Logit NFCI | 0.682 | 0.725 | 0.420 | 0.721 |
| Constant transitions | — | 0.901 | 0.831 | 0.743 |
| TVTP six factors | — | 0.425 | 0.286 | 0.708 |
| TVTP five factors | — | 0.292 | 0.164 | 0.551 |
| Fixed 60/40 | 0.623 | 0.839 | 0.688 | 0.721 |
| Buy and hold | 0.614 | 0.841 | 0.694 | 0.734 |

## Calculation and scope

The notebook calculates simple open-to-open returns from daily net portfolio values. The first return divides the second mark by starting capital, which includes the initial entry fee in the first actual holding interval. Each later return uses two consecutive marks. With daily excess returns $e_t$ and their sample standard deviation $s_e$, annualized Sharpe is

$$
\widehat S=\sqrt{252}\,\frac{\overline e}{s_e}.
$$

The primary calculation uses a 0% reference to match the simulator's zero cash yield. The 3% sensitivity subtracts the session rate $(1.03)^{1/252}-1$ from the same daily net returns. The 3% rate is a hypothetical fixed benchmark. The standard scaling uses no adjustment for serial correlation. [Sharpe (1994)](https://web.stanford.edu/~wfsharpe/art/sr/SR.htm) · [Lo (2002)](https://doi.org/10.2469/faj.v58.n4.2453)

- **Validation.** There are 754 SPY daily returns over the July 2017–June 2020 holding months. Strategy cutoffs use January 2014–June 2017 forecasts. This comparison includes 129 fitted specifications, buy and hold, and the fixed 60/40 portfolio.
- **Later evaluation.** There are 1,484 daily returns per portfolio from the January 4, 2021 open through the December 1, 2026 open. Cutoffs use July 2017–June 2020 forecasts. Each portfolio starts at $100,000, trades at adjusted opens, and pays 5 basis points on absolute stock dollars traded. The 134 strategies per ticker include all fit variants, the two passive portfolios, both TVTP rules, and constant transitions.
- **Interpretation.** The later sample was previously examined. Across 63 subsets per macro family, rankings can reflect selection on a short window. The three asset portfolios share a SPY signal, and their returns are related. These Sharpe ratios describe the backtests, with no test of whether close rankings are statistically distinguishable.

## All GARCH specifications

Within each family the rows are sorted by validation SPY Sharpe. All ratios in these tables use the 0% reference.

| Strategy | Validation SPY | Later SPY | Later QQQ | Later AAPL |
| --- | ---: | ---: | ---: | ---: |
| GARCH-X Z1+Z2+Z3+Z4+Z6 | 1.046 | 0.932 | 0.664 | 0.884 |
| GARCH-X Z1+Z2+Z3+Z6 | 1.046 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z1+Z2+Z4+Z6 | 1.046 | 0.978 | 0.676 | 0.874 |
| GARCH-X Z1+Z2+Z6 | 1.046 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z1+Z2 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z2+Z3 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z2+Z3+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z2+Z3+Z4+Z5 | 0.951 | 0.872 | 0.532 | 0.798 |
| GARCH-X Z1+Z2+Z3+Z5 | 0.951 | 1.014 | 0.645 | 0.917 |
| GARCH-X Z1+Z2+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z2+Z4+Z5 | 0.951 | 0.872 | 0.532 | 0.798 |
| GARCH-X Z1+Z3 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z3+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z3+Z4+Z5 | 0.951 | 1.144 | 0.841 | 0.967 |
| GARCH-X Z1+Z3+Z4+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z3+Z5 | 0.951 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z1+Z3+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z4+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z2 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z2+Z3 | 0.951 | 0.903 | 0.692 | 0.900 |
| GARCH-X Z2+Z3+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z2+Z3+Z4+Z5 | 0.951 | 0.992 | 0.632 | 0.882 |
| GARCH-X Z2+Z3+Z4+Z6 | 0.951 | 0.848 | 0.606 | 0.800 |
| GARCH-X Z2+Z3+Z5 | 0.951 | 0.992 | 0.632 | 0.882 |
| GARCH-X Z2+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z2+Z4+Z5 | 0.951 | 1.170 | 0.806 | 0.979 |
| GARCH-X Z2+Z5 | 0.951 | 0.992 | 0.632 | 0.882 |
| GARCH-X Z3 | 0.951 | 0.903 | 0.692 | 0.900 |
| GARCH-X Z3+Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z3+Z4+Z5 | 0.951 | 1.006 | 0.766 | 0.890 |
| GARCH-X Z3+Z4+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z3+Z5 | 0.951 | 1.054 | 0.779 | 0.879 |
| GARCH-X Z3+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z4 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z4+Z5 | 0.951 | 1.006 | 0.766 | 0.890 |
| GARCH-X Z4+Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z5 | 0.951 | 1.054 | 0.779 | 0.879 |
| GARCH-X Z6 | 0.951 | 0.883 | 0.682 | 0.879 |
| Plain GARCH | 0.951 | 0.903 | 0.692 | 0.900 |
| GARCH-X Z1 | 0.678 | 0.883 | 0.682 | 0.879 |
| GARCH-X Z1+Z2+Z3+Z4+Z5+Z6 | 0.678 | 0.892 | 0.544 | 0.832 |
| GARCH-X Z1+Z2+Z3+Z5+Z6 | 0.678 | 0.892 | 0.544 | 0.832 |
| GARCH-X Z1+Z2+Z5 | 0.678 | 1.014 | 0.645 | 0.917 |
| GARCH-X Z1+Z3+Z4+Z5+Z6 | 0.678 | 1.023 | 0.742 | 0.884 |
| GARCH-X Z1+Z3+Z5+Z6 | 0.678 | 0.856 | 0.576 | 0.791 |
| GARCH-X Z1+Z4+Z5 | 0.678 | 1.144 | 0.841 | 0.967 |
| GARCH-X Z1+Z4+Z5+Z6 | 0.678 | 1.023 | 0.742 | 0.884 |
| GARCH-X Z1+Z5 | 0.678 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z1+Z5+Z6 | 0.678 | 0.856 | 0.576 | 0.791 |
| GARCH-X Z2+Z3+Z4+Z5+Z6 | 0.678 | 0.872 | 0.532 | 0.798 |
| GARCH-X Z2+Z3+Z6 | 0.678 | 0.925 | 0.692 | 0.868 |
| GARCH-X Z2+Z4+Z6 | 0.678 | 0.848 | 0.606 | 0.800 |
| GARCH-X Z3+Z4+Z5+Z6 | 0.678 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z3+Z5+Z6 | 0.678 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z4+Z5+Z6 | 0.678 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z5+Z6 | 0.678 | 0.892 | 0.616 | 0.789 |
| GARCH-X Z1+Z2+Z4+Z5+Z6 | 0.552 | 0.892 | 0.544 | 0.832 |
| GARCH-X Z1+Z2+Z5+Z6 | 0.552 | 0.818 | 0.479 | 0.809 |
| GARCH-X Z2+Z3+Z5+Z6 | 0.552 | 0.892 | 0.544 | 0.832 |
| GARCH-X Z2+Z4+Z5+Z6 | 0.552 | 0.872 | 0.532 | 0.798 |
| GARCH-X Z2+Z5+Z6 | 0.552 | 0.892 | 0.544 | 0.832 |
| GARCH-X Z2+Z6 | 0.552 | 0.925 | 0.692 | 0.868 |

## All downside logit specifications

Each logit includes the two SPY market predictors. Subset codes refer to additional features. [Factor definitions and the earlier return comparison](Allocation_Model_Indicator_Comparison.md)

| Strategy | Validation SPY | Later SPY | Later QQQ | Later AAPL |
| --- | ---: | ---: | ---: | ---: |
| Logit Z5 | 0.688 | 0.831 | 0.574 | 0.898 |
| Logit Z3 | 0.687 | 0.847 | 0.521 | 0.726 |
| Logit NFCI | 0.682 | 0.725 | 0.420 | 0.721 |
| Logit Z1 | 0.682 | 0.696 | 0.396 | 0.644 |
| Logit Z2 | 0.682 | 0.928 | 0.581 | 0.790 |
| Logit Z2+Z6 | 0.682 | 0.720 | 0.403 | 0.781 |
| Logit Z6 | 0.682 | 0.692 | 0.381 | 0.722 |
| Logit market only | 0.682 | 0.928 | 0.581 | 0.790 |
| Logit Z1+Z2+Z3 | 0.651 | 0.763 | 0.442 | 0.745 |
| Logit Z1+Z2+Z3+Z5 | 0.651 | 0.732 | 0.334 | 0.531 |
| Logit Z1+Z2+Z3+Z6 | 0.651 | 0.285 | 0.123 | 0.387 |
| Logit Z1+Z3 | 0.651 | 0.763 | 0.442 | 0.745 |
| Logit Z1+Z3+Z5 | 0.651 | 0.536 | 0.340 | 0.414 |
| Logit Z1+Z3+Z6 | 0.651 | 0.614 | 0.364 | 0.484 |
| Logit Z2+Z3 | 0.651 | 0.847 | 0.521 | 0.726 |
| Logit Z1+Z6 | 0.600 | 0.614 | 0.364 | 0.484 |
| Logit Z5+Z6 | 0.600 | 0.794 | 0.552 | 0.930 |
| Logit Z2+Z3+Z5 | 0.582 | 0.748 | 0.498 | 0.866 |
| Logit Z2+Z3+Z5+Z6 | 0.582 | 0.839 | 0.558 | 0.871 |
| Logit Z2+Z5 | 0.582 | 0.748 | 0.498 | 0.866 |
| Logit Z2+Z5+Z6 | 0.582 | 0.889 | 0.551 | 0.826 |
| Logit Z3+Z5 | 0.582 | 0.831 | 0.574 | 0.898 |
| Logit Z3+Z5+Z6 | 0.582 | 0.794 | 0.552 | 0.930 |
| Logit Z3+Z6 | 0.580 | 0.692 | 0.381 | 0.722 |
| Logit Z2+Z3+Z6 | 0.533 | 0.720 | 0.403 | 0.781 |
| Logit Z1+Z5+Z6 | 0.493 | 0.827 | 0.621 | 0.139 |
| Logit Z2+Z3+Z4 | 0.483 | 0.867 | 0.698 | 0.770 |
| Logit Z1+Z2+Z5+Z6 | 0.407 | 0.663 | 0.386 | 0.122 |
| Logit Z1+Z2+Z3+Z4 | 0.389 | 0.748 | 0.506 | 0.673 |
| Logit Z1+Z2+Z3+Z4+Z5+Z6 | 0.389 | 0.599 | 0.267 | 0.605 |
| Logit Z1+Z2+Z3+Z4+Z6 | 0.389 | 0.659 | 0.351 | 0.832 |
| Logit Z1+Z2+Z4 | 0.389 | 0.813 | 0.492 | 0.726 |
| Logit Z1+Z2+Z4+Z6 | 0.389 | 0.658 | 0.342 | 0.748 |
| Logit Z1+Z3+Z4 | 0.389 | 0.795 | 0.480 | 0.743 |
| Logit Z1+Z3+Z4+Z5+Z6 | 0.389 | 0.761 | 0.393 | 0.757 |
| Logit Z1+Z3+Z4+Z6 | 0.389 | 0.554 | 0.271 | 0.680 |
| Logit Z1+Z4 | 0.389 | 0.813 | 0.492 | 0.726 |
| Logit Z1+Z4+Z6 | 0.389 | 0.521 | 0.239 | 0.629 |
| Logit Z4 | 0.389 | 0.836 | 0.630 | 0.699 |
| Logit Z3+Z4 | 0.340 | 0.838 | 0.672 | 0.770 |
| Logit Z1+Z2+Z5 | 0.336 | 0.774 | 0.411 | 0.483 |
| Logit Z1+Z5 | 0.336 | 0.501 | 0.205 | 0.376 |
| Logit Z1+Z2+Z3+Z5+Z6 | 0.295 | 0.464 | 0.249 | 0.160 |
| Logit Z1+Z3+Z5+Z6 | 0.295 | 0.810 | 0.487 | 0.242 |
| Logit Z1+Z2 | 0.294 | 0.782 | 0.454 | 0.728 |
| Logit Z2+Z3+Z4+Z6 | 0.286 | 0.771 | 0.519 | 0.682 |
| Logit Z3+Z4+Z6 | 0.286 | 0.831 | 0.505 | 0.731 |
| Logit Z1+Z2+Z3+Z4+Z5 | 0.276 | 0.759 | 0.464 | 0.758 |
| Logit Z1+Z2+Z4+Z5 | 0.276 | 0.710 | 0.420 | 0.682 |
| Logit Z1+Z2+Z4+Z5+Z6 | 0.276 | 0.721 | 0.403 | 0.664 |
| Logit Z1+Z3+Z4+Z5 | 0.276 | 0.759 | 0.464 | 0.758 |
| Logit Z1+Z4+Z5 | 0.276 | 0.790 | 0.534 | 0.842 |
| Logit Z1+Z4+Z5+Z6 | 0.276 | 0.681 | 0.359 | 0.624 |
| Logit Z3+Z4+Z5+Z6 | 0.258 | 0.780 | 0.527 | 0.820 |
| Logit Z1+Z2+Z6 | 0.215 | 0.375 | 0.093 | 0.641 |
| Logit Z2+Z4 | 0.185 | 0.836 | 0.630 | 0.699 |
| Logit Z4+Z5 | 0.166 | 1.003 | 0.682 | 0.850 |
| Logit Z2+Z3+Z4+Z5 | 0.161 | 0.815 | 0.649 | 0.775 |
| Logit Z3+Z4+Z5 | 0.161 | 0.951 | 0.670 | 0.898 |
| Logit Z2+Z4+Z5+Z6 | -0.076 | 0.802 | 0.541 | 0.799 |
| Logit Z2+Z4+Z6 | -0.076 | 0.848 | 0.516 | 0.715 |
| Logit Z4+Z5+Z6 | -0.076 | 1.003 | 0.682 | 0.850 |
| Logit Z4+Z6 | -0.076 | 0.930 | 0.641 | 0.810 |
| Logit Z2+Z3+Z4+Z5+Z6 | -0.082 | 0.780 | 0.527 | 0.820 |
| Logit Z2+Z4+Z5 | -0.267 | 1.024 | 0.695 | 0.829 |

## Reproduce

Run [07_sharpe_ratio_comparison.ipynb](../notebooks/07_sharpe_ratio_comparison.ipynb) with the cached prices and forecasts described in the [backtest guide](Asset_Allocation_Backtest.md). The [full Sharpe export](../reports/allocation/sharpe/sharpe_ratios.csv) provides both rates, rankings with ties, mean excess returns, volatility, fees, drawdowns, and model forecast scores.
