"""
Factory para criar instâncias das estratégias de trading
"""
from typing import Optional
import logging

from .config_service import ConfigService
from .data_service import DataService
from .strategies.v1 import MovingAverageStrategy

logger = logging.getLogger(__name__)


class StrategyFactory:
    """Factory para criar estratégias de trading"""
    
    @staticmethod
    def create_strategy(
        strategy_version: str = "v1",
        config_service: Optional[ConfigService] = None,
        data_service: Optional[DataService] = None
    ):
        """
        Cria uma instância da estratégia especificada
        
        Args:
            strategy_version: Versão da estratégia ("v1", "v2", etc.)
            config_service: Serviço de configuração (opcional)
            data_service: Serviço de dados (opcional)
            
        Returns:
            Instância da estratégia
            
        Raises:
            ValueError: Se a versão da estratégia não for suportada
        """
        if strategy_version.lower() == "v1":
            logger.info("Criando estratégia V1 - Moving Average Strategy")
            return MovingAverageStrategy(config_service, data_service)
        else:
            raise ValueError(f"Estratégia '{strategy_version}' não suportada. Versões disponíveis: v1")
    
    @staticmethod
    def get_available_strategies():
        """
        Retorna lista de estratégias disponíveis
        
        Returns:
            Lista com versões disponíveis
        """
        return ["v1"]
