#!/bin/bash
# This script runs the visualization specifically for SOL with real API data

echo "Running visualization for Solana (SOL) with REAL API data..."

# Set the path to the Python interpreter
PYTHON_PATH="python"

# Check if we should use a virtual environment
if [ -d "myenv" ]; then
    PYTHON_PATH="myenv/bin/python"
elif [ -d "venv" ]; then
    PYTHON_PATH="venv/bin/python"
fi

echo "Fetching SOL data for the last 365 days..."

# Run the visualization script with real data from the API for SOL
$PYTHON_PATH examples/visualize_backtest.py --symbol SOL --currency USD --days 365 --initial-capital 1000 --debug

echo "Visualization for SOL completed!"
