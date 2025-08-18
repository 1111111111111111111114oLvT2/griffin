#!/bin/bash
# This script generates visualizations for multiple cryptocurrencies with real API data

echo "=== Generating visualizations for multiple cryptocurrencies ==="
echo "Each visualization will be saved as a PNG file"

# Set the path to the Python interpreter
PYTHON_PATH="python"

# Check if we should use a virtual environment
if [ -d "myenv" ]; then
    PYTHON_PATH="myenv/bin/python"
elif [ -d "venv" ]; then
    PYTHON_PATH="venv/bin/python"
fi

# Default parameters
DAYS=365
INITIAL_CAPITAL=1000
CURRENCY="USD"

# Define cryptocurrencies to visualize
CRYPTOS=(
    "BTC"  # Bitcoin
    "ETH"  # Ethereum
    "SOL"  # Solana
    "AVAX" # Avalanche
    "BNB"  # Binance Coin
)

# Function to run visualization for a specific cryptocurrency
visualize_crypto() {
    local symbol=$1
    local days=$2
    local capital=$3
    local currency=$4

    echo ""
    echo "=== Generating visualization for $symbol/$currency ==="
    echo "- Period: $days days"
    echo "- Initial capital: \$$capital"

    $PYTHON_PATH examples/visualize_backtest.py \
        --symbol $symbol \
        --currency $currency \
        --days $days \
        --initial-capital $capital

    echo "✓ Visualization for $symbol completed"
}

# Parse command line arguments
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -d|--days)
            DAYS="$2"
            shift 2
            ;;
        -i|--initial)
            INITIAL_CAPITAL="$2"
            shift 2
            ;;
        -c|--currency)
            CURRENCY="$2"
            shift 2
            ;;
        -s|--symbols)
            # Custom list of cryptocurrencies
            IFS=',' read -ra CRYPTOS <<< "$2"
            shift 2
            ;;
        *)
            echo "Unknown parameter: $1"
            echo "Usage: $0 [-d|--days DAYS] [-i|--initial AMOUNT] [-c|--currency CURRENCY] [-s|--symbols SYMBOL1,SYMBOL2,...]"
            exit 1
            ;;
    esac
done

# Display the configuration
echo ""
echo "Configuration:"
echo "- Cryptocurrencies: ${CRYPTOS[*]}"
echo "- Period: $DAYS days"
echo "- Initial capital: \$$INITIAL_CAPITAL"
echo "- Currency: $CURRENCY"
echo ""

# Process each cryptocurrency
for crypto in "${CRYPTOS[@]}"; do
    visualize_crypto $crypto $DAYS $INITIAL_CAPITAL $CURRENCY
done

echo ""
echo "=== All visualizations completed ==="
echo "Check the current directory for PNG files with the visualizations"
