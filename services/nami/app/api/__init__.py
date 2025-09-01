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
    title="Nami API",
    description="A simple API to manage swaps and bridges through SimpleSwap",
    doc="/swagger",
)

# Import and register namespaces
from .routes.posts import ns as posts_ns
api.add_namespace(posts_ns)
