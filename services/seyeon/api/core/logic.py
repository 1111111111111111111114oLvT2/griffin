import logging
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from typing import Optional

from api.core.signal import get_buy_signal, get_sell_signal

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Backtest:
    def __init__(self,
                 ma_window: int = 7,
                 buy_threshold: float = 0.9,
                 sell_threshold: float = 1.2,
                 backtest_period: int = 365,
                 start_date: Optional[str] = None,
                 end_date: Optional[str] = None,
                 initial_capital: float = 10_000):
        self.ma_window = ma_window
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        self.backtest_period = backtest_period
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital

    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df['datetime'] = pd.to_datetime(df['datetime'])

        if self.start_date or self.end_date:
            start = pd.to_datetime(self.start_date) if self.start_date else df['datetime'].min()
            end = pd.to_datetime(self.end_date) if self.end_date else df['datetime'].max()
            date_mask = (df['datetime'] >= start) & (df['datetime'] <= end)
            df_last = df.loc[date_mask].copy()
        else:
            df_last = df.iloc[-self.backtest_period:].copy()

        df_last = df_last.reset_index(drop=True)
        df_last.set_index('datetime', inplace=True)

        df_last['ma5'] = df_last['price'].rolling(window=5).mean()
        df_last[f'ma{self.ma_window}'] = df_last['price'].rolling(window=self.ma_window).mean()
        df_last['ma25'] = df_last['price'].rolling(window=25).mean()

        return df_last

    def run(self, df: pd.DataFrame, plot: bool = True):
        df_last = self._prepare_data(df)

        capital = self.initial_capital
        position = None
        trades = []
        portfolio_values = []
        buy_signals = []
        sell_signals = []
        ma_values = []
        dates = []

        period_info = f"Period: {df_last.index.min().date()} to {df_last.index.max().date()}"
        print("=" * 70)
        print(f"STRATEGY: MA {self.ma_window} days | Buy below {self.buy_threshold*100:.0f}% | Sell above {self.sell_threshold*100:.0f}%")
        print(period_info)
        print("=" * 70)
        print(f"{ 'Date':<12} | { 'Price':<10} | { 'MA':<10} | { 'Signal':<6} | { 'Capital':<10} | { 'Position':<15} | { 'Portfolio Value':<15}")
        print("-" * 85)

        for date, row in df_last.iterrows():
            current_price = row['price']
            dates.append(date)
            ma_value = row[f'ma{self.ma_window}']
            ma_values.append(ma_value)
            signal = ""

            if not position and get_buy_signal(current_price, ma_value, self.buy_threshold):
                quantity = capital / current_price
                position = (quantity, current_price, date)
                capital = 0
                trades.append(('BUY', date, current_price, quantity))
                buy_signals.append((date, current_price))
                signal = "BUY"

            elif position and get_sell_signal(current_price, position[1], self.sell_threshold):
                quantity, buy_price, buy_date = position
                capital = quantity * current_price
                profit_percent = (current_price / buy_price - 1) * 100
                hold_days = (date - buy_date).days
                position = None
                trades.append(('SELL', date, current_price, quantity, profit_percent, hold_days))
                sell_signals.append((date, current_price))
                signal = f"SELL +{profit_percent:.1f}%"

            portfolio_value = capital + (position[0] * current_price if position else 0)
            portfolio_values.append(portfolio_value)

            position_str = f"{position[0]:.1f}@{position[1]:.2f}" if position else "None"
            print(f"{date.date()} | {current_price:<10.6f} | {ma_value:<10.6f} | {signal:<6} | ${capital:<9.2f} | {position_str:<15} | ${portfolio_value:<14.2f}")

        final_value = portfolio_values[-1]
        returns = (final_value - self.initial_capital) / self.initial_capital * 100

        if plot:
            self.plot_results(df_last, dates, portfolio_values, buy_signals, sell_signals, ma_values, period_info)

        return {
            'final_value': final_value,
            'return_percent': returns,
            'trades': trades,
            'portfolio_history': portfolio_values
        }

    def plot_results(self, df, dates, portfolio_values, buy_signals, sell_signals, ma_values, period_info):
        plt.figure(figsize=(16, 12))

        ax1 = plt.subplot(2, 1, 1)
        ax1.plot(df.index, df['price'], label='SOL Price', linewidth=2, color='black')
        ax1.plot(df.index, df['ma5'], label='MA 5 Days', linestyle='--', alpha=0.7)
        ax1.plot(df.index, df[f'ma{self.ma_window}'], label=f'MA {self.ma_window} Days (Strategy)', linestyle='-', linewidth=2, color='blue')
        ax1.plot(df.index, df['ma25'], label='MA 25 Days', linestyle='-', linewidth=1.5, color='purple')

        buy_dates, buy_prices = [], []
        if buy_signals:
            buy_dates, buy_prices = zip(*buy_signals)
            ax1.scatter(buy_dates, buy_prices, marker='^', color='green', s=100, label='Buy', zorder=5)

        sell_dates, sell_prices = [], []
        if sell_signals:
            sell_dates, sell_prices = zip(*sell_signals)
            ax1.scatter(sell_dates, sell_prices, marker='v', color='red', s=100, label='Sell', zorder=5)

        ax1.plot(df.index, self.buy_threshold * df[f'ma{self.ma_window}'],
                 label=f'Buy Limit ({self.buy_threshold*100:.0f}% MA{self.ma_window})',
                 linestyle=':', color='darkgreen')

        title = f'''Strategy: MA{self.ma_window} | Buy < {self.buy_threshold*100:.0f}% | Sell > {self.sell_threshold*100:.0f}%
{period_info}'''
        ax1.set_title(title)
        ax1.set_ylabel('Price (USD)')
        ax1.legend()
        ax1.grid(True)

        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
        ax1.set_xlim(df.index.min(), df.index.max())

        print("\n" + "="*70 + "\n")

        ax2 = plt.subplot(2, 1, 2)
        ax2.plot(dates, portfolio_values, label='Portfolio Value', linewidth=2, color='blue')
        ax2.axhline(y=self.initial_capital, color='red', linestyle='--', label='Initial Investment')

        trade_dates = list(buy_dates) + list(sell_dates)
        for date in trade_dates:
            ax2.axvline(x=date, color='gray', linestyle=':', alpha=0.4)

        ax2.set_title('Portfolio Performance')
        ax2.set_ylabel('Value (USD)')
        ax2.set_xlabel('Date')
        ax2.legend()
        ax2.grid(True)
        ax2.set_xlim(df.index.min(), df.index.max())

        plt.tight_layout()
        plt.show()

if __name__ == '__main__':
    df = pd.read_csv('api/core/data.csv')
    backtest = Backtest()
    results = backtest.run(df)

    print("\n" + "="*70)
    print(f"STRATEGY SUMMARY")
    print("="*70)
    print(f"Configuration: Moving Average = {backtest.ma_window} days | Buy below {backtest.buy_threshold*100:.0f}% | Sell above {backtest.sell_threshold*100:.0f}%")
    print(f"Initial Capital: ${backtest.initial_capital:.2f}")
    print(f"Final Capital: ${results['final_value']:.2f}")
    print(f"Return: {results['return_percent']:.2f}%")
    print(f"Total Trades: {len(results['trades'])}")

    print("\n" + "="*70)
    print(f"TRADE DETAILS")
    print("="*70)
    print(f"{ 'Date':<12} | { 'Type':<6} | { 'Price':<10} | { 'Quantity':<12} | { 'Result':<10} | { 'Days':<5}")
    print("-" * 70)


def get_current_signal(current_price: float, ma_value: float, buy_threshold: float, buy_price: Optional[float], sell_threshold: float):
    if buy_price is None and get_buy_signal(current_price, ma_value, buy_threshold):
        return "BUY"
    elif buy_price is not None and get_sell_signal(current_price, buy_price, sell_threshold):
        return "SELL"
    else:
        return "HOLD"
