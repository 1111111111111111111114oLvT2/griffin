# Reach out to the SimpleSwap API at https://api.simpleswap.io/
# TODO(ry-diffusion): correct type this

import requests

from griffin.logger import setup_logger
from utils.env_var_fallback import get_env_var_with_fallback

from .ipify_client import PublicIPFetcher

logger = setup_logger(__name__)


class SimpleSwapClient:
    BASE_URL: str = "https://api.simpleswap.io"
    VERSION: str = "v3"
    RATE_LIMIT: int = 50  # // 50 requests per 10 seconds

    def __init__(self) -> None:
        api_key = get_env_var_with_fallback(
            secret_name="GRIFFIN_SIMPLESWAP_KEY", default_value=""
        )
        self._headers: dict[str, str | None] = {
            "Content-Type": "application/json",
            "x-api-key": str(api_key),
            "x-user-agent": "SimpleSwapClient/1.0",
            "x-client-ip": PublicIPFetcher().get_public_ip(),
            "x-user-language": "en-US",
            "x-user-timezone": "UTC",
            "x-device-os": "Linux x86_64",
        }

    def get_all_currencies(self) -> dict[str, str]:
        """
        Get all currencies

        Returns list with all supported currencies
        """
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/currencies",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching currencies: {str(e)}")
            raise

    def get_currency_info(
        self, ticker: str, network: str
    ) -> dict[str, str | int | None]:
        """
        Get currency info

        Returns info about currency by provided ticker and network
        """
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/currencies/{ticker}/{network}",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(
                f"Error fetching currency info for {ticker}/{network}: {str(e)}"
            )
            raise

    def get_all_exchange_pairs(
        self, fixed: bool = False
    ) -> dict[str, str | int | None]:
        """
        Get all exchange pairs

        Returns list with all active exchange pairs
        """
        _parameters: dict[str, str | int | None] = {"fixed": str(fixed).lower()}

        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/pairs",
                headers=self._headers,
                params=_parameters,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching exchange pairs: {str(e)}")
            raise

    def get_exchange_pairs_from_currency(
        self, ticker: str, network: str
    ) -> dict[str, str | int | None]:
        """
        Get exchange pairs from currency

        Returns all active pairs by provided ticker and network
        """
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/pairs/{ticker}/{network}",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(
                f"Error fetching exchange pairs for {ticker}/{network}: {str(e)}"
            )
            raise

    def create_new_exchange(
        self,
        ticker_from: str,
        network_from: str,
        ticker_to: str,
        network_to: str,
        amount: str,
        address_to: str,
        extra_id_to: str,
        user_refund_address: str,
        user_refund_extra_id: str,
        fixed: bool = False,
        reverse: bool = False,
        rate_id: str | None = None,
        custom_fee: str | None = None,
    ) -> dict[str, str | int] | None:
        """
        Create a new exchange and returns its details
        """
        _payload: dict[str, str | int | None] = {
            "fixed": fixed,
            "tickerFrom": ticker_from,
            "tickerTo": ticker_to,
            "amount": str(amount),
            "networkFrom": network_from,
            "networkTo": network_to,
            "reverse": reverse,
            "addressTo": address_to,
            "extraIdTo": extra_id_to,
            "userRefundAddress": user_refund_address,
            "userRefundExtraId": user_refund_extra_id,
            "rateId": rate_id,
            "customFee": custom_fee,
        }

        try:
            res = requests.post(
                url=f"{self.BASE_URL}/{self.VERSION}/exchanges",
                headers=self._headers,
                json=_payload,
                timeout=30,
            )

            if not res.ok:
                logger.error(f"{res.status_code}: {res.reason}")
                logger.error(res.json()["message"])
                logger.error(f"Trace Id: {res.json()['traceId']}")

            result = res.json()["result"]

            logger.info(f"Public Id ...... {result['id']}")
            logger.info(
                f"Address From ... ({ticker_from}-{network_from}) {result['addressFrom']} (send {ticker_from}-{network_from} to this address)"
            )
            logger.info(
                f"Address To ..... ({ticker_to}-{network_to}) {result['addressTo']}"
            )
            logger.info(f"Amount From .... {result['amountFrom']}")
            logger.info(f"Amount To ...... {result['amountTo']}")

            return result
        except requests.RequestException as e:
            logger.error(f"Error creating exchange: {str(e)}")
            raise

    def get_exchange_by_id(self, exchange_id: str | None) -> dict[str, str | None]:
        """
        Get exchange by ID

        Return information about a specific exchange
        """
        if exchange_id is None:
            return {"status": ""}
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/exchanges/{exchange_id}",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            result = res.json()["result"]

            logger.info(f"Public Id ...... {result['id']}")
            logger.info(f"Status ......... {result['status']}")

            return result
        except requests.RequestException as e:
            logger.error(f"Error fetching exchange by ID {exchange_id}: {str(e)}")
            raise

    def get_exchange_range(
        self,
        ticker_from: str,
        ticker_to: str,
        network_from: str,
        network_to: str,
        fixed: bool = False,
    ) -> dict[str, str | int | None]:
        """
        Get minimal exchange amount

        Return minimal and maximal (if exists) amount for exchange between selected currencies
        """
        _parameters: dict[str, str | int | None] = {
            "fixed": str(fixed).lower(),
            "tickerFrom": ticker_from,
            "tickerTo": ticker_to,
            "networkFrom": network_from,
            "networkTo": network_to,
        }

        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/ranges",
                headers=self._headers,
                params=_parameters,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching exchange range: {str(e)}")
            raise

    def get_exchange_estimate(
        self,
        ticker_from: str,
        ticker_to: str,
        amount: str,
        network_from: str,
        network_to: str,
        fixed: bool = False,
        reverse: bool = False,
        rate_id: str | None = None,
    ) -> dict[str, str | int | None]:
        """
        Get estimated exchange amount

        Return estimated exchange amount
        """
        _parameters: dict[str, str | int | None] = {
            "fixed": str(fixed).lower(),
            "reverse": str(reverse).lower(),
            "tickerFrom": ticker_from,
            "tickerTo": ticker_to,
            "amount": amount,
            "networkFrom": network_from,
            "networkTo": network_to,
        }

        if rate_id:
            _parameters["rateId"] = rate_id

        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/estimates",
                headers=self._headers,
                params=_parameters,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching exchange estimate: {str(e)}")
            raise

    def get_all_exchanges(
        self, limit: int = 100, offset: int = 0
    ) -> dict[str, str | int | None]:
        """
        Get all exchanges

        Return a list of all exchanges associated with the API key
        """
        _parameters: dict[str, str | int | None] = {"limit": limit, "offset": offset}

        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/exchanges",
                headers=self._headers,
                params=_parameters,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching all exchanges: {str(e)}")
            raise

    def get_exchange_by_address(self, address: str) -> dict[str, str | int | None]:
        """
        Get exchange by address

        Return information about exchanges associated with a specific address
        """
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/exchanges/address/{address}",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching exchange by address {address}: {str(e)}")
            raise

    def get_exchange_by_address_and_currency(
        self, address: str, ticker: str, network: str
    ) -> dict[str, str | int | None]:
        """
        Get exchange by address and currency

        Return information about exchanges associated with a specific address and currency
        """
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/exchanges/address/{address}/{ticker}/{network}",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(
                f"Error fetching exchange by address {address} and currency {ticker}/{network}: {str(e)}"
            )
            raise

    def get_rate_by_id(self, rate_id: str) -> dict[str, str | int | None]:
        """
        Get rate by ID

        Return information about a specific rate
        """
        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/rates/{rate_id}",
                headers=self._headers,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching rate by ID {rate_id}: {str(e)}")
            raise

    def get_full_market_info(self, fixed: bool = False) -> dict[str, str | int | None]:
        """
        Get full market info

        Return info about all supported markets
        """
        _parameters: dict[str, str | int | None] = {"fixed": str(fixed).lower()}

        try:
            res = requests.get(
                url=f"{self.BASE_URL}/{self.VERSION}/market",
                headers=self._headers,
                params=_parameters,
                timeout=30,
            )
            res.raise_for_status()
            return res.json()["result"]
        except requests.RequestException as e:
            logger.error(f"Error fetching market info: {str(e)}")
            raise


if __name__ == "__main__":
    client = SimpleSwapClient()
    logger.info("SimpleSwap API client initialized")

    ### get_all_currencies ####
    # all_currencies = client.get_all_currencies()

    # for i, currency in enumerate(all_currencies):
    #     if currency["ticker"] == "usdt" and currency["network"] == "sol":
    #         pprint(currency)

    # for i, crypto in enumerate(all_currencies):
    #     # pprint(crypto)

    #     if i == 5:
    #         break

    ### get_all_currencies ####

    ### get_currency_info ###
    # currency_info = client.get_currency_info("sol", "sol")
    # pprint(currency_info)

    ### get_currency_info ###

    ### get_all_exchange_pairs ###
    # all_exchange_pairs = client.get_all_exchange_pairs()

    # for i, pair in enumerate(all_exchange_pairs):
    #     pprint(pair)

    #     if i == 5:
    #         break

    ### get_all_exchange_pairs ###

    ### get_exchange_pairs_from_currency ###
    # exchange_pairs_from_currency = client.get_exchange_pairs_from_currency("btc", "btc")
    # pprint(exchange_pairs_from_currency)

    ### get_exchange_pairs_from_currency ###

    ### create_new_exchange ###
    # exchange = client.create_new_exchange(
    #     ticker_from="sol",
    #     network_from="sol",
    #     ticker_to="usdt",
    #     network_to="sol",
    #     amount="0.05",
    #     address_to="9BQ6ZBzapc341T8UksNQviXT9civayJnAM5NwSA6n4UU",  # Wallet2 - USDT (Solana)
    #     extra_id_to="9BQ6ZBzapc341T8UksNQviXT9civayJnAM5NwSA6n4UU",
    #     user_refund_address="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",  # Wallet1 - SOL
    #     user_refund_extra_id="5dgRv8Z8Yk5yZ6ToBwCTH7c2dPrNpVH8VvtFr11fEoJr",
    #     # custom_fee=0.0001
    # )
    # # pprint(exchange)

    ### create_new_exchange ###

    ### get_exchange_by_id ### # q0cl22svcvidiu8r (receive sol), wr2spevvn1w8nrnr (receive usdt-sol)
    exchange = client.get_exchange_by_id("umbsfu4apg64g5ni")
    # pprint(exchange)
    ### get_exchange_by_id ###

    ### get_full_market_info ###

    ### get_exchange_range ###
    # exchange_range = client.get_exchange_range(
    #     ticker_from="btc",
    #     ticker_to="eth",
    #     network_from="btc",
    #     network_to="eth"
    # )
    # pprint(exchange_range)
    ### get_exchange_range ###

    ### get_exchange_estimate ###
    # exchange_estimate = client.get_exchange_estimate(
    #     ticker_from="btc",
    #     ticker_to="eth",
    #     amount="0.01",
    #     network_from="btc",
    #     network_to="eth"
    # )
    # pprint(exchange_estimate)
    ### get_exchange_estimate ###

    ### get_all_exchanges ###
    # all_exchanges = client.get_all_exchanges(limit=10)
    # pprint(all_exchanges)
    ### get_all_exchanges ###

    ### get_exchange_by_address ###
    # exchange_by_address = client.get_exchange_by_address("0x1234567890abcdef")
    # pprint(exchange_by_address)
    ### get_exchange_by_address ###

    ### get_exchange_by_address_and_currency ###
    # exchange_by_address_currency = client.get_exchange_by_address_and_currency(
    #     address="0x1234567890abcdef",
    #     ticker="btc",
    #     network="btc"
    # )
    # pprint(exchange_by_address_currency)
    ### get_exchange_by_address_and_currency ###

    ### get_rate_by_id ###
    # rate = client.get_rate_by_id("rate-id-12345")
    # pprint(rate)
    ### get_rate_by_id ###
    # full_market_info = client.get_full_market_info()
    # pprint(full_market_info)

    ### get_full_market_info ###
