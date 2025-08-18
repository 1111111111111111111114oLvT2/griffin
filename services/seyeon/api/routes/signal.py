from fastapi import APIRouter, Query
from typing import Optional
from ..core.logic import get_current_signal

router = APIRouter()

@router.get("/signal/")
def get_signal(
    current_price: float,
    ma_value: float,
    buy_threshold: float,
    sell_threshold: float,
    buy_price: Optional[float] = None,
):
    signal = get_current_signal(
        current_price=current_price,
        ma_value=ma_value,
        buy_threshold=buy_threshold,
        buy_price=buy_price,
        sell_threshold=sell_threshold,
    )
    return {"signal": signal}
