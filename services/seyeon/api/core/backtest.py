
import pandas as pd
import numpy as np

def backtest_strategy(df, initial_capital=10_000, ma_window=7, buy_threshold=0.9, sell_threshold=1.2, backtest_period=365, start_date=None, end_date=None):
    # Filtrar o período desejado
    df = df.copy()

    # Converter datetime para tipo datetime
    df['datetime'] = pd.to_datetime(df['datetime'])

    # Aplicar filtros de data se especificados
    if start_date or end_date:
        start = pd.to_datetime(start_date) if start_date else df['datetime'].min()
        end = pd.to_datetime(end_date) if end_date else df['datetime'].max()
        date_mask = (df['datetime'] >= start) & (df['datetime'] <= end)
        df_last = df.loc[date_mask].copy()
    else:
        # Usar os últimos N dias
        df_last = df.iloc[-backtest_period:].copy()

    # Resetar index para evitar problemas
    df_last = df_last.reset_index(drop=True)
    df_last.set_index('datetime', inplace=True)

    # Calcular médias móveis
    df_last[f'ma{ma_window}'] = df_last['price'].rolling(window=ma_window).mean()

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
    final_value = portfolio_values[-1]
    returns = (final_value - initial_capital) / initial_capital * 100

    return {
        'final_value': final_value,
        'return_percent': returns,
        'trades': trades,
        'portfolio_history': portfolio_values
    }
