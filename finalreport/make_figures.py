"""Build the report's vector figures from the repository backtests."""

from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from allocation_backtest import run_backtest
from allocation_data import FIRST_CALIBRATION, FIRST_TARGET, LAST_CALIBRATION, LAST_TARGET
from compare_allocation_models import make_orders
import garch_x
from model_data import PREDICTOR_COLUMNS

REPORTS = ROOT / "reports"
ALLOCATION = REPORTS / "allocation"
FIGURES = HERE / "figures"
NAVY = "#163554"
TEAL = "#067f78"
ORANGE = "#ad4f17"
PURPLE = "#6e4f96"
GRAY = "#52606f"
LIGHT = "#e4eaf0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "axes.labelsize": 8.5,
    "axes.titlesize": 9, "axes.titleweight": "bold", "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": "#a9b3be",
    "axes.labelcolor": NAVY, "text.color": NAVY, "xtick.color": GRAY, "ytick.color": GRAY,
    "legend.frameon": False, "legend.fontsize": 8, "pdf.fonttype": 42,
})


def grid(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=LIGHT, linewidth=0.65)
    ax.tick_params(axis="y", length=0)
    ax.margins(x=0)


def years(ax, step=1):
    ax.xaxis.set_major_locator(mdates.YearLocator(step))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def save(fig, name):
    fig.savefig(FIGURES / name, bbox_inches="tight", pad_inches=0.055)
    plt.close(fig)


def nfci_history():
    rows = pd.read_csv(
        REPORTS / "model" / "tvtp_ms_ar1_filtered_probabilities.csv", parse_dates=["date"],
    )
    fig, axes = plt.subplots(2, 1, figsize=(6.8, 2.65), sharex=True, layout="constrained")
    for ax in axes:
        grid(ax)
        ax.axvspan(pd.Timestamp(FIRST_TARGET), rows["date"].max(), color=LIGHT, alpha=0.75, zorder=0)
    axes[0].plot(rows["date"], rows["nfci"], color=NAVY, linewidth=0.95)
    axes[0].axhline(0, color=GRAY, linewidth=0.75, linestyle=":")
    axes[0].set_ylabel("Monthly NFCI")
    axes[0].text(0.98, 0.90, "Evaluation", ha="right", transform=axes[0].transAxes, color=GRAY)
    axes[1].plot(rows["date"], rows["prob_stress"], color=TEAL, linewidth=0.95)
    axes[1].set(ylabel="Filtered risk", ylim=(-0.025, 1.06), yticks=[0, 0.5, 1])
    axes[1].yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    years(axes[1], 5)
    save(fig, "01_nfci_history.pdf")


def nfci_forecasts():
    rows = pd.read_csv(REPORTS / "forecasts" / "actual_vs_forecast.csv", parse_dates=["target_month"])
    rows = rows.loc[rows["horizon"].eq(1)].set_index("target_month").loc[:LAST_TARGET]
    calibration = pd.read_csv(REPORTS / "forecasts" / "allocation_calibration.csv")
    fig, axes = plt.subplots(2, 1, figsize=(6.8, 3.05), sharex=True, layout="constrained")
    ax = axes[0]
    ax.fill_between(rows.index, rows["nfci_lower_90"], rows["nfci_upper_90"], color=LIGHT, label="TVTP 90% interval")
    ax.plot(rows.index, rows["actual_nfci"], color=GRAY, linewidth=1.2, label="Observed NFCI")
    ax.plot(rows.index, rows["six_factor_nfci"], color=TEAL, linewidth=1.35, label="Six-factor TVTP")
    ax.set_ylabel("Monthly NFCI")
    ax.legend(loc="upper right", ncols=3)

    ax = axes[1]
    for column, name, color, style in [
        ("six_factor_regime_probability", "Six-factor TVTP", TEAL, "-"),
        ("constant_transition_regime_probability", "Constant transitions", PURPLE, "--"),
    ]:
        ax.plot(rows.index, rows[column], color=color, linestyle=style, linewidth=1.25, label=name)
        ax.axhline(calibration[column].quantile(0.75), color=color, linewidth=0.85, linestyle=":", alpha=0.8)
    ax.set_ylabel("Forecast state risk")
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.legend(loc="upper right", ncols=2)
    for ax in axes:
        grid(ax)
    years(axes[1])
    save(fig, "02_nfci_forecasts.pdf")


def equity_signals():
    volatility = pd.read_csv(ALLOCATION / "garch_search" / "variance_forecasts.csv", parse_dates=["target_month"])
    volatility = volatility.loc[volatility["sample"].eq("evaluation")]
    logit = pd.read_csv(ALLOCATION / "equity_downside" / "forecasts.csv", parse_dates=["target_month"])
    logit = logit.loc[logit["target_month"].le(pd.Timestamp(LAST_TARGET))]
    cutoff = pd.read_csv(ALLOCATION / "equity_downside" / "calibration.csv")["spy_downside_probability"].quantile(0.75)

    fig, axes = plt.subplots(2, 1, figsize=(6.8, 3.10), sharex=True, layout="constrained")
    ax = axes[0]
    plain = volatility.loc[volatility["model"].eq("garch")]
    realized = np.sqrt(252 * plain["realized_holding_variance"] / plain["holding_sessions"])
    ax.plot(plain["target_month"], realized, color=GRAY, alpha=0.75, linewidth=1, label="Realized proxy")
    ax.plot(plain["target_month"], plain["forecast_annualized_volatility"], color=NAVY, linewidth=1.15, label="Plain GARCH")
    extended = volatility.loc[volatility["model"].eq("garch_x")]
    ax.plot(extended["target_month"], extended["forecast_annualized_volatility"], color=TEAL,
            linestyle="--", linewidth=1.2, label="GARCH-X Z1+Z2+Z4")
    ax.set_ylabel("SPY annualized vol.")
    ax.legend(loc="upper left", ncols=3)

    ax = axes[1]
    ax.plot(logit["target_month"], logit["spy_downside_probability"], color=PURPLE, linewidth=1.3, label="Logit with NFCI")
    ax.axhline(cutoff, color=GRAY, linestyle=":", linewidth=1.0, label="Cash threshold")
    events = logit.loc[logit["spy_downside_event"].eq(1)]
    ax.plot(events["target_month"], np.full(len(events), 0.012), linestyle="none", marker="|",
            markersize=8, markeredgewidth=1.25, color=ORANGE, label="SPY loss of 5% or more")
    ax.set(ylabel="SPY loss probability", ylim=(0, None))
    ax.legend(loc="upper left", ncols=3)
    for ax in axes:
        grid(ax)
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    years(axes[1])
    save(fig, "03_equity_signals.pdf")


def garch_daily():
    prices, returns, daily_inputs, inputs, schedule = garch_x.prepare_data()
    historical = schedule.loc[FIRST_CALIBRATION:LAST_CALIBRATION]
    evaluation = schedule.loc[FIRST_TARGET:LAST_TARGET]
    variants = {
        "Validation Sharpe selection": [0, 1, 2, 3, 5],
        "Exploratory Sharpe leader": [1, 3, 4],
    }
    orders = {}
    for name, indices in variants.items():
        columns = [PREDICTOR_COLUMNS[i] for i in indices]

        def predict(periods):
            fit_at = periods["issued_at_month_end"].iloc[0]
            fit = garch_x.fit_garch(returns, daily_inputs[columns], inputs[columns], fit_at)
            return garch_x.forecast_periods(fit, periods).set_index("target_month")

        calibration = predict(historical)["forecast_annualized_volatility"]
        forecasts = pd.concat([predict(periods) for _, periods in evaluation.groupby(evaluation.index.year)])
        orders[name] = make_orders(evaluation, forecasts["forecast_annualized_volatility"], calibration)
    sample = prices.loc[evaluation["execution_date"].iloc[0]:evaluation["outcome_known_at"].iloc[-1]]
    return run_backtest({"SPY": sample}, orders).daily


def spy_paths(sharpe):
    archive = pd.read_csv(ALLOCATION / "daily_portfolio.csv", parse_dates=["date"])
    names = {
        "Buy and hold": "Buy and hold",
        "GARCH": "Plain GARCH",
        "Six-factor TVTP": "Six-factor TVTP",
    }
    base = archive.loc[archive["ticker"].eq("SPY") & archive["strategy"].isin(names)].copy()
    base["strategy"] = base["strategy"].map(names)
    paths = pd.concat([base, garch_daily()], ignore_index=True)
    reference = {
        "Buy and hold": "Buy and hold",
        "Plain GARCH": "Plain GARCH",
        "Six-factor TVTP": "TVTP six factors",
        "Validation Sharpe selection": "GARCH-X Z1+Z2+Z3+Z4+Z6",
        "Exploratory Sharpe leader": "GARCH-X Z2+Z4+Z5",
    }
    fig, axes = plt.subplots(2, 1, figsize=(6.8, 3.10), sharex=True, layout="constrained")
    for (name, color, style) in [
        ("Buy and hold", GRAY, "-"),
        ("Six-factor TVTP", ORANGE, "--"),
        ("Plain GARCH", NAVY, ":"),
        ("Validation Sharpe selection", PURPLE, "-."),
        ("Exploratory Sharpe leader", TEAL, "-"),
    ]:
        marks = paths.loc[paths["strategy"].eq(name)].sort_values("date")
        saved = sharpe.loc[sharpe["strategy"].eq(reference[name]) & sharpe["ticker"].eq("SPY")].iloc[0]
        np.testing.assert_allclose(marks["portfolio_value"].iloc[-1], saved["final_value"], rtol=1e-11)
        np.testing.assert_allclose(marks["drawdown"].min(), saved["max_drawdown"], rtol=1e-11)
        axes[0].plot(marks["date"], marks["portfolio_value"] / 100_000, color=color, linestyle=style,
                     linewidth=1.25, label=name)
        axes[1].plot(marks["date"], marks["drawdown"], color=color, linestyle=style, linewidth=0.95)
    axes[0].set_ylabel("Growth of $1")
    axes[0].legend(loc="upper left", ncols=2, fontsize=7.2)
    axes[1].set_ylabel("Drawdown")
    axes[1].yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    for ax in axes:
        grid(ax)
    axes[1].set_xlim(pd.Timestamp(FIRST_TARGET), paths["date"].max())
    years(axes[1])
    save(fig, "04_spy_wealth_drawdown.pdf")


def risk_return(sharpe):
    roles = [
        ("GARCH-X subsets", sharpe["strategy"].str.startswith("GARCH-X"), TEAL, "o", 14),
        ("Downside logits", sharpe["strategy"].str.startswith("Logit"), PURPLE, "o", 14),
        ("Plain GARCH", sharpe["strategy"].eq("Plain GARCH"), NAVY, "s", 32),
        ("NFCI switching rules", sharpe["strategy"].str.startswith("TVTP") |
         sharpe["strategy"].eq("Constant transitions"), ORANGE, "D", 24),
        ("Passive portfolios", sharpe["strategy"].isin(["Buy and hold", "Fixed 60/40"]), GRAY, "X", 32),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(6.8, 2.7), sharey=True)
    for ticker, ax in zip(("SPY", "QQQ", "AAPL"), axes):
        for _, mask, color, marker, size in roles:
            rows = sharpe.loc[sharpe["ticker"].eq(ticker) & mask]
            ax.scatter(rows["annualized_volatility"], rows["annualized_mean_excess"], s=size,
                       color=color, marker=marker, alpha=0.58 if marker == "o" else 0.96,
                       edgecolors="none", zorder=3 if marker != "o" else 2)
        winners = sharpe.loc[sharpe["ticker"].eq(ticker) & sharpe["sharpe_rank"].eq(1)]
        ax.scatter(winners["annualized_volatility"], winners["annualized_mean_excess"],
                   facecolors="none", edgecolors=NAVY, s=63, linewidths=0.9, zorder=4)
        ax.set(title=ticker, xlim=(0.04, 0.305), ylim=(-0.02, 0.25), xticks=[0.10, 0.20, 0.30])
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        grid(ax)
    axes[0].set_ylabel("Annualized mean net return")
    axes[0].yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axes[1].set_xlabel("Annualized volatility")
    handles = [Line2D([], [], marker=marker, markersize=5.2, color=color, linestyle="none", label=name)
               for name, _, color, marker, _ in roles]
    fig.legend(handles=handles, loc="upper center", ncol=3, columnspacing=1.5, bbox_to_anchor=(0.52, 1.015))
    fig.subplots_adjust(left=0.112, right=0.98, top=0.72, bottom=0.18, wspace=0.17)
    save(fig, "05_risk_return.pdf")


def main():
    FIGURES.mkdir(exist_ok=True)
    sharpe = pd.read_csv(ALLOCATION / "sharpe" / "sharpe_ratios.csv")
    sharpe = sharpe.loc[sharpe["sample"].eq("evaluation") & sharpe["risk_free_annual"].eq(0)]
    nfci_history()
    nfci_forecasts()
    equity_signals()
    spy_paths(sharpe)
    risk_return(sharpe)
    print(f"Saved five figures to {FIGURES.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
