"""
Serviço principal da estratégia de trading baseada em médias móveis
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
import logging

from ...data_service import DataService
from ...config_service import ConfigService

logger = logging.getLogger(__name__)


class MovingAverageStrategy:
    """Estratégia de trading V1 baseada em médias móveis com stop loss e trailing stop"""
    
    def __init__(self, config_service: ConfigService = None, data_service: DataService = None):
        self.config = config_service or ConfigService()
        self.data_service = data_service or DataService()
        
        # Validar configurações
        if not self.config.validate_config():
            raise ValueError("Configurações inválidas")
        
        # Estado da estratégia
        self.position = None  # {'qty', 'buy_price', 'buy_date', 'peak_price'}
        self.trades_history = []
        self.last_signal = "HOLD"
        self.last_analysis_date = None
        
        logger.info("Estratégia de trading inicializada")
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula os indicadores técnicos necessários"""
        df = df.copy()
        
        # Médias móveis
        df['ma5'] = df['price'].rolling(window=5).mean()
        df[f'ma{self.config.get("ma_window")}'] = df['price'].rolling(window=self.config.get('ma_window')).mean()
        df['ma25'] = df['price'].rolling(window=25).mean()
        
        return df
    
    def analyze_signal(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analisa os dados e retorna o sinal de trading atual
        
        Args:
            df: DataFrame com dados históricos de preços
            
        Returns:
            Dicionário com sinal, preço atual, MA, e informações da posição
        """
        try:
            # Calcular indicadores
            df_with_indicators = self.calculate_indicators(df)
            
            # Pegar os dados mais recentes
            latest_data = df_with_indicators.iloc[-1]
            current_price = latest_data['price']
            ma_value = latest_data[f'ma{self.config.get("ma_window")}']
            
            # Verificar se temos dados suficientes
            if pd.isna(ma_value):
                logger.warning("Dados insuficientes para análise")
                return {
                    'signal': 'HOLD',
                    'reason': 'Dados insuficientes',
                    'current_price': current_price,
                    'ma_value': None,
                    'position': None,
                    'analysis_date': datetime.now().isoformat()
                }
            
            signal = "HOLD"
            reason = ""
            
            # LÓGICA DE VENDA (executada primeiro se houver posição)
            if self.position:
                # Atualizar preço de pico
                self.position['peak_price'] = max(self.position['peak_price'], current_price)
                
                # Calcular preços de stop
                hard_stop_price = self.position['buy_price'] * (1 - self.config.get('stop_loss_percent'))
                trailing_stop_price = self.position['peak_price'] * (1 - self.config.get('trailing_stop_percent'))
                
                # Verificar condições de venda
                if current_price <= hard_stop_price:
                    signal = "SELL"
                    reason = "STOP_LOSS"
                elif current_price <= trailing_stop_price:
                    signal = "SELL"
                    reason = "TRAILING_STOP"
                else:
                    signal = "HOLD"
                    reason = "Posição ativa - aguardando sinal de venda"
            
            # LÓGICA DE COMPRA (só executa se não houver posição)
            elif current_price < self.config.get('buy_threshold') * ma_value:
                signal = "BUY"
                reason = f"Preço abaixo de {self.config.get('buy_threshold')*100:.0f}% da MA"
            
            # Atualizar estado
            self.last_signal = signal
            self.last_analysis_date = datetime.now()
            
            result = {
                'signal': signal,
                'reason': reason,
                'current_price': float(current_price),
                'ma_value': float(ma_value),
                'ma_threshold': float(self.config.get('buy_threshold') * ma_value),
                'position': self.position.copy() if self.position else None,
                'analysis_date': self.last_analysis_date.isoformat(),
                'strategy_params': self.config.get_strategy_params()
            }
            
            logger.info(f"Sinal analisado: {signal} - {reason}")
            return result
            
        except Exception as e:
            logger.error(f"Erro na análise do sinal: {e}")
            return {
                'signal': 'HOLD',
                'reason': f'Erro na análise: {str(e)}',
                'current_price': None,
                'ma_value': None,
                'position': None,
                'analysis_date': datetime.now().isoformat()
            }
    
    def execute_signal(self, signal_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executa o sinal de trading (simulação)
        
        Args:
            signal_data: Dados do sinal retornado por analyze_signal
            
        Returns:
            Resultado da execução
        """
        try:
            signal = signal_data['signal']
            current_price = signal_data['current_price']
            
            if signal == "BUY" and not self.position:
                # Simular compra
                self.position = {
                    'qty': 1.0,  # Quantidade fixa para simulação
                    'buy_price': current_price,
                    'buy_date': datetime.now(),
                    'peak_price': current_price
                }
                
                trade = {
                    'type': 'BUY',
                    'date': self.position['buy_date'].isoformat(),
                    'price': current_price,
                    'qty': self.position['qty']
                }
                self.trades_history.append(trade)
                
                logger.info(f"Compra executada: {self.position['qty']} @ ${current_price:.6f}")
                
            elif signal == "SELL" and self.position:
                # Simular venda
                profit_percent = (current_price / self.position['buy_price'] - 1) * 100
                hold_days = (datetime.now() - self.position['buy_date']).days
                
                trade = {
                    'type': 'SELL',
                    'date': datetime.now().isoformat(),
                    'price': current_price,
                    'qty': self.position['qty'],
                    'profit_percent': profit_percent,
                    'hold_days': hold_days,
                    'reason': signal_data['reason']
                }
                self.trades_history.append(trade)
                
                logger.info(f"Venda executada: {self.position['qty']} @ ${current_price:.6f} - Lucro: {profit_percent:+.1f}%")
                
                # Limpar posição
                self.position = None
            
            return {
                'executed': True,
                'signal': signal,
                'position': self.position,
                'trade': self.trades_history[-1] if self.trades_history else None
            }
            
        except Exception as e:
            logger.error(f"Erro na execução do sinal: {e}")
            return {
                'executed': False,
                'error': str(e),
                'signal': signal_data.get('signal', 'HOLD')
            }
    
    def get_current_signal(self, coin_symbol: str = None) -> Dict[str, Any]:
        """
        Obtém o sinal atual baseado em análise técnica
        
        Args:
            coin_symbol: Símbolo da moeda (ex: SOL, BTC, ETH) - se None, usa configuração padrão
        
        Returns:
            Dicionário com o sinal técnico e informações relevantes
        """
        try:
            # 1. Buscar dados históricos do CryptoCompare
            data_params = self.config.get_data_params()
            
            # Usar parâmetro fornecido ou configuração padrão
            coin_id = coin_symbol or data_params['coin_id']
            
            df = self.data_service.get_historical_data(
                coin_id=coin_id,
                days=data_params['data_days'],
                vs_currency=data_params['vs_currency']
            )
            
            # 2. Analisar sinal técnico
            technical_analysis = self.analyze_signal(df)
            
            # 3. Construir resposta completa
            result = {
                'signal': technical_analysis['signal'],
                'reason': technical_analysis['reason'],
                'current_price': technical_analysis['current_price'],
                'ma_value': technical_analysis['ma_value'],
                'ma_threshold': technical_analysis.get('ma_threshold'),
                'position': technical_analysis['position'],
                'analysis_date': datetime.now().isoformat(),
                'strategy_params': technical_analysis['strategy_params'],
                
                # Dados da análise técnica
                'technical_analysis': {
                    'signal': technical_analysis['signal'],
                    'reason': technical_analysis['reason']
                },
                
                # Status da integração
                'analysis_type': 'technical_only',
                'sentiment_enabled': False
            }
            
            logger.info(f"Sinal técnico: {technical_analysis['signal']} - {technical_analysis['reason']}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao obter sinal atual: {e}")
            return {
                'signal': 'HOLD',
                'reason': f'Erro na análise: {str(e)}',
                'current_price': None,
                'ma_value': None,
                'position': None,
                'analysis_date': datetime.now().isoformat(),
                'analysis_type': 'error',
                'sentiment_enabled': False,
                'error': str(e)
            }
    
    
    def get_strategy_status(self) -> Dict[str, Any]:
        """Retorna o status atual da estratégia"""
        return {
            'current_position': self.position,
            'last_signal': self.last_signal,
            'last_analysis_date': self.last_analysis_date.isoformat() if self.last_analysis_date else None,
            'total_trades': len(self.trades_history),
            'config': self.config.get_strategy_params()
        }
    
    def reset_strategy(self):
        """Reseta o estado da estratégia"""
        self.position = None
        self.trades_history = []
        self.last_signal = "HOLD"
        self.last_analysis_date = None
        logger.info("Estratégia resetada")
