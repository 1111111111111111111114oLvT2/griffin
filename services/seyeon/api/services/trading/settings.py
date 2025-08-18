"""
Trading strategy settings module.

This module contains settings related to trading strategies and backtesting.
These were previously located in infra/settings.py but have been moved to
the services layer as they're not infrastructure concerns.
"""

# Default strategy settings
DEFAULT_MA_WINDOW: int = 7
DEFAULT_BUY_THRESHOLD: float = 0.9
DEFAULT_SELL_THRESHOLD: float = 1.2
DEFAULT_BACKTEST_PERIOD: int = 365
DEFAULT_INITIAL_CAPITAL: float = 10000
