import io
import base64
import logging
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

logger = logging.getLogger(__name__)

class ChartGenerator:
    """
    Utility class for generating charts from backtest data.
    """

    @staticmethod
    def generate_performance_chart(
        dates: List[datetime],
        prices: List[float],
        portfolio_values: List[float],
        ma_values: Optional[List[float]] = None,
        buy_signals: Optional[List[Tuple[datetime, float]]] = None,
        sell_signals: Optional[List[Tuple[datetime, float]]] = None,
        title: str = "Trading Strategy Performance",
        initial_capital: float = 10000
    ) -> str:
        """
        Generate a base64 encoded chart image showing price, portfolio value, and signals.

        Args:
            dates: List of datetime objects
            prices: List of price values
            portfolio_values: List of portfolio values over time
            ma_values: List of moving average values (optional)
            buy_signals: List of (date, price) tuples for buy signals
            sell_signals: List of (date, price) tuples for sell signals
            title: Chart title
            initial_capital: Initial investment amount

        Returns:
            Base64 encoded PNG image
        """
        try:
            # Create figure and subplots
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), gridspec_kw={'height_ratios': [2, 1]})

            # Price chart (top)
            ax1.plot(dates, prices, label='Asset Price', color='black', linewidth=1.5)

            # Add MA line if provided
            if ma_values:
                ax1.plot(dates, ma_values, label='Moving Average', color='blue', linewidth=1.5, alpha=0.7)

            # Add buy/sell signals
            if buy_signals:
                buy_dates, buy_prices = zip(*buy_signals)
                ax1.scatter(buy_dates, buy_prices, color='green', marker='^', s=100, label='Buy Signal')

            if sell_signals:
                sell_dates, sell_prices = zip(*sell_signals)
                ax1.scatter(sell_dates, sell_prices, color='red', marker='v', s=100, label='Sell Signal')

            # Portfolio performance chart (bottom)
            ax2.plot(dates, portfolio_values, label='Portfolio Value', color='blue', linewidth=2)
            ax2.axhline(y=initial_capital, color='red', linestyle='--', label='Initial Capital')

            # Format the x-axis to show dates nicely
            date_format = mdates.DateFormatter('%Y-%m-%d')
            for ax in [ax1, ax2]:
                ax.xaxis.set_major_formatter(date_format)
                ax.xaxis.set_major_locator(mdates.MonthLocator())
                plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
                ax.grid(True, alpha=0.3)

            # Labels and legends
            ax1.set_title(title, fontsize=14)
            ax1.set_ylabel('Price', fontsize=12)
            ax1.legend(loc='upper left')

            ax2.set_xlabel('Date', fontsize=12)
            ax2.set_ylabel('Portfolio Value ($)', fontsize=12)
            ax2.legend(loc='upper left')

            # Calculate and add performance metrics
            if portfolio_values:
                final_value = portfolio_values[-1]
                roi = ((final_value - initial_capital) / initial_capital) * 100
                text = f"ROI: {roi:.2f}%\nFinal Value: ${final_value:.2f}"
                ax2.annotate(text, xy=(0.02, 0.85), xycoords='axes fraction',
                             bbox=dict(boxstyle="round,pad=0.5", fc="white", alpha=0.8))

            plt.tight_layout()

            # Save plot to a bytes buffer
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            buf.seek(0)

            # Encode the buffer as base64
            img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
            plt.close(fig)

            return img_base64

        except Exception as e:
            logger.error(f"Error generating chart: {str(e)}")
            return ""

    @staticmethod
    def backtest_results_chart(results: Dict[str, Any], df: pd.DataFrame, ma_window: int) -> str:
        """
        Generate a chart from backtest results.

        Args:
            results: Backtest results dictionary
            df: Price dataframe
            ma_window: Moving average window size

        Returns:
            Base64 encoded PNG image
        """
        try:
            # Process data from backtest results
            df = df.copy()
            df['datetime'] = pd.to_datetime(df['datetime'])
            df.set_index('datetime', inplace=True)

            # Calculate moving average
            df[f'ma{ma_window}'] = df['price'].rolling(window=ma_window).mean()

            # Extract dates and prices from the dataframe
            dates = df.index.tolist()
            prices = df['price'].tolist()
            ma_values = df[f'ma{ma_window}'].tolist()

            # Process trades to extract buy/sell signals
            buy_signals = []
            sell_signals = []

            for trade in results['trades']:
                if trade[0] == 'BUY':
                    buy_signals.append((pd.to_datetime(trade[1]), trade[2]))
                elif trade[0] == 'SELL':
                    sell_signals.append((pd.to_datetime(trade[1]), trade[2]))

            # Generate the chart
            return ChartGenerator.generate_performance_chart(
                dates=dates,
                prices=prices,
                portfolio_values=results['portfolio_history'],
                ma_values=ma_values,
                buy_signals=buy_signals,
                sell_signals=sell_signals,
                title=f"Backtest Results (MA{ma_window})",
                initial_capital=results['portfolio_history'][0]
            )

        except Exception as e:
            logger.error(f"Error generating backtest chart: {str(e)}")
            return ""
