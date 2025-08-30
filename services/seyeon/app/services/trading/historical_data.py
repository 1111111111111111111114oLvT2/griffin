import requests
import pandas as pd
from datetime import datetime
from typing import Optional, Dict, Any, List
import time
from app.settings import config


class CryptoDataFetcher:
    """
    A class for fetching and managing cryptocurrency historical data
    from the CryptoCompare API.

    Attributes:
        api_key (str): The API key for CryptoCompare
        base_url (str): The base URL for the API
        session (requests.Session): HTTP session for connection pooling
    """

    def __init__(self) -> None:
        """
        Initialize the CryptoDataFetcher with an API key.

        Args:
            api_key (str): Your CryptoCompare API key
        """
        self.api_key = config['production'].CRYPTOCOMPARE_KEY
        self.base_url = "https://min-api.cryptocompare.com/data/v2"
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Apikey {self.api_key}",
            "User-Agent": "CryptoDataFetcher/1.0"
        })

    def get_historical_data(
        self,
        crypto_symbol: str,
        days: int = 2000,
        retries: int = 3,
        backoff_factor: float = 0.5
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical daily data for a cryptocurrency.

        Args:
            crypto_symbol (str): Cryptocurrency symbol (e.g., 'BTC', 'ETH')
            days (int): Number of days of historical data to fetch
            retries (int): Number of retry attempts on failure
            backoff_factor (float): Backoff factor for retries

        Returns:
            Optional[pd.DataFrame]: DataFrame with historical data or None if failed

        Raises:
            ValueError: If crypto_symbol is empty or days is invalid
        """
        if not crypto_symbol or not isinstance(crypto_symbol, str):
            raise ValueError("crypto_symbol must be a non-empty string")

        if days <= 0 or days > 2000:  # API limit check
            raise ValueError("days must be between 1 and 2000")

        url = f"{self.base_url}/histoday"
        params = {
            "fsym": crypto_symbol.upper(),
            "tsym": "USD",
            "limit": days
        }

        # Retry mechanism with exponential backoff
        for attempt in range(retries):
            try:
                response = self.session.get(url, params=params, timeout=10)

                if not response.ok:
                    print(f"HTTP Error {response.status_code}: {response.reason}")
                    return None

                data = response.json()

                if data.get('Response') == 'Error':
                    error_message = data.get('Message', 'Unknown error')
                    print(f"API Error: {error_message}")
                    return None

                return self._process_response_data(data, crypto_symbol)

            except requests.exceptions.RequestException as e:
                print(f"Request failed (attempt {attempt + 1}/{retries}): {e}")
                if attempt == retries - 1:
                    return None
                time.sleep(backoff_factor * (2 ** attempt))

            except (KeyError, ValueError) as e:
                print(f"Data processing error: {e}")
                return None

        return None

    def _process_response_data(self, data: Dict[str, Any], crypto_symbol: str) -> pd.DataFrame:
        """
        Process the raw API response into a structured DataFrame.

        Args:
            data (Dict): Raw API response data
            crypto_symbol (str): The cryptocurrency symbol

        Returns:
            pd.DataFrame: Processed DataFrame with historical data
        """
        historical_data = data['Data']['Data']

        processed_data = []
        for entry in historical_data:
            processed_data.append({
                'timestamp': entry['time'],
                'datetime': datetime.utcfromtimestamp(entry['time']),
                'symbol': crypto_symbol.upper(),
                'open': entry['open'],
                'high': entry['high'],
                'low': entry['low'],
                'close': entry['close'],
                'volumefrom': entry['volumefrom'],
                'volumeto': entry['volumeto'],
                'conversion_type': entry.get('conversionType', ''),
                'conversion_symbol': entry.get('conversionSymbol', '')
            })

        df = pd.DataFrame(processed_data)

        df.set_index('datetime', inplace=True)
        df.sort_index(inplace=True)

        return df

    def get_multiple_cryptos(
        self,
        crypto_symbols: List[str],
        days: int = 2000
    ) -> Dict[str, pd.DataFrame]:
        """
        Fetch historical data for multiple cryptocurrencies.

        Args:
            crypto_symbols (List[str]): List of cryptocurrency symbols
            days (int): Number of days of historical data to fetch

        Returns:
            Dict[str, pd.DataFrame]: Dictionary mapping symbols to their DataFrames
        """
        results = {}
        for symbol in crypto_symbols:
            print(f"Fetching data for {symbol}...")
            df = self.get_historical_data(symbol, days)
            if df is not None:
                results[symbol] = df
            time.sleep(0.1)  # Rate limiting

        return results

    def close(self):
        """Close the HTTP session."""
        self.session.close()

    def __enter__(self):
        """Support context manager protocol."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Ensure session is closed when exiting context."""
        self.close()


if __name__ == "__main__":
    with CryptoDataFetcher() as fetcher:
        # Fetch single cryptocurrency
        btc_data = fetcher.get_historical_data('BTC', 2000)

        if btc_data is not None:
            print(f"BTC data shape: {btc_data.shape}")
            print(btc_data.head())
            print(btc_data.info())

        # Fetch multiple cryptocurrencies
        crypto_list = ['BTC', 'ETH', 'ADA']
        multiple_data = fetcher.get_multiple_cryptos(crypto_list, 365)

        for symbol, data in multiple_data.items():
            print(f"{symbol}: {len(data)} days of data")
