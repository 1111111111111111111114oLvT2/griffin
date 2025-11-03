import os
import sys
import django
import time
import json
import requests
from decimal import Decimal, getcontext
from typing import Optional, Dict, Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "griffin.settings")
django.setup()

from griffin.logger import setup_logger
from griffin.settings import GRIFFIN_HARPIE_API_URL
from utils.env_var_fallback import get_env_var_with_fallback
from operation.models import Operation, OperationLog
from services import SimpleSwapClient, resend
from services.seyeon import SignalResult, V1MovingAverageStrategy
from .wallet import WalletManager

getcontext().prec = 28

logger = setup_logger(__name__)


class OperationEngine:
    """Trading operation engine with clean separation of concerns"""

    HARPIE_API_URL = GRIFFIN_HARPIE_API_URL
    PROFIT_MULTIPLIER = 3  # Take profit when balance >= base_balance * 3
    NETWORK_FEE = Decimal("0.005")  # Network fee buffer

    def __init__(self, operation: Operation, interval: int = 300) -> None:
        self.operation = operation
        self.interval = interval
        self.resend_to = list(
            str(
                get_env_var_with_fallback(
                    secret_name="GRIFFIN_RESEND_TO", default_value=""
                )
            ).split(",")
        )
        self._initialize_operation()
        self._initialize_wallets()
        self._initialize_services()

    def _initialize_operation(self) -> None:
        """Initialize operation signal result"""
        if not self.operation.signal_result:
            self.operation.signal_result = {}
            self.operation.save()

    def _initialize_wallets(self) -> None:
        """Initialize wallet managers"""
        try:
            self.stable_wallet = WalletManager(
                self.operation.stable_wallet
            ).initialize()
            self.volatile_wallet = WalletManager(
                self.operation.volatile_wallet
            ).initialize()
            self.cold_wallet = WalletManager(self.operation.cold_wallet).initialize()
        except Exception as e:
            logger.error(f"Failed to initialize wallets: {e}")
            self._send_error_email(str(e), "Wallet initialization")
            raise

    def _initialize_services(self) -> None:
        """Initialize external services"""
        self.simple_swap_client = SimpleSwapClient()
        self.strategy = V1MovingAverageStrategy(ticker=self.volatile_wallet.ticker)

    def _send_error_email(self, error_message: str, context: str = "") -> None:
        """Send simple error notification email"""
        try:
            for recipient in self.resend_to:
                params: resend.Emails.SendParams = {
                    "from": "onboarding@resend.dev",
                    "to": recipient,
                    "subject": f"🚨 Griffin - ERROR in Operation: {self.operation.name}",
                    "html": f"""
                    <h2>ERROR DETECTED</h2>
                    <p><strong>Operation:</strong> {self.operation.name}</p>
                    <p><strong>Context:</strong> {context}</p>
                    <p><strong>Error:</strong> {error_message}</p>
                    <p><strong>Date/Time:</strong> {time.strftime("%Y-%m-%d %H:%M:%S")}</p>
                    """,
                }
                resend.Emails.send(params)
        except Exception as e:
            logger.error(f"Failed to send error email: {e}")

    def _get_trading_signal(self) -> SignalResult:
        """Get trading signal from strategy"""
        try:
            position = self.operation.signal_result.get("position")
            signal_data = self.strategy.signal(position=position)

            logger.info(
                f"Trading signal: {signal_data.get('signal', 'hold')} - "
                f"{signal_data.get('reason', 'No reason')}"
            )
            return signal_data

        except Exception as e:
            logger.error(f"Error getting trading signal: {e}")
            self._send_error_email(str(e), "Trading signal retrieval")
            return self._create_error_signal(str(e))

    def _create_error_signal(self, error_msg: str) -> SignalResult:
        """Create error signal result"""
        return SignalResult(
            signal="hold",
            reason=f"Error: {error_msg}",
            current_price=0.0,
            ma_value=None,
            ma_threshold=None,
            position=None,
            analysis_date="",
            strategy_params={},
        )

    def _sign_transaction(
        self, wallet: WalletManager, to_address: str, amount: str | int
    ) -> dict:
        """Send transaction via Harpie API"""
        payload = {"toAddress": to_address, "amount": amount}

        try:
            response = requests.post(
                url=f"{self.HARPIE_API_URL}/{wallet.ticker}/send",
                params={"privKey": wallet.credentials["privateKey"]},
                json=payload,
                timeout=70,
            )

            if response.ok:
                logger.info(f"Transaction successfully signed for {wallet.symbol}")
                wallet.refresh()
                return response.json()
            else:
                error_msg = (
                    f"Transaction signing failed for {wallet.symbol}: {response.text}"
                )
                self._send_error_email(error_msg, "Transaction signing")
                raise Exception(error_msg)

        except requests.RequestException as e:
            error_msg = f"Network error during transaction: {e}"
            self._send_error_email(error_msg, "Network error in transaction")
            raise Exception(error_msg)

    def _log_exchange_operation(
        self, pair: str, signal_result: SignalResult, public_id: str
    ) -> None:
        """Log exchange operation details"""
        self.operation.latest_exchange_pair = pair
        self.operation.signal_result = signal_result
        self.operation.latest_exchange_public_id = public_id
        self.operation.latest_exchange_status = "waiting"
        self.operation.save()

        try:
            OperationLog.objects.create(
                operation=self.operation,
                message={
                    "signal_result": signal_result,
                    "latest_exchange_pair": pair,
                    "latest_exchange_public_id": public_id,
                },
            )

            for recipient in self.resend_to:
                params: resend.Emails.SendParams = {
                    "from": "onboarding@resend.dev",
                    "to": recipient,
                    "subject": f"Griffin - Trading Operation: {signal_result['signal'].upper()} - {pair}",
                    "html": f"""
                    <p><strong>Trading Executed</strong></p>
                    <ul>
                        <li><strong>Action:</strong> {signal_result["signal"].upper()}</li>
                        <li><strong>Pair:</strong> {pair}</li>
                        <li><strong>Reason:</strong> {signal_result.get("reason", "N/A")}</li>
                        <li><strong>Current Price:</strong> {signal_result.get("current_price", "N/A")}</li>
                    </ul>
                    """,
                }
                _email: resend.Email = resend.Emails.send(params)
        except Exception as e:
            logger.error(f"Failed to create operation log: {e}")
            self._send_error_email(str(e), "Operation log creation")

    def _create_exchange_parameters(
        self, from_wallet: WalletManager, to_wallet: WalletManager, amount: str | int
    ) -> Dict[str, Any]:
        """Create standardized exchange parameters"""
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

    def _execute_buy_signal(self, signal_result: SignalResult) -> Optional[dict]:
        """Execute buy signal"""
        amount = int(self.stable_wallet.balance)
        if amount <= 0:
            logger.warning("Insufficient stable wallet balance for buy")
            return None

        parameters = self._create_exchange_parameters(
            self.stable_wallet, self.volatile_wallet, amount
        )

        exchange = self.simple_swap_client.create_new_exchange(**parameters)

        if exchange:
            logger.info("Buy exchange created successfully")
            self._sign_transaction(self.stable_wallet, exchange["addressFrom"], amount)
            pair = f"{self.stable_wallet.symbol}/{self.volatile_wallet.symbol}"
            self._log_exchange_operation(pair, signal_result, exchange["id"])
            return exchange

        return None

    def _execute_sell_signal(self, signal_result: SignalResult) -> Optional[dict]:
        """Execute sell signal"""
        available_balance = self.volatile_wallet.balance - self.NETWORK_FEE

        if available_balance <= 0:
            logger.warning("Insufficient volatile wallet balance for sell")
            return None

        amount = str(available_balance)
        parameters = self._create_exchange_parameters(
            self.volatile_wallet, self.stable_wallet, amount
        )

        exchange = self.simple_swap_client.create_new_exchange(**parameters)

        if exchange:
            logger.info("Sell exchange created successfully")
            self._sign_transaction(
                self.volatile_wallet, exchange["addressFrom"], amount
            )
            pair = f"{self.volatile_wallet.symbol}/{self.stable_wallet.symbol}"
            self._log_exchange_operation(pair, signal_result, exchange["id"])
            return exchange

        return None

    def _execute_trading_signal(self, signal_result: SignalResult) -> Optional[dict]:
        """Execute trading signal based on type"""
        if signal_result["signal"] == "buy":
            return self._execute_buy_signal(signal_result)
        elif signal_result["signal"] == "sell":
            return self._execute_sell_signal(signal_result)
        else:
            logger.warning(f"No action required for signal: {signal_result['signal']}")
            return None

    def _should_take_profit(self) -> bool:
        """Check if profit taking conditions are met"""
        return (
            self.stable_wallet.balance
            >= self.stable_wallet.base_balance * self.PROFIT_MULTIPLIER
        )

    def _execute_take_profit(self) -> Optional[dict]:
        """Execute profit taking operation"""
        if not self._should_take_profit():
            return None

        logger.info("Taking profit - conditions met")

        profit_amount = int(self.stable_wallet.balance / 3)
        parameters = self._create_exchange_parameters(
            self.stable_wallet, self.cold_wallet, profit_amount
        )

        exchange = self.simple_swap_client.create_new_exchange(**parameters)

        if exchange:
            logger.info("Profit-taking exchange created successfully")

            self._sign_transaction(
                self.stable_wallet, exchange["addressFrom"], profit_amount
            )

            profit_signal = SignalResult(
                signal="take_profit",
                reason="Profit taking triggered",
                current_price=0.0,
                ma_value=None,
                ma_threshold=None,
                position=None,
                analysis_date="",
                strategy_params={},
            )

            pair = f"{self.stable_wallet.symbol}/{self.cold_wallet.symbol}"
            self._log_exchange_operation(pair, profit_signal, exchange["id"])

            self.stable_wallet.refresh()
            self.volatile_wallet.refresh()

            self.stable_wallet.base_balance = self.stable_wallet.balance

            return exchange

        return None

    def _check_pending_exchange(self) -> bool:
        """Check if there's a pending exchange that needs to complete"""
        if (
            self.operation.latest_exchange_status != "finished"
            and self.operation.latest_exchange_public_id
        ):
            try:
                result = self.simple_swap_client.get_exchange_by_id(
                    self.operation.latest_exchange_public_id
                )

                self.operation.latest_exchange_status = result["status"]
                self.operation.save()

                if result["status"] != "finished":
                    logger.info(
                        f"Exchange {self.operation.latest_exchange_public_id} still pending"
                    )
                    return True
                else:
                    logger.info(
                        f"Exchange {self.operation.latest_exchange_public_id} completed"
                    )

                    self.stable_wallet.refresh()
                    self.volatile_wallet.refresh()

            except Exception as e:
                logger.error(f"Error checking exchange status: {e}")
                self._send_error_email(str(e), "Exchange status verification")
                return True

        return False

    def _validate_wallet_balances(self) -> bool:
        """Validate that wallets have sufficient balances"""
        if self.stable_wallet.balance <= 0 and self.volatile_wallet.balance <= 0:
            logger.error(
                f"Stable and Volatile wallet ({self.stable_wallet.symbol}) has zero balance"
            )
            return False

        return True

    def execute(self) -> None:
        """Main execution loop for the trading operation"""
        logger.info(f"Executing operation: {self.operation.name}")

        try:
            logger.info(
                f"Balances - Stable ({self.stable_wallet.symbol}): {self.stable_wallet.balance}, "
                f"Volatile ({self.volatile_wallet.symbol}): {self.volatile_wallet.balance}"
            )

            if self._check_pending_exchange():
                return

            if not self._validate_wallet_balances():
                return

            signal_result = self._get_trading_signal()

            current_signal = self.operation.signal_result.get("signal", "")
            if signal_result["signal"] == current_signal:
                logger.info("Signal unchanged, skipping execution")
                return

            if signal_result["signal"] != "hold":
                if self._execute_trading_signal(signal_result):
                    self.stable_wallet.refresh()
                    self.volatile_wallet.refresh()

            self._execute_take_profit()

        except Exception as e:
            logger.error(f"Error during operation execution: {e}")
            self._send_error_email(str(e), "Main operation execution")


if __name__ == "__main__":
    logger.info("Trading daemon started")

    try:
        operation = Operation.objects.get(name="genesis")
        engine = OperationEngine(operation)
    except Operation.DoesNotExist:
        logger.error("Operation 'genesis' not found")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error initializing operation: {e}")
        try:
            for recipient in str(
                get_env_var_with_fallback(
                    secret_name="GRIFFIN_RESEND_TO", default_value=""
                )
            ).split(","):
                params: resend.Emails.SendParams = {
                    "from": "onboarding@resend.dev",
                    "to": recipient,
                    "subject": "🚨 Griffin - INITIALIZATION ERROR",
                    "html": f"<h2>🚨 DAEMON INITIALIZATION ERROR</h2><p><strong>Error:</strong> {e}</p>",
                }
                resend.Emails.send(params)
        except:
            pass
        sys.exit(1)

    try:
        while True:
            try:
                engine.operation.refresh_from_db()
                if engine.operation.is_active:
                    engine.execute()
                else:
                    logger.info(
                        f"Operation '{engine.operation.name}' is inactive, skipping execution"
                    )
            except Exception as e:
                logger.error(f"Error in execution loop: {e}")
                try:
                    engine._send_error_email(str(e), "Execution loop")
                except:
                    pass

            time.sleep(engine.interval)

    except KeyboardInterrupt:
        logger.info("Trading daemon stopped by user")
    except Exception as e:
        logger.error(f"Fatal error in daemon: {e}")
        try:
            for recipient in str(
                get_env_var_with_fallback(
                    secret_name="GRIFFIN_RESEND_TO", default_value=""
                )
            ).split(","):
                params: resend.Emails.SendParams = {
                    "from": "onboarding@resend.dev",
                    "to": recipient,
                    "subject": "🚨 Griffin - FATAL ERROR",
                    "html": f"<h2>FATAL ERROR in daemon</h2><p><strong>Error:</strong> {e}</p>",
                }
                resend.Emails.send(params)
        except:
            pass
        sys.exit(1)
