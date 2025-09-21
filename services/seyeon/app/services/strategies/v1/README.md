# Estratégia V1 - Moving Average Strategy

## 📊 Descrição

Estratégia de trading baseada em **médias móveis** com gestão de risco através de **stop loss** e **trailing stop**.

## 🎯 Lógica Principal

### Indicadores Técnicos
- **MA5**: Média móvel de 5 períodos
- **MA7**: Média móvel de 7 períodos (configurável)
- **MA25**: Média móvel de 25 períodos

### Regras de Trading

#### 🟢 **COMPRA (BUY)**
- **Condição**: `preço_atual < 95% da média_móvel`
- **Lógica**: "Preço abaixo da média = oportunidade de compra"

#### 🔴 **VENDA (SELL)**
1. **Stop Loss**: `preço_atual <= preço_compra * 75%`
2. **Trailing Stop**: `preço_atual <= preço_pico * 90.9%`

#### ⏸️ **MANTER (HOLD)**
- Todas as outras situações

## ⚙️ Parâmetros Configuráveis

```python
MA_WINDOW = 7                    # Janela da média móvel
BUY_THRESHOLD = 0.95            # Compra quando preço < 95% da MA
STOP_LOSS_PERCENT = 0.25        # Stop loss de 25%
TRAILING_STOP_PERCENT = 0.091   # Trailing stop de 9.1%
```

## 📈 Exemplo de Trade

```
Dia 1: Preço = $100, MA = $105 → HOLD (não atende critério de compra)
Dia 2: Preço = $95, MA = $104 → BUY a $95
Dia 3: Preço = $98, MA = $103 → HOLD (posição ativa)
Dia 4: Preço = $88, MA = $102 → SELL a $88 (trailing stop atingido)
```

## 🎯 Características

- ✅ **Simples**: Lógica clara e objetiva
- ✅ **Rápida**: Sem dependências externas
- ✅ **Confiável**: Baseada apenas em dados de preço
- ✅ **Testável**: Fácil de fazer backtesting
- ✅ **Transparente**: Regras compreensíveis

## 🔄 Fluxo de Decisão

1. **Calcular médias móveis**
2. **Verificar posição atual**
3. **Se tem posição**: Verificar condições de venda
4. **Se não tem posição**: Verificar condições de compra
5. **Retornar sinal**: BUY/SELL/HOLD

## 📊 Resposta da API

```json
{
  "signal": "BUY",
  "reason": "Preço abaixo de 95% da MA",
  "current_price": 95.30,
  "ma_value": 103.67,
  "ma_threshold": 98.49,
  "analysis_type": "technical_only",
  "sentiment_enabled": false
}
```

## 🚀 Como Usar

```python
from app.services.strategies.v1 import MovingAverageStrategy

# Criar instância
strategy = MovingAverageStrategy()

# Obter sinal
signal = strategy.get_current_signal("SOL")
print(f"Sinal: {signal['signal']} - {signal['reason']}")
```
