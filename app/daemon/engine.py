import os, sys, json, django, time, requests

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'griffin.settings')
django.setup()

from griffin import setup_logger
from operation.models import Operation
from utils.env_var_fallback import get_env_var_with_fallback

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
        return "BUY"

    def execute(self) -> None:
        logger.info("Executing operation: %s", self.operation.name)

        # priv = wallet["privateKey"]
        # pub = wallet["publicKey"]
        # addr = wallet["address"]

        logger.info(f"Stable Wallet balance ({self.stable_wallet_symbol}): {self.stable_wallet_balance}")

        logger.info(f"Volatile Wallet balance ({self.volatile_wallet_symbol}): {self.volatile_wallet_balance}")

        if not self.stable_wallet_balance:
            logger.error("Stable Wallet balance is zero")
            return

        if not self.volatile_wallet_balance:
            logger.error("Volatile Wallet balance is zero")
            return

        signal = self._get_signal()

        if signal == "buy":
            # self._buy()
            ...
        elif signal == "sell":
            # self._sell()
            ...
        elif signal == "hold":
            # self._hold()
            ...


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
