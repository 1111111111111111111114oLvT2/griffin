"""
Serviço para buscar dados históricos de preços
"""
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
import os

logger = logging.getLogger(__name__)


class DataService:
    """Serviço para buscar dados históricos de preços de criptomoedas"""
    
    def __init__(self):
        self.crypto_compare_url = "https://min-api.cryptocompare.com/data/v2/histoday"
        self.timeout = 30
        self.crypto_compare_key = os.getenv('CRYPTOCOMPARE_KEY', '')
    
    def get_crypto_data(self, crypto_symbol: str, days: int = 2000) -> pd.DataFrame:
        """
        Busca dados históricos de preços usando CryptoCompare API
        
        Args:
            crypto_symbol: Símbolo da criptomoeda (ex: 'BTC', 'SOL', 'ETH')
            days: Número de dias de dados históricos
            
        Returns:
            DataFrame com colunas: timestamp, datetime, price, high, low, open, volumefrom, volumeto
        """
        try:
            url = f"{self.crypto_compare_url}?fsym={crypto_symbol}&tsym=USD&limit={days}"
            
            headers = {}
            if self.crypto_compare_key:
                headers["Authorization"] = f"Apikey {self.crypto_compare_key}"
            
            logger.info(f"Buscando dados históricos para {crypto_symbol} - {days} dias")
            response = requests.get(url, headers=headers, timeout=self.timeout)
            
            if response.ok:
                data = response.json()
                historical_data = data['Data']['Data']
                
                timestamps = []
                datetimes = []
                prices = []
                highs = []
                lows = []
                opens = []
                volumefrom = []
                volumeto = []
                
                for entry in historical_data:
                    timestamps.append(entry['time'])
                    datetimes.append(datetime.utcfromtimestamp(entry['time']).strftime('%Y-%m-%d %H:%M:%S'))
                    prices.append(entry['close'])
                    highs.append(entry['high'])
                    lows.append(entry['low'])
                    opens.append(entry['open'])
                    volumefrom.append(entry['volumefrom'])
                    volumeto.append(entry['volumeto'])
                
                df = pd.DataFrame({
                    'timestamp': timestamps,
                    'datetime': datetimes,
                    'price': prices,
                    'high': highs,
                    'low': lows,
                    'open': opens,
                    'volumefrom': volumefrom,
                    'volumeto': volumeto
                })
                
                # Converter datetime para pandas datetime
                df['datetime'] = pd.to_datetime(df['datetime'])
                
                # Ordenar por data
                df = df.sort_values('datetime').reset_index(drop=True)
                
                logger.info(f"Dados obtidos: {len(df)} registros de {df['datetime'].min()} a {df['datetime'].max()}")
                return df
            else:
                logger.error(f"Erro na API CryptoCompare: {response.status_code}")
                raise Exception(f"Erro na API CryptoCompare: {response.status_code}")
                
        except requests.RequestException as e:
            logger.error(f"Erro ao buscar dados históricos: {e}")
            raise Exception(f"Falha ao buscar dados históricos: {e}")
        except Exception as e:
            logger.error(f"Erro inesperado ao processar dados: {e}")
            raise Exception(f"Erro ao processar dados históricos: {e}")
    
    def get_historical_data(
        self, 
        coin_id: str = "SOL", 
        days: int = 30,
        vs_currency: str = "USD"
    ) -> pd.DataFrame:
        """
        Busca dados históricos de preços usando CryptoCompare API
        
        Args:
            coin_id: Símbolo da moeda (ex: 'SOL', 'BTC', 'ETH')
            days: Número de dias de dados históricos
            vs_currency: Moeda de referência (ignorado, sempre USD)
            
        Returns:
            DataFrame com colunas: datetime, price, high, low, open, volumefrom, volumeto
        """
        return self.get_crypto_data(coin_id, days)
    
    def get_current_price(self, coin_id: str = "SOL", vs_currency: str = "USD") -> float:
        """
        Busca o preço atual de uma moeda usando CryptoCompare
        
        Args:
            coin_id: Símbolo da moeda (ex: 'SOL', 'BTC', 'ETH')
            vs_currency: Moeda de referência (ex: 'USD')
            
        Returns:
            Preço atual da moeda
        """
        try:
            url = f"https://min-api.cryptocompare.com/data/price"
            params = {
                'fsym': coin_id,
                'tsyms': vs_currency
            }
            
            headers = {}
            if self.crypto_compare_key:
                headers["Authorization"] = f"Apikey {self.crypto_compare_key}"
            
            response = requests.get(url, params=params, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            price = data[vs_currency]
            
            logger.info(f"Preço atual de {coin_id}: ${price}")
            return price
            
        except requests.RequestException as e:
            logger.error(f"Erro ao buscar preço atual: {e}")
            raise Exception(f"Falha ao buscar preço atual: {e}")
    
