# -*- coding: utf-8 -*-
"""Technical indicator calculations for stock analysis."""

import numpy as np
import yfinance as yf
from typing import Any, Optional


class TechnicalAnalyzer:
    """Calculates technical indicators for stock analysis."""

    DIVIDEND_RATES = {
        "600900": 3.5,
        "601328": 5.0,
        "515080": 4.0,
        "520550": 4.5,
        "513650": 1.5,
    }

    def calculate_rsi(self, prices: list[float], period: int = 14) -> Optional[float]:
        """Calculate RSI (Relative Strength Index).

        Args:
            prices: List of historical prices.
            period: Calculation period.

        Returns:
            RSI value or None if insufficient data.
        """
        if len(prices) < period + 1:
            return None

        deltas = np.diff(prices)
        gains = deltas[deltas > 0]
        losses = -deltas[deltas < 0]

        avg_gain = np.mean(gains[:period]) if len(gains) > 0 else 0
        avg_loss = np.mean(losses[:period]) if len(losses) > 0 else 0

        if avg_loss == 0:
            return 100

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return round(float(rsi), 2)

    def calculate_ma(self, prices: list[float], period: int = 20) -> Optional[float]:
        """Calculate Moving Average.

        Args:
            prices: List of historical prices.
            period: Calculation period.

        Returns:
            Moving average value or None if insufficient data.
        """
        if len(prices) < period:
            return None

        return round(float(np.mean(prices[-period:])), 2)

    def calculate_ma_deviation(self, current_price: float, ma: float) -> float:
        """Calculate deviation from moving average.

        Args:
            current_price: Current stock price.
            ma: Moving average value.

        Returns:
            Deviation percentage.
        """
        if ma == 0:
            return 0

        return round((current_price - ma) / ma * 100, 2)

    def get_stock_prices(self, code: str, stock_type: str, period: str = "1mo") -> list[float]:
        """Get historical stock prices.

        Args:
            code: Stock code.
            stock_type: Type of stock (stock, etf, hk_etf, us_etf).
            period: Time period for historical data.

        Returns:
            List of closing prices.
        """
        try:
            if stock_type == "stock" or stock_type == "etf":
                ticker = yf.Ticker(f"{code}.SS")
            elif stock_type == "hk_etf":
                ticker = yf.Ticker(f"{code}.HK")
            elif stock_type == "us_etf":
                ticker = yf.Ticker(f"{code}.SS")
            else:
                return []

            hist = ticker.history(period=period)
            if hist.empty:
                return []

            return hist["Close"].tolist()

        except Exception as exc:
            print(f"Failed to get historical prices for {code}: {exc}")
            return []

    def analyze_stock(self, stock_data: dict[str, Any]) -> dict[str, Any]:
        """Analyze a stock with technical indicators.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Stock data with added technical indicators.
        """
        code = stock_data["code"]
        stock_type = stock_data.get("type", "stock")
        current_price = stock_data["price"]

        prices = self.get_stock_prices(code, stock_type)

        if prices:
            rsi = self.calculate_rsi(prices)
            stock_data["rsi"] = rsi

            ma20 = self.calculate_ma(prices, 20)
            if ma20:
                ma20_deviation = self.calculate_ma_deviation(current_price, ma20)
                stock_data["ma20"] = ma20
                stock_data["ma20_deviation"] = ma20_deviation

        dividend_rate = self.calculate_dividend_rate(stock_data)
        stock_data["dividend_rate"] = dividend_rate

        suggestion, reason = self.generate_suggestion(stock_data)
        stock_data["suggestion"] = suggestion
        stock_data["suggestion_reason"] = reason

        return stock_data

    def calculate_dividend_rate(self, stock_data: dict[str, Any]) -> float:
        """Calculate dividend rate for a stock.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Dividend rate percentage.
        """
        code = stock_data["code"]
        return float(self.DIVIDEND_RATES.get(code, 0))

    def generate_suggestion(self, stock_data: dict[str, Any]) -> tuple[str, str]:
        """Generate trading suggestion based on indicators.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Tuple of (suggestion, reason).
        """
        rsi = stock_data.get("rsi", 50)
        change_percent = stock_data.get("change_percent", 0)
        dividend_rate = stock_data.get("dividend_rate", 0)
        ma20_deviation = stock_data.get("ma20_deviation", 0)

        if rsi < 30 and change_percent < -3:
            return "Buy", "RSI oversold, significant price drop,建议买入"
        if rsi > 70 and change_percent > 5:
            return "Sell", "RSI overbought, significant price rise,建议卖出"
        if dividend_rate > 4:
            return "Hold", "High dividend rate,建议持有"
        if ma20_deviation < -10:
            return "Add", "Price well below MA20,建议加仓"
        if ma20_deviation > 10:
            return "Reduce", "Price well above MA20,建议减仓"

        return "Hold", "Indicators normal,建议持有"


# Global technical analyzer instance
technical_analyzer = TechnicalAnalyzer()
