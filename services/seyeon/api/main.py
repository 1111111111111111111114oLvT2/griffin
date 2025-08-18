
from fastapi import FastAPI

from .routes import backtest, signal

app = FastAPI()

app.include_router(backtest.router)
app.include_router(signal.router)
