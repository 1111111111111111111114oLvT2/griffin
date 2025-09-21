"""
Serviço principal da estratégia de trading - Interface unificada
"""
import os
from typing import Dict, List, Tuple, Optional, Any
import logging

from .strategy_factory import StrategyFactory

logger = logging.getLogger(__name__)

class TradingStrategy:
    """Interface unificada para estratégias de trading"""
    
    def __init__(self, strategy_version: str = None):
        # Determinar versão da estratégia
        self.strategy_version = strategy_version or os.getenv('STRATEGY_VERSION', 'v1')
        
        # Criar instância da estratégia usando factory
        self.strategy = StrategyFactory.create_strategy(self.strategy_version)
        
        logger.info(f"Estratégia de trading {self.strategy_version.upper()} inicializada")
    
    # Delegar todos os métodos para a estratégia específica
    def calculate_indicators(self, df):
        """Calcula os indicadores técnicos necessários"""
        return self.strategy.calculate_indicators(df)
    
    def analyze_signal(self, df):
        """Analisa os dados e retorna o sinal de trading atual"""
        return self.strategy.analyze_signal(df)
    
    def execute_signal(self, signal_data):
        """Executa o sinal de trading (simulação)"""
        return self.strategy.execute_signal(signal_data)
    
    def get_current_signal(self, coin_symbol=None):
        """Obtém o sinal atual baseado em análise técnica"""
        return self.strategy.get_current_signal(coin_symbol)
    
    def get_strategy_status(self):
        """Retorna o status atual da estratégia"""
        return self.strategy.get_strategy_status()
    
    def reset_strategy(self):
        """Reseta o estado da estratégia"""
        return self.strategy.reset_strategy()
    
    # Propriedades para acesso direto aos atributos da estratégia
    @property
    def position(self):
        return self.strategy.position
    
    @property
    def trades_history(self):
        return self.strategy.trades_history
    
    @property
    def last_signal(self):
        return self.strategy.last_signal
    
    @property
    def last_analysis_date(self):
        return self.strategy.last_analysis_date
