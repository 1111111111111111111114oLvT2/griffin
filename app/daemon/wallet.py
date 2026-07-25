import json
from dataclasses import dataclass
from decimal import Decimal

import requests

from griffin.logger import setup_logger
from griffin.settings import GRIFFIN_HARPIE_API_URL
from operation.models import Wallet as WalletModel
from utils.env_var_fallback import get_env_var_with_fallback

logger = setup_logger(__name__)


@dataclass
class WalletInfo:
    """Represents wallet information with strong typing"""

    symbol: str
    balance: Decimal
    credentials: dict[str, str | int | None]
    model: WalletModel

    @property
    def network(self) -> str:
        return str(self.model.crypto.network)

    @property
    def ticker(self) -> str:
        return str(self.model.crypto.ticker)


class WalletManager:
    """Manages wallet operations with proper encapsulation"""

    def __init__(self, wallet_model: WalletModel) -> None:
        self.wallet_model = wallet_model
        self._wallet_info: dict[str, str | int | None] | None = None
        self._credentials_cache: dict[str, str | int | None] | None = None

    def initialize(self) -> "WalletManager":
        """Initialize wallet information"""
        credentials = self._get_credentials()
        balance = self._fetch_balance_from_api()
        symbol = f"{self.wallet_model.crypto.ticker}-{self.wallet_model.crypto.network}"

        self._wallet_info = WalletInfo(
            symbol=symbol,
            balance=balance,
            credentials=credentials,
            model=self.wallet_model,
        )
        return self

    def _get_credentials(self) -> dict[str, str | int | None]:
        """Get wallet credentials (cached)"""
        if self._credentials_cache is None:
            try:
                raw = get_env_var_with_fallback(
                    secret_name=str(self.wallet_model.wallet_json_variable_name),
                    default_value="{}",
                )
                self._credentials_cache = json.loads(str(raw))
            except (json.JSONDecodeError, Exception) as e:
                logger.error(f"Error loading credentials: {e}")
                self._credentials_cache = {}
        return self._credentials_cache

    def _fetch_balance_from_api(self, ticker: str | None = None) -> Decimal:
        """Fetch balance from API with error handling"""
        credentials = self._get_credentials()

        if not credentials or "privateKey" not in credentials:
            if not self.wallet_model.cold_wallet:
                logger.warning("No valid credentials, using stored balance")
            return Decimal(str(self.wallet_model.current_balance or 0))

        _ticker = str(self.wallet_model.crypto.ticker).lower() if not ticker else ticker
        api_url = f"{GRIFFIN_HARPIE_API_URL}/{_ticker}/balance"

        try:
            response = requests.get(
                api_url, params={"privKey": credentials["privateKey"]}, timeout=10
            )

            if response.status_code == 200:
                balance_data = response.json()
                balance = self._extract_balance_from_response(balance_data, _ticker)

                # Update model if this is the main balance fetch
                if not ticker:
                    self.wallet_model.current_balance = float(balance)
                    self.wallet_model.save()

                return balance

        except requests.RequestException as e:
            logger.error(f"API request failed: {e}")
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")

        return Decimal(str(self.wallet_model.current_balance or 0))

    def _extract_balance_from_response(
        self, balance_data: dict[str, str | int | None], ticker: str
    ) -> Decimal:
        """Extract balance from API response"""
        if "balances" in balance_data and ticker in balance_data["balances"]:
            return Decimal(str(balance_data["balances"][ticker]))
        elif ticker in balance_data:
            return Decimal(str(balance_data[ticker]))
        elif "balance" in balance_data:
            return Decimal(str(balance_data["balance"]))
        else:
            return Decimal(str(self.wallet_model.current_balance or 0))

    def update_balance(self) -> Decimal:
        """Update wallet balance and return new balance"""
        if not self._wallet_info:
            raise RuntimeError("Wallet not initialized. Call initialize() first")

        new_balance = self._fetch_balance_from_api()
        self._wallet_info.balance = new_balance
        return new_balance

    def refresh(self) -> "WalletManager":
        """Refresh wallet information including balance"""
        _ = self.update_balance()
        return self

    # Properties - delegating to WalletInfo or WalletModel
    @property
    def info(self) -> WalletInfo:
        """Get wallet information, ensuring it's initialized"""
        if not self._wallet_info:
            raise RuntimeError("Wallet not initialized. Call initialize() first")
        return self._wallet_info

    @property
    def balance(self) -> Decimal:
        """Current wallet balance"""
        return self.info.balance

    @property
    def base_balance(self) -> Decimal:
        """Base balance from model"""
        return Decimal(str(self.wallet_model.base_balance or 0))

    @base_balance.setter
    def base_balance(self, value: Decimal) -> None:
        """Set base balance in model and save"""
        self.wallet_model.base_balance = float(value)
        self.wallet_model.save()

    @property
    def credentials(self) -> dict[str, str | int | None]:
        """Wallet credentials"""
        return self.info.credentials

    @property
    def symbol(self) -> str:
        """Wallet symbol (ticker-network)"""
        return self.info.symbol

    @property
    def network(self) -> str:
        """Wallet network"""
        return self.info.network

    @property
    def ticker(self) -> str:
        """Wallet ticker"""
        return self.info.ticker


def sign_and_send(wallet: WalletManager, to_address: str, amount: str | int) -> dict:
    """Sign and broadcast a send from `wallet` to `to_address` via Harpie.

    Shared by the trading engine and the manual transfer service so there is
    one implementation of "move funds out of a wallet" instead of a copy per
    caller (that duplication is exactly how the position-tracking bug once
    diverged between engine.py and backtest.py).
    """
    response = requests.post(
        url=f"{GRIFFIN_HARPIE_API_URL}/{wallet.ticker}/send",
        params={"privKey": wallet.credentials["privateKey"]},
        json={"toAddress": to_address, "amount": amount},
        timeout=70,
    )
    response.raise_for_status()
    return response.json()


def build_exchange_parameters(
    from_wallet: WalletManager, to_wallet: WalletManager, amount: str | int
) -> dict[str, str | int]:
    """Build SimpleSwapClient.create_new_exchange kwargs for a from->to move."""
    return {
        "ticker_from": from_wallet.ticker,
        "network_from": from_wallet.network,
        "ticker_to": to_wallet.ticker,
        "network_to": to_wallet.network,
        "amount": amount,
        "address_to": to_wallet.credentials["address"],
        "extra_id_to": to_wallet.credentials["address"],
        "user_refund_address": from_wallet.credentials["address"],
        "user_refund_extra_id": from_wallet.credentials["address"],
    }
