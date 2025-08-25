# Enhanced Trading Signals Documentation

## Overview

This document describes the enhanced trading signal system implemented in the Seyeon trading platform. The system uses multiple technical indicators, Fibonacci retracement levels, and pattern recognition to generate more profitable trading signals for swing trading cryptocurrency assets.

## Key Features

- **Multiple Technical Indicators**: Combines RSI, MACD, Bollinger Bands, and moving averages
- **Fibonacci Retracement Levels**: Identifies key support and resistance levels
- **Swing Point Detection**: Locates significant swing highs and lows
- **Signal Strength Scoring**: Weights different signals to generate stronger buy/sell decisions
- **Volume Analysis**: Incorporates volume confirmation for stronger entries

## Technical Indicators Used

| Indicator | Parameters | Description |
|-----------|------------|-------------|
| Simple Moving Averages | 7, 21, 50, 200 days | Trend identification at different timeframes |
| Exponential Moving Averages | 8, 13, 21 days | Faster response to price changes |
| RSI | 14 periods | Identifies overbought (>70) and oversold (<30) conditions |
| MACD | 12, 26, 9 | Trend and momentum measurement |
| Bollinger Bands | 20 periods, 2 standard deviations | Volatility-based support/resistance |
| ATR | 14 periods | Measures market volatility |

## Buy Signal Conditions

A buy signal is generated when multiple conditions align, including:

1. Price is below the buy threshold (default: 90% of 7-day MA)
2. RSI is in oversold territory (<30)
3. Price is near a Fibonacci support level
4. MACD shows a bullish crossover
5. EMA8 crosses above EMA21
6. Price is at a swing low support level
7. Increased volume confirms the move

For a buy signal to trigger, the combination of conditions must reach a minimum strength threshold. This reduces false signals and improves profitability.

## Sell Signal Conditions

A sell signal is generated when:

1. Price reaches the profit target (default: 120% of buy price)
2. RSI is in overbought territory (>70)
3. Price is at a Fibonacci resistance level
4. MACD shows a bearish crossover
5. EMA8 crosses below EMA21
6. Price is above the upper Bollinger Band

The system prioritizes the profit target (condition 1) to ensure profits are taken, but may exit earlier if multiple bearish indicators align.

## Fibonacci Retracement

The system automatically identifies significant swing points in the price data and calculates Fibonacci retracement levels between them. Key levels used are:

- 23.6% (0.236)
- 38.2% (0.382)
- 50.0% (0.5)
- 61.8% (0.618)
- 78.6% (0.786)

These levels often act as support during pullbacks in uptrends or resistance during rallies in downtrends.

## Signal Strength Scoring

Each indicator contributes to an overall signal strength score:

- Major signals (MACD crossovers, EMA crossovers, price at key swing point): 2 points
- Minor signals (RSI conditions, Bollinger Band touches, Fibonacci level): 1 point

Buy signals require a minimum score of 3 points to trigger.
Sell signals triggered by reaching the profit target override the scoring system.

## Usage in Backtesting

The enhanced signal system can be used in backtesting by setting `use_enhanced=True` when calling the backtest service:

```python
results = run_enhanced_backtest(
    df,
    initial_capital=10000,
    buy_threshold=0.9,
    sell_threshold=1.2
)
```

## API Endpoints

Enhanced signals are enabled by default on all signal endpoints:

- `GET /signal/` - Get trading signal with current market data
- `GET /` - Get default signal with strategy parameters

To use the simple moving average strategy instead, pass `enhanced=False` as a query parameter.

## Advantages Over Simple MA Strategy

The enhanced strategy offers several advantages:

1. **Higher Profitability**: By combining multiple indicators, the system can identify stronger entry and exit points
2. **Reduced False Signals**: The scoring system ensures signals are only generated when multiple conditions align
3. **Better Entry Timing**: Fibonacci levels and swing point detection help enter positions at optimal price levels
4. **Trend Awareness**: The system considers multiple timeframes (short, medium, and long term)
5. **Volume Confirmation**: Trade signals are strengthened by volume analysis

## Limitations

1. **No Stop Loss**: As specified, the system doesn't implement stop losses, which may lead to larger drawdowns
2. **Computational Complexity**: More indicators require more historical data and calculation time
3. **Parameter Sensitivity**: Multiple parameters may require more optimization