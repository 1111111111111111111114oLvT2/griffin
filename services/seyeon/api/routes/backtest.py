from fastapi import APIRouter, HTTPException, Depends
from ..models.backtest import BacktestConfig
from ..models.crypto import BacktestRequest, CryptoParams
from ..infra.crypto_client import CryptoClient
from ..infra import settings
from ..services.trading import settings as trading_settings
from ..services.trading.backtest_service import run_backtest
import pandas as pd
import logging
from typing import Dict, Any

from ..infra.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()

# Initialize crypto client
crypto_client = CryptoClient(settings.GRIFFIN_GATEWAY_URL)

# Minimum number of days needed for a valid backtest
MIN_BACKTEST_DAYS = trading_settings.DEFAULT_MA_WINDOW * 3  # Ensure we have enough data for MA calculation

@router.post("/backtest")
def run_backtest_endpoint(config: BacktestRequest) -> Dict[str, Any]:
    """
    Run a backtest of the trading strategy with the provided configuration.

    Args:
        config: The backtest configuration parameters with crypto symbol and period

    Returns:
        dict: The backtest results including final value, returns, and trade history

    Raises:
        HTTPException: If there's an error during the backtest process
    """
    try:
        logger.info(f"Starting backtest with config: {config}")

        # Make sure we have enough days of data
        days_to_fetch = max(config.days, MIN_BACKTEST_DAYS)

        # Check if date range is in the future
        if config.start_date and config.end_date:
            try:
                start = pd.to_datetime(config.start_date)
                end = pd.to_datetime(config.end_date)
                current_date = pd.Timestamp.now()

                if end > current_date:
                    raise ValueError(f"End date {config.end_date} is in the future")

                days_in_range = (end - start).days

                if days_in_range < 0:
                    raise ValueError(f"Start date {config.start_date} is after end date {config.end_date}")

                days_to_fetch = max(days_to_fetch, days_in_range + 30)  # Add buffer days

                logger.info(f"Date range: {config.start_date} to {config.end_date} ({days_in_range} days)")
            except Exception as e:
                logger.warning(f"Error calculating date range: {str(e)}")

        logger.info(f"Will fetch {days_to_fetch} days of data for {config.symbol}")

        # Use the trading service to run the backtest
        results = run_backtest(
            crypto_client=crypto_client,
            symbol=config.symbol,
            currency=config.currency,
            days=days_to_fetch,
            initial_capital=config.initial_capital,
            ma_window=config.ma_window,
            buy_threshold=config.buy_threshold,
            sell_threshold=config.sell_threshold,
            backtest_period=config.backtest_period,
            start_date=config.start_date,
            end_date=config.end_date
        )

        if "error" in results:
            raise ValueError(results["error"])

        if "warning" in results:
            # Include the warning in the response but don't fail the request
            logger.warning(f"Backtest warning for {config.symbol}: {results['warning']}")
            # Remove warning from results after logging it
            results["message"] = results.pop("warning")

        # Add data source info
        results["data_source"] = {
            "provider": "CryptoCompare",
            "symbol": config.symbol,
            "currency": config.currency,
            "request_timestamp": pd.Timestamp.now().isoformat()
        }

        # Add a summary to the results
        trade_count = len(results.get('trades', []))
        results["summary"] = {
            "initial_capital": config.initial_capital,
            "final_capital": results['final_value'],
            "profit": results['final_value'] - config.initial_capital,
            "return_percent": results['return_percent'],
            "trade_count": trade_count,
            "date_range": f"{config.start_date or results['date_range']['start']} to {config.end_date or results['date_range']['end']}"
        }

        logger.info(f"Backtest completed for {config.symbol}. Final value: {results['final_value']}, Return: {results['return_percent']}%, Trades: {trade_count}")
        return results

    except ValueError as ve:
        logger.error(f"Validation error in backtest: {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error running backtest: {str(e)}", exc_info=True)
        # Add more context to the error message
        error_detail = f"Error running backtest: {str(e)}. "

        # Check for common errors and provide helpful messages
        if "index out of range" in str(e):
            error_detail += "This may be caused by insufficient data for the specified date range."
        elif "not in index" in str(e):
            error_detail += "This may be caused by an invalid date range or missing data."
        elif "empty data" in str(e).lower() or "no data" in str(e).lower():
            error_detail += f"No price data found for {config.symbol} in the specified date range."
        elif "out of bounds" in str(e).lower():
            error_detail += "The date range is outside the available data range."
        elif "cannot convert" in str(e).lower() and "datetime" in str(e).lower():
            error_detail += "Invalid date format. Please use YYYY-MM-DD format."

        # Get available date range to help user
        try:
            # Try using a longer historical period to better represent available data
            available_data = crypto_client.fetch_historical_timespan(
                crypto_symbol=config.symbol,
                start_date=(pd.Timestamp.now() - pd.Timedelta(days=3650)).strftime('%Y-%m-%d'),  # Look back up to 10 years
                end_date=pd.Timestamp.now().strftime('%Y-%m-%d'),
                currency=config.currency
            )

            # Fall back to regular method if timespan fetch fails
            if available_data is None:
                available_data = crypto_client.get_crypto_data(
                    crypto_symbol=config.symbol,
                    days=2000,  # Try to get maximum data
                    currency=config.currency
                )

            if available_data is not None and not available_data.empty:
                available_data['datetime'] = pd.to_datetime(available_data['datetime'])
                min_date = available_data['datetime'].min().strftime("%Y-%m-%d")
                max_date = available_data['datetime'].max().strftime("%Y-%m-%d")

                error_detail += f" Available data range: {min_date} to {max_date}."

                # Add a helpful suggestion if the requested date is outside the available range
                if config.start_date and config.end_date:
                    requested_start = pd.to_datetime(config.start_date)
                    requested_end = pd.to_datetime(config.end_date)
                    available_start = available_data['datetime'].min()
                    available_end = available_data['datetime'].max()

                    if requested_start < available_start:
                        error_detail += f" Your start date {config.start_date} is before our earliest available data."

                    if requested_end > available_end:
                        error_detail += f" Your end date {config.end_date} is after our latest available data."

                    # Suggest a valid date range
                    error_detail += f" Try using a date range within the available data period."
        except Exception:
            pass  # Ignore errors in fetching available dates

        raise HTTPException(status_code=500, detail=error_detail)
