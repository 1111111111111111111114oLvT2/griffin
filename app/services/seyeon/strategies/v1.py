"""
Serviço principal da estratégia de trading baseada em médias móveis
"""

import json
import pandas as pd
from datetime import datetime
from typing import Any, Dict

from griffin.logger import setup_logger
from services.cryptocompare_client import CryptocompareClient

logger = setup_logger(__name__)


class V1MovingAverageStrategy:
    """
    Trading Strategy Based on Moving Averages with Stop Loss and Trailing Stop
    """

    STRATEGY_PARAMS = {
        "long_ma_window": 25,
        "intermediate_ma_window": 7,
        "short_ma_window": 5,
        "buy_threshold": 0.95,  # Buy when price is below 95
        "stop_loss_percent": 0.25,  # 25% stop loss
        "trailing_stop_percent": 0.091,  # 9.1% trailing stop
    }

    def __init__(
        self,
        ticker: str | None = None,
        days: int = 30,
    ) -> None:
        """Initialize the Moving Average Strategy.

        Args:
            ticker (str): The cryptocurrency ticker symbol.
            days (int, optional): The number of historical days to retrieve. Defaults to 30.
        """
        self.ticker: str | None = ticker
        self.histo_data: pd.DataFrame | None = None

        self.buy_threshold = self.STRATEGY_PARAMS[
            "buy_threshold"
        ]  # Buy when price is below 95% of MA
        self.stop_loss_percent = self.STRATEGY_PARAMS[
            "stop_loss_percent"
        ]  # 25% stop loss
        self.trailing_stop_percent = self.STRATEGY_PARAMS[
            "trailing_stop_percent"
        ]  # 9.1% trailing stop

        self.position = None  # {'qty', 'buy_price', 'buy_date', 'peak_price'}
        self.trades_history = []
        self.last_signal = "hold"
        self.last_analysis_date = None
        self.indicators_df: pd.DataFrame | None = None

        # logger.info(self.indicators_df.tail(3).to_string())

        logger.info("Moving Average Strategy initialized")

    def calculate_indicators(self) -> pd.DataFrame:
        """Calculate technical indicators for the trading strategy.

        Returns:
            pd.DataFrame: DataFrame containing the calculated indicators.
        """
        if self.histo_data is None:
            raise ValueError("Historical data is not available")

        df = self.histo_data.copy()
        df["ma5"] = df["price"].rolling(window=5).mean()
        df["ma7"] = df["price"].rolling(window=7).mean()
        df["ma25"] = df["price"].rolling(window=25).mean()
        return df

    def signal(
        self, position: str | None = None, histo_data: pd.DataFrame | None = None
    ) -> Dict[str, Any]:
        """Get trading signal based on current market conditions.

        Args:
            position (str, optional): Current position of the trader. Defaults to None.

        Returns:
            Dict[str, Any]: A dictionary containing the trading signal and other relevant information.
        """
        if position:
            self.position = position

        if histo_data is None:
            self.histo_data = (
                CryptocompareClient().get_historical_data(
                    crypto_symbol=self.ticker, days=self.days
                )
                if self.ticker and histo_data is None
                else histo_data
            )

        self.indicators_df = self.calculate_indicators()

        self.position = position if position else self.position
        latest_data = self.indicators_df.iloc[-1]
        current_price = latest_data["price"]
        ma_value = latest_data["ma7"]

        if pd.isna(ma_value):
            logger.warning("Insufficient data for analysis")
            return {
                "signal": "hold",
                "reason": "Insufficient data",
                "current_price": current_price,
                "ma_value": None,
                "ma_threshold": None,
                "position": None,
                "analysis_date": datetime.now().isoformat(),
                "strategy_params": None,
            }

        if self.position:
            # Sell logic - if in position
            self.position["peak_price"] = max(
                self.position["peak_price"], current_price
            )

            hard_stop_price = self.position["buy_price"] * (1 - self.stop_loss_percent)
            trailing_stop_price = self.position["peak_price"] * (
                1 - self.trailing_stop_percent
            )

            if current_price <= hard_stop_price:
                self.last_signal = "sell"
                reason = "STOP_LOSS"
            elif current_price <= trailing_stop_price:
                self.last_signal = "sell"
                reason = "TRAILING_STOP"
            else:
                self.last_signal = "hold"
                reason = "Active position - waiting for sell signal"
        elif current_price < self.buy_threshold * ma_value:
            # Buy logic - only if no current position
            self.last_signal = "buy"
            self.last_analysis_date = datetime.now()
            reason = f"Price below {self.buy_threshold * 100:.0f}% of MA"
        else:
            reason = "No buy conditions met"

        result = {
            "signal": self.last_signal,
            "reason": reason,
            "current_price": float(current_price),
            "ma_value": float(ma_value),
            "ma_threshold": float(self.buy_threshold * ma_value),
            "position": self.position.copy() if self.position else None,
            "analysis_date": self.last_analysis_date.isoformat(),
            "strategy_params": self.STRATEGY_PARAMS,
        }

        logger.info(f"Analysis result: {json.dumps(result, indent=2)}")
        return result


if __name__ == "__main__":
    # $ python3 -m services.seyeon.strategies.v1
    strategy = V1MovingAverageStrategy(ticker="SOL")
    strategy.signal()
