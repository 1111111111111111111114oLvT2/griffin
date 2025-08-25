# Seyeon Trading Strategy Visualization

Este README fornece instruções para usar as ferramentas de visualização para os resultados de backtest da estratégia de trading Seyeon.

## Visão Geral

As ferramentas de visualização ajudam você a:
- Visualizar sinais de compra/venda das estratégias de trading em backtest
- Acompanhar o crescimento do portfólio ao longo do tempo
- Validar o desempenho da estratégia com gráficos claros

## Conteúdo

- `examples/visualize_backtest.py`: Script Python para gerar visualizações
- `examples/run_visualization.sh`: Script para executar a visualização com dados da API
- `test_visualization.sh`: Script para executar a visualização com dados REAIS da API
- `visualize_sol.sh`: Script específico para visualizar SOL com dados reais
- `visualize_multi.sh`: Script para visualizar múltiplas criptomoedas de uma vez

## Início Rápido

### Testar com Dados Reais da API

Para executar com dados reais de backtest da API:

```bash
# A partir do diretório raiz do projeto
./test_visualization.sh
```

Isso executará um backtest para Bitcoin (BTC) nos últimos 365 dias e visualizará os resultados.

### Visualizar Solana (SOL)

Para visualizar especificamente a Solana:

```bash
# A partir do diretório raiz do projeto
./visualize_sol.sh
```

### Visualizar Múltiplas Criptomoedas

Para visualizar várias criptomoedas de uma vez:

```bash
# A partir do diretório raiz do projeto
./visualize_multi.sh
```

Isso gerará visualizações para BTC, ETH, SOL, AVAX e BNB.

## Opções de Personalização

O script de visualização aceita vários parâmetros:

```bash
python examples/visualize_backtest.py --help
```

Parâmetros principais:
- `--symbol`: Símbolo da criptomoeda (ex: BTC, ETH, SOL)
- `--currency`: Moeda para os dados de preço (ex: USD, EUR)
- `--days`: Número de dias de dados históricos
- `--initial-capital`: Capital inicial para o backtest
- `--start-date`: Data de início para o backtest (formato: YYYY-MM-DD)
- `--end-date`: Data de término para o backtest (formato: YYYY-MM-DD)
- `--debug`: Habilitar saída de depuração

O script `test_visualization.sh` também aceita parâmetros:

```bash
./test_visualization.sh --help
```

Exemplos de uso:
```bash
./test_visualization.sh -s ETH -d 730       # Ethereum por 2 anos
./test_visualization.sh -s SOL -i 5000      # Solana com capital inicial de $5000
```

O script `visualize_multi.sh` também é personalizável:

```bash
./visualize_multi.sh --days 180 --initial 2000 --symbols BTC,ETH,DOGE
```

## Exemplos

### Visualizar o desempenho do Ethereum ao longo de 2 anos

```bash
./test_visualization.sh -s ETH -d 730
```

### Visualizar Solana com um intervalo de datas específico

```bash
./test_visualization.sh -s SOL --start-date 2022-01-01 --end-date 2023-01-01
```

### Visualizar múltiplas criptomoedas com capital inicial de $5000

```bash
./visualize_multi.sh -i 5000 -d 365 -s BTC,ETH,SOL,DOT
```

## Saída Gerada

O script gera:

1. Um gráfico de preços mostrando:
   - Preço do ativo ao longo do tempo
   - Sinais de compra (triângulos verdes)
   - Sinais de venda (triângulos vermelhos)
   - Anotações de preços com valores

2. Um gráfico de valor do portfólio mostrando:
   - Valor do portfólio ao longo do tempo
   - Linha de referência do capital inicial
   - Pontos de negociação destacados
   - Métricas de desempenho

A visualização é salva como um arquivo PNG no diretório atual com um nome baseado no símbolo da criptomoeda e timestamp.

## Configuração da API

Por padrão, o script se conecta a um endpoint de API local em `http://localhost:8000/backtest`. Você pode alterar isso definindo a variável de ambiente `SEYEON_API_URL`:

```bash
export SEYEON_API_URL="http://seu-host-api:8000"
```

## Solução de Problemas

Se você encontrar algum problema:

1. **Sem sinais de compra/venda**: Certifique-se de que seu intervalo de datas tem atividade de negociação suficiente ou tente parâmetros de estratégia diferentes.

2. **Erros de conexão com a API**: Verifique se a API está em execução e acessível. Verifique os logs para mensagens de erro específicas.

3. **Problemas de visualização**: Use a flag `--debug` para ver informações detalhadas sobre os resultados do backtest.
   ```bash
   ./test_visualization.sh -s BTC --debug
   ```

4. **Erros de formato de data**: Certifique-se de que as datas estão no formato YYYY-MM-DD.

5. **Para ver mais informações sobre o processamento dos sinais**: Adicione a flag de debug a qualquer um dos scripts:
   ```bash
   ./visualize_sol.sh --debug
   ```

## Requisitos

- Python 3.8+
- matplotlib
- pandas
- numpy
- requests

Instale os pacotes necessários:

```bash
pip install matplotlib pandas numpy requests
```

## Exemplos de Saída

Os scripts geram gráficos detalhados que mostram claramente:
- Pontos de compra e venda no gráfico de preços
- Crescimento do portfólio ao longo do tempo
- Desempenho total da estratégia

Os arquivos PNG gerados podem ser usados para validar a estratégia de trading e entender seu desempenho ao longo do tempo.
