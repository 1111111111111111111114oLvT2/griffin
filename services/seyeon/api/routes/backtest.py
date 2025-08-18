from fastapi import APIRouter
from ..core.backtest import backtest_strategy
from ..models.backtest import BacktestConfig
import pandas as pd

router = APIRouter()

@router.post("/backtest")
def run_backtest(config: BacktestConfig):
    df = pd.read_csv('api/core/data.csv')
    results = backtest_strategy(
        df,
        initial_capital=config.initial_capital,
        ma_window=config.ma_window,
        buy_threshold=config.buy_threshold,
        sell_threshold=config.sell_threshold,
        backtest_period=config.backtest_period,
        start_date=config.start_date,
        end_date=config.end_date,
    )
    return results