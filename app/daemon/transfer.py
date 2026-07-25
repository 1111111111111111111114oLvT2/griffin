"""Manual wallet-to-wallet transfer/swap service.

Reuses the same building blocks the trading engine uses (WalletManager,
SimpleSwapClient, Harpie sign+send) for an on-demand, non-strategy-driven
move of funds between two registered wallets -- e.g. swapping SOL back to
USDT without opening two wallet apps by hand.

Safety is automatic, not a manual confirmation step: every transfer is
checked against the source balance and, for cross-asset/cross-network
moves, against SimpleSwap's exchange range before anything is sent. Every
attempt (rejected, failed, or succeeded) is recorded in WalletTransferLog.
"""

from dataclasses import dataclass
from decimal import Decimal

from griffin.logger import setup_logger
from operation.models import Wallet as WalletModel
from operation.models import WalletTransferLog
from services import SimpleSwapClient, send_email

from .wallet import WalletManager, build_exchange_parameters, sign_and_send

logger = setup_logger(__name__)

# inquisitor: SimpleSwap's /v3/ranges response key names for min/max could
# not be verified here (docs site is client-rendered, API requires a real
# key). These are the plausible variants; if none match, the guard below
# fails closed (rejects) instead of silently treating an unparsed response
# as "no limit". Confirm the real keys with a live API call and trim this
# list down to the one that's actually correct.
_RANGE_MIN_KEYS = ("min", "minAmount", "min_amount")
_RANGE_MAX_KEYS = ("max", "maxAmount", "max_amount")


class TransferRejected(Exception):
    """Raised when an automatic guardrail blocks a transfer before anything is sent."""


@dataclass
class TransferResult:
    log: WalletTransferLog

    @property
    def ok(self) -> bool:
        return self.log.status == WalletTransferLog.Status.SUCCESS


def _extract_range_bound(data: dict, keys: tuple[str, ...]) -> Decimal | None:
    for key in keys:
        if key in data and data[key] is not None:
            return Decimal(str(data[key]))
    return None


class WalletTransferService:
    def __init__(self, simple_swap_client: SimpleSwapClient | None = None) -> None:
        self.simple_swap_client = simple_swap_client or SimpleSwapClient()

    def transfer(
        self,
        from_wallet_model: WalletModel,
        to_wallet_model: WalletModel,
        amount: Decimal | None = None,
    ) -> TransferResult:
        """Move `amount` (or the full balance, if None) from one registered
        wallet to another, swapping via SimpleSwap when the ticker/network
        differ. Never raises: every outcome is captured in the returned
        TransferResult and in WalletTransferLog."""
        from_wallet = WalletManager(from_wallet_model).initialize()
        to_wallet = WalletManager(to_wallet_model).initialize()

        ticker_from = from_wallet.ticker
        ticker_to = to_wallet.ticker
        resolved_amount = amount if amount is not None else from_wallet.balance

        try:
            self._guard(from_wallet, to_wallet, resolved_amount)
        except TransferRejected as e:
            return self._record(
                from_wallet_model,
                to_wallet_model,
                resolved_amount,
                ticker_from,
                ticker_to,
                WalletTransferLog.Status.REJECTED,
                str(e),
                notify=True,
            )

        try:
            exchange_id = None
            same_asset = (
                from_wallet.ticker == to_wallet.ticker
                and from_wallet.network == to_wallet.network
            )

            if same_asset:
                sign_and_send(
                    from_wallet, to_wallet.credentials["address"], str(resolved_amount)
                )
            else:
                parameters = build_exchange_parameters(
                    from_wallet, to_wallet, str(resolved_amount)
                )
                exchange = self.simple_swap_client.create_new_exchange(**parameters)
                if not exchange:
                    raise RuntimeError("SimpleSwap did not return an exchange")
                exchange_id = exchange["id"]
                sign_and_send(from_wallet, exchange["addressFrom"], str(resolved_amount))

            _ = from_wallet.refresh()
            _ = to_wallet.refresh()

            return self._record(
                from_wallet_model,
                to_wallet_model,
                resolved_amount,
                ticker_from,
                ticker_to,
                WalletTransferLog.Status.SUCCESS,
                "",
                exchange_id=exchange_id,
                notify=False,
            )

        except Exception as e:
            return self._record(
                from_wallet_model,
                to_wallet_model,
                resolved_amount,
                ticker_from,
                ticker_to,
                WalletTransferLog.Status.FAILED,
                str(e),
                notify=True,
            )

    def _guard(
        self, from_wallet: WalletManager, to_wallet: WalletManager, amount: Decimal
    ) -> None:
        if amount <= 0:
            raise TransferRejected(f"amount must be positive, got {amount}")

        if amount > from_wallet.balance:
            raise TransferRejected(
                f"amount {amount} exceeds available balance "
                f"{from_wallet.balance} in {from_wallet.symbol}"
            )

        same_asset = (
            from_wallet.ticker == to_wallet.ticker
            and from_wallet.network == to_wallet.network
        )
        if same_asset:
            return

        try:
            exchange_range = self.simple_swap_client.get_exchange_range(
                ticker_from=from_wallet.ticker,
                ticker_to=to_wallet.ticker,
                network_from=from_wallet.network,
                network_to=to_wallet.network,
            )
        except Exception as e:
            raise TransferRejected(f"could not verify exchange range: {e}") from e

        min_amount = _extract_range_bound(exchange_range, _RANGE_MIN_KEYS)
        max_amount = _extract_range_bound(exchange_range, _RANGE_MAX_KEYS)

        if min_amount is None and max_amount is None:
            raise TransferRejected(
                "could not parse SimpleSwap exchange range response "
                f"({exchange_range!r}); refusing to guess at min/max limits"
            )

        if min_amount is not None and amount < min_amount:
            raise TransferRejected(
                f"amount {amount} is below SimpleSwap minimum {min_amount}"
            )
        if max_amount is not None and amount > max_amount:
            raise TransferRejected(
                f"amount {amount} is above SimpleSwap maximum {max_amount}"
            )

    def _record(
        self,
        from_wallet_model: WalletModel,
        to_wallet_model: WalletModel,
        amount: Decimal,
        ticker_from: str,
        ticker_to: str,
        status: str,
        message: str,
        exchange_id: str | None = None,
        notify: bool = False,
    ) -> TransferResult:
        log = WalletTransferLog.objects.create(
            from_wallet=from_wallet_model,
            to_wallet=to_wallet_model,
            amount=amount,
            ticker_from=ticker_from,
            ticker_to=ticker_to,
            exchange_id=exchange_id,
            status=status,
            message=message,
        )

        if status == WalletTransferLog.Status.SUCCESS:
            logger.info(f"Transfer completed: {amount} {ticker_from} -> {ticker_to}")
        else:
            logger.error(f"Transfer {status.lower()}: {message}")

        if notify:
            try:
                send_email(
                    f"Griffin - Transfer {status.lower()}: {ticker_from}->{ticker_to}",
                    f"<p><strong>Amount:</strong> {amount} {ticker_from}</p>"
                    f"<p><strong>To:</strong> {ticker_to}</p>"
                    f"<p><strong>Status:</strong> {status}</p>"
                    f"<p><strong>Detail:</strong> {message}</p>",
                )
            except Exception as e:
                logger.error(f"Failed to send transfer notification email: {e}")

        return TransferResult(log=log)
