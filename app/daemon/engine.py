import os
import sys
import django
import time
import requests
from decimal import Decimal, getcontext
from typing import Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'griffin.settings')
django.setup()

from griffin import setup_logger
from operation.models import Operation, OperationLog
from services import SimpleSwapClient
from .wallet import WalletManager

getcontext().prec = 28

logger = setup_logger(__name__)


class OperationEngine:
    """OperationEngine is a class to manage operations"""
    HARPIE_API_URL: str = "http://127.0.0.1:8081/api"

    def __init__(
        self,
        operation: Operation,
        interval: int = 300
    ) -> None:
        # OperationEngine
        self.operation = operation
        self.interval = interval

        # Initialize wallet managers
        self.stable_wallet_manager = WalletManager(
            operation.stable_wallet
        ).initialize()

        self.volatile_wallet_manager = WalletManager(
            operation.volatile_wallet
        ).initialize()

        # SimpleSwapClient
        self.simple_swap_client = SimpleSwapClient()

    def _get_signal(self) -> str:
        # TODO: Implement signal retrieval logic
        return "BUY"

    def _send(self, network: str, wallet_manager: WalletManager, exchange_addr: str, amount: Optional[Decimal]) -> None:
        _payload: dict = {
            "toAddress": exchange_addr,
            "amount": amount
        }

        req = requests.post(
            url=self.HARPIE_API_URL + f"/{network}/send",
            params={'privKey': wallet_manager.credentials["privateKey"]},
            json=_payload
        )
        if req.ok:
            return req.json()[network]
        else:
            raise Exception(f"Failed to get balance: {req.text}")

    def _log_exchange(self, pair: str, signal: str, public_id: str) -> None:
        self.operation.latest_exchange_pair = pair
        self.operation.latest_exchange_signal = signal
        self.operation.latest_exchange_public_id = public_id
        self.operation.latest_exchange_status = "waiting"
        self.operation.save()

        OperationLog.objects.create(
            operation=self.operation,
            message=f"Exchange {signal} {public_id} {pair}"
        )

    def _execute_signal(self, signal: str, _amount: Optional[Decimal] = None) -> Optional[dict]:
        if signal == "buy":
            _parameters: dict = {
                "ticker_from": self.stable_wallet_manager.ticker,
                "network_from": self.stable_wallet_manager.network,
                "ticker_to": self.volatile_wallet_manager.ticker,
                "network_to": self.volatile_wallet_manager.network,
                "amount": _amount if _amount else self.stable_wallet_manager.balance,
                "address_to": self.volatile_wallet_manager.credentials["address"],
                "extra_id_to": self.volatile_wallet_manager.credentials["address"],
                "user_refund_address": self.stable_wallet_manager.credentials["address"],
                "user_refund_extra_id": self.stable_wallet_manager.credentials["address"],
            }

            _exchange: Optional[dict] = self.simple_swap_client.create_new_exchange(**_parameters)

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    network=self.stable_wallet_manager.network,
                    wallet_manager=self.stable_wallet_manager,
                    exchange_addr=_exchange['addressFrom'],
                    amount=_amount
                )
                self._log_exchange(
                    pair=self.stable_wallet_manager.symbol,
                    signal=signal,
                    public_id=_exchange['publicId']
                )
                return _exchange

        elif signal == "sell":
            if not _amount:
                # remove 2% of the balance to pay fees on the main network
                _amount = self.volatile_wallet_manager.balance - (self.volatile_wallet_manager.balance * Decimal("0.02"))

            _parameters: dict = {
                "ticker_from": self.volatile_wallet_manager.ticker,
                "network_from": self.volatile_wallet_manager.network,
                "ticker_to": self.stable_wallet_manager.ticker,
                "network_to": self.stable_wallet_manager.network,
                "amount": _amount,
                "address_to": self.volatile_wallet_manager.credentials["address"],
                "extra_id_to": self.volatile_wallet_manager.credentials["address"],
                "user_refund_address": self.stable_wallet_manager.credentials["address"],
                "user_refund_extra_id": self.stable_wallet_manager.credentials["address"],
            }

            _exchange: Optional[dict] = self.simple_swap_client.create_new_exchange(**_parameters)

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    network=self.volatile_wallet_manager.network,
                    wallet_manager=self.volatile_wallet_manager,
                    exchange_addr=_exchange['addressFrom'],
                    amount=_amount
                )
                self._log_exchange(
                    pair=self.volatile_wallet_manager.symbol,
                    signal=signal,
                    public_id=_exchange['publicId']
                )
                return _exchange

        else:
            raise ValueError("Invalid signal")
        return None

    def execute(self) -> None:
        logger.info("Executing operation: %s", self.operation.name)

        logger.info(f"Stable Wallet balance ({self.stable_wallet_manager.symbol}): {self.stable_wallet_manager.balance}")
        logger.info(f"Volatile Wallet balance ({self.volatile_wallet_manager.symbol}): {self.volatile_wallet_manager.balance}")

        if not self.stable_wallet_manager.balance:
            logger.error("Stable Wallet balance is zero")
            return

        if not self.volatile_wallet_manager.balance:
            logger.error("Volatile Wallet balance is zero")
            return

        if (self.operation.latest_exchange_status != "finished") and self.operation.latest_exchange_id:
            result = self.simple_swap_client.get_exchange_by_id(self.operation.latest_exchange_id)

            if not result["status"] == "finished":
                logger.error("Exchange status isn't finished yet")
                return

        signal = self._get_signal()

        if signal == self.operation.latest_exchange_signal:
            return

        if signal != "hold":
            self._execute_signal(signal)


if __name__ == '__main__':
    logger.info("Daemon started")

    operation = Operation.objects.get(name="genesis")
    engine = OperationEngine(operation)
    try:
        while True:
            engine.execute()
            time.sleep(engine.interval)
    except KeyboardInterrupt:
        logger.info("Daemon stopped")
