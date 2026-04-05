# -*- coding: utf-8 -*-
"""Alert condition checker for stock data."""

from typing import Any, Optional

from src.config_manager import config_manager


class AlertChecker:
    """Checks stock data against alert conditions."""

    def check_all(self, stocks_data: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        """Check all stocks for alert conditions.

        Args:
            stocks_data: Dictionary mapping stock codes to their data.

        Returns:
            List of triggered alerts.
        """
        alerts = []

        for code, data in stocks_data.items():
            stock_alerts = self.check_stock(data)
            alerts.extend(stock_alerts)

        return alerts

    def check_stock(self, stock_data: dict[str, Any]) -> list[dict[str, Any]]:
        """Check a single stock for alert conditions.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            List of triggered alerts.
        """
        alerts = []

        if alert := self._check_down_alert(stock_data):
            alerts.append(alert)
        if alert := self._check_up_alert(stock_data):
            alerts.append(alert)
        if alert := self._check_volume_alert(stock_data):
            alerts.append(alert)
        if alert := self._check_valuation_alert(stock_data):
            alerts.append(alert)

        return alerts

    def _check_valuation_alert(self, stock_data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Check valuation-based alerts.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Alert dictionary or None if no alert.
        """
        name = stock_data.get("name", "")

        if name == "标普500ETF南方":
            pe_percentile = stock_data.get("pe_percentile")
            if pe_percentile is not None:
                if pe_percentile < 30:
                    valuation_status = "Undervalued"
                    investment_advice = "Increase allocation (1.5x)"
                elif pe_percentile < 70:
                    valuation_status = "Normal"
                    investment_advice = "Normal investment"
                else:
                    valuation_status = "Overvalued"
                    investment_advice = "Reduce allocation"

                return {
                    "type": "valuation",
                    "code": stock_data["code"],
                    "name": name,
                    "message": f"{name}:\nPE Percentile = {pe_percentile}% ({valuation_status})\n{investment_advice}",
                    "valuation_status": valuation_status,
                    "investment_advice": investment_advice,
                    "timestamp": stock_data["timestamp"],
                }

        elif name in ("中证红利ETF", "港股红利低波ETF"):
            dividend_rate = stock_data.get("dividend_rate")
            if dividend_rate is not None:
                if dividend_rate > 6:
                    valuation_status = "Undervalued"
                    investment_advice = "Increase allocation (1.5x)"
                elif dividend_rate > 4:
                    valuation_status = "Normal"
                    investment_advice = "Normal investment"
                else:
                    valuation_status = "Overvalued"
                    investment_advice = "Reduce allocation"

                return {
                    "type": "valuation",
                    "code": stock_data["code"],
                    "name": name,
                    "message": f"{name}:\nDividend Rate = {dividend_rate}% ({valuation_status})\n{investment_advice}",
                    "valuation_status": valuation_status,
                    "investment_advice": investment_advice,
                    "timestamp": stock_data["timestamp"],
                }

        elif name == "长江电力":
            dividend_rate = stock_data.get("dividend_rate")
            if dividend_rate is not None:
                if dividend_rate > 4:
                    valuation_status = "Undervalued"
                    investment_advice = "Increase allocation (1.2x)"
                elif dividend_rate > 3:
                    valuation_status = "Normal"
                    investment_advice = "Normal investment"
                else:
                    valuation_status = "Overvalued"
                    investment_advice = "Reduce allocation"

                return {
                    "type": "valuation",
                    "code": stock_data["code"],
                    "name": name,
                    "message": f"{name}:\nDividend Rate = {dividend_rate}% ({valuation_status})\n{investment_advice}",
                    "valuation_status": valuation_status,
                    "investment_advice": investment_advice,
                    "timestamp": stock_data["timestamp"],
                }

        elif name == "交通银行":
            pb = stock_data.get("pb")
            if pb is not None:
                if pb < 0.7:
                    valuation_status = "Undervalued"
                    investment_advice = "Increase allocation (1.5x)"
                elif pb < 1:
                    valuation_status = "Normal"
                    investment_advice = "Normal investment"
                else:
                    valuation_status = "Overvalued"
                    investment_advice = "Reduce allocation"

                return {
                    "type": "valuation",
                    "code": stock_data["code"],
                    "name": name,
                    "message": f"{name}:\nPB = {pb} ({valuation_status})\n{investment_advice}",
                    "valuation_status": valuation_status,
                    "investment_advice": investment_advice,
                    "timestamp": stock_data["timestamp"],
                }

        return None

    def _check_down_alert(self, stock_data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Check for price drop alert.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Alert dictionary or None if no alert.
        """
        alert_conditions = config_manager.get_alert_conditions()
        down_threshold = alert_conditions.get("down_percent", -3.0)
        change_percent = stock_data.get("change_percent", 0)

        if change_percent < down_threshold:
            return {
                "type": "down",
                "code": stock_data["code"],
                "name": stock_data["name"],
                "message": (
                    f"[Price Alert] {stock_data['name']} Price {stock_data['price']}, "
                    f"Change {change_percent}%, below threshold {down_threshold}%"
                ),
                "price": stock_data["price"],
                "change_percent": change_percent,
                "threshold": down_threshold,
                "timestamp": stock_data["timestamp"],
            }

        return None

    def _check_up_alert(self, stock_data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Check for price rise alert.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Alert dictionary or None if no alert.
        """
        alert_conditions = config_manager.get_alert_conditions()
        up_threshold = alert_conditions.get("up_percent", 5.0)
        change_percent = stock_data.get("change_percent", 0)

        if change_percent > up_threshold:
            return {
                "type": "up",
                "code": stock_data["code"],
                "name": stock_data["name"],
                "message": (
                    f"[Price Alert] {stock_data['name']} Price {stock_data['price']}, "
                    f"Change {change_percent}%, above threshold {up_threshold}%"
                ),
                "price": stock_data["price"],
                "change_percent": change_percent,
                "threshold": up_threshold,
                "timestamp": stock_data["timestamp"],
            }

        return None

    def _check_volume_alert(self, stock_data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Check for unusual volume alert.

        Args:
            stock_data: Stock data dictionary.

        Returns:
            Alert dictionary or None if no alert.
        """
        alert_conditions = config_manager.get_alert_conditions()
        volume_multiplier = alert_conditions.get("volume_multiplier", 2.0)
        current_volume = stock_data.get("volume", 0)
        avg_volume = stock_data.get("avg_volume", 0)

        if avg_volume > 0 and current_volume > avg_volume * volume_multiplier:
            return {
                "type": "volume",
                "code": stock_data["code"],
                "name": stock_data["name"],
                "message": (
                    f"[Volume Alert] {stock_data['name']} Unusual volume spike, "
                    f"Current {current_volume}, 5-day avg {avg_volume}, "
                    f"Ratio {current_volume / avg_volume:.2f}x"
                ),
                "current_volume": current_volume,
                "avg_volume": avg_volume,
                "multiplier": current_volume / avg_volume,
                "threshold": volume_multiplier,
                "timestamp": stock_data["timestamp"],
            }

        return None


# Global alert checker instance
alert_checker = AlertChecker()
