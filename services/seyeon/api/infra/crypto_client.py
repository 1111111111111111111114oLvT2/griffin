import json
import logging
import pandas as pd
import requests
from typing import Dict, Any, Optional, List
from datetime import datetime

from .logger import get_logger

# Configure logger
logger = get_logger(__name__)

class CryptoClient:
    """
    Client for fetching cryptocurrency data through the Griffin Gateway proxy.
    """

    def __init__(self, gateway_url: str = "http://127.0.0.1:3000/proxy"):
        self.gateway_url = gateway_url
        self.proxy_type = "mullvad"  # Default proxy type
        logger.info(f"Initialized CryptoClient with gateway URL: {gateway_url}")

    def _make_proxy_request(self, url: str, method: str = "GET", headers: Optional[Dict[str, str]] = None,
                           data: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Make a request through the Griffin Gateway proxy.

        Args:
            url: The target URL to fetch
            method: HTTP method (GET, POST, etc.)
            headers: Optional HTTP headers
            data: Optional request data

        Returns:
            The JSON response from the proxy or None if the request failed
        """
        if headers is None:
            headers = {}

        payload = {
            "url": url,
            "method": method,
            "proxy_type": self.proxy_type,
            "headers": headers
        }

        if data:
            payload["body"] = json.dumps(data)

        try:
            logger.info(f"Making {method} request to {url} via Griffin Gateway")
            response = requests.post(self.gateway_url, json=payload)

            if response.status_code != 200:
                logger.error(f"Gateway returned status {response.status_code}: {response.text}")
                return None

            proxy_response = response.json()

            if proxy_response.get("status") != 200:
                logger.error(f"Target API returned status {proxy_response.get('status')}: {proxy_response.get('body')}")
                return None

            # Parse the response body
            try:
                body = json.loads(proxy_response.get("body", "{}"))
                return body
            except json.JSONDecodeError:
                logger.error(f"Failed to parse response body: {proxy_response.get('body')}")
                return None

        except Exception as e:
            logger.error(f"Error making proxy request: {str(e)}")
            return None

    def get_crypto_data(self, crypto_symbol: str, days: int = 365, currency: str = "USD", end_time: Optional[int] = None, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """
        Fetch historical cryptocurrency data.

        Args:
            crypto_symbol: The cryptocurrency symbol (e.g., 'BTC', 'ETH', 'SOL')
            days: Number of days of historical data to fetch
            currency: The currency for price data (default: USD)
            end_time: Optional Unix timestamp for the end date (default: now)
            start_date: Optional start date in YYYY-MM-DD format
            end_date: Optional end date in YYYY-MM-DD format

        Returns:
            DataFrame with historical data or None if the request failed
        """
        # If specific dates are provided, calculate required days and timestamp
        if start_date and end_date:
            try:
                start = pd.to_datetime(start_date)
                end = pd.to_datetime(end_date)
                date_range_days = (end - start).days + 1

                # Make sure we have enough days
                days = max(days, date_range_days)

                # Set end time to the end of the specified date
                end_timestamp = int(end.timestamp()) + 86400  # Add one day to include the end date
                logger.info(f"Fetching data for date range: {start_date} to {end_date} ({date_range_days} days)")
                end_time = end_timestamp
            except Exception as e:
                logger.error(f"Error calculating date range: {str(e)}")

        # Make sure we get enough days of data
        limit = min(days, 2000)  # API typically limits to 2000 days

        # Build the API URL
        url = f"https://min-api.cryptocompare.com/data/v2/histoday?fsym={crypto_symbol}&tsym={currency}&limit={limit}"

        # Add end time if specified
        if end_time:
            url += f"&toTs={end_time}"

        logger.info(f"Fetching {limit} days of historical data for {crypto_symbol}")

        # No API key used as it's going through the proxy
        headers = {
            "Accept": "application/json",
            "User-Agent": "Seyeon-Trading-API/1.0"
        }

        response_data = self._make_proxy_request(url, "GET", headers)

        if not response_data or "Data" not in response_data:
            logger.error(f"Failed to fetch data for {crypto_symbol}")
            return None

        try:
            historical_data = response_data.get("Data", {}).get("Data", [])

            if not historical_data:
                logger.warning(f"No historical data found for {crypto_symbol}")
                return None

            # Convert to DataFrame
            timestamps: List[int] = []
            datetimes: List[str] = []
            prices: List[float] = []
            highs: List[float] = []
            lows: List[float] = []
            opens: List[float] = []
            volumefrom: List[float] = []
            volumeto: List[float] = []

            for entry in historical_data:
                timestamps.append(entry.get('time', 0))
                dt = datetime.utcfromtimestamp(entry.get('time', 0))
                datetimes.append(dt.strftime('%Y-%m-%d %H:%M:%S'))
                prices.append(entry.get('close', 0.0))
                highs.append(entry.get('high', 0.0))
                lows.append(entry.get('low', 0.0))
                opens.append(entry.get('open', 0.0))
                volumefrom.append(entry.get('volumefrom', 0.0))
                volumeto.append(entry.get('volumeto', 0.0))

            df = pd.DataFrame({
                'timestamp': timestamps,
                'datetime': datetimes,
                'price': prices,
                'high': highs,
                'low': lows,
                'open': opens,
                'volumefrom': volumefrom,
                'volumeto': volumeto
            })

            # Sort by timestamp to ensure chronological order
            df = df.sort_values('timestamp').reset_index(drop=True)

            # Log the date range fetched
            if len(df) > 0:
                start_date = df['datetime'].iloc[0]
                end_date = df['datetime'].iloc[-1]
                logger.info(f"Successfully fetched {len(df)} days of data for {crypto_symbol} from {start_date} to {end_date}")

                # If we have specific date filtering requirements, check if they're met
                if 'start_date' in locals() and 'end_date' in locals() and isinstance(start_date, str) and isinstance(end_date, str):
                    requested_start = pd.to_datetime(start_date)
                    requested_end = pd.to_datetime(end_date)

                    actual_start = pd.to_datetime(df['datetime'].iloc[0])
                    actual_end = pd.to_datetime(df['datetime'].iloc[-1])

                    if actual_start > requested_start or actual_end < requested_end:
                        logger.warning(f"Incomplete data coverage. Requested: {start_date} to {end_date}, Got: {actual_start.strftime('%Y-%m-%d')} to {actual_end.strftime('%Y-%m-%d')}")
            else:
                logger.warning(f"Fetched 0 days of data for {crypto_symbol}")

            return df

        except Exception as e:
            logger.error(f"Error processing {crypto_symbol} data: {str(e)}")
            return None

    def get_current_price(self, crypto_symbol: str, currency: str = "USD") -> Optional[Dict[str, Any]]:
        """
        Get the current price and market data for a cryptocurrency.

        Args:
            crypto_symbol: The cryptocurrency symbol (e.g., 'BTC', 'ETH', 'SOL')
            currency: The currency for price data (default: USD)

        Returns:
            Dictionary with current price data or None if the request failed
        """
        url = f"https://min-api.cryptocompare.com/data/price?fsym={crypto_symbol}&tsyms={currency}&extraParams=Seyeon-API"

        headers = {
            "Accept": "application/json",
            "User-Agent": "Seyeon-Trading-API/1.0"
        }

        try:
            response_data = self._make_proxy_request(url, "GET", headers)

            if not response_data:
                logger.error(f"Failed to fetch current price for {crypto_symbol}")
                return None

            # Get additional information
            info_url = f"https://min-api.cryptocompare.com/data/pricemultifull?fsyms={crypto_symbol}&tsyms={currency}"
            full_data = self._make_proxy_request(info_url, "GET", headers)

            if not full_data or "RAW" not in full_data:
                # Return basic price data if detailed info is not available
                return {
                    "price": response_data.get(currency, 0.0),
                    "symbol": crypto_symbol,
                    "currency": currency,
                    "timestamp": datetime.now().isoformat()
                }

            try:
                raw_data = full_data.get("RAW", {}).get(crypto_symbol, {}).get(currency, {})

                return {
                    "price": raw_data.get("PRICE", 0.0),
                    "symbol": crypto_symbol,
                    "currency": currency,
                    "timestamp": datetime.now().isoformat(),
                    "market_cap": raw_data.get("MKTCAP", 0.0),
                    "volume_24h": raw_data.get("VOLUME24HOUR", 0.0),
                    "change_24h": raw_data.get("CHANGE24HOUR", 0.0),
                    "change_pct_24h": raw_data.get("CHANGEPCT24HOUR", 0.0),
                    "high_24h": raw_data.get("HIGH24HOUR", 0.0),
                    "low_24h": raw_data.get("LOW24HOUR", 0.0)
                }
            except Exception as e:
                logger.error(f"Error processing current price data for {crypto_symbol}: {str(e)}")
                return None
        except Exception as e:
            logger.error(f"Error fetching current price for {crypto_symbol}: {str(e)}")
            return None

    def get_historical_price_by_date(self, crypto_symbol: str, date_str: str, currency: str = "USD") -> Optional[Dict[str, Any]]:
        """
        Get the historical price for a cryptocurrency on a specific date.

        Args:
            crypto_symbol: The cryptocurrency symbol (e.g., 'BTC', 'ETH', 'SOL')
            date_str: Date string in 'YYYY-MM-DD' format
            currency: The currency for price data (default: USD)

        Returns:
            Dictionary with price data or None if the request failed
        """
        try:
            # Convert date string to timestamp
            date_obj = pd.to_datetime(date_str)
            timestamp = int(date_obj.timestamp())

            # Get the data for that specific day
            url = f"https://min-api.cryptocompare.com/data/v2/histoday?fsym={crypto_symbol}&tsym={currency}&limit=1&toTs={timestamp}"

            headers = {
                "Accept": "application/json",
                "User-Agent": "Seyeon-Trading-API/1.0"
            }

            response_data = self._make_proxy_request(url, "GET", headers)

            if not response_data or "Data" not in response_data:
                logger.error(f"Failed to fetch historical price for {crypto_symbol} on {date_str}")
                return None

            historical_data = response_data.get("Data", {}).get("Data", [])

            if not historical_data:
                logger.warning(f"No historical data found for {crypto_symbol} on {date_str}")
                return None

            price_data = historical_data[0]

            return {
                "price": price_data.get("close", 0.0),
                "high": price_data.get("high", 0.0),
                "low": price_data.get("low", 0.0),
                "open": price_data.get("open", 0.0),
                "symbol": crypto_symbol,
                "currency": currency,
                "date": date_str,
                "volume": price_data.get("volumefrom", 0.0)
            }

        except Exception as e:
            logger.error(f"Error getting historical price for {crypto_symbol} on {date_str}: {str(e)}")
            return None

    def fetch_historical_timespan(self, crypto_symbol: str, start_date: str, end_date: str, currency: str = "USD") -> Optional[pd.DataFrame]:
        """
        Fetch historical data for a specific time span by making multiple API calls if necessary.

        Args:
            crypto_symbol: The cryptocurrency symbol (e.g., 'BTC', 'ETH', 'SOL')
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            currency: The currency for price data (default: USD)

        Returns:
            DataFrame with historical data or None if the request failed
        """
        try:
            # Convert dates to datetime objects
            start = pd.to_datetime(start_date)
            end = pd.to_datetime(end_date)

            # Calculate days in the range
            days = (end - start).days + 1
            logger.info(f"Fetching {days} days of historical data for {crypto_symbol} from {start_date} to {end_date}")

            # If within single API call limit (2000 days), make a direct call
            if days <= 2000:
                return self.get_crypto_data(
                    crypto_symbol=crypto_symbol,
                    days=days,
                    currency=currency,
                    start_date=start_date,
                    end_date=end_date
                )

            # Otherwise, we need to make multiple calls and combine the results
            # Start from the end date and work backwards
            current_end = end
            all_data = []

            while current_end >= start:
                # Calculate end timestamp for this batch
                end_timestamp = int(current_end.timestamp())

                # Fetch up to 2000 days in each batch
                batch_data = self.get_crypto_data(
                    crypto_symbol=crypto_symbol,
                    days=2000,  # Maximum allowed by API
                    currency=currency,
                    end_time=end_timestamp
                )

                if batch_data is None or batch_data.empty:
                    logger.warning(f"No data returned for period ending {current_end.strftime('%Y-%m-%d')}")
                    # Move back in time to avoid infinite loop on failure
                    current_end = current_end - pd.Timedelta(days=2000)
                    continue

                # Filter to ensure we don't have duplicates
                batch_data['datetime'] = pd.to_datetime(batch_data['datetime'])

                # Add to our collection
                all_data.append(batch_data)

                # Find the earliest date in this batch and go back one day
                earliest_date = batch_data['datetime'].min()
                current_end = earliest_date - pd.Timedelta(days=1)

                logger.info(f"Fetched batch of {len(batch_data)} records, earliest date: {earliest_date.strftime('%Y-%m-%d')}")

                # If we've gone far enough back, we can stop
                if earliest_date <= start:
                    break

            # Combine all data frames
            if not all_data:
                logger.error(f"No data could be fetched for {crypto_symbol} between {start_date} and {end_date}")
                return None

            combined_df = pd.concat(all_data)

            # Remove duplicates, sort by date, and reset index
            combined_df = combined_df.drop_duplicates(subset=['timestamp']).sort_values('datetime').reset_index(drop=True)

            # Filter to the exact date range requested
            combined_df = combined_df[(combined_df['datetime'] >= start) & (combined_df['datetime'] <= end)]

            logger.info(f"Successfully compiled {len(combined_df)} days of data for {crypto_symbol} from {start_date} to {end_date}")

            return combined_df

        except Exception as e:
            logger.error(f"Error fetching historical timespan for {crypto_symbol}: {str(e)}")
            return None
