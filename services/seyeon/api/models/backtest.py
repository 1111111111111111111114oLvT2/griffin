
from pydantic import BaseModel, Field
from typing import Optional
from ..services.trading import settings as trading_settings

class BacktestConfig(BaseModel):
    initial_capital: float = Field(default=trading_settings.DEFAULT_INITIAL_CAPITAL, description="Initial capital to use for backtesting")
    ma_window: int = Field(default=trading_settings.DEFAULT_MA_WINDOW, description="Moving average window size")
    buy_threshold: float = Field(default=trading_settings.DEFAULT_BUY_THRESHOLD, description="Buy threshold as percentage of MA")
    sell_threshold: float = Field(default=trading_settings.DEFAULT_SELL_THRESHOLD, description="Sell threshold as percentage of buy price")
    backtest_period: int = Field(default=trading_settings.DEFAULT_BACKTEST_PERIOD, description="Period to backtest in days")
    start_date: Optional[str] = None
    end_date: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "initial_capital": 10000,
                "start_date": "2022-01-01",
                "end_date": "2022-12-31"
            }
        }
    }
