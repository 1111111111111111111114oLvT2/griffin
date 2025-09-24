from typing import Type
from dataclasses import dataclass
from griffin import setup_logger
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
        end_period: str | None = None
    ) -> None:
        self.ticker = ticker
        self.seed_round = seed_round
        self.period = period
        self.start_period = start_period
        self.end_period = end_period
        self.strategy = strategy(ticker=ticker)
        
        self.position = None
        self.trades_history = []
        self.portfolio_values = []
        self.buy_signals = []
        self.sell_signals = []
        self.ma_values = []
        self.dates = []
        
        logger.info(f"Backtest initialized with seed_round: {seed_round}, period: {period} days")

    def backtest(self) -> None:
        ...
    
    #def run_backtest(self) -> None:
    #    # Example backtest logic
    #    print("Starting backtest...")
    #    for i in range(10):  # Simulate 10 time steps
    #        signal_data = self.strategy.signal()
    #        print(f"Step {i+1}: Signal - {signal_data['signal']}, Reason - {signal_data['reason']}")
    #    print("Backtest completed.")


if __name__ == "__main__":
    # $ python3 -m services.seyeon.backtest
    backtest = SeyeonBacktest(
        ticker="SOL",
        strategy=Strategy.v1,
        start_period="2025-01-01",
        end_period="2025-09-12"
    )
