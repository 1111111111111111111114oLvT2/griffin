"""
Service to fetch historical cryptocurrency price data
"""

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TypedDict, cast

import pandas as pd
import requests

from griffin.logger import setup_logger
from utils.env_var_fallback import get_env_var_with_fallback

logger = setup_logger(__name__)


@dataclass
class CryptoPrice:
    time: int
    open: float
    high: float
    low: float
    close: float
    volumefrom: float
    volumeto: float

    @property
    def datetime_str(self) -> str:
        return datetime.fromtimestamp(self.time, tz=timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )


class GatewayResponse(TypedDict):
    body: str


class HistoricalResponse(TypedDict):
    Data: "HistoricalData"


class HistoricalData(TypedDict):
    Data: list["DailyData"]


class DailyData(TypedDict):
    time: int
    open: float
    high: float
    low: float
    close: float
    volumefrom: float
    volumeto: float


class CryptocompareClient:
    """Service for fetching historical cryptocurrency price data"""

    def __init__(self) -> None:
        self.gateway_url: str = str(
            get_env_var_with_fallback(
                secret_name="GRIFFIN_GATEWAY_URL", default_value=""
            )
        )
        self.cryptocompare_base_url: str = "https://min-api.cryptocompare.com/data/v2"
        self.crypto_compare_key: str = str(
            get_env_var_with_fallback(
                secret_name="GRIFFIN_CRYPTO_COMPARE_KEY", default_value=""
            )
        )
        self.headers: dict[str, str] = {
            "Authorization": f"Apikey {self.crypto_compare_key}"
        }

    def get_historical_data(
        self, crypto_symbol: str | None, days: int = 2000
    ) -> pd.DataFrame:
        """
        Fetch historical price data using CryptoCompare API

        Args:
            crypto_symbol: Cryptocurrency symbol (e.g., 'BTC', 'SOL', 'ETH')
            days: Number of days of historical data

        Returns:
            DataFrame with columns: timestamp, datetime, price, high, low, open, volumefrom, volumeto
        """
        try:
            if crypto_symbol is None:
                raise ValueError("crypto_symbol cannot be None")

            logger.info(f"Fetching historical data for {crypto_symbol} - {days} days")

            payload = {
                "url": f"{self.cryptocompare_base_url}/histoday?fsym={crypto_symbol}&tsym=USD&limit={days}",
                "headers": self.headers,
                "method": "GET",
                "proxy_type": "tor",
            }
            response = requests.post(self.gateway_url, json=payload)

            if response.ok:
                gateway_resp: GatewayResponse = cast(GatewayResponse, response.json())
                body_str: str = gateway_resp.get("body", "{}")
                body: HistoricalResponse = cast(
                    HistoricalResponse, json.loads(body_str)
                )
                historical_data: list[DailyData] = body["Data"]["Data"]

                crypto_prices: list[CryptoPrice] = [
                    CryptoPrice(
                        time=int(entry["time"]),
                        open=float(entry["open"]),
                        high=float(entry["high"]),
                        low=float(entry["low"]),
                        close=float(entry["close"]),
                        volumefrom=float(entry["volumefrom"]),
                        volumeto=float(entry["volumeto"]),
                    )
                    for entry in historical_data
                ]

                df = pd.DataFrame(
                    [
                        {
                            "timestamp": price.time,
                            "datetime": price.datetime_str,
                            "price": price.close,
                            "high": price.high,
                            "low": price.low,
                            "open": price.open,
                            "volumefrom": price.volumefrom,
                            "volumeto": price.volumeto,
                        }
                        for price in crypto_prices
                    ]
                )

                df["datetime"] = pd.to_datetime(df["datetime"])
                df = df.sort_values("datetime").reset_index(drop=True)

                logger.info(
                    f"Data retrieved: {len(df)} records from {df['datetime'].min()} to {df['datetime'].max()}"
                )
                return df
            else:
                logger.error(
                    f"CryptoCompare API error: {response.status_code} {response.text}"
                )
                raise Exception(
                    f"CryptoCompare API error: {response.status_code} {response.text}"
                )

        except requests.RequestException as e:
            logger.error(f"Error fetching historical data: {e}")
            raise Exception(f"Failed to fetch historical data: {e}")
        except Exception as e:
            logger.error(f"Unexpected error processing data: {e}")
            raise Exception(f"Error processing historical data: {e}")

    def get_current_price(
        self, crypto_symbol: str = "SOL", vs_currency: str = "USD"
    ) -> float:
        """
        Fetch current price of a coin using CryptoCompare

        Args:
            crypto_symbol: Coin symbol (e.g., 'SOL', 'BTC', 'ETH')
            vs_currency: Reference currency (e.g., 'USD')

        Returns:
            Current price of the cryptocurrency
        """
        try:
            logger.info(f"Fetching current price for {crypto_symbol} in {vs_currency}")

            payload = {
                "url": f"{self.cryptocompare_base_url.rstrip('/v2')}/price?fsym={crypto_symbol}&tsyms={vs_currency}",
                "headers": self.headers,
                "method": "GET",
                "proxy_type": "tor",
            }
            response = requests.post(self.gateway_url, json=payload)

            if response.ok:
                gateway_resp: GatewayResponse = cast(GatewayResponse, response.json())
                body_str: str = gateway_resp.get("body", "{}")
                price_response: dict[str, float] = cast(
                    dict[str, float], json.loads(body_str)
                )
                price: float = price_response[vs_currency]

                logger.info(f"Current price of {crypto_symbol}: ${price}")
                return price
            else:
                logger.error(
                    f"CryptoCompare API error: {response.status_code} {response.text}"
                )
                raise Exception(
                    f"CryptoCompare API error: {response.status_code} {response.text}"
                )

        except requests.RequestException as e:
            logger.error(f"Error fetching current price: {e}")
            raise Exception(f"Failed to fetch current price: {e}")
        except Exception as e:
            logger.error(f"Unexpected error processing data: {e}")
            raise Exception(f"Error processing current price data: {e}")


if __name__ == "__main__":
    # griffin$ RUST_LOG=info cargo run --bin griffin-gateway
    client = CryptocompareClient()
    # print(client.get_historical_data(crypto_symbol="SOL"))
    _ = client.get_current_price(crypto_symbol="SOL")
