# -*- coding: utf-8 -*-
"""Stock data fetcher with robust data handling for A-shares, HK stocks, and US stocks."""

import json
import os
import re
import time
from datetime import datetime
from typing import Any, Optional

import requests
import yfinance as yf

from src.config_manager import config_manager


class StockFetcher:
    """Fetches stock data with robust error handling and fallback mechanisms."""

    SOURCE_CREDIBILITY = {
        "sina": 0.85,
        "yfinance": 0.80,
        "fallback": 0.5,
    }

    # Last known valid data for each stock (for fallback)
    _last_valid_data: dict[str, dict[str, Any]] = {}

    def __init__(self) -> None:
        """Initialize the stock fetcher."""
        self.data_dir = config_manager.get_data_dir()
        os.makedirs(self.data_dir, exist_ok=True)
        self._load_cached_data()

    def _load_cached_data(self) -> None:
        """Load cached valid data from daily JSON files."""
        for code in ["600900", "601328", "515080", "520550", "513650"]:
            try:
                cache_file = os.path.join(self.data_dir, f"{code}_daily.json")
                if os.path.exists(cache_file):
                    with open(cache_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if data:
                            # Get most recent day's data
                            latest_date = sorted(data.keys())[-1]
                            latest_data = data[latest_date]
                            if latest_data.get("close", 0) > 0:
                                self._last_valid_data[code] = {
                                    "price": latest_data.get("close", 0),
                                    "timestamp": latest_date,
                                }
            except Exception:
                continue

    def _safe_float(self, value: Any, default: float = 0.0) -> float:
        """Safely convert to float.

        Args:
            value: Value to convert.
            default: Default value if conversion fails.

        Returns:
            Float value or default.
        """
        try:
            return float(value) if value is not None else default
        except (ValueError, TypeError):
            return default

    def _format_na(self, value: Any) -> str:
        """Format value for display, return "数据更新中" for None/NaN.

        Args:
            value: Value to format.

        Returns:
            Formatted string or "数据更新中".
        """
        if value is None or (isinstance(value, float) and (value != value or abs(value) < 1e-10)):
            return "数据更新中"
        return str(value)

    def fetch_stock_data(self, stock: dict[str, str]) -> Optional[dict[str, Any]]:
        """Fetch stock data for a given stock with fallback.

        Args:
            stock: Stock configuration dictionary.

        Returns:
            Stock data dictionary or None if all sources fail.
        """
        stock_type = stock.get("type", "stock")
        name = str(stock.get("name", ""))
        code = stock["code"]

        try:
            if stock_type in ("stock", "etf", "hk_etf", "us_etf"):
                data = self._fetch_a_stock(stock)

                if not data:
                    # Try fallback to cached data
                    if code in self._last_valid_data:
                        print(f"Using cached data for {name}")
                        return self._build_quote_from_cache(code, name, stock_type)

                if data and stock_type == "us_etf":
                    index_code = stock.get("index", "^GSPC")
                    try:
                        index_ticker = yf.Ticker(index_code)
                        index_hist = index_ticker.history(period="1d")
                        index_price = index_hist["Close"].iloc[-1] if not index_hist.empty else 0

                        index_change_percent = 0
                        if len(index_hist) > 1:
                            index_pre_close = index_hist["Close"].iloc[-2]
                            if index_pre_close > 0:
                                index_change_percent = round((index_price - index_pre_close) / index_pre_close * 100, 2)

                        data["index_price"] = index_price
                        data["index_change_percent"] = index_change_percent
                    except Exception as exc:
                        print(f"Failed to get S&P 500 index data: {exc}")

                return data

            print(f"Unknown stock type: {stock_type}")
            return None

        except Exception as exc:
            print(f"Failed to fetch data for {name}: {exc}, using cache if available")
            if code in self._last_valid_data:
                return self._build_quote_from_cache(code, name, stock_type)
            return None

    def _build_quote_from_cache(self, code: str, name: str, stock_type: str) -> dict[str, Any]:
        """Build quote from cached data.

        Args:
            code: Stock code.
            name: Stock name.
            stock_type: Stock type.

        Returns:
            Stock data dictionary.
        """
        cached = self._last_valid_data.get(code, {})
        price = cached.get("price", 0)

        return {
            "code": code,
            "name": name,
            "price": price,
            "open": price,
            "high": price,
            "low": price,
            "pre_close": price,
            "volume": 0,
            "amount": 0,
            "change_percent": 0.0,
            "change_amount": 0.0,
            "timestamp": cached.get("timestamp", datetime.now().strftime("%Y-%m-%d")),
            "type": stock_type,
            "source": "cache",
            "credibility": 0.5,
        }

    def _fetch_a_stock(self, stock: dict[str, str]) -> Optional[dict[str, Any]]:
        """Fetch A-share stock data from Sina Finance.

        Args:
            stock: Stock configuration dictionary.

        Returns:
            Stock data dictionary or None if fetch fails.
        """
        code = stock["code"]
        market = stock["market"]

        try:
            full_code = f"{market}{code}"
            url = f"http://hq.sinajs.cn/list={full_code}"

            headers = {
                "Referer": "http://finance.sina.com.cn",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            }

            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = "gbk"

            pattern = rf'var hq_str_{full_code}="(.*)";'
            match = re.search(pattern, response.text)

            if not match:
                return None

            data_str = match.group(1)
            if not data_str:
                return None

            parts = data_str.split(",")

            if len(parts) < 32:
                return None

            name = parts[0]
            open_price = self._safe_float(parts[1])
            pre_close = self._safe_float(parts[2])
            price = self._safe_float(parts[3])
            high = self._safe_float(parts[4])
            low = self._safe_float(parts[5])
            volume = self._safe_float(parts[8])
            amount = self._safe_float(parts[9])

            if pre_close > 0:
                change_percent = round((price - pre_close) / pre_close * 100, 2)
                change_amount = round(price - pre_close, 2)
            else:
                change_percent = 0.0
                change_amount = 0.0

            source = "sina"
            credibility = self.SOURCE_CREDIBILITY.get(source, 0.8)

            quote = {
                "code": code,
                "name": name,
                "price": price,
                "open": open_price,
                "high": high,
                "low": low,
                "pre_close": pre_close,
                "volume": volume * 100,
                "amount": amount,
                "change_percent": change_percent,
                "change_amount": change_amount,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": stock.get("type", "stock"),
                "source": source,
                "credibility": credibility,
            }

            self._save_daily_data(code, quote)

            avg_volume = self._get_history_volume(code)
            quote["avg_volume"] = avg_volume

            return quote

        except Exception as exc:
            print(f"Failed to fetch A-share {code}: {exc}")
            return None

    def _get_history_volume(self, code: str, days: int = 5) -> Optional[float]:
        """Get historical average volume for A-share.

        Args:
            code: Stock code.
            days: Number of days to average.

        Returns:
            Average volume or None if fetch fails.
        """
        try:
            cache_file = os.path.join(self.data_dir, f"{code}_history.json")
            today = datetime.now().strftime("%Y-%m-%d")

            if os.path.exists(cache_file):
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("avg_volume") and data.get("update_time", "").startswith(today):
                        return data["avg_volume"]

            secid = f"1.{code}" if code.startswith("6") else f"0.{code}"

            url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
            params = {
                "secid": secid,
                "fields1": "f1,f2,f3,f4,f5,f6",
                "fields2": "f51,f52,f53,f54,f55,f56,f57",
                "klt": 101,
                "fqt": 1,
                "end": "20500101",
                "lmt": days + 1,
            }

            headers = {
                "Referer": "http://quote.eastmoney.com",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            }

            response = requests.get(url, params=params, headers=headers, timeout=10)
            result = response.json()

            if result.get("data") and result["data"].get("klines"):
                klines = result["data"]["klines"]

                if len(klines) > 1:
                    volumes = []
                    for kline in klines[:-1]:
                        parts = kline.split(",")
                        if len(parts) >= 6:
                            vol = float(parts[5])
                            volumes.append(vol * 100)

                    if volumes:
                        avg_volume = sum(volumes) / len(volumes)

                        with open(cache_file, "w", encoding="utf-8") as f:
                            json.dump(
                                {
                                    "avg_volume": float(avg_volume),
                                    "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                },
                                f,
                                ensure_ascii=False,
                                indent=2,
                            )

                        return float(avg_volume)

            return None

        except Exception as exc:
            print(f"Failed to get historical volume for {code}: {exc}")
            return None

    def _save_daily_data(self, code: str, quote: dict[str, Any]) -> None:
        """Save daily stock data to file.

        Args:
            code: Stock code.
            quote: Stock quote data.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        cache_file = os.path.join(self.data_dir, f"{code}_daily.json")

        data = {}
        if os.path.exists(cache_file):
            with open(cache_file, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    data = {}

        data[today] = {
            "open": quote["open"],
            "volume": quote["volume"],
            "high": quote["high"],
            "low": quote["low"],
            "close": quote["price"],
            "change_percent": quote["change_percent"],
        }

        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def fetch_all_stocks(self, stocks: list[dict[str, str]]) -> dict[str, dict[str, Any]]:
        """Fetch data for all stocks.

        Args:
            stocks: List of stock configuration dictionaries.

        Returns:
            Dictionary mapping stock codes to their data.
        """
        results = {}

        for stock in stocks:
            code = stock["code"]
            data = self.fetch_stock_data(stock)
            if data:
                results[code] = data
                # Update cache
                if data.get("price", 0) > 0:
                    self._last_valid_data[code] = {
                        "price": data["price"],
                        "timestamp": datetime.now().strftime("%Y-%m-%d"),
                    }

            time.sleep(0.3)

        return results


# Global stock fetcher instance
stock_fetcher = StockFetcher()
