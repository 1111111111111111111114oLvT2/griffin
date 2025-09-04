# Griffin TUI - Anonymous Trading System

An application for running trading strategies, analyzing signals, and monitoring wallet balances as part of the Griffin project.

## Features

- **Real-time Signal Monitoring**: Track trading signals with detailed information
- **Wallet Balance Display**: Monitor your cryptocurrency balances
- **Automated Trading**: Execute trades based on signals with customizable strategies
- **Portfolio Tracking**: View your portfolio performance and returns
- **Trade History**: Detailed log of all executed trades
- **Customizable Strategies**: Implement different trading strategies
- **TUI Design**: Dark theme with easy-to-read interface

## Installation

### From Source

```bash
git clone https://github.com/griffin/griffin-tui.git
cd griffin-tui
pip install -e .
```

### Using pip

```bash
pip install griffin-tui
```

## Usage

### Basic Usage

```bash
griffin-tui
```

### Options

```
Usage: griffin-tui [OPTIONS]

Options:
  --strategy, -s      Trading strategy to use (default: v1)
  --capital, -c       Initial capital to use (default: 1000.0)
  --period, -p        Time period for analysis (default: 365d)
  --wallet, -w        Wallet address to monitor
  --debug             Enable debug logging
  --help              Show this help message and exit
```

### Example

```bash
griffin-tui --strategy v1 --capital 1000 --period 365d
```

## Trading Strategies

### V1 Strategy (Default)

MA7 (95%) with Filter (MA7>MA25)
- Stop Loss: 20%
- Trail ATR multiplier: 2.41
- ATR Period: 14

## Interface Navigation

- **q**: Quit the application
- **r**: Refresh data
- **Arrow Up/Down**: Navigate through trade history
- **h**: Show help

## Project Structure

```
griffin_tui/
├── core/         # Core application functionality
├── services/     # Service modules for APIs and data processing
├── settings/     # Core application configuration
├── ui/           # User interface components
├── utils/        # Utility functions and helpers
└── logs/         # Application logs
```

## Requirements

- Python 3.8 or higher
- curses (included in standard library on Unix systems)
- windows-curses (for Windows users)

## Development

### Setup Development Environment

```bash
git clone https://github.com/griffin/griffin-tui.git
cd griffin-tui
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```
