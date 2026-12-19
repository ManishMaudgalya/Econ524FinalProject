# Specifications of the leading allocation models

| Role | Specification | Inputs and result |
| --- | --- | --- |
| Primary benchmark | Plain GARCH(1,1) | SPY daily returns. Later Sharpe was 0.903 on SPY, 0.692 on QQQ, and 0.900 on AAPL. |
| Sharpe-selected macro model | GARCH-X Z1+Z2+Z3+Z4+Z6 | Yield curve, credit spread, unemployment change, industrial production growth, and fed funds rate. Validation Sharpe was 1.046, tied with three other subsets. This fit had the lowest validation QLIKE within the tie. |
| Forecast-selected macro model | GARCH-X Z1+Z2+Z4 | Yield curve, credit spread, and industrial production growth. It had the lowest pre-2021 QLIKE at 0.4679. |
| Later SPY and AAPL Sharpe leader | GARCH-X Z2+Z4+Z5 | Credit spread, industrial production growth, and core CPI inflation. Later Sharpe was 1.170 on SPY and 0.979 on AAPL. |
| Later QQQ Sharpe leader | GARCH-X Z1+Z4+Z5 | Yield curve, industrial production growth, and core CPI inflation. Later QQQ Sharpe of 0.841 tied with the specification that also adds unemployment change. |
| Validation downside-logit leader | Logit Z5 | Trailing SPY return, recent SPY volatility, and core CPI inflation. Validation Sharpe was 0.688. |
| Benchmark for NFCI signals | Constant-transition Markov-switching AR(1) | Monthly NFCI and fixed state-transition probabilities. Later QQQ Sharpe was 0.831. |

The later winners are exploratory specifications identified by comparing the 2021–2026 simulations. The validation-selected rows show specifications picked using the pre-2021 window.

The allocation rules share a holding period, execution calendar, and trading cost. The GARCH models forecast the size of SPY moves, the logit forecasts a large SPY loss, and the switching models estimate the probability of a high-volatility NFCI state. These are different forecasting targets. The portfolio simulation translates each forecast into a stock weight and evaluates the resulting returns on the same basis.

The GARCH training history begins with the February 1, 1993 daily return. The logit begins with the February 1994 holding month, when its market features first have sufficient history. For 2021–2026, both families refit on expanding histories at the preceding December month end. Their July 2017–June 2020 forecasts use the June 2017 fit.

## GARCH and GARCH-X

Let $O_d$ be the split- and distribution-adjusted SPY open on session $d$. The model uses daily log returns in percentage points,

$$
r_d=100\log(O_d/O_{d-1}),\qquad u_d=r_d-\widehat\mu,
$$

where $\widehat\mu$ is the mean return in that training vintage. The conditional variance of the return ending at the next open is

$$
h_{d+1}=\exp(\omega+x_d^\top\gamma)+\alpha u_d^2+\beta h_d,
\qquad \alpha,\beta\geq0,\quad \alpha+\beta<1.
$$

Here $\alpha$ measures how strongly variance reacts to the latest squared return shock. The $\beta$ term carries forward the existing variance estimate. Plain GARCH sets the macro slopes to zero, giving a constant variance intercept $\exp(\omega)$. GARCH-X uses the selected indicators to move that intercept. The exponential link keeps the intercept positive even when individual slopes are negative. [Bollerslev’s GARCH paper](https://doi.org/10.1016/0304-4076(86)90063-1) · [Han and Kristensen on GARCH-X](https://doi.org/10.1080/07350015.2014.897954)

The code aligns each return interval with the indicator vector eligible for the month containing the opening session of that interval. Macroeconomic observations are usually two months behind the target month. The full six-factor publication calendar, including its delay rules, is shared by all subsets. Each vintage standardizes its factor columns using training observations and clips the resulting values to $[-3,3]$. The fit minimizes the Gaussian quasi-likelihood loss, up to a constant,

$$
\frac{1}{2}\sum_{d\in\text{training}}
\left(\log h_d+\frac{u_d^2}{h_d}\right).
$$

At each issue, the model first forecasts variance for the bridge from the last known open to the execution open. That return occurs before the new allocation. After execution, expected squared innovations equal their conditional variances, so the forecast iterates with $\alpha+\beta$ as the persistence term and the eligible target-month input held fixed. For $N_m$ open-to-open returns held during target month $m$, the trading score is the annualized volatility forecast

$$
s_m=\frac{1}{100}\sqrt{\frac{252}{N_m}\sum_{j=1}^{N_m}\widehat h_{m,j}}.
$$

**Example annual fit.** The December 31, 2025 vintage used 8,287 daily returns. In the table, $\exp(\omega)$ is the intercept at average predictor values, and $\gamma$ lists the coefficients in the order given by the subset.

| Specification | $\exp(\omega)$ | $\alpha$ | $\beta$ | $\gamma$ |
| --- | ---: | ---: | ---: | --- |
| Plain GARCH | 0.02192 | 0.13023 | 0.85603 | — |
| GARCH-X Z1+Z2+Z3+Z4+Z6 | 0.02722 | 0.13298 | 0.84796 | 0.00135, 0.35276, 0.08319, 0.22791, 0.16638 |
| GARCH-X Z1+Z2+Z4 | 0.02444 | 0.13108 | 0.85241 | −0.11293, 0.25367, 0.22217 |
| GARCH-X Z2+Z4+Z5 | 0.02545 | 0.13263 | 0.85007 | 0.30014, 0.24352, 0.18262 |
| GARCH-X Z1+Z4+Z5 | 0.02154 | 0.13178 | 0.85447 | −0.07667, 0.24930, 0.13043 |

For example, the Z2 coefficient of 0.30014 in the Z2+Z4+Z5 fit means a one-training-standard-deviation larger credit spread multiplies the variance intercept by $\exp(0.30014)\approx1.35$, holding the other inputs fixed within the clipping range. The effect applies to the intercept of that vintage, with the shock and persistence terms also contributing to total variance.

The factor variables used in the fitted specifications are listed in the [indicator comparison](Allocation_Model_Indicator_Comparison.md). The code produces a positive volatility score and chooses its own pre-evaluation cutoff for each subset.

## Ridge equity downside logit

For target month $m$, let $P_m$ be its first adjusted SPY open. The model’s binary target is $Y_m=1$ when $P_{m+1}/P_m-1\leq-0.05$, and $Y_m=0$ otherwise. Its two market predictors are the trailing 12-month return measured at the previous month's last open and the annualized sample volatility of the most recent 21 daily open-to-open returns. A macro subset adds its published, lagged factors. The original version adds monthly NFCI from the calendar month before the issue month.

Each vintage standardizes the predictors using its own training means and standard deviations. The score is

$$
p_m=\Pr(Y_m=1\mid z_m)=\frac{1}{1+\exp[-(a+z_m^\top b)]}.
$$

The fit maximizes a ridge-penalized Bernoulli log likelihood,

$$
\sum_{m\in\text{training}}
\left[Y_m\log p_m+(1-Y_m)\log(1-p_m)\right]
-\frac{10}{2}\Vert b\Vert_2^2.
$$

The intercept $a$ is unpenalized. A vintage includes a training label once its ending open has occurred. A higher score means a higher estimated probability of a loss of at least 5% over the full holding period. It says little about equity performance conditional on a month avoiding that event. The later sample contained seven such loss months, which limits comparisons between closely ranked logits.

## NFCI regime benchmark

The constant-transition benchmark is a two-state Markov-switching AR(1) for monthly NFCI $y_m$. The latent state $S_m\in\{0,1\}$ represents calm or high volatility. The observation equation is

$$
y_m=\mu_{S_m}+\phi(y_{m-1}-\mu_{S_{m-1}})
    +\sigma_{S_m}\epsilon_m,\qquad \epsilon_m\sim\mathcal N(0,1).
$$

The fit uses a shared AR coefficient, a minimum state-mean gap of 0.25 NFCI points, and an ordered shock scale $\sigma_1\geq\sigma_0>0$. Its two free transition probabilities are $p_i=\Pr(S_m=1\mid S_{m-1}=i)$, so row $i$ of the transition matrix is $(1-p_i,p_i)$. Six-factor TVTP replaces each constant with $\operatorname{logit}^{-1}(a_i+z_m^\top b_i)$, with ridge penalty 10 on the slopes. Five-factor TVTP drops the credit spread. For an issue at the end of month $m-1$, the latest complete NFCI month is usually $m-2$. The filtered state probabilities pass through the bridge and target transitions. The resulting probability of state 1 supplies the trading score. [NFCI model and forecast methods](Forecast_Methods_and_Results.md)

## From a forecast to a portfolio

All active models here use a fixed cutoff $c$, calibrated from the 75th percentile of their own historical scores. The later window uses July 2017–June 2020 scores to set that cutoff. If $s_m$ is the risk score of the model at the month-end issue, the stock target at the next opening trade is

$$
w_m=\begin{cases}
1 & s_m<c,\\
0 & s_m\geq c.
\end{cases}
$$

Buy and hold purchases stock at the first open and holds it. The fixed mix resets the stock weight to 0.60 each month. Cash has a zero return in every simulation. For pre-trade portfolio value $V^-$, stock value $E^-$, fee rate $k=0.0005$, and signed stock trade $\Delta E$, the engine solves

$$
E^-+\Delta E=w_m(V^- - k\lvert\Delta E\rvert).
$$

This makes the target a fraction of the portfolio after the fee. The backtest marks portfolios at adjusted opens, with $V_0=\$100{,}000$ at inception and a terminal valuation before any new order. Annualized Sharpe uses the arithmetic mean daily excess return divided by its sample standard deviation, multiplied by $\sqrt{252}$. The first daily interval includes the opening fee. The 3% sensitivity subtracts a fixed reference rate from the same net returns. [Sharpe methodology and portfolio results](Sharpe_Ratio_Report.md)
