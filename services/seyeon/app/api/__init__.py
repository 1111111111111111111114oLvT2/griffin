"""
API module initialization
"""
from flask import Blueprint
from flask_restx import Api

# Create Blueprint for API
api_bp = Blueprint('api', __name__, url_prefix='/api')

# Create API instance
api = Api(
    api_bp,
    version="1.0",
    title="Seyeon Trading Strategy API",
    description="API para análise de mercado e sinais de trading automatizado",
    doc="/swagger",
)

# Import and register namespaces
from .routes.signals import ns as signals_ns
from .routes.debug import ns as debug_ns

api.add_namespace(signals_ns)
api.add_namespace(debug_ns)
