"""Price inputs and exchange dates used in the project's allocation experiments."""

from pathlib import Path

import exchange_calendars as xcals
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / "data" / "raw" / "market"
FIRST_CALIBRATION = "2017-07-01"
LAST_CALIBRATION = "2020-06-01"
FIRST_TARGET = "2021-01-01"
LAST_TARGET = "2026-11-01"


def monthly_schedule(first_month, last_month):
    """Return month-end decisions and common sessions through the terminal open."""
    months = pd.period_range(first_month, last_month, freq="M").to_timestamp()
    if months.empty:
        raise ValueError("The last month must be on or after the first month.")

    next_month = months[-1] + pd.offsets.MonthBegin()
    calendar = xcals.get_calendar(
        "XNYS", start=months[0] - pd.DateOffset(days=14), end=next_month + pd.DateOffset(days=14),
    )
    executions = [calendar.date_to_session(month, direction="next") for month in months]
    terminal = calendar.date_to_session(next_month, direction="next")
    if calendar.session_open(terminal) > pd.Timestamp.now(tz="UTC"):
        raise ValueError("Select holding periods whose ending market open has already occurred.")

    schedule = pd.DataFrame({
        "issued_at_month_end": months - pd.DateOffset(days=1),
        "execution_date": executions,
    }, index=months.rename("target_month"))
    return schedule, calendar.sessions_in_range(executions[0], terminal)


def check_opens(prices, instrument, sessions):
    if prices.index.hasnans or not prices.index.is_unique:
        raise ValueError(f"{instrument} prices must have distinct, valid session dates.")
    prices = prices.reindex(sessions)
    invalid = prices.index[~(np.isfinite(prices) & prices.gt(0))]
    if len(invalid):
        raise ValueError(
            f"{instrument} lacks a valid adjusted open on {len(invalid)} expected sessions "
            f"(first gap {invalid[0]:%Y-%m-%d}). Check the data or select a shorter common window."
        )
    return prices.rename(instrument)


def read_cached_opens(path):
    return pd.read_csv(path, parse_dates=["date"]).set_index("date")["adjusted_open"]


def load_adjusted_opens(ticker, sessions, *, directory=MARKET, download=False):
    """Use cached prices or fetch missing history from Yahoo Finance."""
    path = directory / f"{ticker}.csv"
    cached = read_cached_opens(path) if path.exists() else None
    if cached is not None and (not download or sessions.isin(cached.index).all()):
        return check_opens(cached, ticker, sessions)
    if not download:
        raise FileNotFoundError(f"Supply daily adjusted opens in {path} or enable downloads.")

    import yfinance as yf

    directory.mkdir(parents=True, exist_ok=True)
    yf.set_tz_cache_location(str(directory / ".yfinance"))
    raw = yf.Ticker(ticker).history(
        start=sessions[0].strftime("%Y-%m-%d"),
        end=(sessions[-1] + pd.DateOffset(days=1)).strftime("%Y-%m-%d"),
        interval="1d", auto_adjust=True, actions=False,
    )["Open"]
    raw.index = raw.index.tz_localize(None)
    prices = check_opens(raw, ticker, sessions)
    if cached is not None:
        raw = raw.combine_first(cached)
    raw.rename("adjusted_open").to_csv(path, index_label="date", date_format="%Y-%m-%d")
    return prices


def load_spy_opens():
    history = pd.read_csv(MARKET / "SPY_history.csv", parse_dates=["Date"]).set_index("Date")
    cached = read_cached_opens(MARKET / "SPY.csv")
    adjusted = history["Open"] * (history["Adj Close"] / history["Close"])
    for prices in (adjusted, cached):
        if (prices.index.hasnans or not prices.index.is_unique
                or not (np.isfinite(prices) & prices.gt(0)).all()):
            raise ValueError("SPY prices must have unique dates and finite positive adjusted opens.")

    # Rescale historical prices to the cache at the first common open.
    bridge = pd.Timestamp("2021-01-04")
    if bridge not in adjusted.index or bridge not in cached.index:
        raise ValueError("Both SPY price sources must cover the January 4, 2021 splice.")
    scale = cached.at[bridge] / adjusted.at[bridge]
    return pd.concat([adjusted.loc[adjusted.index < bridge] * scale, cached.loc[bridge:]]).sort_index()


def spy_market_sessions(prices):
    last_month = pd.Timestamp(LAST_TARGET) + pd.offsets.MonthBegin()
    calendar = xcals.get_calendar("XNYS", start="1993-01-29", end=last_month + pd.DateOffset(days=7))
    terminal = calendar.date_to_session(last_month, direction="next")
    sessions = calendar.sessions_in_range("1993-01-29", terminal)
    return check_opens(prices, "SPY", sessions), sessions
