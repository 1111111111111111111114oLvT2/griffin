"""
Rotas de debug para verificar dados do CryptoCompare
"""
from flask_restx import Resource, Namespace
import logging

from app.services.data_service import DataService
from app.services.config_service import ConfigService

logger = logging.getLogger(__name__)

# Criar namespace para debug
ns = Namespace('debug', description='Endpoints de debug para verificar dados')

# Instância dos serviços
data_service = DataService()
config_service = ConfigService()


@ns.route('/raw-data')
class RawData(Resource):
    """Endpoint para ver dados brutos do CryptoCompare"""
    
    def get(self):
        """
        Retorna dados brutos do CryptoCompare para verificação
        """
        try:
            data_params = config_service.get_data_params()
            
            # Buscar dados históricos
            df = data_service.get_historical_data(
                coin_id=data_params['coin_id'],
                days=data_params['data_days'],
                vs_currency=data_params['vs_currency']
            )
            
            # Converter para dict para JSON
            data_dict = {
                'total_records': len(df),
                'date_range': {
                    'start': df['datetime'].min().isoformat() if len(df) > 0 else None,
                    'end': df['datetime'].max().isoformat() if len(df) > 0 else None
                },
                'latest_data': df.iloc[-1].to_dict() if len(df) > 0 else None,
                'sample_data': df.head(5).to_dict('records') if len(df) > 0 else [],
                'columns': list(df.columns) if len(df) > 0 else [],
                'config_used': data_params
            }
            
            logger.info(f"Dados brutos obtidos: {len(df)} registros")
            return data_dict, 200
            
        except Exception as e:
            logger.error(f"Erro ao obter dados brutos: {e}")
            return {'error': str(e), 'status': 500}, 500


@ns.route('/current-price')
class CurrentPrice(Resource):
    """Endpoint para ver preço atual"""
    
    def get(self):
        """
        Retorna preço atual do CryptoCompare
        """
        try:
            data_params = config_service.get_data_params()
            
            current_price = data_service.get_current_price(
                coin_id=data_params['coin_id'],
                vs_currency=data_params['vs_currency']
            )
            
            return {
                'coin_id': data_params['coin_id'],
                'vs_currency': data_params['vs_currency'],
                'current_price': current_price,
                'api_key_configured': bool(data_service.crypto_compare_key)
            }, 200
            
        except Exception as e:
            logger.error(f"Erro ao obter preço atual: {e}")
            return {'error': str(e), 'status': 500}, 500


@ns.route('/test-connection')
class TestConnection(Resource):
    """Endpoint para testar conexão com CryptoCompare"""
    
    def get(self):
        """
        Testa conexão com CryptoCompare API
        """
        try:
            # Teste simples com BTC
            test_price = data_service.get_current_price("BTC", "USD")
            
            return {
                'connection_status': 'success',
                'test_coin': 'BTC',
                'test_price': test_price,
                'api_key_configured': bool(data_service.crypto_compare_key),
                'message': 'CryptoCompare API está funcionando'
            }, 200
            
        except Exception as e:
            logger.error(f"Erro no teste de conexão: {e}")
            return {
                'connection_status': 'failed',
                'error': str(e),
                'api_key_configured': bool(data_service.crypto_compare_key),
                'message': 'Problema na conexão com CryptoCompare API'
            }, 500


