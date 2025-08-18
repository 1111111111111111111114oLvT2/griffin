
from pydantic import BaseModel
from typing import Optional

class BacktestConfig(BaseModel):
    initial_capital: float = 10000
    ma_window: int = 7
    buy_threshold: float = 0.9
    sell_threshold: float = 1.2
    backtest_period: int = 365
    start_date: Optional[str] = None
    end_date: Optional[str] = None
