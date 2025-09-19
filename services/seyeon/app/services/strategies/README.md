# Estratégias de Trading

Este diretório contém as diferentes versões das estratégias de trading organizadas por versão.

## 📁 Estrutura

```
strategies/
├── __init__.py
├── README.md
├── v1/
│   ├── __init__.py
│   ├── README.md
│   └── moving_average_strategy.py
└── v2/
    └── (futura implementação)
```

## 🔄 Como Trocar de Versão

### Via Variável de Ambiente
```bash
export STRATEGY_VERSION=v1
python main.py
```

### Via Código
```python
from app.services.trading_strategy import TradingStrategy

# Usar V1
strategy_v1 = TradingStrategy("v1")

# Usar V2 (quando implementada)
strategy_v2 = TradingStrategy("v2")
```

## 📋 Versões Disponíveis

### V1 - Moving Average Strategy
- **Tipo**: Análise técnica baseada em médias móveis
- **Características**: Stop loss, trailing stop, gestão de risco
- **Status**: ✅ Implementada e testada

### V2 - (Futura)
- **Tipo**: A ser definido
- **Status**: 🚧 Em desenvolvimento

## 🏭 Factory Pattern

O sistema usa o padrão Factory para criar instâncias das estratégias:

```python
from app.services.strategy_factory import StrategyFactory

# Criar estratégia V1
strategy = StrategyFactory.create_strategy("v1")

# Listar estratégias disponíveis
available = StrategyFactory.get_available_strategies()
print(available)  # ['v1']
```

## 🔧 Adicionando Nova Versão

Para adicionar uma nova versão (ex: V2):

1. Criar pasta `v2/`
2. Implementar a estratégia
3. Adicionar ao `__init__.py` da pasta v2
4. Atualizar `strategy_factory.py`
5. Atualizar este README

## 📊 Interface Unificada

Todas as estratégias implementam a mesma interface:

```python
class StrategyInterface:
    def calculate_indicators(self, df): pass
    def analyze_signal(self, df): pass
    def execute_signal(self, signal_data): pass
    def get_current_signal(self, coin_symbol=None): pass
    def get_strategy_status(self): pass
    def reset_strategy(self): pass
```

Isso garante compatibilidade entre versões e facilita a troca de estratégias.
