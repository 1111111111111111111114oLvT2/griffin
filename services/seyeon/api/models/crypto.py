from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime, timedelta
from ..infra import settings
from ..services.trading import settings as trading_settings


class CryptoParams(BaseModel):
    """
    Parameters for cryptocurrency data requests.
    """
    symbol: str = Field(
        default=settings.DEFAULT_CRYPTO,
        description="Cryptocurrency symbol (e.g., BTC, ETH, SOL)"
    )
    days: int = Field(
        default=settings.DEFAULT_DAYS,
        description="Number of days of historical data to fetch",
        ge=1,
        le=2000
    )
    currency: str = Field(
        default=settings.DEFAULT_CURRENCY,
        description="Currency for price data (e.g., USD, EUR)",
        min_length=3,
        max_length=5
    )
    start_date: Optional[str] = Field(
        default=None,
        description="Start date for historical data (format: YYYY-MM-DD)"
    )
    end_date: Optional[str] = Field(
        default=None,
        description="End date for historical data (format: YYYY-MM-DD)"
    )

    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v):
        if not v:
            raise ValueError("Symbol cannot be empty")
        return v.upper()

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v):
        if not v:
            raise ValueError("Currency cannot be empty")
        return v.upper()

    @field_validator('start_date', 'end_date')
    @classmethod
    def validate_date_format(cls, v):
        if v is None:
            return v

        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v

    @field_validator('end_date')
    @classmethod
    def validate_end_date(cls, v, info):
        values = info.data
        if v is None or 'start_date' not in values or values['start_date'] is None:
            return v

        start = datetime.strptime(values['start_date'], '%Y-%m-%d')
        end = datetime.strptime(v, '%Y-%m-%d')

        if end < start:
            raise ValueError("End date must be after start date")

        if (end - start).days > 2000:
            raise ValueError("Date range cannot exceed 2000 days")

        return v


class CryptoResponse(BaseModel):
    """
    Response structure for cryptocurrency data.
    """
    symbol: str
    currency: str
    price: float
    timestamp: str
    change_24h: Optional[float] = None
    change_pct_24h: Optional[float] = None
    market_cap: Optional[float] = None
    volume_24h: Optional[float] = None
    high_24h: Optional[float] = None
    low_24h: Optional[float] = None


class BacktestRequest(BaseModel):
    """
    Combined request for backtest with crypto parameters.
    """
    # Strategy parameters
    initial_capital: float = trading_settings.DEFAULT_INITIAL_CAPITAL
    ma_window: int = trading_settings.DEFAULT_MA_WINDOW
    buy_threshold: float = trading_settings.DEFAULT_BUY_THRESHOLD
    sell_threshold: float = trading_settings.DEFAULT_SELL_THRESHOLD
    backtest_period: int = trading_settings.DEFAULT_BACKTEST_PERIOD

    # Crypto parameters
    symbol: str = settings.DEFAULT_CRYPTO
    days: int = Field(default=max(settings.DEFAULT_DAYS, 2 * trading_settings.DEFAULT_MA_WINDOW), description="Number of days of historical data to fetch")
    currency: str = settings.DEFAULT_CURRENCY
    start_date: Optional[str] = Field(default=None, description="Start date for backtest (format: YYYY-MM-DD)")
    end_date: Optional[str] = Field(default=None, description="End date for backtest (format: YYYY-MM-DD)")

    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v):
        if not v:
            raise ValueError("Symbol cannot be empty")
        return v.upper()

    @field_validator('start_date', 'end_date')
    @classmethod
    def validate_date_format(cls, v):
        if v is None:
            return v
        try:
            datetime.strptime(v, '%Y-%m-%d')
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v

    @field_validator('end_date')
    @classmethod
    def validate_date_range(cls, v, info):
        if v is None or 'start_date' not in info.data or info.data['start_date'] is None:
            return v

        start = datetime.strptime(info.data['start_date'], '%Y-%m-%d')
        end = datetime.strptime(v, '%Y-%m-%d')

        if end < start:
            raise ValueError(f"End date {v} must be after start date {info.data['start_date']}")

        # Check if date range is too large
        if (end - start).days > 3650:  # ~10 years
            raise ValueError("Date range cannot exceed 10 years")

        # Check if end date is in the future
        if end > datetime.now():
            raise ValueError(f"End date {v} cannot be in the future")

        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "symbol": "BTC",
                "currency": "USD",
                "days": 365,
                "start_date": "2023-08-19",
                "end_date": "2024-08-18",
                "initial_capital": 10000,
                "ma_window": 7,
                "buy_threshold": 0.9,
                "sell_threshold": 1.2
            }
        }
    }
