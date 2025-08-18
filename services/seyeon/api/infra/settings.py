import os
from typing import Optional

# API settings
HOST: str = os.getenv("SEYEON_HOST", "0.0.0.0")
PORT: int = int(os.getenv("SEYEON_PORT", "8000"))
DEBUG: bool = os.getenv("SEYEON_DEBUG", "True").lower() in ("true", "1", "t")

# Trading strategy settings have been moved to services/trading/settings.py

# Crypto data settings
DEFAULT_CRYPTO: str = os.getenv("SEYEON_DEFAULT_CRYPTO", "SOL")
DEFAULT_CURRENCY: str = os.getenv("SEYEON_DEFAULT_CURRENCY", "USD")
DEFAULT_DAYS: int = int(os.getenv("SEYEON_DEFAULT_DAYS", "365"))

# Griffin Gateway settings
GRIFFIN_GATEWAY_URL: str = os.getenv("GRIFFIN_GATEWAY_URL", "http://127.0.0.1:3000/proxy")
GRIFFIN_PROXY_TYPE: str = os.getenv("GRIFFIN_PROXY_TYPE", "mullvad")
