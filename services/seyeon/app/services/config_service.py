"""
Serviço de configuração para parâmetros da estratégia de trading
"""
import os
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class ConfigService:
    """Serviço para gerenciar configurações da estratégia de trading"""
    
    def __init__(self):
        self._config = self._load_default_config()
        self._load_env_config()
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Carrega configurações padrão da estratégia"""
        return {
            # Parâmetros da estratégia
            'ma_window': 7,
            'buy_threshold': 0.95,  # Comprar quando preço < 95% da MA
            'stop_loss_percent': 0.25,  # Stop loss de 25%
            'trailing_stop_percent': 0.091,  # Trailing stop de 9.1%
            
            # Configurações de dados
            'coin_id': 'SOL',
            'vs_currency': 'USD',
            'data_days': 30,
            
            # Configurações de backtest
            'backtest_period': 365,
            'initial_capital': 1000,
            
            # Configurações da API
            'api_timeout': 30
        }
    
    def _load_env_config(self):
        """Carrega configurações de variáveis de ambiente"""
        env_mappings = {
            'MA_WINDOW': 'ma_window',
            'BUY_THRESHOLD': 'buy_threshold',
            'STOP_LOSS_PERCENT': 'stop_loss_percent',
            'TRAILING_STOP_PERCENT': 'trailing_stop_percent',
            'COIN_ID': 'coin_id',
            'VS_CURRENCY': 'vs_currency',
            'DATA_DAYS': 'data_days',
            'BACKTEST_PERIOD': 'backtest_period',
            'INITIAL_CAPITAL': 'initial_capital',
            'API_TIMEOUT': 'api_timeout'
        }
        
        for env_var, config_key in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                try:
                    # Converter para o tipo apropriado
                    if config_key in ['ma_window', 'data_days', 'backtest_period', 'initial_capital', 'api_timeout']:
                        self._config[config_key] = int(env_value)
                    elif config_key in ['buy_threshold', 'stop_loss_percent', 'trailing_stop_percent']:
                        self._config[config_key] = float(env_value)
                    else:
                        self._config[config_key] = env_value
                    
                    logger.info(f"Configuração carregada: {config_key} = {self._config[config_key]}")
                except ValueError as e:
                    logger.warning(f"Valor inválido para {env_var}: {env_value}. Usando padrão.")
    
    def get_config(self) -> Dict[str, Any]:
        """Retorna todas as configurações"""
        return self._config.copy()
    
    def get(self, key: str, default: Any = None) -> Any:
        """Retorna um valor de configuração específico"""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Define um valor de configuração"""
        self._config[key] = value
        logger.info(f"Configuração atualizada: {key} = {value}")
    
    def get_strategy_params(self) -> Dict[str, Any]:
        """Retorna apenas os parâmetros da estratégia"""
        return {
            'ma_window': self._config['ma_window'],
            'buy_threshold': self._config['buy_threshold'],
            'stop_loss_percent': self._config['stop_loss_percent'],
            'trailing_stop_percent': self._config['trailing_stop_percent']
        }
    
    def get_data_params(self) -> Dict[str, Any]:
        """Retorna apenas os parâmetros de dados"""
        return {
            'coin_id': self._config['coin_id'],
            'vs_currency': self._config['vs_currency'],
            'data_days': self._config['data_days']
        }
    
    def validate_config(self) -> bool:
        """Valida se as configurações estão corretas"""
        try:
            # Validar parâmetros da estratégia
            assert 0 < self._config['ma_window'] <= 100, "MA_WINDOW deve estar entre 1 e 100"
            assert 0 < self._config['buy_threshold'] < 1, "BUY_THRESHOLD deve estar entre 0 e 1"
            assert 0 < self._config['stop_loss_percent'] < 1, "STOP_LOSS_PERCENT deve estar entre 0 e 1"
            assert 0 < self._config['trailing_stop_percent'] < 1, "TRAILING_STOP_PERCENT deve estar entre 0 e 1"
            
            # Validar parâmetros de dados
            assert 1 <= self._config['data_days'] <= 365, "DATA_DAYS deve estar entre 1 e 365"
            assert self._config['initial_capital'] > 0, "INITIAL_CAPITAL deve ser positivo"
            
            logger.info("Configurações validadas com sucesso")
            return True
            
        except AssertionError as e:
            logger.error(f"Erro de validação: {e}")
            return False
