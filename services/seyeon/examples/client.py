#!/usr/bin/env python3
"""
Example client for Seyeon API.

This script demonstrates how to use the Seyeon API for getting signals and running backtests.
"""

import requests
import json
import pandas as pd
import matplotlib.pyplot as plt
from typing import Dict, Any, Optional

# API configuration
BASE_URL = "http://localhost:8000"
DEFAULT_SYMBOL = "SOL"
DEFAULT_CURRENCY = "USD"

def pretty_print(data: Dict[str, Any]) -> None:
    """Print JSON data in a nicely formatted way."""
    print(json.dumps(data, indent=2))

def get_api_info() -> Dict[str, Any]:
    """Get basic API information."""
    response = requests.get(f"{BASE_URL}/")
    return response.json()

def get_health() -> Dict[str, Any]:
    """Get API health status."""
    response = requests.get(f"{BASE_URL}/health")
    return response.json()

def get_current_price(symbol: str = DEFAULT_SYMBOL, currency: str = DEFAULT_CURRENCY) -> Dict[str, Any]:
    """Get the current price data for a specific cryptocurrency."""
    response = requests.get(f"{BASE_URL}/signal/price", params={"symbol": symbol, "currency": currency})
    return response.json()

def get_signal(symbol: str = DEFAULT_SYMBOL, currency: str = DEFAULT_CURRENCY) -> Dict[str, Any]:
    """Get the current trading signal for a specific cryptocurrency."""
    response = requests.get(f"{BASE_URL}/signal", params={"symbol": symbol, "currency": currency})
    return response.json()

def get_custom_signal(
    current_price: float,
    ma_value: float,
    buy_threshold: float = 0.9,
    sell_threshold: float = 1.2,
    buy_price: Optional[float] = None
) -> Dict[str, Any]:
    """Get a trading signal with custom parameters."""
    params = {
        "current_price": current_price,
        "ma_value": ma_value,
        "buy_threshold": buy_threshold,
        "sell_threshold": sell_threshold
    }

    if buy_price is not None:
        params["buy_price"] = buy_price

    response = requests.get(f"{BASE_URL}/signal/", params=params)
    return response.json()

def run_backtest(
    initial_capital: float = 10000,
    ma_window: int = 7,
    buy_threshold: float = 0.9,
    sell_threshold: float = 1.2,
    backtest_period: int = 365,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    symbol: str = DEFAULT_SYMBOL,
    currency: str = DEFAULT_CURRENCY,
    days: int = 365
) -> Dict[str, Any]:
    """Run a backtest with the given parameters."""
    data = {
        "initial_capital": initial_capital,
        "ma_window": ma_window,
        "buy_threshold": buy_threshold,
        "sell_threshold": sell_threshold,
        "backtest_period": backtest_period,
        "symbol": symbol,
        "currency": currency,
        "days": days
    }

    if start_date:
        data["start_date"] = start_date
    if end_date:
        data["end_date"] = end_date

    response = requests.post(f"{BASE_URL}/backtest", json=data)
    return response.json()

def plot_backtest_results(results: Dict[str, Any]) -> None:
    """Plot the portfolio value over time from backtest results."""
    portfolio_history = results.get("portfolio_history", [])

    if not portfolio_history:
        print("No portfolio history data to plot")
        return

    plt.figure(figsize=(12, 6))
    plt.plot(portfolio_history)
    plt.title("Backtest Portfolio Performance")
    plt.xlabel("Trading Days")
    plt.ylabel("Portfolio Value ($)")
    plt.grid(True)

    # Add initial and final values
    plt.axhline(y=portfolio_history[0], color='r', linestyle='--', label=f"Initial: ${portfolio_history[0]:.2f}")
    plt.axhline(y=portfolio_history[-1], color='g', linestyle='--', label=f"Final: ${portfolio_history[-1]:.2f}")

    # Add ROI
    roi = ((portfolio_history[-1] - portfolio_history[0]) / portfolio_history[0]) * 100
    plt.text(len(portfolio_history) * 0.02, portfolio_history[-1] * 1.02,
             f"ROI: {roi:.2f}%", fontsize=12, color='green')

    plt.legend()
    plt.tight_layout()
    plt.show()

def display_trades(results: Dict[str, Any]) -> None:
    """Display trade information from backtest results."""
    trades = results.get("trades", [])

    if not trades:
        print("No trades were executed in this backtest")
        return

    print(f"\n{'='*60}")
    print(f"TRADE DETAILS ({len(trades)} trades)")
    print(f"{'='*60}")

    for trade in trades:
        if trade[0] == "BUY":
            print(f"BUY  | {trade[1]} | Price: ${trade[2]:.2f} | Qty: {trade[3]:.2f}")
        elif trade[0] == "SELL":
            print(f"SELL | {trade[1]} | Price: ${trade[2]:.2f} | Qty: {trade[3]:.2f} | Profit: {trade[4]:.2f}% | Held: {trade[5]} days")

    print(f"{'='*60}")

def main() -> None:
    """Main function demonstrating the use of the API."""
    print("\n=== Seyeon API Example Client ===\n")

    # Get API information
    print("Getting API info...")
    api_info = get_api_info()
    pretty_print(api_info)

    # Check API health
    print("\nChecking API health...")
    health = get_health()
    pretty_print(health)

    # Default cryptocurrency
    crypto = "SOL"

    # Get current price
    print(f"\nGetting current price data for {crypto}...")
    price_data = get_current_price(symbol=crypto)
    pretty_print(price_data)

    # Get current signal
    print(f"\nGetting current trading signal for {crypto}...")
    signal = get_signal(symbol=crypto)
    pretty_print(signal)

    # Try another cryptocurrency
    crypto2 = "BTC"
    print(f"\nGetting current price data for {crypto2}...")
    price_data2 = get_current_price(symbol=crypto2)
    pretty_print(price_data2)

    # Run a simple backtest
    print(f"\nRunning backtest for {crypto}...")
    backtest_results = run_backtest(
        initial_capital=10000,
        ma_window=7,
        buy_threshold=0.9,
        sell_threshold=1.2,
        backtest_period=365,
        symbol=crypto,
        days=365
    )

    # Display backtest summary
    print("\nBacktest Summary:")
    print(f"Final Value: ${backtest_results['final_value']:.2f}")
    print(f"Return: {backtest_results['return_percent']:.2f}%")
    print(f"Number of Trades: {len(backtest_results['trades'])}")

    # Display trade details
    display_trades(backtest_results)

    # Plot results
    print("\nPlotting portfolio performance...")
    plot_backtest_results(backtest_results)

if __name__ == "__main__":
    main()
