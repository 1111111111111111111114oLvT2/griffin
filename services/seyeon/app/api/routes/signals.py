"""
Rotas da API para sinais de trading
"""
from flask import request
from flask_restx import Resource, Namespace, reqparse
import logging

from app.services.trading_strategy import TradingStrategy
from app.api.models.signal import signal_model, strategy_status_model, error_model

logger = logging.getLogger(__name__)

# Criar namespace para as rotas de sinais
ns = Namespace('signals', description='Endpoints para sinais de trading')

# Parser para argumentos de query
signal_parser = reqparse.RequestParser()
signal_parser.add_argument('coin', type=str, default='SOL', help='Símbolo da moeda (ex: SOL, BTC, ETH, SUI)')

# Instância global da estratégia (singleton)
_strategy_instance = None

def get_strategy():
    """Obtém instância singleton da estratégia"""
    global _strategy_instance
    if _strategy_instance is None:
        _strategy_instance = TradingStrategy()
    return _strategy_instance


@ns.route('/current')
class CurrentSignal(Resource):
    """Endpoint para obter o sinal atual de trading"""
    
    @ns.doc('get_current_signal')
    @ns.expect(signal_parser)
    @ns.marshal_with(signal_model)
    @ns.response(200, 'Sucesso', signal_model)
    @ns.response(500, 'Erro interno', error_model)
    def get(self):
        """
        Obtém o sinal atual de trading
        
        Parâmetros:
        - coin: Símbolo da moeda (ex: SOL, BTC, ETH, SUI) - padrão: SOL
        
        Retorna BUY, SELL ou HOLD baseado na análise técnica
        """
        try:
            # Obter parâmetros da query
            args = signal_parser.parse_args()
            coin_symbol = args['coin'].upper()
            
            # Validar símbolo da moeda
            valid_coins = ['SOL', 'BTC', 'ETH', 'SUI', 'ADA', 'DOT', 'MATIC', 'AVAX', 'LINK']
            if coin_symbol not in valid_coins:
                return {
                    'error': f'Moeda não suportada. Use uma das seguintes: {", ".join(valid_coins)}',
                    'status': 400
                }, 400
            
            strategy = get_strategy()
            signal_data = strategy.get_current_signal(coin_symbol=coin_symbol)
            
            logger.info(f"Sinal atual obtido para {coin_symbol}: {signal_data['signal']}")
            return signal_data, 200
            
        except Exception as e:
            logger.error(f"Erro ao obter sinal atual: {e}")
            return {'error': str(e), 'status': 500}, 500


@ns.route('/status')
class StrategyStatus(Resource):
    """Endpoint para obter o status da estratégia"""
    
    @ns.doc('get_strategy_status')
    @ns.marshal_with(strategy_status_model)
    @ns.response(200, 'Sucesso', strategy_status_model)
    @ns.response(500, 'Erro interno', error_model)
    def get(self):
        """
        Obtém o status atual da estratégia
        
        Inclui posição atual, último sinal e histórico de trades
        """
        try:
            strategy = get_strategy()
            status = strategy.get_strategy_status()
            
            logger.info("Status da estratégia obtido")
            return status, 200
            
        except Exception as e:
            logger.error(f"Erro ao obter status da estratégia: {e}")
            return {'error': str(e), 'status': 500}, 500


