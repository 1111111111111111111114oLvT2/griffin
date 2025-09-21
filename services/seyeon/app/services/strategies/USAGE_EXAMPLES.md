# Exemplos de Uso das Estratégias

## 🚀 **Cenários de Uso**

### 1. **Nas Rotas da API (Atual)**

```python
# app/api/routes/signals.py
from app.services.trading_strategy import TradingStrategy

# Instância global (singleton)
_strategy_instance = None

def get_strategy():
    global _strategy_instance
    if _strategy_instance is None:
        _strategy_instance = TradingStrategy()  # Usa V1 por padrão
    return _strategy_instance

# Uso nas rotas
strategy = get_strategy()
signal_data = strategy.get_current_signal(coin_symbol)
```

### 2. **Importação Direta da V1**

```python
# Para usar especificamente a V1
from app.services.strategies.v1 import MovingAverageStrategy

strategy = MovingAverageStrategy()
signal = strategy.get_current_signal("BTC")
print(f"Sinal V1: {signal['signal']}")
```

### 3. **Via Factory Pattern**

```python
# Para criar estratégias dinamicamente
from app.services.strategy_factory import StrategyFactory

# Criar V1
strategy_v1 = StrategyFactory.create_strategy("v1")

# Quando V2 estiver pronta
strategy_v2 = StrategyFactory.create_strategy("v2")

# Listar estratégias disponíveis
available = StrategyFactory.get_available_strategies()
print(available)  # ['v1']
```

### 4. **Com Configuração Específica**

```python
# Para usar com configurações customizadas
from app.services.strategies.v1 import MovingAverageStrategy
from app.services.config_service import ConfigService
from app.services.data_service import DataService

# Configurações customizadas
config = ConfigService()
data_service = DataService()

# Criar estratégia com configurações específicas
strategy = MovingAverageStrategy(config, data_service)
```

### 5. **Em Outros Serviços**

```python
# Em qualquer outro serviço do projeto
from app.services.trading_strategy import TradingStrategy

class MeuServico:
    def __init__(self):
        self.strategy = TradingStrategy("v1")
    
    def analisar_moeda(self, coin):
        return self.strategy.get_current_signal(coin)
    
    def obter_status(self):
        return self.strategy.get_strategy_status()
```

### 6. **Para Testes**

```python
# Em testes unitários
import unittest
from app.services.strategies.v1 import MovingAverageStrategy

class TestStrategyV1(unittest.TestCase):
    def setUp(self):
        self.strategy = MovingAverageStrategy()
    
    def test_get_signal(self):
        signal = self.strategy.get_current_signal("SOL")
        self.assertIn(signal['signal'], ['BUY', 'SELL', 'HOLD'])
```

### 7. **Para Scripts Standalone**

```python
#!/usr/bin/env python3
# script_trading.py

from app.services.trading_strategy import TradingStrategy

def main():
    # Usar V1
    strategy = TradingStrategy("v1")
    
    # Analisar diferentes moedas
    coins = ["SOL", "BTC", "ETH"]
    
    for coin in coins:
        signal = strategy.get_current_signal(coin)
        print(f"{coin}: {signal['signal']} - {signal['reason']}")

if __name__ == "__main__":
    main()
```

### 8. **Para Background Jobs**

```python
# Em jobs/tasks que rodam em background
from app.services.trading_strategy import TradingStrategy
import schedule
import time

def analisar_moedas():
    strategy = TradingStrategy("v1")
    
    # Analisar todas as moedas suportadas
    coins = ["SOL", "BTC", "ETH", "SUI"]
    
    for coin in coins:
        signal = strategy.get_current_signal(coin)
        # Salvar resultado no banco, enviar notificação, etc.
        print(f"[{coin}] {signal['signal']}")

# Executar a cada 5 minutos
schedule.every(5).minutes.do(analisar_moedas)

while True:
    schedule.run_pending()
    time.sleep(1)
```

## 🔄 **Troca de Versões**

### Via Variável de Ambiente

```bash
# Usar V1
export STRATEGY_VERSION=v1
python main.py

# Usar V2 (quando implementada)
export STRATEGY_VERSION=v2
python main.py
```

### Via Código

```python
# Trocar versão dinamicamente
from app.services.trading_strategy import TradingStrategy

# V1
strategy_v1 = TradingStrategy("v1")

# V2 (futura)
strategy_v2 = TradingStrategy("v2")

# Comparar resultados
signal_v1 = strategy_v1.get_current_signal("SOL")
signal_v2 = strategy_v2.get_current_signal("SOL")

print(f"V1: {signal_v1['signal']}")
print(f"V2: {signal_v2['signal']}")
```

## 📊 **Métodos Disponíveis**

Todas as estratégias implementam a mesma interface:

```python
strategy = TradingStrategy("v1")

# Métodos principais
signal = strategy.get_current_signal("SOL")
status = strategy.get_strategy_status()

# Métodos internos
indicators = strategy.calculate_indicators(df)
analysis = strategy.analyze_signal(df)
execution = strategy.execute_signal(signal_data)

# Propriedades
position = strategy.position
trades = strategy.trades_history
last_signal = strategy.last_signal

# Utilitários
strategy.reset_strategy()
```

## ✅ **Vantagens da Estrutura**

- **Flexibilidade**: Múltiplas formas de importar
- **Compatibilidade**: API não muda entre versões
- **Testabilidade**: Fácil de testar isoladamente
- **Manutenibilidade**: Código organizado por versão
- **Extensibilidade**: Fácil adicionar novas versões
