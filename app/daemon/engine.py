import os, sys, json, django, time, requests
from decimal import Decimal, getcontext

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'griffin.settings')
django.setup()

from griffin import setup_logger
from operation.models import Operation, OperationLog
from utils.env_var_fallback import get_env_var_with_fallback
from services import SimpleSwapClient

getcontext().prec = 28

logger = setup_logger(__name__)

class OperationEngine:

    HARPIE_API_URL: str = "http://127.0.0.1:8081/api"

    @staticmethod
    def _import_wallet(env) -> dict:
        raw = get_env_var_with_fallback(
            secret_name=env,default_value=''
        )
        return json.loads(str(raw))

    def __init__(
        self,
        operation: Operation,
        interval: int = 300
    ) -> None:
        # OperationEngine
        self.operation = operation
        self.interval = interval

        # Wallets
        self.stable_wallet = self._import_wallet(
            operation.stable_wallet.wallet_json_variable_name
        )
        self.stable_wallet_balance = self._get_balance(
            self.operation.stable_wallet.crypto.network,
            self.stable_wallet
        )
        self.stable_wallet_symbol = f"{self.operation.stable_wallet.crypto.ticker}-{self.operation.stable_wallet.crypto.network}"

        self.volatile_wallet = self._import_wallet(
            operation.volatile_wallet.wallet_json_variable_name
        )
        self.volatile_wallet_balance = self._get_balance(
            self.operation.volatile_wallet.crypto.network,
            self.volatile_wallet
        )
        self.volatile_wallet_symbol = f"{self.operation.volatile_wallet.crypto.ticker}-{self.operation.volatile_wallet.crypto.network}"

        # SimpleSwapClient
        self.simple_swap_client = SimpleSwapClient()

    def _get_balance(self, network, wallet):
        req = requests.get(
            url=self.HARPIE_API_URL + f"/{network}/balance",
            params={'privKey': wallet["privateKey"]}
        )
        if req.ok:
            return req.json()[network]
        else:
            raise Exception(f"Failed to get balance: {req.text}")

    def _get_signal(self) -> str:
        # TODO: Implement signal retrieval logic
        return "BUY"

    def _send(self, network: str, wallet: dict, exchange_addr: str, amount: None | Decimal | float) -> None:
        _payload: dict = {
            "toAddress": exchange_addr,
            "amount": amount
        }

        req = requests.post(
            url=self.HARPIE_API_URL + f"/{network}/send",
            params={'privKey': wallet["privateKey"]},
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

    def _execute_signal(self, signal: str, _amount: None | Decimal | float = None) -> dict | None:
        if signal == "buy":
            _parameters: dict = {
                "ticker_from": self.operation.stable_wallet.crypto.ticker,  # Stable Wallet
                "network_from": self.operation.stable_wallet.crypto.network,  # Stable Wallet
                "ticker_to": self.operation.volatile_wallet.crypto.ticker,  # Volatile Wallet
                "network_to": self.operation.volatile_wallet.crypto.network,  # Volatile Wallet
                "amount": _amount if _amount else self.stable_wallet_balance,  # Stable Wallet
                "address_to": self.volatile_wallet["address"],  # Volatile Wallet
                "extra_id_to": self.volatile_wallet["address"],  # Volatile Wallet
                "user_refund_address": self.stable_wallet["address"],  # Stable Wallet
                "user_refund_extra_id": self.stable_wallet["address"],  # Stable Wallet
                # custom_fee=0.0001
            }

            # TODO: Implement 'check exchange's parameters'
            # ...

            _exchange: dict | None = self.simple_swap_client.create_new_exchange(**_parameters)

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    network=self.stable_wallet.crypto.network,
                    wallet=self.stable_wallet,
                    exchange_addr=_exchange['addressFrom'],
                    amount=_amount
                )
                self._log_exchange(pair=self.stable_wallet_symbol, signal=signal, public_id=_exchange['publicId'])
        elif signal == "sell":
            if not _amount:
                # remove 2% of the balance to pay fees on the main network
                _amount = Decimal(self.volatile_wallet_balance) - (Decimal(self.volatile_wallet_balance) * Decimal("0.02"))

            _parameters: dict = {
                "ticker_from": self.volatile_wallet.crypto.ticker,  # Volatile Wallet
                "network_from": self.volatile_wallet.crypto.network,  # Volatile Wallet
                "ticker_to": self.stable_wallet.crypto.ticker,   # Stable Wallet
                "network_to": self.stable_wallet.crypto.network,   # Stable Wallet
                "amount": _amount,  # Volatile Wallet
                "address_to": self.volatile_wallet["address"],  # Volatile Wallet
                "extra_id_to": self.volatile_wallet["address"],  # Volatile Wallet
                "user_refund_address": self.stable_wallet["address"],  # Stable Wallet
                "user_refund_extra_id": self.stable_wallet["address"],  # Stable Wallet
                # custom_fee=0.0001
            }

            # TODO: Implement 'check exchange's parameters'
            # ...

            _exchange: dict | None = self.simple_swap_client.create_new_exchange(**_parameters)

            if _exchange:
                logger.info("Exchange created successfully")
                self._send(
                    network=self.volatile_wallet.crypto.network,
                    wallet=self.volatile_wallet,
                    exchange_addr=_exchange['addressFrom'],
                    amount=_amount
                )
                self._log_exchange(pair=self.volatile_wallet_symbol, signal=signal, public_id=_exchange['publicId'])
        else:
            raise ValueError("Invalid signal")

    def execute(self) -> None:
        logger.info("Executing operation: %s", self.operation.name)

        logger.info(f"Stable Wallet balance ({self.stable_wallet_symbol}): {self.stable_wallet_balance}")

        logger.info(f"Volatile Wallet balance ({self.volatile_wallet_symbol}): {self.volatile_wallet_balance}")

        if not self.stable_wallet_balance:
            logger.error("Stable Wallet balance is zero")
            return

        if not self.volatile_wallet_balance:
            logger.error("Volatile Wallet balance is zero")
            return

        if self.operation.latest_exchange_status != "finished" and self.operation.latest_exchange_id:  # ExchangeStatus.SUCCESS
            result = self.simple_swap_client.get_exchange_by_id(self.operation.latest_exchange_id)

            if not result["status"] == "finished":
                logger.error("Exchange status isn't finished yet")
                return

        signal = self._get_signal()

        if signal == self.operation.latest_exchange_signal:
            return

        if not signal == "hold":
            execution_id = self._execute_signal(signal)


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
