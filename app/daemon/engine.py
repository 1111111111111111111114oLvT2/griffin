# ruff: noqa: E402
import os
import sys
import time
from decimal import Decimal, getcontext
from typing import Any

import django
import requests

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ = os.environ.setdefault("DJANGO_SETTINGS_MODULE", "griffin.settings")
django.setup()


from griffin.logger import setup_logger
from operation.models import Operation, OperationLog
from services import SimpleSwapClient, resend
from services.seyeon import SignalResult, V1MovingAverageStrategy, open_position
from utils.env_var_fallback import get_env_var_with_fallback

from .wallet import WalletManager, build_exchange_parameters, sign_and_send

getcontext().prec = 28

logger = setup_logger(__name__)


class OperationEngine:
    """Trading operation engine with clean separation of concerns"""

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
            self.send_error_email(str(e), "Wallet initialization")
            raise

    def _initialize_services(self) -> None:
        """Initialize external services"""
        self.simple_swap_client = SimpleSwapClient()
        self.strategy = V1MovingAverageStrategy(ticker=self.volatile_wallet.ticker)

    def send_error_email(self, error_message: str, context: str = "") -> None:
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
                _ = resend.Emails.send(params)
        except Exception as e:
            logger.error(f"Failed to send error email: {e}")

    def _get_trading_signal(self) -> SignalResult:
        """Get trading signal from strategy"""
        try:
            position = self.operation.signal_result.get("position")
            signal_data = self.strategy.signal(position=position)

            logger.info(
                f"Trading signal: {signal_data.get('signal', 'hold')} - {signal_data.get('reason', 'No reason')}"
            )
            return signal_data

        except Exception as e:
            logger.error(f"Error getting trading signal: {e}")
            self.send_error_email(str(e), "Trading signal retrieval")
            return self._create_error_signal(str(e))

    def _persist_signal_result(self, signal_result: SignalResult) -> None:
        """Persist the latest signal result, including position state mutated
        in place by the strategy (e.g. trailing-stop peak price tracking)"""
        self.operation.signal_result = signal_result
        self.operation.save()

    def _record_position_open(self, buy_price: float) -> None:
        """Record a newly opened position so the strategy can track it
        (stop-loss/trailing-stop) on subsequent cycles"""
        position = open_position(
            qty=float(self.volatile_wallet.balance), buy_price=buy_price
        )
        self.operation.signal_result["position"] = position
        self.operation.save()

    def _record_position_close(self) -> None:
        """Clear the position after it has been sold"""
        self.operation.signal_result["position"] = None
        self.operation.save()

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
    ) -> dict[str, str] | None:
        """Send transaction via Harpie API"""
        try:
            result = sign_and_send(wallet, to_address, amount)
            logger.info(f"Transaction successfully signed for {wallet.symbol}")
            _ = wallet.refresh()
            return result
        except requests.HTTPError as e:
            body = e.response.text if e.response is not None else str(e)
            error_msg = f"Transaction signing failed for {wallet.symbol}: {body}"
            self.send_error_email(error_msg, "Transaction signing")
            raise Exception(error_msg) from e
        except requests.RequestException as e:
            error_msg = f"Network error during transaction: {e}"
            self.send_error_email(error_msg, "Network error in transaction")
            raise Exception(error_msg) from e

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
            _ = OperationLog.objects.create(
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
                _email = resend.Emails.send(params)
        except Exception as e:
            logger.error(f"Failed to create operation log: {e}")
            self.send_error_email(str(e), "Operation log creation")

    def _create_exchange_parameters(
        self, from_wallet: WalletManager, to_wallet: WalletManager, amount: str | int
    ) -> dict[str, Any]:
        """Create standardized exchange parameters"""
        return build_exchange_parameters(from_wallet, to_wallet, amount)

    def _execute_buy_signal(self, signal_result: SignalResult) -> dict | None:
        """Execute buy signal"""
        if self.stable_wallet.balance <= 0:
            logger.warning("Insufficient stable wallet balance for buy")
            return None

        amount = str(self.stable_wallet.balance)
        parameters = self._create_exchange_parameters(
            self.stable_wallet, self.volatile_wallet, amount
        )

        exchange = self.simple_swap_client.create_new_exchange(**parameters)

        if exchange:
            logger.info("Buy exchange created successfully")
            _ = self._sign_transaction(
                self.stable_wallet, exchange["addressFrom"], amount
            )
            pair = f"{self.stable_wallet.symbol}/{self.volatile_wallet.symbol}"
            self._log_exchange_operation(pair, signal_result, exchange["id"])
            return exchange

        return None

    def _execute_sell_signal(self, signal_result: SignalResult) -> dict | None:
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
            _ = self._sign_transaction(
                self.volatile_wallet, exchange["addressFrom"], amount
            )
            pair = f"{self.volatile_wallet.symbol}/{self.stable_wallet.symbol}"
            self._log_exchange_operation(pair, signal_result, exchange["id"])
            return exchange

        return None

    def _execute_trading_signal(self, signal_result: SignalResult) -> dict | None:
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

    def _execute_take_profit(self) -> dict[str, str | int] | None:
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

            _ = self._sign_transaction(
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

            _ = self.stable_wallet.refresh()
            _ = self.volatile_wallet.refresh()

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

                    _ = self.stable_wallet.refresh()
                    _ = self.volatile_wallet.refresh()

            except Exception as e:
                logger.error(f"Error checking exchange status: {e}")
                self.send_error_email(str(e), "Exchange status verification")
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

    def _validate_position_consistency(self) -> None:
        """Alert if the volatile wallet holds a balance with no tracked
        position. This exact drift (a real holding with no Position record)
        let a position run with zero stop-loss/trailing-stop protection for
        months in production, so it is checked every cycle."""
        if self.volatile_wallet.balance > 0 and not self.operation.signal_result.get(
            "position"
        ):
            msg = (
                f"Volatile wallet ({self.volatile_wallet.symbol}) holds "
                f"{self.volatile_wallet.balance} with no tracked position - "
                "stop-loss/trailing-stop cannot be enforced until this is seeded."
            )
            logger.error(msg)
            self.send_error_email(msg, "Position consistency check")

    def execute(self) -> None:
        """Main execution loop for the trading operation"""
        logger.info(f"Executing operation: {self.operation.name}")

        try:
            logger.info(
                f"Balances - Stable ({self.stable_wallet.symbol}): {self.stable_wallet.balance}, Volatile ({self.volatile_wallet.symbol}): {self.volatile_wallet.balance}"
            )

            if self._check_pending_exchange():
                return

            if not self._validate_wallet_balances():
                return

            self._validate_position_consistency()

            signal_result = self._get_trading_signal()

            current_signal = self.operation.signal_result.get("signal", "")
            signal_changed = signal_result["signal"] != current_signal
            self._persist_signal_result(signal_result)

            if not signal_changed:
                logger.info("Signal unchanged, skipping trade execution")
            elif signal_result["signal"] != "hold":
                if self._execute_trading_signal(signal_result):
                    _ = self.stable_wallet.refresh()
                    _ = self.volatile_wallet.refresh()

                    if signal_result["signal"] == "buy":
                        self._record_position_open(signal_result["current_price"])
                    elif signal_result["signal"] == "sell":
                        self._record_position_close()

            # Take-profit must be evaluated every cycle, independent of
            # whether the trading signal changed, otherwise it never fires
            # once a signal (e.g. "buy"/"sell") persists across cycles.
            _ = self._execute_take_profit()

        except Exception as e:
            logger.error(f"Error during operation execution: {e}")
            _ = self.send_error_email(str(e), "Main operation execution")
