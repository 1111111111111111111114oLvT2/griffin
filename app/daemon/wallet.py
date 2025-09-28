from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Optional
import json
import requests

from griffin.logger import setup_logger
from operation.models import Wallet as WalletModel
from utils.env_var_fallback import get_env_var_with_fallback

logger = setup_logger(__name__)


@dataclass
class WalletInfo:
    """Represents wallet information with strong typing"""

    symbol: str
    balance: Decimal
    credentials: Dict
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
        self._wallet_info: Optional[WalletInfo] = None

    def initialize(self) -> "WalletManager":
        """Initialize wallet information"""
        credentials = self._import_wallet_credentials()
        balance = self._get_balance()
        symbol = f"{str(self.wallet_model.crypto.ticker)}-{str(self.wallet_model.crypto.network)}"

        self._wallet_info = WalletInfo(
            symbol=symbol,
            balance=balance,
            credentials=credentials,
            model=self.wallet_model,
        )
        return self

    def update_balance(self) -> Decimal:
        """Update the wallet balance from the API and return the new balance"""
        if not self._wallet_info:
            raise RuntimeError("Wallet not initialized. Call initialize() first")

        new_balance = self._get_balance()
        self._wallet_info.balance = new_balance

        return new_balance

    @property
    def info(self) -> WalletInfo:
        """Get wallet information, ensuring it's initialized"""
        if not self._wallet_info:
            raise RuntimeError("Wallet not initialized. Call initialize() first")
        return self._wallet_info

    def _import_wallet_credentials(self) -> Dict:
        """Import wallet credentials from environment variables"""
        raw = get_env_var_with_fallback(
            secret_name=str(self.wallet_model.wallet_json_variable_name),
            default_value="",
        )
        return json.loads(str(raw))

    def _get_balance(self) -> Decimal:
        """Fetch the current balance for the wallet from API"""
        credentials = self._import_wallet_credentials()
        if not credentials or "privateKey" not in credentials:
            return Decimal(str(self.wallet_model.current_balance or 0))

        private_key = credentials.get("privateKey")
        network = str(self.wallet_model.crypto.network)
        ticker = str(self.wallet_model.crypto.ticker).lower()

        api_url = f"http://127.0.0.1:8081/api/{ticker}/balance"
        response = requests.get(api_url, params={"privKey": private_key}, timeout=10)

        if response.status_code == 200:
            balance_data = response.json()

            if "balances" in balance_data and ticker in balance_data["balances"]:
                balance = Decimal(str(balance_data["balances"][ticker]))
            elif ticker in balance_data:
                balance = Decimal(str(balance_data[ticker]))
            elif "balance" in balance_data:
                balance = Decimal(str(balance_data["balance"]))
            else:
                return Decimal(str(self.wallet_model.current_balance or 0))

            self.wallet_model.current_balance = float(balance)
            self.wallet_model.save()
            return balance

        return Decimal(str(self.wallet_model.current_balance or 0))

    @property
    def credentials(self) -> Dict:
        """Get wallet credentials"""
        return self.info.credentials

    @property
    def balance(self) -> Decimal:
        """Get wallet balance"""
        return self.info.balance

    @property
    def symbol(self) -> str:
        """Get wallet symbol"""
        return self.info.symbol

    @property
    def network(self) -> str:
        """Get wallet network"""
        return self.info.network

    @property
    def ticker(self) -> str:
        """Get wallet ticker"""
        return self.info.ticker

    def refresh(self) -> "WalletManager":
        """Refresh wallet information including balance"""
        self.update_balance()
        return self
