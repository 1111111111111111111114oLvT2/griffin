from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Optional
import json

from operation.models import Wallet as WalletModel
from utils.env_var_fallback import get_env_var_with_fallback


@dataclass
class WalletInfo:
    """Represents wallet information with strong typing"""
    symbol: str
    balance: Decimal
    credentials: Dict
    model: WalletModel

    @property
    def network(self) -> str:
        return self.model.crypto.network

    @property
    def ticker(self) -> str:
        return self.model.crypto.ticker


class WalletManager:
    """Manages wallet operations with proper encapsulation"""

    def __init__(self, wallet_model: WalletModel) -> None:
        self.wallet_model = wallet_model
        self._wallet_info: Optional[WalletInfo] = None

    def initialize(self) -> 'WalletManager':
        """Initialize wallet information"""
        credentials = self._import_wallet_credentials()
        balance = self._get_balance()
        symbol = f"{self.wallet_model.crypto.ticker}-{self.wallet_model.crypto.network}"

        self._wallet_info = WalletInfo(
            symbol=symbol,
            balance=balance,
            credentials=credentials,
            model=self.wallet_model
        )
        return self

    @property
    def info(self) -> WalletInfo:
        """Get wallet information, ensuring it's initialized"""
        if not self._wallet_info:
            raise RuntimeError("Wallet not initialized. Call initialize() first")
        return self._wallet_info

    def _import_wallet_credentials(self) -> Dict:
        """Import wallet credentials from environment variables"""
        raw = get_env_var_with_fallback(
            secret_name=self.wallet_model.wallet_json_variable_name,
            default_value=''
        )
        return json.loads(str(raw))

    def _get_balance(self) -> Decimal:
        """Fetch the current balance for the wallet"""
        # For now, return the current_balance from the model
        # This method can be extended to fetch real-time balance from blockchain
        return self.wallet_model.current_balance or Decimal('0.0')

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
