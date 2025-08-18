
import pandas as pd
import numpy as np
import logging
from datetime import datetime

# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def backtest_strategy(
    df,
    initial_capital=10_000.00,
    ma_window=7,
    buy_threshold=0.9,
    sell_threshold=1.2,
    backtest_period=365,
    start_date=None,
    end_date=None
):
    df = df.copy()

    # Log the backtest parameters
    logger.info(f"Running backtest with: MA={ma_window}, buy_threshold={buy_threshold}, sell_threshold={sell_threshold}")

    # Make sure dataframe is not empty
    if df.empty:
        logger.error("Empty dataframe provided for backtest")
        return {
            'final_value': initial_capital,
            'return_percent': 0.0,
            'trades': [],
            'portfolio_history': [initial_capital],
            'warning': "No data provided for backtest"
        }

    # Converter datetime para tipo datetime
    df['datetime'] = pd.to_datetime(df['datetime'])

    # Log available date range
    date_min = df['datetime'].min().strftime('%Y-%m-%d')
    date_max = df['datetime'].max().strftime('%Y-%m-%d')
    logger.info(f"Data available from {date_min} to {date_max} ({len(df)} days)")

    # Aplicar filtros de data se especificados
    if start_date or end_date:
        start = pd.to_datetime(start_date) if start_date else df['datetime'].min()
        end = pd.to_datetime(end_date) if end_date else df['datetime'].max()

        logger.info(f"Filtering data between {start.strftime('%Y-%m-%d')} and {end.strftime('%Y-%m-%d')}")

        date_mask = (df['datetime'] >= start) & (df['datetime'] <= end)
        df_last = df.loc[date_mask].copy()

        # Check if filtered data is empty
        if df_last.empty:
            logger.error(f"No data found between {start.strftime('%Y-%m-%d')} and {end.strftime('%Y-%m-%d')}")
            return {
                'final_value': initial_capital,
                'return_percent': 0.0,
                'trades': [],
                'portfolio_history': [initial_capital],
                'warning': f"No data found between {start.strftime('%Y-%m-%d')} and {end.strftime('%Y-%m-%d')}. Available data range: {date_min} to {date_max}"
            }
    else:
        # Usar os últimos N dias
        if len(df) < backtest_period:
            # If we don't have enough data, use all available data
            logger.warning(f"Requested {backtest_period} days but only {len(df)} days available")
            df_last = df.copy()
        else:
            logger.info(f"Using last {backtest_period} days of data")
            df_last = df.iloc[-backtest_period:].copy()

    # Resetar index para evitar problemas
    df_last = df_last.reset_index(drop=True)

    # Check if we have any data
    if df_last.empty:
        print("No data available for backtest")
        return {
            'final_value': initial_capital,
            'return_percent': 0.0,
            'trades': [],
            'portfolio_history': [initial_capital],
            'warning': "No data available for backtest"
        }

    df_last.set_index('datetime', inplace=True)

    # Calcular médias móveis
    df_last[f'ma{ma_window}'] = df_last['price'].rolling(window=ma_window).mean()

    # Verify we have enough data for analysis
    if len(df_last) < ma_window + 1:
        logger.error(f"Not enough data points for analysis. Need at least {ma_window+1} data points, but only have {len(df_last)}.")
        return {
            'final_value': initial_capital,
            'return_percent': 0.0,
            'trades': [],
            'portfolio_history': [initial_capital],
            'warning': f"Insufficient data for analysis. Need at least {ma_window+1} days, but only have {len(df_last)} days available."
        }

    logger.info(f"Using {len(df_last)} days of data from {df_last.index.min().strftime('%Y-%m-%d')} to {df_last.index.max().strftime('%Y-%m-%d')}")

    # Variáveis de controle
    capital = initial_capital
    position = None  # (quantidade, preço_compra, data_compra)
    trades = []
    portfolio_values = []

    for date, row in df_last.iterrows():
        current_price = row['price']

        # Verifica se temos média calculada
        if pd.isna(row[f'ma{ma_window}']):
            portfolio_values.append(capital)
            continue

        ma_value = row[f'ma{ma_window}']

        # Sinal de COMPRA (preço < X% da média)
        if not position and current_price < buy_threshold * ma_value:
            # Executa compra
            quantidade = capital / current_price
            position = (quantidade, current_price, date)
            capital = 0
            trades.append(('BUY', date, current_price, quantidade))

        # Sinal de VENDA (preço >= Y% do preço de compra)
        elif position and current_price >= sell_threshold * position[1]:
            # Executa venda
            quantidade, compra_price, buy_date = position
            capital = quantidade * current_price
            profit_percent = (current_price/compra_price - 1) * 100
            hold_days = (date - buy_date).days
            position = None
            trades.append(('SELL', date, current_price, quantidade, profit_percent, hold_days))

        # Atualiza valor do portfólio
        portfolio_value = capital + (position[0] * current_price if position else 0)
        portfolio_values.append(portfolio_value)

    # Calcular resultados
    if not portfolio_values:
        # Handle case where no portfolio values were calculated
        logger.error(f"No portfolio values generated for {start_date} to {end_date}. Check data availability.")
        return {
            'final_value': initial_capital,
            'return_percent': 0.0,
            'trades': [],
            'portfolio_history': [initial_capital],
            'warning': "No trading activity in the selected period"
        }

    final_value = portfolio_values[-1]
    returns = (final_value - initial_capital) / initial_capital * 100

    # Calculate useful statistics
    num_trades = len(trades)
    num_buys = len([t for t in trades if t[0] == 'BUY'])
    num_sells = len([t for t in trades if t[0] == 'SELL'])

    logger.info(f"Backtest results: Final value: ${final_value:.2f}, Return: {returns:.2f}%, Trades: {num_trades} ({num_buys} buys, {num_sells} sells)")

    return {
        'final_value': final_value,
        'return_percent': returns,
        'trades': trades,
        'portfolio_history': portfolio_values,
        'statistics': {
            'trade_count': num_trades,
            'buy_count': num_buys,
            'sell_count': num_sells
        }
    }
