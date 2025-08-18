
# Seyeon API

Seyeon is a simple API for backtesting and getting signals for a trading strategy.

## Installation

1.  Clone the repository.
2.  Create a virtual environment: `python -m venv myenv`
3.  Activate the virtual environment: `source myenv/bin/activate`
4.  Install the dependencies: `pip install -r requirements.txt`

## Running the API

To run the API, use the following command:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8003
```

## API Endpoints

### `/signal`

*   **Method:** `GET`
*   **Description:** Get the current trading signal.
*   **Response:**

```json
{
  "signal": "hodl"
}
```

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
  "end_date": null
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
  ]
}
```
