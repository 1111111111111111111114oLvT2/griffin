
# Seyeon API

Seyeon is a simple API for backtesting and getting signals for a trading strategy. It provides endpoints for retrieving cryptocurrency price data, generating trading signals, and running backtests with customizable parameters.

## Installation

1.  Clone the repository.
2.  Create a virtual environment: `python -m venv myenv`
3.  Activate the virtual environment: `source myenv/bin/activate`
4.  Install the dependencies: `pip install -r requirements.txt`
5.  Install matplotlib for visualization: `pip install matplotlib`

## Running the API

First, start the Griffin Gateway proxy service (required for accessing cryptocurrency data):

```bash
cd /media/developer/EXT4E/Default/Workspace/griffin
RUST_LOG=info cargo run --bin griffin-gateway
```

Then in a separate terminal, start the Seyeon API:

```bash
python app.py
```

This will start the server at http://0.0.0.0:8000 with automatic reload enabled during development.

Once running, you can access the API documentation at http://localhost:8000/docs.

You can also run it directly with uvicorn if needed:

```bash
uvicorn api.server:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### `/`

*   **Method:** `GET`
*   **Description:** Welcome message and API information.
*   **Response:**

```json
{
  "message": "Welcome to Seyeon API",
  "docs": "/docs"
}
```

### `/signal`

*   **Method:** `GET`
*   **Description:** Get the current trading signal using default parameters.
*   **Query Parameters:**
    * `symbol` (optional): Cryptocurrency symbol (default: SOL)
    * `days` (optional): Number of days of historical data (default: 365)
    * `currency` (optional): Currency for price data (default: USD)
*   **Response:**

```json
{
  "symbol": "SOL",
  "currency": "USD",
  "current_price": 142.64,
  "ma_value": 146.25,
  "signal": "buy",
  "timestamp": "2024-10-13T00:00:00",
  "strategy": {
    "ma_window": 7,
    "buy_threshold": 0.9,
    "sell_threshold": 1.2
  }
}
```

### `/signal/price`

*   **Method:** `GET`
*   **Description:** Get the current market price data.
*   **Query Parameters:**
    * `symbol` (optional): Cryptocurrency symbol (default: SOL)
    * `currency` (optional): Currency for price data (default: USD)
*   **Response:**

```json
{
  "price": 200.02,
  "symbol": "SOL",
  "currency": "USD",
  "timestamp": "2024-11-10T00:00:00",
  "market_cap": 134258972351.0,
  "volume_24h": 3540982345.75,
  "change_24h": 0.04,
  "change_pct_24h": 0.02,
  "high_24h": 205.76,
  "low_24h": 197.65,
  "ma7": 197.65
}
```

### `/signal/`

*   **Method:** `GET`
*   **Parameters:**
    * `current_price` (float): Current asset price
    * `ma_value` (float): Moving average value
    * `buy_threshold` (float): Buy threshold as a percentage of MA
    * `sell_threshold` (float): Sell threshold as a percentage of buy price
    * `buy_price` (float, optional): Current position buy price if holding
    * `symbol` (string, optional): Cryptocurrency symbol (default: SOL)
    * `currency` (string, optional): Currency for price data (default: USD)
*   **Description:** Get a trading signal with custom parameters.
*   **Response:**

```json
{
  "signal": "buy",
  "symbol": "SOL",
  "currency": "USD"
}
```

## Example Client

An example client script is provided to demonstrate how to use the API. You can find it in the `examples` directory.

To run the example client:

```bash
cd examples
python client.py
```

The client demonstrates:
- Getting API information
- Checking API health
- Retrieving current price data
- Getting trading signals
- Running backtests with custom parameters
- Visualizing backtest results


### `/backtest`

*   **Method:** `POST`
*   **Description:** Run a backtest of the trading strategy.
*   **Request Body:**

```json
{
  "initial_capital": 10000,
  "ma_window": 7,
  "buy_threshold": 0.9,
  "sell_threshold": 1.2,
  "backtest_period": 365,
  "start_date": null,
  "end_date": null,
  "symbol": "SOL",
  "days": 365,
  "currency": "USD"
}
```

*   **Response:**

```json
{
  "final_value": 16443.392053768574,
  "return_percent": 64.43392053768574,
  "trades": [
    [
      "BUY",
      "2024-12-19T00:00:00",
      193.67,
      51.634223163112516
    ],
    [
      "SELL",
      "2025-01-18T00:00:00",
      261.87,
      51.634223163112516,
      35.21454019724275,
      30
    ],
    [
      "BUY",
      "2025-02-18T00:00:00",
      169.23,
      79.89986420684438
    ],
    [
      "SELL",
      "2025-07-22T00:00:00",
      205.8,
      79.89986420684438,
      21.609643680198552,
      154
    ]
  ],
  "portfolio_history": [
    10000,
    10000,
    ...
  ],
  "symbol": "SOL",
  "currency": "USD",
  "data_points": 365
}
```
