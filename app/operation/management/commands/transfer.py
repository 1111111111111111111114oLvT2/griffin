from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError

from operation.models import Wallet


class Command(BaseCommand):
    help = "Transfer or swap funds directly between two registered wallets."

    def add_arguments(self, parser):
        parser.add_argument("from_wallet", type=str, help="Name of the source wallet")
        parser.add_argument("to_wallet", type=str, help="Name of the destination wallet")
        parser.add_argument(
            "--amount",
            type=str,
            default=None,
            help="Amount to transfer. Omit to transfer the entire available balance.",
        )

    def handle(self, *args, **options):
        from daemon.transfer import WalletTransferService

        from_wallet = self._get_wallet(options["from_wallet"])
        to_wallet = self._get_wallet(options["to_wallet"])

        amount = None
        if options["amount"] is not None:
            try:
                amount = Decimal(options["amount"])
            except InvalidOperation as e:
                raise CommandError(f"Invalid amount: {options['amount']}") from e

        result = WalletTransferService().transfer(from_wallet, to_wallet, amount)

        if result.ok:
            self.stdout.write(self.style.SUCCESS(f"Transfer completed: {result.log}"))
        else:
            self.stdout.write(
                self.style.ERROR(
                    f"Transfer {result.log.status.lower()}: {result.log.message}"
                )
            )
            raise CommandError("Transfer did not complete successfully")

    def _get_wallet(self, name: str) -> Wallet:
        try:
            return Wallet.objects.get(name=name)
        except Wallet.DoesNotExist as e:
            raise CommandError(f"Wallet '{name}' does not exist") from e
        except Wallet.MultipleObjectsReturned as e:
            raise CommandError(
                f"Multiple wallets named '{name}' - rename them or use the "
                "admin action instead, which selects by ID"
            ) from e
