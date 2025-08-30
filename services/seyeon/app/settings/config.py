"""
Configuration settings for the Flask application
"""
import os
from typing import Dict, Any

class Config:
    """Base configuration class."""
    DEBUG = False
    TESTING = False
    CRYPTOCOMPARE_KEY = os.environ.get('CRYPTOCOMPARE_KEY', '')
    JSON_SORT_KEYS = False
    LOG_CONFIG: Dict[str, Any] = {
        'lvl': os.getenv('LOGGING_LEVEL', 'INFO'),
        'filepath': os.getenv('LOGGING_PATH', 'logs/app.log'),
        'terminal_level': 20
    }



class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = os.environ.get('DEBUG', False)


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""
    # In production, set SECRET_KEY from environment variable
    SECRET_KEY = os.environ.get('SECRET_KEY')


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
