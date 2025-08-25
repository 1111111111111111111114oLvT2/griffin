from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .routes import backtest, signal

app = FastAPI(
    title="Seyeon API",
    description="""
    Seyeon is a simple API for backtesting and getting signals for a trading strategy.

    ## Features

    * Get current trading signals based on moving average strategy
    * Run backtests with customizable parameters
    * Access real-time market data

    ## How it works

    The API uses a simple moving average (MA) strategy:
    * Buy when price drops below a certain percentage of the MA
    * Sell when price rises above a certain percentage of the buy price
    """,
    version="1.0.0",
    contact={
        "name": "Griffin Team",
        "url": "https://github.com/denzylegacy/griffin",
    }
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers with documentation
app.include_router(
    backtest.router,
    tags=["backtest"],
    responses={404: {"description": "Not found"}},
)
app.include_router(
    signal.router,
    tags=["signal"],
    responses={404: {"description": "Not found"}},
)

@app.get("/", tags=["root"], summary="API Root", response_description="Welcome message and API information")
async def root():
    """
    Root endpoint providing basic API information and available endpoints.

    Returns:
        dict: API information, available endpoints and current status
    """
    return {
        "message": "Welcome to Seyeon API",
        "description": "A simple API for backtesting and getting signals for a trading strategy",
        "endpoints": {
            "documentation": "/docs",
            "redoc": "/redoc",
            "health_check": "/health",
            "current_price": "/signal/price",
            "default_signal": "/signal",
            "custom_signal": "/signal/?current_price=100&ma_value=110&buy_threshold=0.9&sell_threshold=1.2",
            "backtest": "/backtest"
        },
        "status": "active",
        "version": app.version
    }

@app.get("/health", tags=["monitoring"], summary="Health Check", response_description="Health status of the API")
async def health_check():
    """
    Health check endpoint to verify the API is running correctly.

    Returns:
        JSONResponse: A 200 OK status with health information if the API is functioning properly

    Example:
        ```
        {
            "status": "healthy",
            "message": "API is running normally"
        }
        ```
    """
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "message": "API is running normally",
            "timestamp": import_time(),
            "version": app.version
        }
    )

def import_time():
    """Helper function to get current time for health check"""
    from datetime import datetime
    return datetime.now().isoformat()
