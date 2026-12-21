# Allocation model and macro indicator comparison

Use **GARCH-X with Z1, Z2, and Z4** as the main macro specification and **plain GARCH** as its benchmark. The macro model had the lowest pre-2021 volatility forecast loss of the 64 GARCH specifications. Plain GARCH had lower forecast loss and higher net returns on all three assets in the later window. Buy and hold led every tested active strategy on SPY and QQQ.

- **Main macro model.** GARCH-X with yield curve, credit spread, and industrial production growth lowered validation QLIKE from 0.4810 to 0.4679. Its later net returns were 81.99% for SPY, 85.11% for QQQ, and 178.13% for AAPL.
- **Portfolio comparison.** The validation-return winner used five indicators and tied three other subsets at 33.26% on SPY. The tie-breaker was lower QLIKE. In the later run, it beat plain GARCH on SPY by 0.29 percentage points. Plain GARCH earned more on QQQ and AAPL.
- **Downside forecast comparison.** Credit spread and core inflation (Z2, Z5) gave the lowest validation Brier score among the fitted logits. Its SPY drawdown was 9.70% in the later window, with 43.60% average stock exposure. The market-only logit had higher returns on all three assets and larger drawdowns. The different exposures matter when interpreting downside protection.
- **Exploratory result.** GARCH-X with Z1, Z4, and Z5 led the later GARCH-X portfolios on all three assets, tied with Z1, Z3, Z4, and Z5. It returned 109.44% on SPY, 109.95% on QQQ, and 199.43% on AAPL. Its validation SPY return was 19.09%, compared with 29.08% for plain GARCH. Present the later result as exploratory.

## Shortlist and benchmarks

Portfolio columns show **net total return / maximum drawdown magnitude**. Forecast losses are QLIKE for GARCH and Brier for the logit. Compare those scores within each family. Lower forecast loss and smaller drawdown are better.

| Strategy | Validation forecast loss | Validation SPY return | Later forecast loss | SPY | QQQ | AAPL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain GARCH | 0.4810 | 29.08% | 0.2558 | 85.12% / 24.14% | 87.23% / 30.93% | 186.90% / 26.06% |
| Original GARCH-X · Z1+Z2+Z3 | 0.4747 | 29.08% | 0.2690 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Best validation QLIKE · GARCH-X Z1+Z2+Z4 | 0.4679 | 29.08% | 0.2620 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Best validation SPY return · GARCH-X Z1+Z2+Z3+Z4+Z6 | 0.4898 | 33.26% | 0.2735 | 85.41% / 23.13% | 79.96% / 30.53% | 174.86% / 26.06% |
| Best later GARCH-X returns · Z1+Z4+Z5 | 0.4743 | 19.09% | 0.2623 | 109.44% / 13.16% | 109.95% / 19.33% | 199.43% / 18.58% |
| Original downside logit · NFCI | 0.1262 | 23.52% | 0.0865 | 59.15% / 22.83% | 39.93% / 31.14% | 121.12% / 30.48% |
| Downside logit · market only | 0.1268 | 23.52% | 0.0863 | 85.42% / 17.94% | 66.03% / 26.61% | 145.20% / 24.19% |
| Best validation Brier · logit Z2+Z5 | 0.1259 | 20.08% | 0.0831 | 44.93% / 9.70% | 39.56% / 18.86% | 120.82% / 16.99% |

| Benchmark | SPY | QQQ | AAPL |
| --- | ---: | ---: | ---: |
| Buy and hold | 111.48% / 26.29% | 116.91% / 36.69% | 170.85% / 33.33% |
| Fixed 60/40 | 59.12% / 16.32% | 63.61% / 23.32% | 89.21% / 20.89% |
| Constant transitions | 85.43% / 19.77% | 109.03% / 24.17% | 128.34% / 33.33% |
| TVTP six factors | 33.20% / 24.16% | 23.27% / 34.12% | 123.23% / 30.67% |
| TVTP five factors | 18.77% / 28.95% | 8.23% / 37.36% | 77.83% / 32.04% |

The best later GARCH variance forecast by QLIKE used Z3 and Z4 (0.2499), while the best later logit forecast by Brier used Z1 and Z5 (0.0823). These assignments produced different portfolios from the later return leaders. Forecast accuracy measures how well the model predicts its target. Portfolio performance also depends on the cutoff, market exposure, and which months the rule spends in cash.

## What was run

- **GARCH family.** Plain GARCH and all 63 nonempty subsets of Z1–Z6 in GARCH-X. These models forecast SPY holding-period variance using daily open-to-open returns. GARCH-X enters the selected factors in the variance intercept. Inputs are standardized by training vintage and capped at three standard deviations. QLIKE compares forecast variance with realized variance.
- **Downside logit family.** The two SPY market predictors, trailing 12-month return and 21-session volatility, stay fixed. The experiment adds each of the 63 Z1–Z6 subsets and includes both a market-only control and the original market-plus-NFCI model. The ridge model forecasts a SPY holding-period loss of at least 5%. Brier score measures squared probability error. There were five events in validation and seven in the later window.
- **Validation.** The model-specific 75th-percentile trading cutoffs come from January 2014–June 2017 forecasts. The models are refit in June 2017 and scored on July 2017–June 2020. Validation portfolio returns use SPY. Over that window, buy and hold returned 34.99% with a 32.05% maximum drawdown. The fixed 60/40 mix returned 21.47% with a 19.98% drawdown.
- **Later evaluation.** July 2017–June 2020 forecasts set the fixed cutoffs for the later backtest, with annual expanding model refits. Portfolios start at the January 4, 2021 open and end at the December 1, 2026 open. Each starts with $100,000, pays 5 basis points per dollar of equity traded, and earns zero on cash. At or above the cutoff the strategy holds cash. Below it the strategy holds the ticker. The same SPY signal drives separate SPY, QQQ, and AAPL portfolios.
- **Limits.** The macro subsets share the project's complete-vector release timing and revised data. Searching 63 subsets on 36 validation months creates selection risk. The later window was previously examined, and comparisons that choose a winner from its realized performance are exploratory. Shared equity exposure and a shared signal limit what three asset results establish independently.

| Code | Project indicator |
| --- | --- |
| Z1 | 10-year minus 2-year Treasury spread |
| Z2 | Baa minus Aaa credit spread |
| Z3 | Monthly unemployment rate change |
| Z4 | Monthly industrial production growth |
| Z5 | Year-over-year core CPI inflation |
| Z6 | Month-end effective federal funds rate |

## All GARCH specifications

Rows are ordered by validation QLIKE. The three asset columns show later net return / drawdown.

| Inputs | Validation QLIKE | Validation SPY return | Later QLIKE | SPY | QQQ | AAPL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Z1+Z2+Z4 | 0.4679 | 29.08% | 0.2620 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z1+Z2+Z4+Z5 | 0.4682 | 29.08% | 0.2929 | 71.15% / 18.96% | 53.59% / 28.06% | 137.39% / 28.05% |
| Z1+Z2+Z3+Z4 | 0.4708 | 29.08% | 0.2617 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z1+Z2+Z3+Z4+Z5 | 0.4712 | 29.08% | 0.2932 | 71.15% / 18.96% | 53.59% / 28.06% | 137.39% / 28.05% |
| Z1+Z2 | 0.4721 | 29.08% | 0.2680 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z1+Z2+Z5 | 0.4724 | 19.09% | 0.2989 | 87.54% / 14.68% | 70.34% / 22.58% | 173.90% / 18.09% |
| Z2+Z4 | 0.4727 | 29.08% | 0.2610 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z2+Z4+Z5 | 0.4728 | 29.08% | 0.2873 | 104.91% / 10.76% | 96.57% / 18.86% | 194.11% / 18.09% |
| Z2+Z4+Z6 | 0.4735 | 19.09% | 0.2715 | 75.34% / 23.13% | 70.04% / 30.53% | 148.60% / 26.06% |
| Z1+Z4 | 0.4741 | 29.08% | 0.2508 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z1+Z4+Z5 | 0.4743 | 19.09% | 0.2623 | 109.44% / 13.16% | 109.95% / 19.33% | 199.43% / 18.58% |
| Z2+Z3+Z4+Z6 | 0.4747 | 29.08% | 0.2713 | 75.34% / 23.13% | 70.04% / 30.53% | 148.60% / 26.06% |
| Z1+Z2+Z3 | 0.4747 | 29.08% | 0.2690 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z1+Z2+Z3+Z5 | 0.4751 | 29.08% | 0.2999 | 87.54% / 14.68% | 70.34% / 22.58% | 173.90% / 18.09% |
| Z2+Z3+Z4 | 0.4751 | 29.08% | 0.2601 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z2+Z3+Z4+Z5 | 0.4754 | 29.08% | 0.2870 | 86.08% / 18.96% | 69.32% / 28.06% | 164.57% / 24.72% |
| Z2 | 0.4763 | 29.08% | 0.2659 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z2+Z5 | 0.4764 | 29.08% | 0.2934 | 86.08% / 18.96% | 69.32% / 28.06% | 164.57% / 24.72% |
| Z2+Z6 | 0.4766 | 14.92% | 0.2789 | 86.50% / 22.26% | 85.84% / 30.66% | 172.30% / 26.06% |
| Z1 | 0.4767 | 19.09% | 0.2573 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z1+Z5 | 0.4771 | 19.09% | 0.2705 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z1+Z3+Z4+Z5 | 0.4774 | 29.08% | 0.2632 | 109.44% / 13.16% | 109.95% / 19.33% | 199.43% / 18.58% |
| Z2+Z3+Z6 | 0.4776 | 19.09% | 0.2804 | 86.50% / 22.26% | 85.84% / 30.66% | 172.30% / 26.06% |
| Z1+Z3+Z4 | 0.4778 | 29.08% | 0.2505 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z2+Z3 | 0.4785 | 29.08% | 0.2669 | 85.12% / 24.14% | 87.23% / 30.93% | 186.90% / 26.06% |
| Z2+Z3+Z5 | 0.4788 | 29.08% | 0.2943 | 86.08% / 18.96% | 69.32% / 28.06% | 164.57% / 24.72% |
| Z2+Z4+Z5+Z6 | 0.4788 | 14.92% | 0.3050 | 71.15% / 18.96% | 53.59% / 28.06% | 137.39% / 28.05% |
| Z4 | 0.4788 | 29.08% | 0.2504 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z4+Z6 | 0.4789 | 29.08% | 0.2508 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z2+Z3+Z4+Z5+Z6 | 0.4794 | 19.09% | 0.3064 | 71.15% / 18.96% | 53.59% / 28.06% | 137.39% / 28.05% |
| Z1+Z3+Z5 | 0.4798 | 29.08% | 0.2721 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z1+Z3 | 0.4799 | 29.08% | 0.2587 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z4+Z5 | 0.4802 | 29.08% | 0.2573 | 93.08% / 15.35% | 97.40% / 19.35% | 176.36% / 18.09% |
| Z1+Z4+Z6 | 0.4806 | 29.08% | 0.2516 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z6 | 0.4807 | 29.08% | 0.2576 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| **No macro inputs** | 0.4810 | 29.08% | 0.2558 | 85.12% / 24.14% | 87.23% / 30.93% | 186.90% / 26.06% |
| Z3+Z4+Z6 | 0.4813 | 29.08% | 0.2511 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z3+Z4 | 0.4814 | 29.08% | 0.2499 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z2+Z5+Z6 | 0.4814 | 14.92% | 0.3139 | 72.49% / 14.78% | 54.52% / 23.25% | 145.76% / 25.52% |
| Z2+Z3+Z5+Z6 | 0.4821 | 14.92% | 0.3162 | 72.49% / 14.78% | 54.52% / 23.25% | 145.76% / 25.52% |
| Z5 | 0.4823 | 29.08% | 0.2653 | 98.06% / 13.16% | 98.37% / 19.33% | 170.83% / 18.58% |
| Z3+Z4+Z5 | 0.4826 | 29.08% | 0.2578 | 93.08% / 15.35% | 97.40% / 19.35% | 176.36% / 18.09% |
| Z3+Z6 | 0.4829 | 29.08% | 0.2600 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z3 | 0.4833 | 29.08% | 0.2573 | 85.12% / 24.14% | 87.23% / 30.93% | 186.90% / 26.06% |
| Z1+Z6 | 0.4837 | 29.08% | 0.2588 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z3+Z5 | 0.4843 | 29.08% | 0.2667 | 98.06% / 13.16% | 98.37% / 19.33% | 170.83% / 18.58% |
| Z1+Z3+Z4+Z6 | 0.4845 | 29.08% | 0.2516 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z4+Z5+Z6 | 0.4851 | 19.09% | 0.2668 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z3+Z4+Z5+Z6 | 0.4862 | 19.09% | 0.2681 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z5+Z6 | 0.4865 | 19.09% | 0.2762 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z1+Z3+Z6 | 0.4875 | 29.08% | 0.2613 | 81.99% / 24.14% | 85.11% / 30.93% | 178.13% / 26.06% |
| Z3+Z5+Z6 | 0.4876 | 19.09% | 0.2786 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z1+Z2+Z3+Z4+Z6 | 0.4898 | 33.26% | 0.2735 | 85.41% / 23.13% | 79.96% / 30.53% | 174.86% / 26.06% |
| Z1+Z2+Z4+Z6 | 0.4898 | 33.26% | 0.2739 | 90.20% / 21.14% | 80.85% / 30.51% | 169.36% / 26.76% |
| Z1+Z2+Z6 | 0.4935 | 33.26% | 0.2818 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z1+Z2+Z3+Z6 | 0.4936 | 33.26% | 0.2834 | 79.86% / 21.14% | 70.87% / 30.51% | 143.63% / 26.76% |
| Z1+Z4+Z5+Z6 | 0.4942 | 19.09% | 0.2761 | 90.40% / 13.16% | 88.56% / 19.33% | 166.17% / 21.85% |
| Z1+Z3+Z4+Z5+Z6 | 0.4961 | 19.09% | 0.2771 | 90.40% / 13.16% | 88.56% / 19.33% | 166.17% / 21.85% |
| Z1+Z5+Z6 | 0.4962 | 19.09% | 0.2851 | 72.90% / 21.14% | 62.42% / 30.51% | 139.44% / 29.70% |
| Z1+Z3+Z5+Z6 | 0.4986 | 19.09% | 0.2878 | 72.90% / 21.14% | 62.42% / 30.51% | 139.44% / 29.70% |
| Z1+Z2+Z3+Z4+Z5+Z6 | 0.5010 | 19.09% | 0.3146 | 72.49% / 14.78% | 54.52% / 23.25% | 145.76% / 25.52% |
| Z1+Z2+Z4+Z5+Z6 | 0.5016 | 14.92% | 0.3134 | 72.49% / 14.78% | 54.52% / 23.25% | 145.76% / 25.52% |
| Z1+Z2+Z5+Z6 | 0.5045 | 14.92% | 0.3223 | 64.00% / 14.78% | 45.22% / 23.25% | 138.16% / 25.52% |
| Z1+Z2+Z3+Z5+Z6 | 0.5045 | 19.09% | 0.3244 | 72.49% / 14.78% | 54.52% / 23.25% | 145.76% / 25.52% |

## All downside logit specifications

Rows are ordered by validation Brier score. Every row includes the two market predictors. The three asset columns show later net return / drawdown.

| Inputs | Validation Brier | Validation SPY return | Later Brier | SPY | QQQ | AAPL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Z2+Z5 | 0.1259 | 20.08% | 0.0831 | 44.93% / 9.70% | 39.56% / 18.86% | 120.82% / 16.99% |
| Z2+Z5+Z6 | 0.1260 | 20.08% | 0.0847 | 51.04% / 9.70% | 41.95% / 18.86% | 103.04% / 16.99% |
| NFCI | 0.1262 | 23.52% | 0.0865 | 59.15% / 22.83% | 39.93% / 31.14% | 121.12% / 30.48% |
| Z2+Z6 | 0.1263 | 23.52% | 0.0876 | 58.29% / 16.47% | 37.45% / 25.36% | 136.94% / 25.51% |
| Z2 | 0.1264 | 23.52% | 0.0864 | 85.42% / 17.94% | 66.03% / 26.61% | 145.20% / 24.19% |
| Z1+Z2 | 0.1265 | 8.93% | 0.0864 | 64.94% / 19.42% | 44.62% / 29.49% | 121.67% / 31.11% |
| Z1+Z2+Z5 | 0.1266 | 11.69% | 0.0830 | 38.94% / 9.70% | 26.48% / 18.86% | 43.87% / 16.99% |
| Z5 | 0.1266 | 26.43% | 0.0828 | 52.59% / 9.70% | 48.83% / 18.86% | 132.37% / 16.99% |
| Z5+Z6 | 0.1267 | 22.91% | 0.0844 | 46.71% / 9.70% | 43.93% / 18.86% | 132.00% / 16.99% |
| **No macro inputs** | 0.1268 | 23.52% | 0.0863 | 85.42% / 17.94% | 66.03% / 26.61% | 145.20% / 24.19% |
| Z6 | 0.1268 | 23.52% | 0.0872 | 54.63% / 19.42% | 34.21% / 29.49% | 119.13% / 31.11% |
| Z1 | 0.1269 | 23.52% | 0.0864 | 55.98% / 22.83% | 36.65% / 31.14% | 100.50% / 37.69% |
| Z1+Z5 | 0.1272 | 11.69% | 0.0823 | 20.44% / 9.70% | 9.66% / 18.86% | 26.83% / 16.99% |
| Z1+Z2+Z6 | 0.1273 | 5.90% | 0.0886 | 20.12% / 21.73% | 1.94% / 31.11% | 80.78% / 21.62% |
| Z1+Z2+Z5+Z6 | 0.1273 | 15.38% | 0.0840 | 19.03% / 3.88% | 16.81% / 9.03% | 4.31% / 20.70% |
| Z1+Z6 | 0.1277 | 22.91% | 0.0883 | 36.25% / 18.46% | 26.66% / 28.25% | 50.84% / 28.21% |
| Z1+Z5+Z6 | 0.1278 | 19.77% | 0.0838 | 24.23% / 3.88% | 27.62% / 9.03% | 5.27% / 16.99% |
| Z2+Z3+Z5+Z6 | 0.1535 | 20.08% | 0.0847 | 48.29% / 9.70% | 43.24% / 18.86% | 113.23% / 16.99% |
| Z2+Z3+Z5 | 0.1537 | 20.08% | 0.0831 | 44.93% / 9.70% | 39.56% / 18.86% | 120.82% / 16.99% |
| Z2+Z3+Z6 | 0.1538 | 17.77% | 0.0876 | 58.29% / 16.47% | 37.45% / 25.36% | 136.94% / 25.51% |
| Z2+Z3 | 0.1544 | 23.92% | 0.0864 | 74.38% / 22.83% | 55.79% / 31.14% | 124.85% / 30.48% |
| Z1+Z2+Z3+Z5 | 0.1544 | 23.92% | 0.0830 | 33.90% / 9.70% | 19.35% / 18.86% | 47.15% / 16.99% |
| Z3+Z6 | 0.1545 | 19.36% | 0.0873 | 54.63% / 19.42% | 34.21% / 29.49% | 119.13% / 31.11% |
| Z3+Z5+Z6 | 0.1546 | 20.08% | 0.0844 | 46.71% / 9.70% | 43.93% / 18.86% | 132.00% / 16.99% |
| Z1+Z2+Z3 | 0.1546 | 23.92% | 0.0864 | 62.63% / 19.42% | 42.80% / 29.49% | 126.12% / 31.11% |
| Z3+Z5 | 0.1546 | 20.08% | 0.0828 | 52.59% / 9.70% | 48.83% / 18.86% | 132.37% / 16.99% |
| Z3 | 0.1547 | 22.90% | 0.0863 | 74.38% / 22.83% | 55.79% / 31.14% | 124.85% / 30.48% |
| Z1+Z2+Z3+Z5+Z6 | 0.1547 | 9.39% | 0.0840 | 15.34% / 9.70% | 11.16% / 18.86% | 6.98% / 20.70% |
| Z1+Z3 | 0.1548 | 23.92% | 0.0865 | 62.63% / 19.42% | 42.80% / 29.49% | 126.12% / 31.11% |
| Z1+Z2+Z3+Z6 | 0.1548 | 23.92% | 0.0886 | 13.23% / 22.08% | 4.56% / 31.36% | 33.80% / 23.02% |
| Z1+Z3+Z5 | 0.1551 | 23.92% | 0.0823 | 25.40% / 9.70% | 20.77% / 18.86% | 33.66% / 16.99% |
| Z1+Z3+Z6 | 0.1554 | 23.92% | 0.0884 | 36.25% / 18.46% | 26.66% / 28.25% | 50.84% / 28.21% |
| Z1+Z3+Z5+Z6 | 0.1555 | 9.39% | 0.0838 | 25.50% / 3.88% | 22.82% / 9.03% | 12.02% / 16.99% |
| Z2+Z4+Z6 | 0.1602 | -5.19% | 0.0884 | 78.95% / 18.65% | 57.39% / 29.38% | 126.64% / 29.56% |
| Z2+Z4+Z5+Z6 | 0.1602 | -5.19% | 0.0862 | 52.64% / 9.82% | 46.73% / 18.86% | 113.69% / 18.09% |
| Z1+Z2+Z4+Z6 | 0.1603 | 13.56% | 0.0896 | 53.32% / 18.65% | 30.00% / 29.38% | 130.84% / 27.43% |
| Z1+Z2+Z4+Z5+Z6 | 0.1605 | 8.59% | 0.0855 | 37.42% / 9.70% | 26.86% / 18.86% | 71.87% / 16.99% |
| Z1+Z4+Z6 | 0.1605 | 13.56% | 0.0895 | 38.44% / 24.01% | 16.68% / 34.13% | 97.20% / 38.00% |
| Z4+Z6 | 0.1606 | -5.19% | 0.0882 | 91.48% / 18.65% | 81.09% / 29.38% | 159.80% / 24.56% |
| Z2+Z4+Z5 | 0.1609 | -11.63% | 0.0846 | 74.98% / 9.82% | 68.04% / 18.86% | 127.22% / 18.09% |
| Z1+Z4 | 0.1611 | 13.56% | 0.0873 | 69.75% / 22.83% | 50.79% / 31.14% | 123.68% / 30.48% |
| Z4 | 0.1611 | 13.56% | 0.0871 | 88.98% / 22.25% | 84.02% / 32.85% | 134.86% / 33.33% |
| Z1+Z4+Z5+Z6 | 0.1611 | 8.59% | 0.0854 | 35.26% / 9.70% | 23.21% / 18.86% | 65.52% / 16.99% |
| Z4+Z5+Z6 | 0.1612 | -5.19% | 0.0860 | 72.53% / 9.82% | 65.92% / 18.86% | 131.78% / 18.09% |
| Z1+Z2+Z4+Z5 | 0.1614 | 8.59% | 0.0845 | 43.97% / 9.82% | 32.47% / 18.86% | 86.29% / 18.09% |
| Z4+Z5 | 0.1615 | 3.82% | 0.0843 | 72.53% / 9.82% | 65.92% / 18.86% | 131.78% / 18.09% |
| Z1+Z4+Z5 | 0.1616 | 8.59% | 0.0840 | 48.61% / 9.70% | 43.87% / 18.86% | 116.87% / 16.99% |
| Z2+Z4 | 0.1617 | 4.76% | 0.0871 | 88.98% / 22.25% | 84.02% / 32.85% | 134.86% / 33.33% |
| Z1+Z2+Z4 | 0.1619 | 13.56% | 0.0872 | 69.75% / 22.83% | 50.79% / 31.14% | 123.68% / 30.48% |
| Z2+Z3+Z4+Z5+Z6 | 0.1621 | -5.36% | 0.0873 | 50.51% / 9.82% | 44.88% / 18.86% | 117.99% / 18.09% |
| Z2+Z3+Z4+Z6 | 0.1622 | 8.31% | 0.0888 | 78.41% / 19.77% | 61.41% / 29.38% | 127.21% / 33.33% |
| Z1+Z3+Z4+Z6 | 0.1624 | 13.56% | 0.0899 | 39.85% / 24.01% | 20.20% / 35.08% | 105.67% / 35.04% |
| Z3+Z4+Z6 | 0.1624 | 8.31% | 0.0886 | 76.45% / 18.65% | 55.40% / 29.38% | 131.19% / 29.56% |
| Z1+Z2+Z3+Z4+Z5+Z6 | 0.1625 | 13.56% | 0.0866 | 26.32% / 9.70% | 14.57% / 18.86% | 57.29% / 16.99% |
| Z1+Z2+Z3+Z4+Z6 | 0.1625 | 13.56% | 0.0900 | 50.23% / 18.65% | 30.10% / 29.74% | 146.95% / 24.56% |
| Z3+Z4+Z5+Z6 | 0.1630 | 7.21% | 0.0872 | 50.51% / 9.82% | 44.88% / 18.86% | 117.99% / 18.09% |
| Z2+Z3+Z4+Z5 | 0.1630 | 3.63% | 0.0854 | 67.83% / 19.77% | 69.29% / 24.17% | 131.00% / 33.33% |
| Z3+Z4 | 0.1630 | 11.26% | 0.0875 | 90.76% / 22.25% | 93.72% / 32.85% | 161.12% / 33.33% |
| Z1+Z3+Z4+Z5+Z6 | 0.1630 | 13.56% | 0.0865 | 36.89% / 9.70% | 24.75% / 18.86% | 81.16% / 16.99% |
| Z1+Z3+Z4 | 0.1630 | 13.56% | 0.0877 | 67.38% / 22.83% | 48.89% / 31.14% | 128.17% / 30.48% |
| Z3+Z4+Z5 | 0.1632 | 3.63% | 0.0852 | 66.95% / 9.82% | 63.65% / 18.86% | 142.86% / 18.09% |
| Z1+Z3+Z4+Z5 | 0.1635 | 8.59% | 0.0849 | 45.95% / 9.70% | 36.08% / 18.86% | 98.59% / 17.19% |
| Z1+Z2+Z3+Z4+Z5 | 0.1637 | 8.59% | 0.0853 | 45.95% / 9.70% | 36.08% / 18.86% | 98.59% / 17.19% |
| Z2+Z3+Z4 | 0.1641 | 16.27% | 0.0875 | 95.95% / 22.25% | 100.14% / 32.85% | 162.49% / 33.33% |
| Z1+Z2+Z3+Z4 | 0.1645 | 13.56% | 0.0877 | 71.64% / 22.38% | 56.62% / 30.86% | 119.82% / 33.33% |

## Reproduce the comparison

Run from the project root with the cached market prices and forecast inputs described in the [backtest guide](Asset_Allocation_Backtest.md).

```sh
python -m analysis.compare_allocation_models
```

The [portfolio results](../reports/allocation/model_comparison/portfolio_results.csv) include final value, return, CAGR, volatility, drawdown, average stock weight, turnover, and fees for each portfolio. The [forecast scores](../reports/allocation/model_comparison/forecast_scores.csv) include the cutoff, cash months, and complementary loss metrics. The [model selection notebook](../notebooks/06_model_selection_backtest.ipynb) can replay the saved standalone forecast models and the existing QLIKE- and return-selected GARCH-X fits.
