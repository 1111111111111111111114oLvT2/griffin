#!/bin/bash
# This script demonstrates how to run the visualization tool with sample data

# Set the path to the Python interpreter
# Adjust this path if your virtual environment is in a different location
PYTHON_PATH="python"

# Check if we should use a virtual environment
if [ -d "../myenv" ]; then
    PYTHON_PATH="../myenv/bin/python"
elif [ -d "../venv" ]; then
    PYTHON_PATH="../venv/bin/python"
fi

echo "Testing visualization with sample data..."

# Run the visualization script with the sample data file
$PYTHON_PATH examples/visualize_backtest.py --json-file examples/sample_backtest_result.json --debug

echo "Done!"
