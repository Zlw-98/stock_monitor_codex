# -*- coding: utf-8 -*-
"""Upcoming dividend reminder module."""

from datetime import datetime, timedelta
from typing import Any, Optional

import yfinance as yf

from src.config_manager import config_manager


class DividendMonitor:
    """Monitors upcoming dividend events."""

    def __init__(self) -> None:
        """Initialize the dividend monitor."""
        self.manual_calendar = config_manager.get_upcoming_dividends()

    @staticmethod
    def _safe_parse_date(date_str: str) -> Optional[datetime]:
        """Parse date string safely.

        Args:
            date_str: Date string in YYYY-MM-DD format.

        Returns:
            Parsed datetime or None if parsing fails.
        """
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return None

    def _from_config(self, days: int) -> list[dict[str, Any]]:
        """Get dividend events from manual config.

        Args:
            days: Lookahead days.

        Returns:
            List of dividend events.
        """
        today = datetime.now().date()
        horizon = today + timedelta(days=days)
        items: list[dict[str, Any]] = []

        for item in self.manual_calendar:
            ex_str = str(item.get("ex_dividend_date", ""))
            ex_dt = self._safe_parse_date(ex_str)
            if not ex_dt:
                continue

            ex_date = ex_dt.date()
            if today <= ex_date <= horizon:
                days_left = (ex_date - today).days
                items.append(
                    {
                        "name": item.get("name", "Unknown"),
                        "code": item.get("code", ""),
                        "ex_dividend_date": ex_str,
                        "dividend_per_share": item.get("dividend_per_share", ""),
                        "source": "config",
                        "days_left": days_left,
                    }
                )

        return items

    @staticmethod
    def _ticker_symbol(code: str, market: str) -> str:
        """Convert stock code to ticker symbol.

        Args:
            code: Stock code.
            market: Market identifier (sh, sz, hk).

        Returns:
            Ticker symbol for yfinance.
        """
        if market == "sh":
            return f"{code}.SS"
        if market == "sz":
            return f"{code}.SZ"
        if market == "hk":
            return f"{code}.HK"
        return code

    def _from_yfinance(self, days: int) -> list[dict[str, Any]]:
        """Get dividend events from yfinance.

        Args:
            days: Lookahead days.

        Returns:
            List of dividend events.
        """
        today = datetime.now().date()
        horizon = today + timedelta(days=days)
        results: list[dict[str, Any]] = []

        for stock in config_manager.get_stocks():
            code = str(stock.get("code", ""))
            market = str(stock.get("market", "sh"))
            symbol = self._ticker_symbol(code, market)

            try:
                cal = yf.Ticker(symbol).calendar
                if cal is None or cal.empty:
                    continue

                row_names = [str(i) for i in cal.index]
                idx = next((x for x in row_names if "Ex-Dividend Date" in x), None)
                if not idx:
                    continue

                ex_date_raw = cal.loc[idx].iloc[0]
                ex_date = ex_date_raw.date() if hasattr(ex_date_raw, "date") else None
                if not ex_date or not (today <= ex_date <= horizon):
                    continue

                days_left = (ex_date - today).days
                results.append(
                    {
                        "name": stock.get("name", symbol),
                        "code": code,
                        "ex_dividend_date": ex_date.strftime("%Y-%m-%d"),
                        "dividend_per_share": "",
                        "source": "yfinance",
                        "days_left": days_left,
                    }
                )
            except Exception:
                continue

        return results

    def get_upcoming_dividends(self, days: int = 30) -> list[dict[str, Any]]:
        """Get upcoming dividend events.

        Args:
            days: Lookahead days.

        Returns:
            Sorted list of dividend events.
        """
        merged: dict[str, dict[str, Any]] = {}

        for item in self._from_yfinance(days) + self._from_config(days):
            key = f"{item['code']}_{item['ex_dividend_date']}"
            merged[key] = item

        return sorted(merged.values(), key=lambda x: x["ex_dividend_date"])


# Global dividend monitor instance
dividend_monitor = DividendMonitor()
