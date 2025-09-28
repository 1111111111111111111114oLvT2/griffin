import os
import sys
import django
import time
import requests
from decimal import Decimal, getcontext
from typing import Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "griffin.settings")
django.setup()

from griffin.logger import setup_logger
from operation.models import Operation, OperationLog
from services import SimpleSwapClient
from services.seyeon import V1MovingAverageStrategy
from .wallet import WalletManager

getcontext().prec = 28

logger = setup_logger(__name__)


class OperationEngine:
    """OperationEngine is a class to manage operations"""

    HARPIE_API_URL: str = "http://127.0.0.1:8081/api"

    def __init__(self, operation: Operation, interval: int = 300) -> None:
        self.operation = operation
        self.interval = interval

        self.stable_wallet_manager = WalletManager(operation.stable_wallet).initialize()

        self.volatile_wallet_manager = WalletManager(
            operation.volatile_wallet
        ).initialize()

        self.cold_wallet_manager = WalletManager(operation.cold_wallet).initialize()

        self.simple_swap_client = SimpleSwapClient()

        self.strategy = V1MovingAverageStrategy(
            ticker=self.volatile_wallet_manager.ticker
        )

    def _get_signal(self) -> str:
        """
        Get trading signal from strategy service

        Returns:
            Signal as string: "buy", "sell", or "hold"
        """
        try:
            signal_data = self.strategy.signal(
                position=self.operation.latest_exchange_signal
            )
            signal = signal_data.get("signal", "hold").lower()

            logger.info(
                f"Trading signal received: {signal} - {signal_data.get('reason', 'No reason')}"
            )
            return signal
        except Exception as e:
            logger.error(f"Error getting trading signal: {str(e)}")
            return "hold"  # Default to hold on error

    def _send(
        self, wallet_manager: WalletManager, exchange_addr: str, amount: int | str
    ) -> None:
        _payload: dict = {"toAddress": exchange_addr, "amount": amount}

        req = requests.post(
            url=self.HARPIE_API_URL + f"/{wallet_manager.ticker}/send",
            params={"privKey": wallet_manager.credentials["privateKey"]},
            json=_payload,
        )
        if req.ok:
            logger.info(
                f"Transaction successful. Updating {wallet_manager.symbol} wallet balance!"
            )
            wallet_manager.refresh()
            return req.json()
        else:
            raise Exception(f"Failed to send transaction: {req.text}")

    def _log_exchange(self, pair: str, signal: str, public_id: str) -> None:
        self.operation.latest_exchange_pair = str(pair)
        self.operation.latest_exchange_signal = str(signal)
        self.operation.latest_exchange_public_id = str(public_id)
        self.operation.latest_exchange_status = str("waiting")
        self.operation.save()

        try:
            OperationLog.objects.create(
                operation=self.operation,
                message=f"Exchange {signal} {public_id} {pair}",
            )
        except Exception as e:
            logger.error(f"Error creating operation log: {str(e)}")

    def _execute_signal(
        self, signal: str, _amount: Optional[Decimal] = None
    ) -> Optional[dict]:
        if signal == "buy":
            _amount = self.stable_wallet_manager.balance if _amount == None else _amount
            # _amount = _amount - (_amount * Decimal("0.1"))

            _parameters: dict = {
                "ticker_from": self.stable_wallet_manager.ticker,
                "network_from": self.stable_wallet_manager.network,
                "ticker_to": self.volatile_wallet_manager.ticker,
                "network_to": self.volatile_wallet_manager.network,
                "amount": int(_amount),
                "address_to": self.volatile_wallet_manager.credentials["address"],
                "extra_id_to": self.volatile_wallet_manager.credentials["address"],
                "user_refund_address": self.stable_wallet_manager.credentials[
                    "address"
                ],
                "user_refund_extra_id": self.stable_wallet_manager.credentials[
                    "address"
                ],
            }

            # _exchange_check = self.simple_swap_client.check_exchange(**_parameters)
            _exchange: Optional[dict] = self.simple_swap_client.create_new_exchange(
                **_parameters
            )

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    wallet_manager=self.stable_wallet_manager,
                    exchange_addr=_exchange["addressFrom"],
                    amount=int(_amount),
                )
                self._log_exchange(
                    pair=f"{self.stable_wallet_manager.symbol}/{self.volatile_wallet_manager.symbol}",
                    signal=signal,
                    public_id=_exchange["id"],
                )
                return _exchange

        elif signal == "sell":
            if _amount is None:
                # remove 0.005 of the balance to pay fees on the main network
                _amount = self.volatile_wallet_manager.balance - Decimal("0.005")

            _parameters: dict = {
                "ticker_from": self.volatile_wallet_manager.ticker,
                "network_from": self.volatile_wallet_manager.network,
                "ticker_to": self.stable_wallet_manager.ticker,
                "network_to": self.stable_wallet_manager.network,
                "amount": str(_amount),
                "address_to": self.stable_wallet_manager.credentials["address"],
                "extra_id_to": self.stable_wallet_manager.credentials["address"],
                "user_refund_address": self.volatile_wallet_manager.credentials[
                    "address"
                ],
                "user_refund_extra_id": self.volatile_wallet_manager.credentials[
                    "address"
                ],
            }

            # _exchange_check = self.simple_swap_client.check_exchange(**_parameters)
            _exchange: Optional[dict] = self.simple_swap_client.create_new_exchange(
                **_parameters
            )

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    wallet_manager=self.volatile_wallet_manager,
                    exchange_addr=_exchange["addressFrom"],
                    amount=str(_amount),
                )
                self._log_exchange(
                    pair=f"{self.volatile_wallet_manager.symbol}/{self.stable_wallet_manager.symbol}",
                    signal=signal,
                    public_id=_exchange["id"],
                )
                return _exchange

        else:
            raise ValueError("Invalid signal")
        return None

    def take_profit(self) -> Optional[dict]:
        if self.stable_wallet_manager.balance >= (
            self.stable_wallet_manager.base_balance * 3
        ):
            logger.info("Taking profit")

            _amount = int(self.stable_wallet_manager.balance / 3)

            _parameters: dict = {
                "ticker_from": self.stable_wallet_manager.ticker,
                "network_from": self.stable_wallet_manager.network,
                "ticker_to": self.cold_wallet_manager.ticker,
                "network_to": self.cold_wallet_manager.network,
                "amount": _amount,
                "address_to": self.cold_wallet_manager.credentials["address"],
                "extra_id_to": self.cold_wallet_manager.credentials["address"],
                "user_refund_address": self.stable_wallet_manager.credentials[
                    "address"
                ],
                "user_refund_extra_id": self.stable_wallet_manager.credentials[
                    "address"
                ],
            }

            # _exchange_check = self.simple_swap_client.check_exchange(**_parameters)
            _exchange: Optional[dict] = self.simple_swap_client.create_new_exchange(
                **_parameters
            )

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    wallet_manager=self.stable_wallet_manager,
                    exchange_addr=_exchange["addressFrom"],
                    amount=int(_amount),
                )
                self._log_exchange(
                    pair=f"{self.stable_wallet_manager.symbol}/{self.volatile_wallet_manager.symbol}",
                    signal="securing_profits",
                    public_id=_exchange["id"],
                )

                self.stable_wallet_manager.refresh()

                self.stable_wallet_manager.base_balance = (
                    self.stable_wallet_manager.balance
                )
                return _exchange

    def execute(self) -> None:
        logger.info("Executing operation: %s", self.operation.name)

        logger.info(
            f"Stable Wallet balance ({self.stable_wallet_manager.symbol}): {self.stable_wallet_manager.balance}"
        )
        logger.info(
            f"Volatile Wallet balance ({self.volatile_wallet_manager.symbol}): {self.volatile_wallet_manager.balance}"
        )

        if not self.stable_wallet_manager.balance:
            logger.error(
                f"Stable Wallet ({self.stable_wallet_manager.symbol}) balance is zero"
            )
            return

        if not self.volatile_wallet_manager.balance:
            logger.error(
                f"Volatile Wallet ({self.volatile_wallet_manager.symbol}) balance is zero"
            )
            return

        if (
            self.operation.latest_exchange_status != "finished"
        ) and self.operation.latest_exchange_public_id:
            result = self.simple_swap_client.get_exchange_by_id(
                self.operation.latest_exchange_public_id
            )

            self.operation.latest_exchange_status = result["status"]
            self.operation.save()

            self.stable_wallet_manager.refresh()
            self.volatile_wallet_manager.refresh()

            if not result["status"] == "finished":
                logger.error("Exchange status isn't finished yet")
                return

        signal = self._get_signal()

        if signal == self.operation.latest_exchange_signal:
            return

        if signal != "hold":
            # self._execute_signal(signal)  # TEMPORARY STOPPED
            self.stable_wallet_manager.refresh()
            self.volatile_wallet_manager.refresh()

        self.take_profit()


if __name__ == "__main__":
    logger.info("Daemon started")

    try:
        operation = Operation.objects.get(name="genesis")
        engine = OperationEngine(operation)
    except Exception as e:
        logger.error(f"Error getting operation: {str(e)}")
        sys.exit(1)
    try:
        while True:
            try:
                engine.execute()
            except Exception as e:
                logger.error(f"Error executing operation: {str(e)}")
            time.sleep(engine.interval)
    except KeyboardInterrupt:
        logger.info("Daemon stopped")
