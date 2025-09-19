"""
Flask application initialization
"""
import os
from flask import Flask
from flask_restx import Api
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
load_dotenv()

from app.settings import config
from app.services.logging_service import LoggingService


def create_app(config_name=None):
    """
    Create and configure the Flask application

    Args:
        config_name (str, optional): Configuration to use ('development', 'testing', 'production')
                                     If None, reads from FLASK_ENV environment variable

    Returns:
        Flask: Configured Flask application
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Configurar logging
    LoggingService.setup_logging(app)

    @app.route("/")
    def root_home():
        return "Welcome to the Seyeon Trading Strategy API!"

    @app.route("/health")
    def health_check():
        return {"status": "healthy", "service": "seyeon-trading-strategy"}

    from .api import api_bp
    app.register_blueprint(api_bp)

    return app
