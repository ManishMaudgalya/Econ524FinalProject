"""Simulate long-only stock/cash portfolios from dated target weights."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


EXECUTION_FIELDS = (
    "action", "stock_trade_dollars", "trading_cost", "turnover",
    "value_before_trade", "stock_value_after_trade", "cash_after_trade",
)


@dataclass(frozen=True)
class BacktestResult:
    summary: pd.DataFrame
    trades: pd.DataFrame
    daily: pd.DataFrame

    def write(self, directory):
        """Write the performance summary, order ledger and daily marks."""
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.summary.to_csv(directory / "performance_summary.csv")
        self.trades.to_csv(directory / "rebalance_ledger.csv", index=False, date_format="%Y-%m-%d")
        self.daily.to_csv(directory / "daily_portfolio.csv", index=False, date_format="%Y-%m-%d")


def calibrate_threshold(scores, percentile, first_issue):
    """Calculate a cutoff using only historical dated scores."""
    if (scores.empty or not isinstance(scores.index, pd.DatetimeIndex)
            or scores.index.hasnans or not scores.index.is_unique
            or scores.index.max() >= first_issue):
        raise ValueError("Calibration requires distinct dates before the first issue.")
    if not 0 < percentile < 1 or not np.isfinite(scores).all():
        raise ValueError("Calibration scores must be finite and the percentile must be between zero and one.")
    return float(scores.quantile(percentile))


def threshold_targets(schedule, scores, cutoff, *, high_score_is_risk=True,
                      risk_on_weight=1.0, risk_off_weight=0.0, score_name="model_score"):
    """Translate a finite score series to weights using an inclusive risk-off cutoff.

    Schedules and scores share the same observation labels. The schedule carries
    execution_date and any metadata to forward to the ledger.
    """
    if not schedule.index.is_unique or not scores.index.is_unique:
        raise ValueError("Score and schedule indices must be unique.")
    aligned = scores.reindex(schedule.index)
    if not np.isfinite(aligned).all() or not np.isfinite(cutoff):
        raise ValueError("Provide a finite cutoff and one finite score per scheduled decision.")
    risk_off = aligned.ge(cutoff) if high_score_is_risk else aligned.le(cutoff)
    return schedule.assign(
        **{score_name: aligned},
        stress_threshold=cutoff,
        target_stock_weight=np.where(risk_off, risk_off_weight, risk_on_weight),
    )


def validate_prices(prices):
    index = prices.index
    if (not isinstance(index, pd.DatetimeIndex) or index.hasnans or not index.is_unique
            or not index.is_monotonic_increasing or len(index) < 2
            or not (np.isfinite(prices) & prices.gt(0)).all()):
        raise ValueError("Provide at least two positive finite prices with unique, increasing dates.")


def validate_orders(orders, dates):
    required = {"execution_date", "target_stock_weight"}
    if not isinstance(orders, pd.DataFrame) or not required.issubset(orders.columns):
        raise ValueError("Orders need execution_date and target_stock_weight columns.")
    if not orders.columns.is_unique or set(orders.columns) & {*EXECUTION_FIELDS, "ticker", "strategy"}:
        raise ValueError("Order metadata must have unique names distinct from generated ledger fields.")
    executions = orders["execution_date"]
    if (executions.isna().any() or not executions.is_unique
            or not executions.isin(dates[:-1]).all()):
        raise ValueError("Execution dates must be distinct price dates before the terminal mark.")
    weights = orders["target_stock_weight"]
    if not weights.between(0, 1).all():
        raise ValueError("Stock targets must be finite weights between zero and one.")


def simulate(open_returns, targets, starting_capital, cost_bps):
    stock_value, cash = 0.0, starting_capital
    fee_rate = cost_bps / 10_000
    daily_rows, trade_rows = [], []
    orders = targets.set_index("execution_date")

    for date, stock_return in open_returns.items():
        stock_value *= 1 + stock_return
        before = stock_value + cash

        if date in orders.index:
            order = orders.loc[date]
            weight = order["target_stock_weight"]
            desired_trade = weight * before - stock_value
            if abs(desired_trade) <= 1e-12 * before:
                desired_trade = 0.0
            # Solve stock_value + trade = weight * (before - fee_rate * abs(trade)).
            trade = desired_trade / (1 + weight * fee_rate * np.sign(desired_trade))
            fee = fee_rate * abs(trade)
            stock_value += trade
            cash -= trade + fee
            if weight == 1.0:
                cash = 0.0  # Remove rounding noise from a full purchase.
            trade_rows.append({
                "execution_date": date,
                **order.to_dict(),
                "action": "BUY" if trade > 0 else "SELL" if trade < 0 else "HOLD",
                "stock_trade_dollars": trade,
                "trading_cost": fee,
                "turnover": abs(trade) / before,
                "value_before_trade": before,
                "stock_value_after_trade": stock_value,
                "cash_after_trade": cash,
            })

        value = stock_value + cash
        daily_rows.append({"date": date, "portfolio_value": value, "stock_weight": stock_value / value})

    marks = pd.DataFrame(daily_rows)
    marks["drawdown"] = marks["portfolio_value"] / marks["portfolio_value"].cummax().clip(lower=starting_capital) - 1
    ledger_columns = ["execution_date", *orders.columns, *EXECUTION_FIELDS]
    return marks, pd.DataFrame(trade_rows, columns=ledger_columns)


def net_open_returns(values, starting_capital):
    """Compute session returns from one or more paths with time along axis zero."""
    daily_returns = values[1:] / values[:-1] - 1
    # Include the opening entry fee in the first actual holding interval.
    daily_returns[0] = values[1] / starting_capital - 1
    return daily_returns


def summarize(marks, ledger, starting_capital, periods_per_year):
    values = marks["portfolio_value"].to_numpy()
    years = (marks["date"].iloc[-1] - marks["date"].iloc[0]) / pd.Timedelta(days=365.25)
    daily_returns = net_open_returns(values, starting_capital)
    return {
        "final_value": values[-1],
        "total_return": values[-1] / starting_capital - 1,
        "cagr": (values[-1] / starting_capital) ** (1 / years) - 1,
        "annualized_volatility": (
            daily_returns.std(ddof=1) * np.sqrt(periods_per_year) if len(daily_returns) > 1 else np.nan
        ),
        "max_drawdown": marks["drawdown"].min(),
        "mean_stock_weight": marks["stock_weight"].iloc[:-1].mean(),
        "annualized_turnover": ledger["turnover"].sum() / years,
        "trading_cost": ledger["trading_cost"].sum(),
        "buys": ledger["action"].eq("BUY").sum(),
        "sells": ledger["action"].eq("SELL").sum(),
    }


def run_backtest(prices_by_ticker, strategies, *, starting_capital=100_000.0,
                 cost_bps=5.0, periods_per_year=252):
    """Run independent stock/cash portfolios on a common price calendar.

    Each strategy supplies a target DataFrame for all tickers or a mapping of
    ticker to target DataFrame. Required columns are execution_date and
    target_stock_weight. Any other columns are preserved in the trade ledger.
    Positions drift between the supplied execution dates. The final price is a
    valuation mark. The engine accepts forecasts through threshold_targets or
    any rule that produces weights, including partial allocations.
    """
    if not prices_by_ticker or not strategies:
        raise ValueError("Provide at least one ticker and one strategy.")
    if (not np.isfinite(starting_capital) or starting_capital <= 0
            or not 0 <= cost_bps < 10_000
            or not np.isfinite(periods_per_year) or periods_per_year <= 0):
        raise ValueError("Check the starting capital, trading cost and periods per year.")
    reference = next(iter(prices_by_ticker.values())).index
    for prices in prices_by_ticker.values():
        validate_prices(prices)
        if not prices.index.equals(reference):
            raise ValueError("All tickers must share the same price dates.")
    for targets in strategies.values():
        if isinstance(targets, Mapping):
            if targets.keys() != prices_by_ticker.keys():
                raise ValueError("A ticker-specific strategy requires a target schedule for every ticker.")
            for orders in targets.values():
                validate_orders(orders, reference)
        else:
            validate_orders(targets, reference)

    daily_frames, trade_frames, summary_rows = [], [], []
    for ticker, prices in prices_by_ticker.items():
        open_returns = prices.pct_change(fill_method=None).fillna(0.0)
        for strategy, targets in strategies.items():
            orders = targets[ticker] if isinstance(targets, Mapping) else targets
            marks, ledger = simulate(open_returns, orders, starting_capital, cost_bps)
            summary_rows.append({
                "ticker": ticker, "strategy": strategy,
                **summarize(marks, ledger, starting_capital, periods_per_year),
            })
            if not ledger.empty:
                trade_frames.append(ledger.assign(ticker=ticker, strategy=strategy))
            daily_frames.append(marks.assign(ticker=ticker, strategy=strategy))

    summary = pd.DataFrame(summary_rows).set_index(["ticker", "strategy"])
    trades = (
        pd.concat(trade_frames, ignore_index=True) if trade_frames else
        pd.DataFrame(columns=["execution_date", "target_stock_weight", *EXECUTION_FIELDS, "ticker", "strategy"])
    )
    daily = pd.concat(daily_frames, ignore_index=True)
    daily = daily[["date", "portfolio_value", "stock_weight", "ticker", "strategy", "drawdown"]]
    return BacktestResult(summary, trades, daily)
