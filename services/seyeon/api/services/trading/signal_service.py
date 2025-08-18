"""
Trading signal service.

This module provides functions to generate trading signals based on
cryptocurrency data and strategy parameters.
"""

from typing import Dict, Any, Optional
import pandas as pd

from ...core.signal import get_buy_signal, get_sell_signal
from ...infra.crypto_client import CryptoClient
from ...infra.logger import get_logger
from . import settings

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
    buy_price: Optional[float] = None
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

    Returns:
        dict: Signal information with current price, moving average and strategy details
    """
    # Get the crypto data
    df = crypto_client.get_crypto_data(
        crypto_symbol=symbol,
        days=days,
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

    # Calculate the MA using the window
    recent_prices = df.iloc[:ma_window]['price'].values
    ma_value = recent_prices.mean()

    # Get the signal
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
            "ma_window": ma_window,
            "buy_threshold": buy_threshold,
            "sell_threshold": sell_threshold
        }
    }
