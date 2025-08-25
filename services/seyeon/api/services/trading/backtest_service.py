"""
Backtest service for trading strategies.

This module provides functionality for backtesting trading strategies
using historical cryptocurrency data.
"""

import pandas as pd
import logging
from typing import Dict, Any, Optional, List

from ...core.backtest import backtest_strategy
from ...infra.crypto_client import CryptoClient
from ...infra.logger import get_logger
from . import settings
from .enhanced_signals import process_historical_data, run_enhanced_backtest, get_enhanced_current_signal

# Configure logger
logger = get_logger(__name__)


def run_backtest(
    crypto_client: CryptoClient,
    symbol: str,
    currency: str,
    days: int,
    initial_capital: float = settings.DEFAULT_INITIAL_CAPITAL,
    ma_window: int = settings.DEFAULT_MA_WINDOW,
    buy_threshold: float = settings.DEFAULT_BUY_THRESHOLD,
    sell_threshold: float = settings.DEFAULT_SELL_THRESHOLD,
    backtest_period: int = settings.DEFAULT_BACKTEST_PERIOD,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run a backtest of the trading strategy with the provided configuration.

    Args:
        crypto_client: Client for fetching cryptocurrency data
        symbol: Cryptocurrency symbol (e.g., 'BTC', 'ETH', 'SOL')
        currency: Currency for price data (e.g., 'USD')
        days: Number of days of historical data to fetch
        initial_capital: Starting capital for the backtest
        ma_window: Moving average window size
        buy_threshold: Buy threshold as percentage of MA
        sell_threshold: Sell threshold as percentage of buy price
        backtest_period: Period to backtest in days
        start_date: Optional start date for backtesting (format: YYYY-MM-DD)
        end_date: Optional end date for backtesting (format: YYYY-MM-DD)

    Returns:
        Dict with backtest results including final value, returns, and trade history
    """
    logger.info(f"Starting backtest for {symbol} with MA window {ma_window}, buy threshold {buy_threshold}, sell threshold {sell_threshold}")

    # Calculate how many days of data we need to fetch
    # We need to fetch more days than the specified period to ensure we have enough data
    # This is especially important when using date filters
    fetch_days = max(days, 730)  # Fetch at least 2 years or specified days

    # Check if we need specific date filtering
    if start_date and end_date:
        try:
            start = pd.to_datetime(start_date)
            end = pd.to_datetime(end_date)
            date_range_days = (end - start).days + 30  # Add buffer
            fetch_days = max(fetch_days, date_range_days)

            # Use the specialized timespan fetching method for date ranges
            logger.info(f"Using historical timespan fetching for date range: {start_date} to {end_date}")
            df = crypto_client.fetch_historical_timespan(
                crypto_symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                currency=currency
            )
        except Exception as e:
            logger.warning(f"Error with date range fetching: {str(e)}")
            df = None
    else:
        # Standard fetching without specific date range
        logger.info(f"Fetching {fetch_days} days of {symbol} data for backtest")
        df = crypto_client.get_crypto_data(
            crypto_symbol=symbol,
            days=fetch_days,
            currency=currency
        )

    if df is None or df.empty:
        logger.error(f"Could not retrieve price data for {symbol}")
        return {"error": f"Could not retrieve price data for {symbol}"}

    # Convert dates for proper filtering
    df['datetime'] = pd.to_datetime(df['datetime'])
    logger.info(f"Retrieved {len(df)} days of {symbol} data for backtest from {df['datetime'].min().date()} to {df['datetime'].max().date()}")

    # Verify we have data for the requested date range
    if start_date and end_date:
        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        filtered_df = df[(df['datetime'] >= start) & (df['datetime'] <= end)]
        if filtered_df.empty:
            logger.error(f"No data found for {symbol} between {start_date} and {end_date}")
            return {
                "error": f"No data found for {symbol} between {start_date} and {end_date}. Available date range: {df['datetime'].min().date()} to {df['datetime'].max().date()}"
            }
        logger.info(f"Filtered to {len(filtered_df)} days of data between {start_date} and {end_date}")

    # Make sure we have sufficient data before proceeding
    if len(df) < 50:
        logger.error(f"Insufficient data for {symbol}. Need at least 50 days, but only have {len(df)}.")
        return {
            "error": f"Insufficient data for {symbol}. Need at least 50 days for technical indicators, but only have {len(df)}."
        }

    # Run the enhanced backtest strategy with multiple indicators
    try:
        # Filter data - simple approach
        filtered_df = df.copy()

        # Apply date filters if specified
        if start_date and end_date:
            filtered_df['datetime'] = pd.to_datetime(filtered_df['datetime'])
            filtered_df = filtered_df[(filtered_df['datetime'] >= pd.to_datetime(start_date)) &
                                     (filtered_df['datetime'] <= pd.to_datetime(end_date))].copy()
            logger.info(f"Filtered to {len(filtered_df)} days of data between {start_date} and {end_date}")
        # Otherwise use last N days
        elif len(filtered_df) > backtest_period:
            filtered_df = filtered_df.tail(backtest_period).copy()
            logger.info(f"Using last {backtest_period} days for backtest")

        # Make sure we have enough data
        if len(filtered_df) < 50:
            return {
                'error': f"Insufficient data for backtest. Need at least 50 days, got {len(filtered_df)}."
            }

        # Run backtest with improved strategy
        results = run_enhanced_backtest(
            filtered_df,
            initial_capital=initial_capital,
            buy_threshold=buy_threshold,
            sell_threshold=sell_threshold
        )
        logger.info("Running backtest with Fibonacci levels and enhanced signals")
    except Exception as e:
        logger.warning(f"Enhanced backtest failed: {str(e)}. Falling back to simple strategy.")
        # Fall back to simple strategy if enhanced one fails
        results = backtest_strategy(
            df,
            initial_capital=initial_capital,
            ma_window=ma_window,
            buy_threshold=buy_threshold,
            sell_threshold=sell_threshold,
            backtest_period=backtest_period,
            start_date=start_date,
            end_date=end_date,
        )

    # Add crypto information to results
    results["symbol"] = symbol
    results["currency"] = currency
    results["data_points"] = len(df)
    results["date_range"] = {
        "start": df['datetime'].min().strftime("%Y-%m-%d"),
        "end": df['datetime'].max().strftime("%Y-%m-%d")
    }
    results["settings"] = {
        "initial_capital": initial_capital,
        "ma_window": ma_window,
        "buy_threshold": buy_threshold,
        "sell_threshold": sell_threshold,
        "backtest_period": backtest_period,
        "strategy_type": "enhanced_fibonacci"
    }

    # Check if there was a warning in the backtest
    if "warning" in results:
        logger.warning(f"Backtest warning: {results['warning']}")

    # Count number of trades
    trade_count = len(results.get('trades', []))
    profit_pct = results.get('return_percent', 0)

    logger.info(f"Backtest completed for {symbol}. Final value: {results['final_value']}, Return: {profit_pct:.2f}%, Trades: {trade_count}")
    return results


def analyze_strategy_performance(
    crypto_client: CryptoClient,
    symbol: str,
    currency: str,
    days: int = 365,
    ma_window_range: List[int] = [5, 7, 10, 14, 20],
    buy_threshold_range: List[float] = [0.85, 0.9, 0.95],
    sell_threshold_range: List[float] = [1.1, 1.2, 1.3]
) -> Dict[str, Any]:
    """
    Analyze performance of different strategy parameter combinations.

    Args:
        crypto_client: Client for fetching cryptocurrency data
        symbol: Cryptocurrency symbol (e.g., 'BTC', 'ETH', 'SOL')
        currency: Currency for price data (e.g., 'USD')
        days: Number of days of historical data to fetch
        ma_window_range: List of moving average window sizes to test
        buy_threshold_range: List of buy thresholds to test
        sell_threshold_range: List of sell thresholds to test

    Returns:
        Dict with results of all strategy combinations
    """
    logger.info(f"Analyzing strategy performance for {symbol}")

    # Fetch more data to ensure we have enough for analysis
    fetch_days = max(days, 730)  # Fetch at least 2 years

    # Fetch the crypto data using the historical timespan method
    # This ensures we get as much data as possible
    df = crypto_client.fetch_historical_timespan(
        crypto_symbol=symbol,
        start_date=(pd.Timestamp.now() - pd.Timedelta(days=fetch_days)).strftime('%Y-%m-%d'),
        end_date=pd.Timestamp.now().strftime('%Y-%m-%d'),
        currency=currency
    )

    # Fall back to regular method if timespan fetch fails
    if df is None:
        df = crypto_client.get_crypto_data(
            crypto_symbol=symbol,
            days=fetch_days,
            currency=currency
        )

    if df is None or df.empty:
        logger.error(f"Could not retrieve price data for {symbol}")
        return {"error": f"Could not retrieve price data for {symbol}"}

    # Convert dates for proper filtering
    df['datetime'] = pd.to_datetime(df['datetime'])
    logger.info(f"Retrieved {len(df)} days of {symbol} data from {df['datetime'].min().date()} to {df['datetime'].max().date()}")

    results = []
    best_return = -float('inf')
    best_strategy = None

    # Test all combinations
    for ma_window in ma_window_range:
        for buy_threshold in buy_threshold_range:
            for sell_threshold in sell_threshold_range:
                try:
                    try:
                        # Simple filter for strategy analysis
                        filtered_df = df.tail(settings.DEFAULT_BACKTEST_PERIOD).copy() if len(df) > settings.DEFAULT_BACKTEST_PERIOD else df.copy()

                        if len(filtered_df) < 50:
                            continue  # Skip if not enough data

                        # Try enhanced strategy first
                        backtest_result = run_enhanced_backtest(
                            filtered_df,
                            initial_capital=settings.DEFAULT_INITIAL_CAPITAL,
                            buy_threshold=buy_threshold,
                            sell_threshold=sell_threshold
                        )
                    except Exception:
                        # Fall back to simple strategy
                        backtest_result = backtest_strategy(
                            df.copy(),
                            initial_capital=settings.DEFAULT_INITIAL_CAPITAL,
                            ma_window=ma_window,
                            buy_threshold=buy_threshold,
                            sell_threshold=sell_threshold
                        )

                    # Skip combinations that produce warnings
                    if "warning" in backtest_result:
                        logger.debug(f"Skipping strategy combination due to warning: {backtest_result['warning']}")
                        continue
                except Exception as e:
                    logger.error(f"Error in strategy combination: {str(e)}")
                    continue

                strategy_result = {
                    "ma_window": ma_window,
                    "buy_threshold": buy_threshold,
                    "sell_threshold": sell_threshold,
                    "return_percent": backtest_result["return_percent"],
                    "final_value": backtest_result["final_value"],
                    "num_trades": len(backtest_result["trades"])
                }

                results.append(strategy_result)

                # Track best strategy
                if backtest_result["return_percent"] > best_return:
                    best_return = backtest_result["return_percent"]
                    best_strategy = strategy_result.copy()

    # Sort results by return percentage (descending)
    sorted_results = sorted(results, key=lambda x: x["return_percent"], reverse=True)

    return {
        "symbol": symbol,
        "currency": currency,
        "data_points": len(df),
        "best_strategy": best_strategy,
        "all_results": sorted_results[:10]  # Return top 10 strategies
    }
