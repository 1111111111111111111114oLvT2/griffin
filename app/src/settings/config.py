"""
Configuration settings for the Flask application
"""
import os
from dotenv import load_dotenv
from typing import Dict, Any

load_dotenv()

DEBUG: bool = False

SECRET_KEY: str = os.environ.get('SECRET_KEY', '')

LOG_CONFIG: Dict[str, Any] = {
    'lvl': os.getenv('LOGGING_LEVEL', 'INFO'),
    'filepath': os.getenv('LOGGING_PATH', 'logs/app.log'),
    'terminal_level': 20
}

SIMPLE_SWAP_KEY: str = os.environ.get('SIMPLE_SWAP_KEY', '')
