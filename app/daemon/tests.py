"""Regression tests for the position-lifecycle bug found in production:

The live engine never built a Position after a buy, so V1MovingAverageStrategy
always evaluated the buy branch and never the stop-loss/trailing-stop branch.
A real SOL position bought on 2025-11-03 sat unmanaged for 8+ months while the
strategy's own rules (trailing-stop, then hard stop-loss) were breached and
never enforced. These tests drive the real OperationEngine + strategy through
that exact scenario and assert the fix holds, then cross-check the backtest
(which never had this bug) agrees on the same price data.
"""

from unittest.mock import MagicMock, patch

import pandas as pd
from django.test import TestCase

from daemon.engine import OperationEngine
from operation.models import Crypto, Operation, Wallet
from services.seyeon import V1MovingAverageStrategy
from services.seyeon.backtest import SeyeonBacktest

# Flat for 10 days, dip to trigger a buy, peak, then a fall that should
# trigger the strategy's trailing-stop (9.1% off the post-buy peak).
PRICES = [
    100.0,
    100.0,
    100.0,
    100.0,
    100.0,
    100.0,
    100.0,
    100.0,
    100.0,
    100.0,
    90.0,
    95.0,
    110.0,
    95.0,
]


def _price_series() -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=len(PRICES), freq="D")
    return pd.DataFrame({"datetime": dates, "price": PRICES})


class PositionLifecycleTests(TestCase):
    """Drives OperationEngine.execute() day-by-day over PRICES with all
    external I/O (exchange API, transaction signing, email) mocked out, but
    the real V1MovingAverageStrategy and real position bookkeeping."""

    def setUp(self) -> None:
        crypto_usdt = Crypto.objects.create(name="Tether", network="sol", ticker="usdt")
        crypto_sol = Crypto.objects.create(name="Solana", network="sol", ticker="sol")
        crypto_btc = Crypto.objects.create(name="Bitcoin", network="btc", ticker="btc")

        self.stable = Wallet.objects.create(
            name="stable", crypto=crypto_usdt, base_balance=1000, current_balance=1000
        )
        self.volatile = Wallet.objects.create(
            name="volatile", crypto=crypto_sol, base_balance=0, current_balance=0
        )
        self.cold = Wallet.objects.create(
            name="cold", crypto=crypto_btc, cold_wallet=True, current_balance=0
        )

        self.operation = Operation.objects.create(
            name="genesis",
            description="test",
            stable_wallet=self.stable,
            volatile_wallet=self.volatile,
            cold_wallet=self.cold,
        )

        patch_swap = patch("daemon.engine.SimpleSwapClient")
        mock_swap_cls = patch_swap.start()
        self.addCleanup(patch_swap.stop)
        self.mock_swap = MagicMock()
        self.mock_swap.create_new_exchange.return_value = {
            "id": "fake-id",
            "addressFrom": "fake-address",
        }
        self.mock_swap.get_exchange_by_id.return_value = {"status": "finished"}
        mock_swap_cls.return_value = self.mock_swap

        patch_resend = patch("daemon.engine.resend.Emails.send")
        patch_resend.start()
        self.addCleanup(patch_resend.stop)

        # No privateKey => WalletManager takes its no-network balance path;
        # "address" is still present since _create_exchange_parameters reads
        # wallet.credentials["address"] directly.
        patch_creds = patch(
            "daemon.wallet.WalletManager._get_credentials",
            return_value={"address": "fake-address"},
        )
        patch_creds.start()
        self.addCleanup(patch_creds.stop)

        self.current_price = PRICES[0]
        patch_sign = patch(
            "daemon.engine.OperationEngine._sign_transaction",
            side_effect=self._fake_sign_transaction,
        )
        patch_sign.start()
        self.addCleanup(patch_sign.stop)

        self.engine = OperationEngine(self.operation)

    def _fake_sign_transaction(self, wallet, to_address, amount):
        """Simulate a settled exchange by moving balances at self.current_price,
        without any real network/signing call."""
        amt = float(amount)
        if wallet is self.engine.stable_wallet:
            self.stable.current_balance = 0
            self.stable.save()
            self.volatile.current_balance = amt / self.current_price
            self.volatile.save()
        else:
            self.volatile.current_balance = 0
            self.volatile.save()
            self.stable.current_balance = amt * self.current_price
            self.stable.save()
        return {"txHash": "fake"}

    def _run_days(self, upto_index: int) -> None:
        full_df = _price_series()
        for i in range(upto_index + 1):
            self.current_price = PRICES[i]
            self.engine.strategy.histo_data = full_df.iloc[: i + 1].copy()
            self.engine.execute()

    def test_position_is_recorded_after_buy(self) -> None:
        """Regression: previously 'position' stayed None forever because
        nothing in the engine ever built one after a buy executed."""
        self._run_days(10)  # through day 11 (index 10), the buy day

        self.operation.refresh_from_db()
        position = self.operation.signal_result.get("position")
        self.assertIsNotNone(position, "buy did not record a position")
        self.assertEqual(position["buy_price"], 90)
        self.assertAlmostEqual(position["peak_price"], 90)

    def test_peak_price_tracks_across_hold_cycles(self) -> None:
        """Regression: peak_price must persist and update every cycle, not
        just on cycles where a trade executes, or trailing-stop can never
        be computed correctly."""
        self._run_days(12)  # through day 13 (index 12), price has risen to 110

        self.operation.refresh_from_db()
        position = self.operation.signal_result.get("position")
        self.assertIsNotNone(position)
        self.assertAlmostEqual(position["peak_price"], 110)

    def test_trailing_stop_sells_and_clears_position(self) -> None:
        """Regression: this is the exact scenario that failed in production.
        Once a position exists and price falls far enough from the peak, the
        engine must actually sell and clear the position."""
        self._run_days(13)  # through day 14 (index 13), the trailing-stop day

        self.operation.refresh_from_db()
        self.assertEqual(self.operation.signal_result.get("signal"), "sell")
        self.assertIsNone(self.operation.signal_result.get("position"))

        sell_calls = [
            call
            for call in self.mock_swap.create_new_exchange.call_args_list
            if call.kwargs.get("ticker_from") == "sol"
        ]
        self.assertEqual(
            len(sell_calls), 1, "expected exactly one sell exchange to be created"
        )

    def test_take_profit_runs_even_when_signal_is_unchanged(self) -> None:
        """Regression: take-profit used to be gated behind an early return
        that only proceeded when the signal changed, so it silently stopped
        firing once a signal (e.g. 'hold') repeated across cycles."""
        with patch.object(
            OperationEngine, "_execute_take_profit", return_value=None
        ) as mock_take_profit:
            self._run_days(8)  # several consecutive identical "hold" cycles
            self.assertGreaterEqual(mock_take_profit.call_count, 2)


class BacktestParityTests(TestCase):
    """The backtest never had the position-tracking bug (it always built its
    own position dict). These checks confirm it agrees with the live engine
    on the same price data now that both share `open_position()`."""

    def test_backtest_matches_expected_buy_and_trailing_stop(self) -> None:
        backtest = SeyeonBacktest(
            ticker="TEST",
            strategy=V1MovingAverageStrategy,
            seed_round=1000,
            period=len(PRICES),
            histo_data=_price_series(),
        )
        backtest.run()

        actions = [trade[0] for trade in backtest.trades_history]
        self.assertEqual(actions, ["BUY", "SELL"])

        buy_trade, sell_trade = backtest.trades_history
        self.assertEqual(buy_trade[2], 90)  # buy price
        self.assertEqual(sell_trade[2], 95)  # sell price
        self.assertIn("TRAILING_STOP", sell_trade[6])
