from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional, Dict, Any, List
import pandas as pd
from datetime import datetime
from ..services.trading.signal_service import get_current_signal, get_signal_with_market_data
from ..services.trading.enhanced_signals import get_enhanced_current_signal
from ..infra import settings
from ..services.trading import settings as trading_settings
from ..infra.crypto_client import CryptoClient
from ..models.crypto import CryptoParams, CryptoResponse
from ..infra.logger import get_logger

# Configure logger
logger = get_logger(__name__)

# Initialize crypto client
crypto_client = CryptoClient(settings.GRIFFIN_GATEWAY_URL)

router = APIRouter()

@router.get("/signal/")
def get_signal(
    symbol: str = Query(settings.DEFAULT_CRYPTO, description="Cryptocurrency symbol"),
    currency: str = Query(settings.DEFAULT_CURRENCY, description="Currency for price data"),
    buy_price: Optional[float] = None,
    ma_window: int = Query(trading_settings.DEFAULT_MA_WINDOW, description="Moving average window size", include_in_schema=False),
    buy_threshold: float = Query(trading_settings.DEFAULT_BUY_THRESHOLD, description="Buy threshold as percentage of MA", include_in_schema=False),
    sell_threshold: float = Query(trading_settings.DEFAULT_SELL_THRESHOLD, description="Sell threshold as percentage of buy price", include_in_schema=False),
    enhanced: bool = Query(True, description="Use enhanced signals with Fibonacci and multiple indicators"),
):
    """
    Get a trading signal based on current market data.

    Args:
        symbol: Cryptocurrency symbol
        currency: Currency for price data
        buy_price: Current position buy price if holding
        ma_window: Moving average window size
        buy_threshold: Buy threshold as a percentage of MA
        sell_threshold: Sell threshold as a percentage of buy price

    Returns:
        dict: Signal information
    """
    # Get signal using current market data
    result = get_signal_with_market_data(
        crypto_client=crypto_client,
        symbol=symbol,
        currency=currency,
        days=ma_window * 2,  # Get enough data for the MA calculation
        ma_window=ma_window,
        buy_threshold=buy_threshold,
        sell_threshold=sell_threshold,
        buy_price=buy_price,
        use_enhanced=enhanced
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result

@router.get("/price")
def get_current_price(
    params: CryptoParams = Depends()
) -> Dict[str, Any]:
    """
    Get the current market price and related information.

    Args:
        params: Cryptocurrency parameters including symbol and currency

    Returns:
        dict: Current market data including price, date, and recent price movement
    """
    try:
        # Get current price from crypto client
        price_data = crypto_client.get_current_price(params.symbol, params.currency)

        if not price_data:
            raise HTTPException(
                status_code=404,
                detail=f"Could not retrieve current price for {params.symbol}"
            )

        # Get historical data for additional calculations
        df = crypto_client.get_crypto_data(params.symbol, 7, params.currency)

        if df is not None and len(df) >= 7:
            # Calculate 7-day moving average
            ma7 = df['price'].mean()
            price_data["ma7"] = ma7

        return price_data

    except Exception as e:
        logger.error(f"Error retrieving current price data: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving current price data: {str(e)}"
        )

@router.get("/")
def get_default_signal(
    params: CryptoParams = Depends(),
    enhanced: bool = Query(True, description="Use enhanced signals with Fibonacci and multiple indicators")
):
    """
    Get a trading signal using default strategy parameters and current market data.

    Args:
        params: Cryptocurrency parameters including symbol and days

    Returns:
        dict: Signal information with current price, moving average and strategy details
    """
    # Use the trading service to get the signal
    result = get_signal_with_market_data(
        crypto_client=crypto_client,
        symbol=params.symbol,
        currency=params.currency,
        days=params.days,
        ma_window=trading_settings.DEFAULT_MA_WINDOW,
        buy_threshold=trading_settings.DEFAULT_BUY_THRESHOLD,
        sell_threshold=trading_settings.DEFAULT_SELL_THRESHOLD,
        use_enhanced=enhanced
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result
