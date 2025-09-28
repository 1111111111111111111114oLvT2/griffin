from typing import Type
from dataclasses import dataclass
import pandas as pd
from griffin.logger import setup_logger
from . import V1MovingAverageStrategy

logger = setup_logger(__name__)


@dataclass
class Strategy:
    v1 = V1MovingAverageStrategy


class SeyeonBacktest:
    def __init__(
        self,
        ticker: str,
        strategy: Type[Strategy],
        seed_round: int = 1_000,
        period: int = 30,
        start_period: str | None = None,
        end_period: str | None = None,
        histo_data: pd.DataFrame | None = None,
    ) -> None:
        self.ticker = ticker
        self.seed_round = seed_round
        self.period = period
        self.start_period = start_period
        self.end_period = end_period
        self.strategy = strategy()
        self.histo_data = histo_data

        self.position = None
        self.trades_history = []
        self.portfolio_values = []
        self.buy_signals = []
        self.sell_signals = []
        self.ma_values = []
        self.dates = []

        logger.info(
            f"Backtest initialized with seed_round: {seed_round}, period: {period} days"
        )

    def backtest(self) -> None:
        if not self.histo_data:
            raise ValueError("Historical data is required for backtesting.")

        df = self.histo_data.copy()
        df["datetime"] = pd.to_datetime(df["datetime"])

        if self.start_period or self.end_period:
            self.start_period = (
                pd.to_datetime(self.start_period)
                if self.start_period
                else df["datetime"].min()
            )
            self.end_period = (
                pd.to_datetime(self.end_period)
                if self.end_period
                else df["datetime"].max()
            )
            date_mask = (df["datetime"] >= self.start_period) & (
                df["datetime"] <= self.end_period
            )
            df_last = df.loc[date_mask].copy()
        else:
            df_last = df.iloc[-self.period :].copy()

        df_last = df_last.reset_index(drop=True)
        df_last.set_index("datetime", inplace=True)

        period_info = (
            f"Period: {df_last.index.min().date()} to {df_last.index.max().date()}"
        )
        logger.info("=" * 85)
        logger.info(
            f"Strategy: MA{MA_WINDOW} ({BUY_THRESHOLD * 100:.0f}%) | Stop-Loss: {STOP_LOSS_PERCENT * 100:.0f}% | Trailing Stop: {TRAILING_STOP_PERCENT * 100:.0f}%"
        )
        logger.info(period_info)
        logger.info("=" * 85)
        logger.info(
            f"{'Date':<12} | {'Price':<10} | {'MA':<10} | {'Signal':<12} | {'Capital':<10} | {'Position':<15} | {'Portfolio Value':<15}"
        )
        logger.info("-" * 95)

        for date, row in df_last.iterrows():
            current_price = row["price"]
            self.dates.append(date)
            signal = ""

            if self.position:
                temp_date_mask = (df["datetime"] >= self.start_period) & (
                    df["datetime"] <= row["datetime"]
                )
                signal_data = self.strategy.signal(
                    histo_data=df.loc[temp_date_mask].copy()
                )
                self.position = signal_data["position"]
            # Implement the logic for handling the signal and updating the position
            ...
        logger.info("Backtest completed.")


if __name__ == "__main__":
    # $ python3 -m services.seyeon.backtest
    histo_data = CryptocompareClient().get_historical_data(
        crypto_symbol="SOL", days=200
    )
    backtest = SeyeonBacktest(
        ticker="SOL",
        strategy=Strategy.v1,
        start_period="2025-01-01",
        end_period="2025-09-12",
        histo_data=histo_data,
    )
