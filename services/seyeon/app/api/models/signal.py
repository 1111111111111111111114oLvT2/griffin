"""
Modelos para os sinais de trading
"""
from flask_restx import fields
from app.api import api

# Modelo para resposta de sinal
signal_model = api.model('Signal', {
    'signal': fields.String(required=True, description='Sinal de trading: BUY, SELL ou HOLD'),
    'reason': fields.String(required=True, description='Motivo do sinal'),
    'current_price': fields.Float(description='Preço atual da moeda'),
    'ma_value': fields.Float(description='Valor da média móvel'),
    'ma_threshold': fields.Float(description='Limite de compra baseado na MA'),
    'position': fields.Raw(description='Informações da posição atual'),
    'analysis_date': fields.String(description='Data da análise'),
    'strategy_params': fields.Raw(description='Parâmetros da estratégia'),
    'technical_analysis': fields.Raw(description='Detalhes da análise técnica'),
    'analysis_type': fields.String(description='Tipo de análise realizada'),
    'sentiment_enabled': fields.Boolean(description='Indica se a análise de sentimento está ativa')
})

# Modelo para resposta de status da estratégia
strategy_status_model = api.model('StrategyStatus', {
    'current_position': fields.Raw(description='Posição atual'),
    'last_signal': fields.String(description='Último sinal gerado'),
    'last_analysis_date': fields.String(description='Data da última análise'),
    'total_trades': fields.Integer(description='Total de trades executados'),
    'config': fields.Raw(description='Configurações da estratégia')
})

# Modelo para resposta de configuração
config_model = api.model('Config', {
    'strategy_params': fields.Raw(description='Parâmetros da estratégia'),
    'data_params': fields.Raw(description='Parâmetros de dados'),
    'all_config': fields.Raw(description='Todas as configurações')
})

# Modelo para resposta de erro
error_model = api.model('Error', {
    'error': fields.String(required=True, description='Mensagem de erro'),
    'status': fields.Integer(description='Código de status HTTP')
})
