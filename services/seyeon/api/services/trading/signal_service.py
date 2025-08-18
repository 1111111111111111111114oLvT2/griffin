"""
Trading signal service.

This module provides functions to generate trading signals based on
cryptocurrency data and strategy parameters.
Enhanced with Fibonacci retracement and multiple technical indicators
for more profitable swing trading.
"""

from typing import Dict, Any, Optional
import pandas as pd

from ...core.signal import get_buy_signal, get_sell_signal
from ...infra.crypto_client import CryptoClient
from ...infra.logger import get_logger
from . import settings
from .enhanced_signals import process_historical_data, get_enhanced_current_signal, run_enhanced_backtest

# Configure logger
logger = get_logger(__name__)

def get_current_signal(
    current_price: float,
    ma_value: float,
    buy_threshold: float,
    buy_price: Optional[float],
    sell_threshold: float
) -> str:
    """
    Get the current trading signal based on strategy parameters.

    Args:
        current_price: Current asset price
        ma_value: Moving average value
        buy_threshold: Buy threshold as a percentage of MA
        buy_price: Current position buy price if holding
        sell_threshold: Sell threshold as a percentage of buy price

    Returns:
        str: Trading signal (BUY, SELL, or HOLD)
    """
    if buy_price is None and get_buy_signal(current_price, ma_value, buy_threshold):
        return "BUY"
    elif buy_price is not None and get_sell_signal(current_price, buy_price, sell_threshold):
        return "SELL"
    else:
        return "HOLD"

def get_signal_with_market_data(
    crypto_client: CryptoClient,
    symbol: str,
    currency: str,
    days: int = settings.DEFAULT_MA_WINDOW,
    ma_window: int = settings.DEFAULT_MA_WINDOW,
    buy_threshold: float = settings.DEFAULT_BUY_THRESHOLD,
    sell_threshold: float = settings.DEFAULT_SELL_THRESHOLD,
    buy_price: Optional[float] = None,
    use_enhanced: bool = True
) -> Dict[str, Any]:
    """
    Get a trading signal using real-time market data.

    Args:
        crypto_client: Cryptocurrency data client
        symbol: Cryptocurrency symbol (e.g., BTC, ETH)
        currency: Base currency (e.g., USD)
        days: Number of days of historical data to fetch
        ma_window: Moving average window size
        buy_threshold: Buy threshold as a percentage of MA
        sell_threshold: Sell threshold as a percentage of buy price
        buy_price: Current position buy price if holding
        use_enhanced: Whether to use enhanced signals with multiple indicators

    Returns:
        dict: Signal information with current price, moving average and strategy details
    """
    # Get the crypto data
    # We need at least 200 days for enhanced indicators (e.g., 200-day SMA)
    fetch_days = max(days, 200) if use_enhanced else days

    df = crypto_client.get_crypto_data(
        crypto_symbol=symbol,
        days=fetch_days,
        currency=currency
    )

    if df is None:
        logger.error(f"Could not retrieve price data for {symbol}")
        return {"error": f"Could not retrieve price data for {symbol}"}

    df['datetime'] = pd.to_datetime(df['datetime'])
    df = df.sort_values('datetime', ascending=False).reset_index(drop=True)

    if len(df) < ma_window:
        logger.error(f"Not enough data points for MA calculation. Need at least {ma_window} days.")
        return {"error": f"Not enough data points for MA calculation. Need at least {ma_window} days."}

    # Get the most recent price
    current_price = df.iloc[0]['price']

    if use_enhanced:
        try:
            # Try to use enhanced signals with multiple indicators
            logger.info(f"Using enhanced signals for {symbol}")

            # Sort dataframe chronologically for indicator calculations
            df_sorted = df.sort_values('datetime').reset_index(drop=True)

            # Get enhanced signal
            result = get_enhanced_current_signal(
                df_sorted,
                buy_threshold=buy_threshold,
                sell_threshold=sell_threshold,
                buy_price=buy_price
            )

            # Add additional information
            result["symbol"] = symbol
            result["currency"] = currency
            result["timestamp"] = df.iloc[0]['datetime']
            result["strategy"] = {
                "type": "enhanced_fibonacci",
                "buy_threshold": buy_threshold,
                "sell_threshold": sell_threshold
            }

            return result
        except Exception as e:
            logger.warning(f"Enhanced signal calculation failed: {str(e)}. Falling back to simple strategy.")
            # If enhanced signal fails, fall back to simple strategy

    # Calculate the MA using the window
    recent_prices = df.iloc[:ma_window]['price'].values
    ma_value = recent_prices.mean()

    # Get the signal using simple strategy
    signal = get_current_signal(
        current_price=current_price,
        ma_value=ma_value,
        buy_threshold=buy_threshold,
        buy_price=buy_price,
        sell_threshold=sell_threshold,
    )

    return {
        "symbol": symbol,
        "currency": currency,
        "current_price": current_price,
        "ma_value": ma_value,
        "signal": signal.lower(),
        "timestamp": df.iloc[0]['datetime'],
        "strategy": {
            "type": "simple_ma",
            "ma_window": ma_window,
            "buy_threshold": buy_threshold,
            "sell_threshold": sell_threshold
        }
    }
