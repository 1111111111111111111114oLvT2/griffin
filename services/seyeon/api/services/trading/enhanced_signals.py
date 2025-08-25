"""
Enhanced trading signals module.

This module provides advanced trading signal generation using multiple technical
indicators including Fibonacci retracement levels, RSI, MACD, and Bollinger Bands
for more profitable swing trading strategies.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional
import logging
import numpy as np

from ...infra.logger import get_logger

# Configure logger
logger = get_logger(__name__)

# Make sure we have a logger even if get_logger fails
if not logger:
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.INFO)

# Technical analysis constants - optimized for higher profits
RSI_PERIOD = 9  # Fast RSI response for early signals
RSI_OVERSOLD = 23  # Aggressive oversold threshold for better entries
RSI_OVERBOUGHT = 77  # Higher overbought threshold to ride strong trends
MACD_FAST = 8  # Very fast MACD for quicker signals
MACD_SLOW = 21  # Optimized slow period for crypto
MACD_SIGNAL = 8  # Fast signal line
BOLLINGER_PERIOD = 18  # Shorter for more responsiveness
BOLLINGER_STD = 2.8  # Wider bands for crypto volatility
FIBONACCI_LEVELS = [0.236, 0.382, 0.5, 0.618, 0.786, 0.886]  # Full Fibonacci sequence
ATR_PERIOD = 10  # Shorter ATR for faster volatility adaptation
VOLUME_THRESHOLD = 1.8  # Higher volume confirmation
TRAILING_STOP_PERCENT = 0.10  # 10% trailing stop loss
TAKE_PROFIT_STEPS = [1.3, 1.5, 1.8]  # Higher profit targets
MAX_LOSS_PERCENT = 0.10  # 10% maximum loss threshold
MAX_LOOKBACK = 15  # Shorter lookback for responsiveness
RISK_REWARD_MIN = 3.0  # Higher risk/reward requirement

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

    # Enhanced MACD with improved signal generation and momentum detection
    df['macd_fast'] = df['price'].ewm(span=MACD_FAST, adjust=False).mean()
    df['macd_slow'] = df['price'].ewm(span=MACD_SLOW, adjust=False).mean()
    df['macd'] = df['macd_fast'] - df['macd_slow']
    df['macd_signal'] = df['macd'].ewm(span=MACD_SIGNAL, adjust=False).mean()
    df['macd_histogram'] = df['macd'] - df['macd_signal']

    # Advanced MACD momentum and reversal detection
    df['macd_histogram_slope'] = df['macd_histogram'].diff()
    df['macd_zero_cross'] = ((df['macd'] > 0) & (df['macd'].shift(1) < 0)) | ((df['macd'] < 0) & (df['macd'].shift(1) > 0))

    # MACD histogram reversal (better early signal than crossover)
    df['macd_hist_reversal'] = ((df['macd_histogram'] > 0) & (df['macd_histogram'].shift(1) < 0)) | \
                              ((df['macd_histogram'] < 0) & (df['macd_histogram'].shift(1) > 0))

    # MACD divergence detection (simplified)
    df['macd_higher_high'] = (df['macd'] > df['macd'].shift(1)) & (df['macd'].shift(1) > df['macd'].shift(2))
    df['price_lower_high'] = (df['price'] < df['price'].shift(1)) & (df['price'].shift(1) > df['price'].shift(2))
    df['macd_bullish_div'] = df['macd_higher_high'] & df['price_lower_high']

    # Simple MACD trend reversal detection
    df['macd_reversal'] = (df['macd'] > df['macd'].shift(1)) & (df['macd'].shift(1) < df['macd'].shift(2))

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
    buy_threshold: float = 0.82,  # More aggressive buy threshold for better entries
    sell_threshold: float = 1.5,  # Higher profit target for better returns
    buy_price: Optional[float] = None,
    current_idx: int = -1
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
        "reasons": [],
        "signal_strength": 0
    }

    # Check if we have enough data for indicators
    if current_idx < 50:
        return "HOLD", {"reason": "Insufficient data for indicators"}

    # Get previous data points for comparison (safely)
    prev = df.iloc[current_idx-1] if current_idx > 0 and current_idx-1 < len(df) else None
    prev2 = df.iloc[current_idx-2] if current_idx > 1 and current_idx-2 < len(df) else None

    # Get price action context (safely)
    lookback_start = max(0, current_idx-min(MAX_LOOKBACK, current_idx))
    lookback_end = min(current_idx+1, len(df))
    recent_high = df['price'].iloc[lookback_start:lookback_end].max() if lookback_start < lookback_end else price
    recent_low = df['price'].iloc[lookback_start:lookback_end].min() if lookback_start < lookback_end else price

    # Price momentum and volatility
    price_change_pct = (price / prev['price'] - 1) * 100 if prev is not None else 0

    # Add key indicator values to details
    for indicator in ['sma7', 'sma21', 'sma50', 'sma200', 'ema8', 'ema13', 'ema21',
                      'rsi', 'macd', 'macd_signal', 'bb_upper', 'bb_lower']:
        if indicator in current and not pd.isna(current[indicator]):
            details["indicators"][indicator] = current[indicator]

    # SELL SIGNAL LOGIC
    if buy_price is not None:
        sell_reasons = []
        sell_strength = 0

        # Multi-tiered profit targets for progressive profit-taking
        profit_pct = (price / buy_price - 1) * 100

        # Aggressive profit target reached
        if price >= sell_threshold * buy_price:
            sell_reasons.append(f"Price ${price:.2f} reached main profit target (${sell_threshold * buy_price:.2f})")
            sell_strength += 5
        # Second profit target with strong reversal signals
        elif price >= TAKE_PROFIT_STEPS[1] * buy_price and ('rsi' in current and not pd.isna(current['rsi']) and current['rsi'] > RSI_OVERBOUGHT-5):
            sell_reasons.append(f"Price ${price:.2f} reached second profit target with high RSI")
            sell_strength += 4
        # First profit target with confirmation
        elif price >= TAKE_PROFIT_STEPS[0] * buy_price and ('bb_upper' in current and not pd.isna(current['bb_upper']) and price > current['bb_upper']):
            sell_reasons.append(f"Price ${price:.2f} reached first profit target with upper BB break")
            sell_strength += 3
        # Small profit taking in downtrend
        elif price >= 1.15 * buy_price and 'sma200' in current and not pd.isna(current['sma200']) and price < current['sma200']:
            sell_reasons.append(f"Taking modest profit in downtrend market")
            sell_strength += 2

        # Stop loss protection - prevent large losses
        if price <= buy_price * (1 - MAX_LOSS_PERCENT):
            sell_reasons.append(f"Stop loss triggered at ${price:.2f} (-{MAX_LOSS_PERCENT*100:.1f}%)")
            sell_strength += 10  # Immediate sell signal

        # Trailing stop logic with tiered approach
        if profit_pct > 25:
            # Tighter trailing stop for larger gains (5%)
            if price < recent_high * 0.95:
                sell_reasons.append(f"Tight trailing stop triggered at ${price:.2f} after {profit_pct:.1f}% gain")
                sell_strength += 5
        elif profit_pct > 15:
            # Standard trailing stop
            if price < recent_high * (1 - TRAILING_STOP_PERCENT):
                sell_reasons.append(f"Trailing stop triggered at ${price:.2f} after {profit_pct:.1f}% gain")
                sell_strength += 4

        # RSI overbought with divergence
        if 'rsi' in current and current['rsi'] > RSI_OVERBOUGHT:
            sell_reasons.append(f"RSI overbought at {current['rsi']:.1f}")
            sell_strength += 2

            # Extremely overbought
            if current['rsi'] > 85:
                sell_reasons.append(f"Extremely overbought RSI at {current['rsi']:.1f}")
                sell_strength += 2

            # Check for bearish RSI divergence (stronger sell signal)
            if 'rsi_divergence' in current and current['rsi_divergence'] and current['price_slope'] > 0:
                sell_reasons.append("Bearish RSI divergence detected")
                sell_strength += 3

            # RSI double top formation
            if prev is not None and prev2 is not None:
                if current['rsi'] < prev['rsi'] and prev['rsi'] > prev2['rsi'] and current['rsi'] > 70:
                    sell_reasons.append("RSI forming bearish double top")
                    sell_strength += 2

        # Price above upper Bollinger Band with volume
        if 'bb_upper' in current and price > current['bb_upper']:
            sell_reasons.append(f"Price above upper Bollinger Band (${current['bb_upper']:.2f})")
            sell_strength += 1

            # With increased volume (stronger confirmation)
            if 'volume_ratio' in current and not pd.isna(current['volume_ratio']) and current['volume_ratio'] > 1.5:
                sell_reasons.append("High volume on BB upper break")
                sell_strength += 1

        # MACD bearish signals (multiple types)
        if 'macd' in current and 'macd_signal' in current:
            # Classic MACD bearish crossover
            if prev is not None and prev['macd'] > prev['macd_signal'] and current['macd'] < current['macd_signal']:
                sell_reasons.append("MACD bearish crossover")
                sell_strength += 2

            # MACD histogram reversal (earlier signal)
            if 'macd_hist_reversal' in current and current['macd_hist_reversal'] and current['macd_histogram'] < 0:
                sell_reasons.append("MACD histogram bearish reversal")
                sell_strength += 1

            # MACD momentum loss (safely check)
            if (prev is not None and 'macd' in prev and not pd.isna(prev['macd']) and
                current['macd'] < prev['macd'] and
                (prev2 is not None and 'macd' in prev2 and not pd.isna(prev2['macd']) and prev['macd'] < prev2['macd'])):
                sell_reasons.append("MACD momentum fading")
                sell_strength += 1

        # EMA crossover signals (with safety checks)
        if 'ema8' in current and 'ema21' in current and not pd.isna(current['ema8']) and not pd.isna(current['ema21']):
            if (prev is not None and 'ema8' in prev and 'ema21' in prev and
                not pd.isna(prev['ema8']) and not pd.isna(prev['ema21']) and
                prev['ema8'] > prev['ema21'] and current['ema8'] < current['ema21']):
                sell_reasons.append("EMA8 crossed below EMA21")
                sell_strength += 2

        # Check Fibonacci resistance levels with precision
        for level in FIBONACCI_LEVELS:
            fib_col = f'fib_{level}'
            if fib_col in current and not np.isnan(current[fib_col]):
                # Price testing Fibonacci resistance with precision
                if abs(price - current[fib_col]) / price < 0.01:  # Within 1%
                    sell_reasons.append(f"Price at Fibonacci {level} resistance level (${current[fib_col]:.2f})")
                    sell_strength += 1

                    # If this is a major Fibonacci level with additional confirmation
                    if level >= 0.618 and ('rsi' in current and current['rsi'] > 65):
                        sell_reasons.append(f"Strong Fibonacci {level} resistance with high RSI")
                        sell_strength += 1

        # Candlestick reversal patterns (approximated through price action)
        if current_idx >= 2:
            # Detect potential shooting star or bearish engulfing
            if price_change_pct < -1.5 and prev['price'] > prev2['price']:
                sell_reasons.append("Bearish reversal price pattern")
                sell_strength += 1

        # If we have strong sell signals
        details["reasons"] = sell_reasons
        details["signal_strength"] = sell_strength

        # Immediate triggers that override signal strength
        if (price >= sell_threshold * buy_price) or price <= buy_price * (1 - MAX_LOSS_PERCENT):
            return "SELL", details

        # Normal sell strength threshold
        if sell_strength >= 3:
            return "SELL", details

    # BUY SIGNAL LOGIC
    if buy_price is None:
        buy_reasons = []
        buy_strength = 0

        # Multiple entry strategies combined for better entries

        # Strategy 1: Value buying on pullbacks
        if 'sma7' in current and not pd.isna(current['sma7']) and price < buy_threshold * current['sma7']:
            buy_reasons.append(f"Price ${price:.2f} below {buy_threshold:.2f} × SMA7 (${buy_threshold * current['sma7']:.2f})")
            buy_strength += 2

            # Deeper discount
            if price < (buy_threshold - 0.05) * current['sma7']:
                buy_reasons.append(f"Deep discount at {(price/current['sma7']):.2f} × SMA7")
                buy_strength += 2

            # Stronger signal if price is at a local bottom
            if 'swing_low' in current and current['swing_low']:
                buy_reasons.append("Price also at swing low support")
                buy_strength += 3

            # Risk-reward calculation
            potential_upside = current['sma7'] - price
            potential_downside = price - (price * (1-MAX_LOSS_PERCENT))
            if potential_upside / potential_downside > RISK_REWARD_MIN:
                buy_reasons.append(f"Favorable risk-reward ratio of {(potential_upside/potential_downside):.1f}")
                buy_strength += 1

        # Strategy 2: RSI oversold with bullish divergence
        if 'rsi' in current and not pd.isna(current['rsi']) and current['rsi'] < RSI_OVERSOLD:
            buy_reasons.append(f"RSI oversold at {current['rsi']:.1f}")
            buy_strength += 3

            # Check for bullish RSI divergence (stronger buy signal)
            if 'rsi_divergence' in current and current['rsi_divergence'] and current['price_slope'] < 0:
                buy_reasons.append("Bullish RSI divergence detected")
                buy_strength += 3

            # Extremely oversold conditions - even stronger signal
            if current['rsi'] < RSI_OVERSOLD - 7:
                buy_reasons.append(f"Extremely oversold RSI at {current['rsi']:.1f}")
                buy_strength += 2

        # Strategy 3: Bollinger Band strategies
        if 'bb_lower' in current and not pd.isna(current['bb_lower']) and price < current['bb_lower']:
            buy_reasons.append(f"Price below lower Bollinger Band (${current['bb_lower']:.2f})")
            buy_strength += 3

            # Bollinger Band squeeze breakout (high probability setup)
            if 'bb_squeeze' in current and current['bb_squeeze']:
                buy_reasons.append("Bollinger Band squeeze detected - potential breakout")
                buy_strength += 3

            # With positive momentum shift
            if prev is not None and price > prev['price'] and 'bb_lower' in prev and not pd.isna(prev['bb_lower']) and prev['price'] < prev['bb_lower']:
                buy_reasons.append("Bullish bounce from lower Bollinger Band")
                buy_strength += 2

        # Strategy 4: MACD momentum signals
        if 'macd' in current and 'macd_signal' in current:
            # Classic MACD bullish crossover
            if prev is not None and prev['macd'] < prev['macd_signal'] and current['macd'] > current['macd_signal']:
                buy_reasons.append("MACD bullish crossover")
                buy_strength += 2

            # MACD histogram reversal (earlier signal)
            if 'macd_hist_reversal' in current and current['macd_hist_reversal'] and current['macd_histogram'] > 0:
                buy_reasons.append("MACD histogram bullish reversal")
                buy_strength += 1

            # MACD bullish divergence
            if 'macd_bullish_div' in current and current['macd_bullish_div']:
                buy_reasons.append("MACD bullish divergence")
                buy_strength += 2

            # Zero line cross (strong trend confirmation)
            if 'macd_zero_cross' in current and current['macd_zero_cross'] and current['macd'] > 0:
                buy_reasons.append("MACD crossed above zero line")
                buy_strength += 1

        # Strategy 5: Moving average crossover signals
        if 'ema8' in current and 'ema21' in current:
            if prev is not None and prev['ema8'] < prev['ema21'] and current['ema8'] > current['ema21']:
                buy_reasons.append("EMA8 crossed above EMA21 (bullish)")
                buy_strength += 2

            # Additional MA signals
            if 'sma50' in current and price > current['sma50'] and 'ema8' in current and current['ema8'] > current['ema21']:
                buy_reasons.append("Price above SMA50 with bullish EMA alignment")
                buy_strength += 1

        # Strategy 6: Support level identification
        if 'swing_low' in current and current['swing_low']:
            buy_reasons.append("Price at swing low support level")
            buy_strength += 2

            # Multiple support confluence
            if 'sma50' in current and abs(price - current['sma50'])/price < 0.02:
                buy_reasons.append("Swing low coincides with SMA50 support")
                buy_strength += 1

        # Strategy 7: Fibonacci retracement entries
        for level in FIBONACCI_LEVELS:
            fib_col = f'fib_{level}'
            if fib_col in current and not np.isnan(current[fib_col]):
                # Price at key Fibonacci support with precision
                if abs(price - current[fib_col]) / price < 0.01:  # Within 1%
                    buy_reasons.append(f"Price at Fibonacci {level} support level (${current[fib_col]:.2f})")
                    buy_strength += 1

                    # Major Fibonacci levels are stronger
                    if level >= 0.618:
                        buy_reasons.append(f"Major Fibonacci {level} support level")
                        buy_strength += 1

                    # Confluence of signals at Fibonacci level
                    if 'rsi' in current and current['rsi'] < 40:
                        buy_reasons.append(f"Fibonacci {level} support with low RSI")
                        buy_strength += 1

        # Strategy 8: Volume analysis
        if 'volume_ratio' in current and current['volume_ratio'] > VOLUME_THRESHOLD:
            buy_reasons.append(f"High volume confirmation ({current['volume_ratio']:.1f}x average)")
            buy_strength += 1

            # Volume climax after decline (capitulation)
            if 'volume_ratio' in current and current['volume_ratio'] > VOLUME_THRESHOLD * 1.5 and price_change_pct < -5:
                buy_reasons.append("Volume climax on large down day (potential capitulation)")
                buy_strength += 2

            # Rising price on rising volume (strong confirmation)
            if prev is not None and price > prev['price'] and 'volume' in current and 'volume' in prev:
                if current['volume'] > prev['volume'] * 1.2:
                    buy_reasons.append("Rising price on increasing volume")
                    buy_strength += 2

            # Volume after Bollinger Band squeeze (breakout confirmation)
            if 'bb_squeeze_release' in current and current['bb_squeeze_release']:
                buy_reasons.append("Volume confirming Bollinger Band squeeze breakout")
                buy_strength += 3

        # Strategy 9: Trend filter - avoid counter-trend trading
        if 'sma200' in current and not pd.isna(current['sma200']) and price > current['sma200']:
            buy_reasons.append("Long-term uptrend (price above SMA200)")
            buy_strength += 3

            # Strong trend with higher-timeframe alignment
            if 'ema8' in current and 'ema21' in current and not pd.isna(current['ema8']) and not pd.isna(current['ema21']) and current['ema8'] > current['ema21']:
                buy_reasons.append("Multiple timeframe bullish alignment")
                buy_strength += 3

            # Price pullback to SMA50 in uptrend (high probability setup)
            if 'sma50' in current and not pd.isna(current['sma50']) and abs(price - current['sma50'])/price < 0.03:
                buy_reasons.append("Pullback to SMA50 in uptrend (strong support)")
                buy_strength += 4

            # Golden cross detection (powerful trend signal) with safety checks
            if ('sma50' in current and 'sma200' in current and
                not pd.isna(current['sma50']) and not pd.isna(current['sma200']) and
                prev is not None and 'sma50' in prev and 'sma200' in prev and
                not pd.isna(prev['sma50']) and not pd.isna(prev['sma200'])):
                if current['sma50'] > current['sma200'] and prev['sma50'] <= prev['sma200']:
                    buy_reasons.append("Golden cross detected (SMA50 crossing above SMA200)")
                    buy_strength += 4

        # Strategy 10: Market context - buying near long-term support
        if price < recent_low * 1.05:
            buy_reasons.append(f"Price near recent low support (${recent_low:.2f})")
            buy_strength += 1

        # Record buy signal information
        details["reasons"] = buy_reasons
        details["signal_strength"] = buy_strength

        # Stronger requirement for buy signals in bear markets
        required_strength = 3
        if 'sma200' in current and not pd.isna(current['sma200']) and price < current['sma200']:
            required_strength = 4  # Need stronger signals in bear market
        elif 'sma200' in current and not pd.isna(current['sma200']) and price > current['sma200'] * 1.3:
            required_strength = 5  # Need very strong signals when far above SMA200 (potential top)

        # Special case: extremely strong signals override requirements
        if buy_strength >= 8:
            return "BUY", details

        # Normal threshold check
        if buy_strength >= required_strength:
            return "BUY", details

    # Default HOLD signal
    return "HOLD", {"reasons": ["No strong signals detected"], "signal_strength": 0}

def process_historical_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Process historical price data to add technical indicators and identify trading signals.

    Args:
        df: DataFrame with price data

    Returns:
        DataFrame with indicators and signals
    """
    # Create a copy to avoid modifying the original
    df = df.copy()

    # Make sure the DataFrame is not empty
    if df.empty:
        logger.warning("Empty DataFrame provided to process_historical_data")
        return df

    # Convert datetime to a column if it's the index
    # Ensure we have a datetime column and proper integer indices
    if isinstance(df.index, pd.DatetimeIndex) and 'datetime' not in df.columns:
        df['datetime'] = df.index.copy()

    # Always reset the index to ensure integer indexing for our algorithm
    df = df.reset_index(drop=True)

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

    # Start after we have enough data for indicators
    for i in range(50, len(df)):
        try:
            signal, details = get_enhanced_signal(
                df,
                buy_threshold=0.82,  # More aggressive buy threshold for better entries
                sell_threshold=1.5,  # Higher profit target for better returns
                buy_price=position[1] if position else None,
                current_idx=i
            )
        except Exception as e:
            # Skip this iteration if there's an error
            logger.warning(f"Error generating signal at index {i}: {str(e)}")
            continue

        df.iloc[i, df.columns.get_loc('signal')] = signal

        if 'reasons' in details:
            df.iloc[i, df.columns.get_loc('signal_reason')] = '; '.join(details['reasons'])

        # Update position based on signals
        if signal == 'BUY' and position is None:
            position = (1, df.iloc[i]['price'], i)
        elif signal == 'SELL' and position is not None:
            position = None

    return df

def run_enhanced_backtest(
    df: pd.DataFrame,
    initial_capital: float = 10000.0,
    buy_threshold: float = 0.82,
    sell_threshold: float = 1.5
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
    try:
        # Create a copy to avoid modifying the original
        df = df.copy()

        # Make sure we have integer indices
        df = df.reset_index(drop=True)

        # Process data with indicators
        df = process_historical_data(df)

        # Variables for tracking performance
        capital = initial_capital
        position = None  # (quantity, buy_price, buy_index)
        trades = []

        # Pre-fill portfolio values with initial capital
        portfolio_values = [initial_capital] * len(df)

        # Loop through data points by index (skip first 50 for indicator warm-up)
        for i in range(50, len(df)):
            try:
                # Get the current row and check if it has required columns
                row = df.iloc[i]
                if 'price' not in row or pd.isna(row['price']) or 'signal' not in row:
                    continue

                current_price = row['price']
                signal = row['signal']

                # Safety check for signal reason
                signal_reason = row.get('signal_reason', 'No reason provided')
                if pd.isna(signal_reason):
                    signal_reason = 'No reason provided'

                # Execute buy signal
                if signal == 'BUY' and position is None:
                    quantity = capital / current_price
                    position = (quantity, current_price, i)
                    capital = 0
                    trades.append({
                        'type': 'BUY',
                        'date': i,
                        'price': current_price,
                        'quantity': quantity,
                        'reason': signal_reason
                    })

                # Execute sell signal
                elif signal == 'SELL' and position is not None:
                    quantity, buy_price, buy_index = position
                    capital = quantity * current_price
                    profit_percent = (current_price / buy_price - 1) * 100
                    hold_days = i - buy_index
                    position = None
                    trades.append({
                        'type': 'SELL',
                        'date': i,
                        'price': current_price,
                        'quantity': quantity,
                        'profit_percent': profit_percent,
                        'hold_days': hold_days,
                        'reason': signal_reason
                    })

                # Update portfolio value
                portfolio_values[i] = capital + (position[0] * current_price if position else 0)
            except Exception as row_error:
                # Log error but continue with next row
                logger.warning(f"Error processing row at index {i}: {str(row_error)}")
                continue

        # Handle final position if still open
        if position is not None:
            # Get final price and calculate value
            final_price = df['price'].iloc[-1] if not df.empty else 0
            if not pd.isna(final_price) and final_price > 0:
                final_value = position[0] * final_price
            else:
                final_value = position[0] * position[1]  # Use buy price as fallback
        else:
            final_value = capital

        # Calculate returns
        returns = (final_value - initial_capital) / initial_capital * 100

        # Calculate trade statistics
        num_trades = len(trades)
        winning_trades = [t for t in trades if t['type'] == 'SELL' and t.get('profit_percent', 0) > 0]
        losing_trades = [t for t in trades if t['type'] == 'SELL' and t.get('profit_percent', 0) <= 0]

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
                'profit_factor': abs(avg_profit / avg_loss) if avg_loss != 0 and avg_loss < 0 else float('inf')
            }
        }

        # Add date range if datetime column exists
        if 'datetime' in df.columns and len(df) > 0:
            try:
                result['date_range'] = {
                    'start': df['datetime'].iloc[0].strftime('%Y-%m-%d'),
                    'end': df['datetime'].iloc[-1].strftime('%Y-%m-%d')
                }
            except Exception as date_error:
                logger.warning(f"Error formatting date range: {str(date_error)}")
                # Add a generic date range as fallback
                result['date_range'] = {
                    'start': 'Unknown',
                    'end': 'Unknown'
                }

        return result

    except Exception as e:
        logger.error(f"Error in enhanced backtest: {str(e)}")
        # Return a basic result with the error
        portfolio_size = len(df) if not df.empty else 365
        error_result = {
            'final_value': initial_capital,
            'return_percent': 0.0,
            'trades': [],
            'portfolio_history': [initial_capital] * portfolio_size,
            'warning': f"Error during backtest: {str(e)}"
        }

        # Add date range if datetime column exists
        if not df.empty and 'datetime' in df.columns:
            try:
                error_result['date_range'] = {
                    'start': df['datetime'].iloc[0].strftime('%Y-%m-%d') if len(df) > 0 else 'Unknown',
                    'end': df['datetime'].iloc[-1].strftime('%Y-%m-%d') if len(df) > 0 else 'Unknown'
                }
            except:
                error_result['date_range'] = {'start': 'Unknown', 'end': 'Unknown'}

        return error_result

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
