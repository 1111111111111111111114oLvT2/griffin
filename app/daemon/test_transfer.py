"""Tests for the manual wallet transfer/swap feature (WalletTransferService).

Covers: same-asset direct transfer, cross-asset swap via SimpleSwap,
insufficient-balance guard, and the SimpleSwap min/max range guard
(including the fail-closed case when the range response can't be parsed).
"""

from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.test import TestCase

from daemon.transfer import WalletTransferService
from operation.models import Crypto, Wallet, WalletTransferLog


class WalletTransferServiceTests(TestCase):
    def setUp(self) -> None:
        crypto_sol = Crypto.objects.create(name="Solana", network="sol", ticker="sol")
        crypto_usdt = Crypto.objects.create(name="Tether", network="sol", ticker="usdt")

        self.sol_wallet_a = Wallet.objects.create(
            name="sol-a", crypto=crypto_sol, current_balance=10
        )
        self.sol_wallet_b = Wallet.objects.create(
            name="sol-b", crypto=crypto_sol, current_balance=0
        )
        self.usdt_wallet = Wallet.objects.create(
            name="usdt-a", crypto=crypto_usdt, current_balance=0
        )

        patch_creds = patch(
            "daemon.wallet.WalletManager._get_credentials",
            return_value={"address": "fake-address"},
        )
        patch_creds.start()
        self.addCleanup(patch_creds.stop)

        self.mock_swap = MagicMock()
        self.mock_swap.create_new_exchange.return_value = {
            "id": "fake-exchange-id",
            "addressFrom": "fake-deposit-address",
        }

        patch_sign = patch("daemon.transfer.sign_and_send", return_value={"txHash": "x"})
        self.mock_sign = patch_sign.start()
        self.addCleanup(patch_sign.stop)

        patch_email = patch("daemon.transfer.send_email")
        patch_email.start()
        self.addCleanup(patch_email.stop)

        self.service = WalletTransferService(simple_swap_client=self.mock_swap)

    def test_same_asset_transfer_sends_directly_without_a_swap(self) -> None:
        result = self.service.transfer(self.sol_wallet_a, self.sol_wallet_b, Decimal("4"))

        self.assertTrue(result.ok)
        self.assertEqual(result.log.status, WalletTransferLog.Status.SUCCESS)
        self.assertIsNone(result.log.exchange_id)
        self.mock_swap.create_new_exchange.assert_not_called()
        self.mock_sign.assert_called_once()
        called_wallet, called_address, called_amount = self.mock_sign.call_args.args
        self.assertEqual(called_address, "fake-address")
        self.assertEqual(called_amount, "4")

    def test_cross_asset_transfer_creates_a_swap_first(self) -> None:
        self.mock_swap.get_exchange_range.return_value = {"min": "0.1", "max": "100"}

        result = self.service.transfer(self.sol_wallet_a, self.usdt_wallet, Decimal("5"))

        self.assertTrue(result.ok)
        self.assertEqual(result.log.exchange_id, "fake-exchange-id")
        self.mock_swap.create_new_exchange.assert_called_once()
        called_wallet, called_address, called_amount = self.mock_sign.call_args.args
        self.assertEqual(called_address, "fake-deposit-address")

    def test_amount_exceeding_balance_is_rejected_automatically(self) -> None:
        result = self.service.transfer(self.sol_wallet_a, self.sol_wallet_b, Decimal("999"))

        self.assertFalse(result.ok)
        self.assertEqual(result.log.status, WalletTransferLog.Status.REJECTED)
        self.assertIn("exceeds available balance", result.log.message)
        self.mock_sign.assert_not_called()

    def test_amount_below_simpleswap_minimum_is_rejected(self) -> None:
        self.mock_swap.get_exchange_range.return_value = {"min": "1", "max": "100"}

        result = self.service.transfer(self.sol_wallet_a, self.usdt_wallet, Decimal("0.5"))

        self.assertFalse(result.ok)
        self.assertEqual(result.log.status, WalletTransferLog.Status.REJECTED)
        self.assertIn("below SimpleSwap minimum", result.log.message)
        self.mock_swap.create_new_exchange.assert_not_called()

    def test_amount_above_simpleswap_maximum_is_rejected(self) -> None:
        self.mock_swap.get_exchange_range.return_value = {"min": "0.1", "max": "1"}

        result = self.service.transfer(self.sol_wallet_a, self.usdt_wallet, Decimal("5"))

        self.assertFalse(result.ok)
        self.assertIn("above SimpleSwap maximum", result.log.message)
        self.mock_swap.create_new_exchange.assert_not_called()

    def test_unparseable_range_response_fails_closed(self) -> None:
        """If SimpleSwap's response doesn't match any known min/max key, do
        not silently assume 'no limit' - reject instead."""
        self.mock_swap.get_exchange_range.return_value = {"unexpected_key": "1"}

        result = self.service.transfer(self.sol_wallet_a, self.usdt_wallet, Decimal("5"))

        self.assertFalse(result.ok)
        self.assertEqual(result.log.status, WalletTransferLog.Status.REJECTED)
        self.assertIn("could not parse", result.log.message)
        self.mock_swap.create_new_exchange.assert_not_called()

    def test_amount_omitted_uses_full_balance(self) -> None:
        result = self.service.transfer(self.sol_wallet_a, self.sol_wallet_b, None)

        self.assertTrue(result.ok)
        self.assertEqual(result.log.amount, Decimal("10"))
