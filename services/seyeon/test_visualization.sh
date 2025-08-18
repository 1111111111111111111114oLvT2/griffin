#!/bin/bash
# This script runs the visualization test with real API data

echo "Running visualization test with REAL API data..."

# Navigate to the examples directory
cd examples

# Set the path to the Python interpreter
PYTHON_PATH="python"

# Check if we should use a virtual environment
if [ -d "../myenv" ]; then
    PYTHON_PATH="../myenv/bin/python"
elif [ -d "../venv" ]; then
    PYTHON_PATH="../venv/bin/python"
fi

# Function to display usage information
show_usage() {
    echo "Usage: $0 [options]"
    echo
    echo "Options:"
    echo "  -h, --help                 Show this help message"
    echo "  -s, --symbol SYMBOL        Cryptocurrency symbol (default: BTC)"
    echo "  -c, --currency CURRENCY    Currency for price data (default: USD)"
    echo "  -d, --days DAYS            Number of days of historical data (default: 365)"
    echo "  -i, --initial AMOUNT       Initial capital (default: 10000)"
    echo "  --start-date DATE          Start date (format: YYYY-MM-DD)"
    echo "  --end-date DATE            End date (format: YYYY-MM-DD)"
    echo "  --debug                    Enable debug output"
    echo
    echo "Examples:"
    echo "  $0                                   # Run with default parameters (BTC/USD, 365 days)"
    echo "  $0 -s ETH -d 730                     # Ethereum over 2 years"
    echo "  $0 -s SOL -i 5000                    # Solana with $5000 initial capital"
    echo "  $0 --start-date 2022-01-01 --end-date 2023-01-01  # Specific date range"
}

# Default parameter values
SYMBOL="BTC"
CURRENCY="USD"
DAYS=365
INITIAL_CAPITAL=10000
START_DATE=""
END_DATE=""
DEBUG=""

# Parse command line arguments
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_usage
            exit 0
            ;;
        -s|--symbol)
            SYMBOL="$2"
            shift 2
            ;;
        -c|--currency)
            CURRENCY="$2"
            shift 2
            ;;
        -d|--days)
            DAYS="$2"
            shift 2
            ;;
        -i|--initial)
            INITIAL_CAPITAL="$2"
            shift 2
            ;;
        --start-date)
            START_DATE="$2"
            shift 2
            ;;
        --end-date)
            END_DATE="$2"
            shift 2
            ;;
        --debug)
            DEBUG="--debug"
            shift
            ;;
        *)
            echo "Unknown parameter: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Build the command
CMD="$PYTHON_PATH visualize_backtest.py --symbol $SYMBOL --currency $CURRENCY --days $DAYS --initial-capital $INITIAL_CAPITAL $DEBUG"

# Add date parameters if provided
if [ -n "$START_DATE" ]; then
    CMD="$CMD --start-date $START_DATE"
fi

if [ -n "$END_DATE" ]; then
    CMD="$CMD --end-date $END_DATE"
fi

echo "Testing visualization with REAL data from API..."
echo "Parameters: Symbol=$SYMBOL, Currency=$CURRENCY, Days=$DAYS, Initial Capital=$INITIAL_CAPITAL"
if [ -n "$START_DATE" ] || [ -n "$END_DATE" ]; then
    echo "Date Range: ${START_DATE:-auto} to ${END_DATE:-auto}"
fi

# Run the visualization script with real data from the API
eval $CMD

echo "Done!"
