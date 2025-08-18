#!/bin/bash
# This script demonstrates how to run the visualization tool for a backtest

# Set the path to the Python interpreter
# Adjust this path if your virtual environment is in a different location
PYTHON_PATH="python"

# Check if we should use a virtual environment
if [ -d "../myenv" ]; then
    PYTHON_PATH="../myenv/bin/python"
elif [ -d "../venv" ]; then
    PYTHON_PATH="../venv/bin/python"
fi

# Run the visualization tool with default parameters
echo "Running backtest visualization for SOL with default parameters..."
$PYTHON_PATH examples/visualize_backtest.py --symbol SOL --currency USD --days 365 --initial-capital 10000

# To run with different parameters, uncomment and modify the desired example:

# Example 1: Ethereum over 2 years
# $PYTHON_PATH examples/visualize_backtest.py --symbol ETH --currency USD --days 730 --initial-capital 10000

# Example 2: Solana with specific date range
# $PYTHON_PATH examples/visualize_backtest.py --symbol SOL --currency USD --start-date 2022-01-01 --end-date 2023-01-01 --initial-capital 10000

# Example 3: Load results from a previously saved JSON file
# $PYTHON_PATH examples/visualize_backtest.py --json-file examples/sample_backtest_result.json

echo "Done!"

# For testing with sample data, uncomment this line:
# $PYTHON_PATH examples/visualize_backtest.py --json-file examples/sample_backtest_result.json --debug
