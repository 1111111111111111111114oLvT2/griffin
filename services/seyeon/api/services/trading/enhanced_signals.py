"""
Enhanced trading signals module.

This module provides advanced trading signal generation using multiple technical
indicators including Fibonacci retracement levels, RSI, MACD, and Bollinger Bands
for more profitable swing trading strategies.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List, Tuple
import logging

from ...infra.logger import get_logger

# Configure logger
logger = get_logger(__name__)

# Technical analysis constants
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70
MACD_FAST = 12
MACD_SLOW = 26
MACD_SIGNAL = 9
BOLLINGER_PERIOD = 20
BOLLINGER_STD = 2
FIBONACCI_LEVELS = [0.236, 0.382, 0.5, 0.618, 0.786]
ATR_PERIOD = 14

def calculate_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate various technical indicators on the price data.

    Args:
        df: DataFrame with price data (must contain 'price' column)

    Returns:
        DataFrame with added technical indicators
    """
    df = df.copy()

    # Simple Moving Averages
    df['sma7'] = df['price'].rolling(window=7).mean()
    df['sma21'] = df['price'].rolling(window=21).mean()
    df['sma50'] = df['price'].rolling(window=50).mean()
    df['sma200'] = df['price'].rolling(window=200).mean()

    # Exponential Moving Averages
    df['ema8'] = df['price'].ewm(span=8, adjust=False).mean()
    df['ema13'] = df['price'].ewm(span=13, adjust=False).mean()
    df['ema21'] = df['price'].ewm(span=21, adjust=False).mean()

    # Relative Strength Index (RSI)
    delta = df['price'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=RSI_PERIOD).mean()
    avg_loss = loss.rolling(window=RSI_PERIOD).mean()

    # Handle division by zero
    avg_loss_safe = avg_loss.copy()
    avg_loss_safe[avg_loss_safe == 0] = np.finfo(float).eps
    rs = avg_gain / avg_loss_safe
    df['rsi'] = 100 - (100 / (1 + rs))

    # MACD
    df['ema12'] = df['price'].ewm(span=MACD_FAST, adjust=False).mean()
    df['ema26'] = df['price'].ewm(span=MACD_SLOW, adjust=False).mean()
    df['macd'] = df['ema12'] - df['ema26']
    df['macd_signal'] = df['macd'].ewm(span=MACD_SIGNAL, adjust=False).mean()
    df['macd_hist'] = df['macd'] - df['macd_signal']

    # Bollinger Bands
    df['bb_middle'] = df['price'].rolling(window=BOLLINGER_PERIOD).mean()
    df['bb_std'] = df['price'].rolling(window=BOLLINGER_PERIOD).std()
    df['bb_upper'] = df['bb_middle'] + (df['bb_std'] * BOLLINGER_STD)
    df['bb_lower'] = df['bb_middle'] - (df['bb_std'] * BOLLINGER_STD)

    # Average True Range (ATR) for volatility
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['price'].shift())
    low_close = np.abs(df['low'] - df['price'].shift())

    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['atr'] = true_range.rolling(window=ATR_PERIOD).mean()

    # Volume indicators
    if 'volumeto' in df.columns:
        df['volume'] = df['volumeto']  # Standardize volume column name
        df['volume_ma21'] = df['volume'].rolling(window=21).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma21']

    return df

def identify_swing_points(df: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    Identify swing high and low points for Fibonacci retracement calculations.

    Args:
        df: DataFrame with price data
        window: Window size for identifying swing points

    Returns:
        DataFrame with swing high and low points identified
    """
    df = df.copy()

    # Initialize swing columns
    df['swing_high'] = False
    df['swing_low'] = False

    # Identify swing highs
    for i in range(window, len(df) - window):
        if all(df.iloc[i]['price'] > df.iloc[i-j]['price'] for j in range(1, window+1)) and \
           all(df.iloc[i]['price'] > df.iloc[i+j]['price'] for j in range(1, window+1)):
            df.at[df.index[i], 'swing_high'] = True

    # Identify swing lows
    for i in range(window, len(df) - window):
        if all(df.iloc[i]['price'] < df.iloc[i-j]['price'] for j in range(1, window+1)) and \
           all(df.iloc[i]['price'] < df.iloc[i+j]['price'] for j in range(1, window+1)):
            df.at[df.index[i], 'swing_low'] = True

    return df

def calculate_fibonacci_levels(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate Fibonacci retracement levels based on recent swing high and low points.

    Args:
        df: DataFrame with price data and swing points identified

    Returns:
        DataFrame with Fibonacci levels added
    """
    df = df.copy()

    # Initialize Fibonacci columns
    for level in FIBONACCI_LEVELS:
        df[f'fib_{level}'] = np.nan

    # Find recent significant swing high and low
    swing_highs = df[df['swing_high']].index.tolist()
    swing_lows = df[df['swing_low']].index.tolist()

    if not swing_highs or not swing_lows:
        logger.warning("No swing points found for Fibonacci calculation")
        return df

    # Calculate Fibonacci levels for the most recent trend
    # Convert index locations to integers for comparison
    last_high_loc = df.index.get_loc(swing_highs[-1])
    last_low_loc = df.index.get_loc(swing_lows[-1])

    if last_high_loc > last_low_loc:
        # Downtrend: From most recent swing high to the most recent swing low
        high_idx = swing_highs[-1]
        low_idx = swing_lows[-1]

        high_loc = last_high_loc
        low_loc = last_low_loc

        if high_loc < low_loc:
            # Find previous swing low before the high
            prev_lows = [idx for idx in swing_lows if df.index.get_loc(idx) < high_loc]
            if not prev_lows:
                return df
            low_idx = prev_lows[-1]

        high_price = df.iloc[high_idx]['price']
        low_price = df.iloc[low_idx]['price']
        diff = high_price - low_price

        # Calculate retracement levels
        for level in FIBONACCI_LEVELS:
            df[f'fib_{level}'] = low_price + diff * level
    else:
        # Uptrend: From most recent swing low to the most recent swing high
        low_idx = swing_lows[-1]
        high_idx = swing_highs[-1]

        low_loc = last_low_loc
        high_loc = last_high_loc

        if low_loc < high_loc:
            # Find previous swing high before the low
            prev_highs = [idx for idx in swing_highs if df.index.get_loc(idx) < low_loc]
            if not prev_highs:
                return df
            high_idx = prev_highs[-1]

        high_price = df.iloc[high_idx]['price']
        low_price = df.iloc[low_idx]['price']
        diff = high_price - low_price

        # Calculate retracement levels
        for level in FIBONACCI_LEVELS:
            df[f'fib_{level}'] = high_price - diff * level

    return df

def get_enhanced_signal(
    df: pd.DataFrame,
    buy_threshold: float = 0.9,
    sell_threshold: float = 1.2,
    buy_price: Optional[float] = None,
    current_idx: int = 0
) -> Tuple[str, Dict[str, Any]]:
    """
    Generate enhanced trading signals using multiple technical indicators.

    Args:
        df: DataFrame with price and indicator data
        buy_threshold: Buy threshold parameter (as a multiplier)
        sell_threshold: Sell threshold parameter (as a multiplier)
        buy_price: Current position buy price if holding
        current_idx: Index of the current price point

    Returns:
        Tuple of (signal, details) where signal is 'BUY', 'SELL', or 'HOLD'
        and details is a dictionary with the signal reasoning
    """
    if current_idx >= len(df):
        current_idx = len(df) - 1

    current = df.iloc[current_idx]

    # Get current price and indicators
    price = current['price']

    # Initialize signal details
    details = {
        "price": price,
        "indicators": {},
        "reasons": []
    }

    # Check if we have enough data for indicators
    if current_idx < 50:
        return "HOLD", {"reason": "Insufficient data for indicators"}

    # Add indicator values to details
    for indicator in ['sma7', 'sma21', 'sma50', 'ema8', 'ema13', 'ema21', 'rsi', 'macd', 'macd_signal']:
        if indicator in current:
            details["indicators"][indicator] = current[indicator]

    # SELL SIGNAL LOGIC
    if buy_price is not None:
        sell_reasons = []
        sell_strength = 0

        # Profit target reached
        if price >= sell_threshold * buy_price:
            sell_reasons.append(f"Price ${price:.2f} reached profit target (${sell_threshold * buy_price:.2f})")
            sell_strength += 3

        # RSI overbought
        if 'rsi' in current and current['rsi'] > RSI_OVERBOUGHT:
            sell_reasons.append(f"RSI overbought at {current['rsi']:.1f}")
            sell_strength += 1

        # Price above upper Bollinger Band
        if 'bb_upper' in current and price > current['bb_upper']:
            sell_reasons.append(f"Price above upper Bollinger Band (${current['bb_upper']:.2f})")
            sell_strength += 1

        # MACD bearish crossover
        if 'macd' in current and 'macd_signal' in current:
            if current_idx > 0 and 'macd' in df.iloc[current_idx-1] and 'macd_signal' in df.iloc[current_idx-1]:
                prev = df.iloc[current_idx-1]
                if prev['macd'] > prev['macd_signal'] and current['macd'] < current['macd_signal']:
                    sell_reasons.append("MACD bearish crossover")
                    sell_strength += 2

        # EMA crossover (8 below 21)
        if 'ema8' in current and 'ema21' in current:
            if current_idx > 0 and 'ema8' in df.iloc[current_idx-1] and 'ema21' in df.iloc[current_idx-1]:
                prev = df.iloc[current_idx-1]
                if prev['ema8'] > prev['ema21'] and current['ema8'] < current['ema21']:
                    sell_reasons.append("EMA8 crossed below EMA21")
                    sell_strength += 2

        # Check Fibonacci resistance levels
        for level in FIBONACCI_LEVELS:
            fib_col = f'fib_{level}'
            if fib_col in current and not np.isnan(current[fib_col]):
                # If price is near a Fibonacci resistance level
                if abs(price - current[fib_col]) / price < 0.01:  # Within 1%
                    sell_reasons.append(f"Price at Fibonacci {level} resistance level (${current[fib_col]:.2f})")
                    sell_strength += 1

        # If we have strong sell signals
        if sell_strength >= 3 or (price >= sell_threshold * buy_price):
            details["reasons"] = sell_reasons
            return "SELL", details

    # BUY SIGNAL LOGIC
    if buy_price is None:
        buy_reasons = []
        buy_strength = 0

        # Price below MA threshold
        if 'sma7' in current and price < buy_threshold * current['sma7']:
            buy_reasons.append(f"Price ${price:.2f} below {buy_threshold:.2f} × SMA7 (${buy_threshold * current['sma7']:.2f})")
            buy_strength += 2

        # RSI oversold
        if 'rsi' in current and current['rsi'] < RSI_OVERSOLD:
            buy_reasons.append(f"RSI oversold at {current['rsi']:.1f}")
            buy_strength += 1

        # Price below lower Bollinger Band
        if 'bb_lower' in current and price < current['bb_lower']:
            buy_reasons.append(f"Price below lower Bollinger Band (${current['bb_lower']:.2f})")
            buy_strength += 1

        # MACD bullish crossover
        if 'macd' in current and 'macd_signal' in current:
            if current_idx > 0 and 'macd' in df.iloc[current_idx-1] and 'macd_signal' in df.iloc[current_idx-1]:
                prev = df.iloc[current_idx-1]
                if prev['macd'] < prev['macd_signal'] and current['macd'] > current['macd_signal']:
                    buy_reasons.append("MACD bullish crossover")
                    buy_strength += 2

        # EMA crossover (8 above 21)
        if 'ema8' in current and 'ema21' in current:
            if current_idx > 0 and 'ema8' in df.iloc[current_idx-1] and 'ema21' in df.iloc[current_idx-1]:
                prev = df.iloc[current_idx-1]
                if prev['ema8'] < prev['ema21'] and current['ema8'] > current['ema21']:
                    buy_reasons.append("EMA8 crossed above EMA21")
                    buy_strength += 2

        # Check if price is at support level
        if 'swing_low' in current and current['swing_low']:
            buy_reasons.append("Price at swing low support level")
            buy_strength += 2

        # Check Fibonacci support levels
        for level in FIBONACCI_LEVELS:
            fib_col = f'fib_{level}'
            if fib_col in current and not np.isnan(current[fib_col]):
                # If price is near a Fibonacci support level
                if abs(price - current[fib_col]) / price < 0.01:  # Within 1%
                    buy_reasons.append(f"Price at Fibonacci {level} support level (${current[fib_col]:.2f})")
                    buy_strength += 1

        # Volume confirmation
        if 'volume_ratio' in current and current['volume_ratio'] > 1.5:
            buy_reasons.append(f"High volume confirmation ({current['volume_ratio']:.1f}x average)")
            buy_strength += 1

        # Trend confirmation - price above 200 SMA
        if 'sma200' in current and price > current['sma200']:
            buy_reasons.append("Long-term uptrend (price above 200 SMA)")
            buy_strength += 1

        # If we have strong buy signals
        if buy_strength >= 3:
            details["reasons"] = buy_reasons
            return "BUY", details

    # Default HOLD signal
    return "HOLD", {"reasons": ["No strong signals detected"]}

def process_historical_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Process historical price data to add technical indicators and identify trading signals.

    Args:
        df: DataFrame with price data

    Returns:
        DataFrame with indicators and signals
    """
    # Ensure we have the high and low columns for calculations
    if 'high' not in df or 'low' not in df:
        df['high'] = df['price']
        df['low'] = df['price']

    # Calculate technical indicators
    df = calculate_technical_indicators(df)

    # Identify swing points
    df = identify_swing_points(df)

    # Calculate Fibonacci levels
    df = calculate_fibonacci_levels(df)

    # Initialize signal and reasoning columns
    df['signal'] = 'HOLD'
    df['signal_reason'] = ''

    # Process each day to generate signals
    position = None  # (quantity, buy_price, buy_idx)

    for i in range(50, len(df)):  # Start after we have enough data for indicators
        signal, details = get_enhanced_signal(
            df,
            buy_threshold=0.9,
            sell_threshold=1.2,
            buy_price=position[1] if position else None,
            current_idx=i
        )

        df.loc[df.index[i], 'signal'] = signal

        if 'reasons' in details:
            df.loc[df.index[i], 'signal_reason'] = '; '.join(details['reasons'])

        # Update position based on signals
        if signal == 'BUY' and position is None:
            position = (1, df.iloc[i]['price'], i)
        elif signal == 'SELL' and position is not None:
            position = None

    return df

def run_enhanced_backtest(
    df: pd.DataFrame,
    initial_capital: float = 10000.0,
    buy_threshold: float = 0.9,
    sell_threshold: float = 1.2
) -> Dict[str, Any]:
    """
    Run backtest using enhanced trading signals.

    Args:
        df: DataFrame with price data
        initial_capital: Initial capital for backtest
        buy_threshold: Buy threshold parameter
        sell_threshold: Sell threshold parameter

    Returns:
        Dictionary with backtest results
    """
    # Process data with indicators
    df = process_historical_data(df)

    # Variables for tracking performance
    capital = initial_capital
    position = None  # (quantity, buy_price, buy_date)
    trades = []
    portfolio_values = []

    for date, row in df.iterrows():
        current_price = row['price']
        signal = row['signal']

        # Execute buy signal
        if signal == 'BUY' and position is None:
            quantity = capital / current_price
            position = (quantity, current_price, date)
            capital = 0
            trades.append({
                'type': 'BUY',
                'date': date,
                'price': current_price,
                'quantity': quantity,
                'reason': row['signal_reason']
            })

        # Execute sell signal
        elif signal == 'SELL' and position is not None:
            quantity, buy_price, buy_date = position
            capital = quantity * current_price
            profit_percent = (current_price / buy_price - 1) * 100
            try:
                hold_days = (date - buy_date).days
            except:
                # Fallback if dates can't be subtracted
                hold_days = 0
            position = None
            trades.append({
                'type': 'SELL',
                'date': date,
                'price': current_price,
                'quantity': quantity,
                'profit_percent': profit_percent,
                'hold_days': hold_days,
                'reason': row['signal_reason']
            })

        # Update portfolio value
        portfolio_value = capital + (position[0] * current_price if position else 0)
        portfolio_values.append(portfolio_value)

    # Calculate final results
    final_value = portfolio_values[-1] if portfolio_values else initial_capital
    returns = (final_value - initial_capital) / initial_capital * 100

    # Calculate trade statistics
    num_trades = len(trades)
    winning_trades = [t for t in trades if t['type'] == 'SELL' and t['profit_percent'] > 0]
    losing_trades = [t for t in trades if t['type'] == 'SELL' and t['profit_percent'] <= 0]

    win_rate = len(winning_trades) / max(1, len(winning_trades) + len(losing_trades)) * 100

    avg_profit = np.mean([t['profit_percent'] for t in winning_trades]) if winning_trades else 0
    avg_loss = np.mean([t['profit_percent'] for t in losing_trades]) if losing_trades else 0

    # Create result dictionary
    result = {
        'final_value': final_value,
        'return_percent': returns,
        'trades': trades,
        'portfolio_history': portfolio_values,
        'statistics': {
            'trade_count': num_trades,
            'win_rate': win_rate,
            'avg_profit': avg_profit,
            'avg_loss': avg_loss,
            'profit_factor': abs(avg_profit / avg_loss) if avg_loss != 0 else float('inf')
        }
    }

    return result

def get_enhanced_current_signal(
    df: pd.DataFrame,
    buy_threshold: float = 0.9,
    sell_threshold: float = 1.2,
    buy_price: Optional[float] = None
) -> Dict[str, Any]:
    """
    Get the current trading signal based on enhanced strategy.

    Args:
        df: DataFrame with price data
        buy_threshold: Buy threshold parameter
        sell_threshold: Sell threshold parameter
        buy_price: Current position buy price if holding

    Returns:
        Dictionary with signal information
    """
    # Process data with indicators
    df = process_historical_data(df)

    # Get the most recent data point
    current = df.iloc[-1]

    # Get signal for the most recent day
    signal, details = get_enhanced_signal(
        df,
        buy_threshold=buy_threshold,
        sell_threshold=sell_threshold,
        buy_price=buy_price,
        current_idx=len(df) - 1
    )

    # Create result dictionary
    result = {
        'signal': signal.lower(),
        'price': current['price'],
        'datetime': current.name,  # Index value (datetime)
        'indicators': details.get('indicators', {}),
        'reasons': details.get('reasons', [])
    }

    return result
