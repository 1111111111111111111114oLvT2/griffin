# Seyeon Trading Strategy API

API para análise de mercado com **análise técnica** baseada em médias móveis para sinais de trading precisos.

## Endpoints Principais

### 1. Sinal Atual de Trading
```
GET /api/signals/current?coin=SOL
```

Retorna o sinal atual de trading (BUY, SELL ou HOLD) baseado em **análise técnica**.

**Parâmetros:**
- `coin`: Símbolo da moeda (SOL, BTC, ETH, SUI, ADA, DOT, MATIC, AVAX, LINK) - padrão: SOL

**Resposta:**
```json
{
  "signal": "BUY",
  "reason": "Preço abaixo de 95% da MA",
  "current_price": 98.45,
  "ma_value": 103.67,
  "ma_threshold": 98.49,
  "position": null,
  "analysis_date": "2025-01-27T10:30:00",
  "strategy_params": {
    "ma_window": 7,
    "buy_threshold": 0.95,
    "stop_loss_percent": 0.25,
    "trailing_stop_percent": 0.091
  },
  "technical_analysis": {
    "signal": "BUY",
    "reason": "Preço abaixo de 95% da MA"
  },
  "analysis_type": "technical_only",
  "sentiment_enabled": false
}
```

### 2. Status da Estratégia
```
GET /api/signals/status
```

Retorna o status atual da estratégia incluindo posição e histórico.

**Resposta:**
```json
{
  "current_position": {
    "qty": 1.0,
    "buy_price": 95.30,
    "buy_date": "2025-01-25T14:20:00",
    "peak_price": 98.45
  },
  "last_signal": "HOLD",
  "last_analysis_date": "2025-01-27T10:30:00",
  "total_trades": 3,
  "config": {
    "ma_window": 7,
    "buy_threshold": 0.95,
    "stop_loss_percent": 0.25,
    "trailing_stop_percent": 0.091
  }
}
```

## Endpoints de Debug e Teste

### Dados Brutos
```
GET /api/debug/raw-data
```

Retorna dados brutos do CryptoCompare para verificação.

### Preço Atual
```
GET /api/debug/current-price
```

Retorna preço atual do CryptoCompare.

### Teste de Conexão
```
GET /api/debug/test-connection
```

Testa conexão com CryptoCompare API.

## Parâmetros da Estratégia

- **ma_window**: Janela da média móvel (padrão: 7)
- **buy_threshold**: Limite de compra como % da MA (padrão: 0.95 = 95%)
- **stop_loss_percent**: Stop loss como % do preço de compra (padrão: 0.25 = 25%)
- **trailing_stop_percent**: Trailing stop como % do pico (padrão: 0.091 = 9.1%)

## Variáveis de Ambiente

```bash
# Parâmetros da estratégia
MA_WINDOW=7
BUY_THRESHOLD=0.95
STOP_LOSS_PERCENT=0.25
TRAILING_STOP_PERCENT=0.091

# Configurações de dados (CryptoCompare)
COIN_ID=SOL
VS_CURRENCY=USD
DATA_DAYS=30
CRYPTOCOMPARE_KEY=your_cryptocompare_key_here

# Configurações gerais
INITIAL_CAPITAL=1000
API_TIMEOUT=30
```

### Como Obter a API Key

1. **CryptoCompare**: [https://cryptocompare.com/cryptopian/api-keys](https://cryptocompare.com/cryptopian/api-keys)

## Como Usar

### 1. Iniciar o Servidor
```bash
cd /home/joker/Documentos/GitHub/griffin/services/seyeon
source myenv/bin/activate.fish
python main.py
```

### 2. Consumir a API
```bash
# Obter sinal atual para Solana (padrão)
curl http://localhost:5000/api/signals/current

# Obter sinal atual para Bitcoin
curl http://localhost:5000/api/signals/current?coin=BTC

# Obter sinal atual para Ethereum
curl http://localhost:5000/api/signals/current?coin=ETH

# Obter sinal atual para Sui
curl http://localhost:5000/api/signals/current?coin=SUI

# Verificar status
curl http://localhost:5000/api/signals/status

# Verificar dados brutos
curl http://localhost:5000/api/debug/raw-data

# Testar conexão
curl http://localhost:5000/api/debug/test-connection
```

### 3. Documentação Swagger
Acesse: http://localhost:5000/api/swagger

## Lógica da Estratégia

### Análise Técnica
1. **Compra (BUY)**: Quando o preço atual < threshold * média móvel
2. **Venda por Stop Loss (SELL)**: Quando o preço atual <= preço_compra * (1 - stop_loss_percent)
3. **Venda por Trailing Stop (SELL)**: Quando o preço atual <= pico * (1 - trailing_stop_percent)
4. **Manter (HOLD)**: Em todas as outras situações

### Fluxo de Análise
1. **Análise Técnica** → Gera sinal baseado em médias móveis
2. **Gestão de Risco** → Aplica stop loss e trailing stop
3. **Sinal Final** → Retorna recomendação técnica

## Logs

Os logs são salvos em `logs/trading_strategy.log` com rotação automática.

## Monitoramento

- **Health Check**: `GET /health`
- **Status da Estratégia**: `GET /api/signals/status`
- **Logs Estruturados**: `logs/trading_strategy.log`
- **Teste de Componentes**:
  - CryptoCompare: `GET /api/debug/test-connection`
  - Dados Brutos: `GET /api/debug/raw-data`
  - Preço Atual: `GET /api/debug/current-price`

## Tecnologias Utilizadas

- **Backend**: Flask + Flask-RESTX
- **Análise Técnica**: Pandas + NumPy
- **Dados de Preços**: CryptoCompare API
- **Documentação**: Swagger UI automático