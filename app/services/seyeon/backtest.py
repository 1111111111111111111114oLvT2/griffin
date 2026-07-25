#!/usr/bin/env python3

from typing import Any
import os
import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from griffin.logger import setup_logger
from services.seyeon.strategies import (
    Position,
    SignalResult,
    V1MovingAverageStrategy,
    open_position,
)
from services.cryptocompare_client import CryptocompareClient

logger = setup_logger(__name__)


class SeyeonBacktest:
    def __init__(
        self,
        ticker: str,
        strategy: type[Any],
        seed_round: int = 1_000,
        period: int = 365,
        start_period: str | None = None,
        end_period: str | None = None,
        histo_data: pd.DataFrame | None = None,
    ) -> None:
        self.ticker = ticker
        self.seed_round = seed_round
        self.period = period
        self.start_period = start_period
        self.end_period = end_period
        self.strategy = strategy
        self.histo_data = histo_data
        self.capital = self.seed_round
        self.position: Position | None = None
        self.trades_history = []
        self.portfolio_values = []
        self.buy_signals = []
        self.sell_signals = []
        self.dates = []
        self.df_last = pd.DataFrame()
        self.period_info = ""

        logger.info(
            f"Backtest initialized with seed_round: {seed_round}, period: {period} days"
        )

    def backtest(self) -> None:
        """Run the simulation and report results (prints + saves a plot)."""
        self.run()
        self.print_summary()
        self.plot_results()

    def run(self) -> None:
        """Run the day-by-day simulation only, with no I/O side effects.
        Separated from backtest() so the simulation itself is testable
        without writing plot files to disk."""
        if self.histo_data is None:
            raise ValueError("Historical data is required for backtesting.")

        df = self.histo_data.copy()
        df["datetime"] = pd.to_datetime(df["datetime"])

        if self.start_period or self.end_period:
            start = (
                pd.to_datetime(self.start_period)
                if self.start_period
                else df["datetime"].min()
            )
            end = (
                pd.to_datetime(self.end_period)
                if self.end_period
                else df["datetime"].max()
            )
            date_mask = (df["datetime"] >= start) & (df["datetime"] <= end)
            self.df_last = df.loc[date_mask].copy()
        else:
            self.df_last = df.iloc[-self.period :].copy()

        self.df_last = self.df_last.reset_index(drop=True)
        self.df_last.set_index("datetime", inplace=True)

        self.period_info = f"Period: {self.df_last.index.min().date()} to {self.df_last.index.max().date()}"

        strategy_params = self.strategy.STRATEGY_PARAMS
        logger.info("=" * 85)
        logger.info(
            f"STRATEGY: MA{strategy_params['intermediate_ma_window']} "
            f"({strategy_params['buy_threshold'] * 100:.0f}%) | "
            f"Stop-Loss: {strategy_params['stop_loss_percent'] * 100:.0f}% | "
            f"Trailing Stop: {strategy_params['trailing_stop_percent'] * 100:.0f}%"
        )
        logger.info(self.period_info)
        logger.info("=" * 85)
        logger.info(
            f"{'Date':<12} | {'Price':<10} | {'Signal':<12} | {'Capital':<10} | {'Position':<15} | {'Portfolio Value':<15}"
        )
        logger.info("-" * 95)

        for date, row in self.df_last.iterrows():
            # Get 30-day window + current day for strategy
            start_window = date - pd.Timedelta(days=30)
            df_to_n = (
                df[(df["datetime"] >= start_window) & (df["datetime"] <= date)]
                .copy()
                .set_index("datetime")
            )
            current_price = row["price"]
            strategy_instance = self.strategy(ticker=self.ticker, histo_data=df_to_n)
            signal_result: SignalResult = strategy_instance.signal(
                position=self.position
            )

            self.dates.append(date)
            signal = signal_result["signal"]
            reason = signal_result["reason"]

            if signal == "buy" and not self.position:
                qty = self.capital / current_price
                self.position = open_position(
                    qty=qty, buy_price=current_price, buy_date=date.isoformat()
                )
                self.capital = 0
                self.trades_history.append(
                    ("BUY", date, current_price, qty, 0.0, 0, reason)
                )
                self.buy_signals.append((date, current_price))
                signal_display = "BUY"

            elif signal == "sell" and self.position:
                buy_date = pd.to_datetime(self.position["buy_date"])
                hold_days = (date - buy_date).days
                profit_percent = (current_price / self.position["buy_price"] - 1) * 100

                self.capital = self.position["qty"] * current_price
                self.trades_history.append(
                    (
                        "SELL",
                        date,
                        current_price,
                        self.position["qty"],
                        profit_percent,
                        hold_days,
                        reason,
                    )
                )
                self.sell_signals.append((date, current_price))
                signal_display = f"SELL ({reason}) {profit_percent:+.1f}%"
                self.position = None

            else:
                signal_display = "HOLD"

            portfolio_value = self.capital + (
                self.position["qty"] * current_price if self.position else 0
            )
            self.portfolio_values.append(portfolio_value)

            position_str = (
                f"{self.position['qty']:.1f}@{self.position['buy_price']:.2f}"
                if self.position
                else "None"
            )
            logger.info(
                f"{date.date()} | {current_price:<10.6f} | {signal_display:<12} | "
                f"${self.capital:<9.2f} | {position_str:<15} | ${portfolio_value:<14.2f}"
            )

    def plot_results(self):
        df_plot = self.df_last.copy()
        df_plot["ma5"] = df_plot["price"].rolling(window=5).mean()
        df_plot["ma7"] = df_plot["price"].rolling(window=7).mean()
        df_plot["ma25"] = df_plot["price"].rolling(window=25).mean()

        plt.style.use("dark_background")
        plt.figure(figsize=(20, 14))

        ax1 = plt.subplot(2, 1, 1)
        ax1.plot(
            df_plot.index,
            df_plot["price"],
            label=f"Price {self.ticker}",
            linewidth=2,
            color="deepskyblue",
        )
        ax1.plot(
            df_plot.index,
            df_plot["ma5"],
            label="MA 5 Days",
            linestyle="--",
            alpha=0.7,
            color="lightgray",
        )
        ax1.plot(
            df_plot.index,
            df_plot["ma7"],
            label="MA 7 Days (Strategy)",
            linestyle="-",
            linewidth=2,
            color="blue",
        )
        ax1.plot(
            df_plot.index,
            df_plot["ma25"],
            label="MA 25 Days",
            linestyle="-",
            linewidth=1.5,
            color="purple",
        )

        if self.buy_signals:
            buy_dates, buy_prices = zip(*self.buy_signals)
            ax1.scatter(
                buy_dates,
                buy_prices,
                marker="^",
                color="lime",
                s=150,
                label="Buy",
                zorder=5,
                edgecolors="black",
            )
        if self.sell_signals:
            sell_dates, sell_prices = zip(*self.sell_signals)
            ax1.scatter(
                sell_dates,
                sell_prices,
                marker="v",
                color="red",
                s=150,
                label="Sell",
                zorder=5,
                edgecolors="black",
            )

        # Buy threshold line
        strategy_params = self.strategy.STRATEGY_PARAMS
        buy_threshold = strategy_params["buy_threshold"]
        ax1.plot(
            df_plot.index,
            buy_threshold * df_plot["ma7"],
            label=f"Buy Threshold ({buy_threshold * 100:.0f}% MA7)",
            linestyle=":",
            color="lime",
            alpha=0.6,
        )

        title = (
            f"Strategy: MA{strategy_params['intermediate_ma_window']} "
            f"({buy_threshold * 100:.0f}%) | "
            f"Stop: {strategy_params['stop_loss_percent'] * 100:.0f}% | "
            f"Trailing Stop: {strategy_params['trailing_stop_percent'] * 100:.0f}%\n"
            f"{self.period_info}"
        )
        ax1.set_title(title, fontsize=16)
        ax1.set_ylabel("Price (USD)", fontsize=12)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        ax1.set_xlim(df_plot.index.min(), df_plot.index.max())

        ax2 = plt.subplot(2, 1, 2)
        ax2.plot(
            self.dates,
            self.portfolio_values,
            label="Portfolio Value",
            linewidth=2,
            color="deepskyblue",
        )
        ax2.fill_between(
            self.dates,
            self.seed_round,
            self.portfolio_values,
            where=np.array(self.portfolio_values) > self.seed_round,
            facecolor="green",
            alpha=0.3,
        )
        ax2.fill_between(
            self.dates,
            self.seed_round,
            self.portfolio_values,
            where=np.array(self.portfolio_values) < self.seed_round,
            facecolor="red",
            alpha=0.3,
        )
        ax2.axhline(
            y=self.seed_round,
            color="white",
            linestyle="--",
            label=f"Initial Investment (${self.seed_round})",
        )

        ax2.set_title("Portfolio Performance", fontsize=16)
        ax2.set_ylabel("Value (USD)", fontsize=12)
        ax2.set_xlabel("Date", fontsize=12)
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        ax2.set_xlim(df_plot.index.min(), df_plot.index.max())

        plt.tight_layout()

        static_img_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "static",
            "img",
            "backtest",
        )
        os.makedirs(static_img_dir, exist_ok=True)

        plot_filename = os.path.join(static_img_dir, f"backtest_{self.ticker}.png")
        plt.savefig(plot_filename)
        plt.close()
        logger.info(f"Plot saved to {plot_filename}")

    def print_summary(self):
        final_value = (
            self.portfolio_values[-1] if self.portfolio_values else self.seed_round
        )
        returns = (final_value - self.seed_round) / self.seed_round * 100

        strategy_params = self.strategy.STRATEGY_PARAMS
        logger.info("\n" + "=" * 85)
        logger.info("FINAL STRATEGY SUMMARY")
        logger.info("=" * 85)
        logger.info(
            f"Configuration: MA={strategy_params['intermediate_ma_window']} | "
            f"Buy<{strategy_params['buy_threshold'] * 100:.0f}% | "
            f"Stop<{strategy_params['stop_loss_percent'] * 100:.0f}% | "
            f"Trail<{strategy_params['trailing_stop_percent'] * 100:.0f}%"
        )
        logger.info(f"Analyzed Period: {self.start_period} to {self.end_period}")
        logger.info(f"Initial Capital: ${self.seed_round:.2f}")
        logger.info(f"Final Capital: ${final_value:.2f}")
        logger.info(f"Return: {returns:.2f}%")
        logger.info(f"Total Trades: {len(self.trades_history)}")

        if self.trades_history:
            logger.info("\n" + "=" * 85)
            logger.info("TRADE DETAILS")
            logger.info("=" * 85)
            logger.info(
                f"{'Date':<12} | {'Type':<6} | {'Price':<10} | {'Quantity':<12} | {'Result':<12} | {'Days':<5} | {'Reason'}"
            )
            logger.info("-" * 85)

            for trade in self.trades_history:
                if trade[0] == "BUY":
                    logger.info(
                        f"{trade[1].date()} | {trade[0]:<6} | {trade[2]:<10.6f} | "
                        f"{trade[3]:<12.2f} | {'-':<12} | {'-':<5} | {trade[6]}"
                    )
                else:
                    logger.info(
                        f"{trade[1].date()} | {trade[0]:<6} | {trade[2]:<10.6f} | "
                        f"{trade[3]:<12.2f} | {trade[4]:+9.1f}% | {trade[5]:<5} | {trade[6]}"
                    )


if __name__ == "__main__":
    histo_data = CryptocompareClient().get_historical_data(
        crypto_symbol="SOL", days=2000
    )

    backtest = SeyeonBacktest(
        ticker="SOL",
        strategy=V1MovingAverageStrategy,
        seed_round=1000,
        period=365,
        start_period=None,
        end_period=None,
        histo_data=histo_data,
    )
    backtest.backtest()
