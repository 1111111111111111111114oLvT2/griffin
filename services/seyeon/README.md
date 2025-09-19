# Seyeon Trading Strategy API

API para análise de mercado com **análise técnica** baseada em médias móveis para sinais de trading precisos.

## 🎯 Visão Geral

O Seyeon é uma API RESTful para análise de mercado de criptomoedas que implementa estratégias de trading baseadas em análise técnica. A arquitetura modular permite fácil extensão com novas estratégias (V1, V2, etc.).

## 📁 Estrutura do Projeto

```
seyeon/
├── app/                           # Pacote principal da aplicação
│   ├── api/                       # Módulo da API
│   │   ├── models/                # Modelos de dados (signal.py)
│   │   └── routes/                # Endpoints da API
│   │       ├── signals.py         # Rotas de sinais de trading
│   │       └── debug.py           # Rotas de debug e teste
│   ├── services/                  # Serviços da aplicação
│   │   ├── strategies/             # Estratégias de trading organizadas por versão
│   │   │   ├── v1/                # Estratégia V1 - Moving Average
│   │   │   │   ├── moving_average_strategy.py
│   │   │   │   └── README.md
│   │   │   ├── README.md          # Documentação das estratégias
│   │   │   └── USAGE_EXAMPLES.md  # Exemplos de uso
│   │   ├── config_service.py      # Gerenciamento de configurações
│   │   ├── data_service.py        # Serviço de dados (CryptoCompare)
│   │   ├── logging_service.py    # Sistema de logging
│   │   ├── strategy_factory.py   # Factory para criar estratégias
│   │   └── trading_strategy.py    # Interface unificada
│   └── settings/                  # Configurações
│       ├── config.py              # Configurações da aplicação
│       └── logger.py              # Configuração de logging
├── logs/                          # Arquivos de log (gerados automaticamente)
├── API_README.md                  # Documentação detalhada da API
├── requirements.txt               # Dependências do projeto
└── main.py                        # Ponto de entrada da aplicação
```

## 🚀 Funcionalidades

- **📊 Análise Técnica**: Estratégias baseadas em médias móveis
- **🎯 Sinais de Trading**: BUY, SELL, HOLD com gestão de risco
- **🔄 Arquitetura Modular**: Fácil adição de novas estratégias (V1, V2, etc.)
- **📈 Múltiplas Moedas**: Suporte a SOL, BTC, ETH, SUI, ADA, DOT, MATIC, AVAX, LINK
- **🛡️ Gestão de Risco**: Stop loss e trailing stop automáticos
- **📚 Documentação Swagger**: Interface interativa da API
- **🔍 Endpoints de Debug**: Ferramentas para teste e monitoramento

## ⚙️ Instalação

1. **Navegue para o diretório do projeto:**
   ```bash
   cd services/seyeon
   ```

2. **Ative o ambiente virtual:**
   ```bash
   source myenv/bin/activate  # Linux/Mac
   # ou
   myenv\Scripts\activate    # Windows
   ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

## 🏃‍♂️ Executando a Aplicação

**Inicie o servidor de desenvolvimento:**
```bash
python main.py
```

A API estará disponível em: http://localhost:5000

**Para desenvolvimento com debug:**
```bash
export FLASK_APP=main.py
export FLASK_DEBUG=1
flask run
```

## 📊 Endpoints Principais

| Método | URL | Descrição |
|--------|-----|-----------|
| GET | `/api/signals/current?coin=SOL` | Obter sinal atual de trading |
| GET | `/api/signals/status` | Status da estratégia e posições |
| GET | `/api/debug/raw-data` | Dados brutos do CryptoCompare |
| GET | `/api/debug/test-connection` | Testar conexão com APIs |
| GET | `/api/swagger` | Documentação interativa |

## 🎯 Exemplo de Uso

```bash
# Obter sinal para Solana
curl "http://localhost:5000/api/signals/current?coin=SOL"

# Obter sinal para Bitcoin
curl "http://localhost:5000/api/signals/current?coin=BTC"

# Verificar status da estratégia
curl "http://localhost:5000/api/signals/status"
```

**Resposta típica:**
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

## 🔧 Configuração

### Variáveis de Ambiente

```bash
# Estratégia (padrão: v1)
STRATEGY_VERSION=v1

# Parâmetros da estratégia
MA_WINDOW=7
BUY_THRESHOLD=0.95
STOP_LOSS_PERCENT=0.25
TRAILING_STOP_PERCENT=0.091

# Dados (CryptoCompare)
COIN_ID=SOL
VS_CURRENCY=USD
DATA_DAYS=30
CRYPTOCOMPARE_KEY=your_api_key_here

# Logging
LOGGING_LEVEL=INFO
LOGGING_PATH=logs/app.log
```

### Como Obter API Key

1. **CryptoCompare**: [https://cryptocompare.com/cryptopian/api-keys](https://cryptocompare.com/cryptopian/api-keys)

## 📚 Documentação

- **API Detalhada**: [API_README.md](API_README.md)
- **Estratégias**: [app/services/strategies/README.md](app/services/strategies/README.md)
- **Exemplos de Uso**: [app/services/strategies/USAGE_EXAMPLES.md](app/services/strategies/USAGE_EXAMPLES.md)
- **Swagger UI**: http://localhost:5000/api/swagger

## 🏗️ Arquitetura

### Estratégias de Trading

O sistema usa o padrão **Factory** para gerenciar diferentes versões de estratégias:

```python
from app.services.trading_strategy import TradingStrategy

# Usar V1 (padrão)
strategy = TradingStrategy("v1")

# Quando V2 estiver implementada
strategy = TradingStrategy("v2")
```

### Estrutura Modular

- **Interface Unificada**: `TradingStrategy` funciona com qualquer versão
- **Factory Pattern**: Criação dinâmica de estratégias
- **Separação por Versão**: Cada estratégia em sua própria pasta
- **Extensibilidade**: Fácil adição de novas estratégias

## 🔍 Monitoramento

- **Logs**: Salvos em `logs/` com rotação automática
- **Health Check**: `GET /health`
- **Debug Endpoints**: Ferramentas de teste e diagnóstico
- **Status da Estratégia**: Monitoramento de posições e trades

## 🤝 Contribuindo

1. Fork o repositório
2. Crie uma branch: `git checkout -b feature/nova-estrategia`
3. Implemente sua estratégia em `app/services/strategies/v2/`
4. Adicione testes e documentação
5. Commit: `git commit -m 'Add V2 strategy'`
6. Push: `git push origin feature/nova-estrategia`
7. Abra um Pull Request

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🆘 Suporte

Para dúvidas ou problemas:
- Consulte a [documentação da API](API_README.md)
- Verifique os [exemplos de uso](app/services/strategies/USAGE_EXAMPLES.md)
- Use os endpoints de debug para diagnóstico