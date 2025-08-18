# Seyeon Trading Strategy Visualization

This directory contains tools for visualizing trading strategy backtest results. These examples demonstrate how to use the Seyeon API for backtesting and how to visualize the results.

## Contents

- `visualize_backtest.py` - A Python script that runs a backtest via the API and visualizes the results
- `run_visualization.sh` - A shell script that demonstrates how to run the visualization tool

## Requirements

- Python 3.8+
- matplotlib
- pandas
- numpy
- requests

Install the required packages:

```bash
pip install matplotlib pandas numpy requests
```

## Usage

### Basic Usage

Run the visualization tool with default parameters:

```bash
python visualize_backtest.py
```

This will run a backtest for Bitcoin (BTC) over the past 365 days and visualize the results.

### Command Line Options

```
usage: visualize_backtest.py [-h] [--symbol SYMBOL] [--currency CURRENCY] [--days DAYS]
                            [--initial-capital INITIAL_CAPITAL] [--start-date START_DATE]
                            [--end-date END_DATE] [--json-file JSON_FILE]

Visualize trading strategy backtest results

options:
  -h, --help            show this help message and exit
  --symbol SYMBOL       Cryptocurrency symbol (e.g., BTC, ETH, SOL)
  --currency CURRENCY   Currency for price data (e.g., USD, EUR)
  --days DAYS           Number of days of historical data
  --initial-capital INITIAL_CAPITAL
                        Initial capital for the backtest
  --start-date START_DATE
                        Start date for backtest (format: YYYY-MM-DD)
  --end-date END_DATE   End date for backtest (format: YYYY-MM-DD)
  --json-file JSON_FILE
                        Path to JSON file with backtest results (skip API call)
```

### Examples

#### Run a backtest for Ethereum over the past 2 years

```bash
python visualize_backtest.py --symbol ETH --currency USD --days 730 --initial-capital 10000
```

#### Run a backtest for Solana with a specific date range

```bash
python visualize_backtest.py --symbol SOL --currency USD --start-date 2022-01-01 --end-date 2023-01-01 --initial-capital 10000
```

#### Visualize results from a previously saved JSON file

```bash
python visualize_backtest.py --json-file btc_backtest_results.json
```

## Output

The script will generate a visualization with two charts:
1. Price chart with buy/sell signals
2. Portfolio value over time

The visualization will be saved as a PNG file in the current directory with a filename based on the cryptocurrency symbol and timestamp.

## API Configuration

By default, the script connects to a local API endpoint at `http://localhost:8000/backtest`. 
You can change this by setting the `SEYEON_API_URL` environment variable:

```bash
export SEYEON_API_URL="http://your-api-host:8000"
```

## License

This code is part of the Seyeon trading strategy system and is subject to the same license as the main project.