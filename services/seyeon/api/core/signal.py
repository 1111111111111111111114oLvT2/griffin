import pandas as pd

def get_buy_signal(current_price: float, ma_value: float, buy_threshold: float) -> bool:
    """
    Determines if a buy signal should be generated.

    Args:
        current_price (float): The current price.
        ma_value (float): The moving average value.
        buy_threshold (float): The buy threshold.

    Returns:
        bool: True if a buy signal should be generated, False otherwise.
    """
    if pd.isna(ma_value):
        return False
    return current_price < buy_threshold * ma_value

def get_sell_signal(current_price: float, buy_price: float, sell_threshold: float) -> bool:
    """
    Determines if a sell signal should be generated.

    Args:
        current_price (float): The current price.
        buy_price (float): The price at which the asset was bought.
        sell_threshold (float): The sell threshold.

    Returns:
        bool: True if a sell signal should be generated, False otherwise.
    """
    return current_price >= sell_threshold * buy_price
