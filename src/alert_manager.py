# -*- coding: utf-8 -*-
"""Alert manager to prevent duplicate notifications."""

from datetime import datetime, timedelta
from typing import Any


class AlertManager:
    """Manages alert history and cooldown periods."""

    def __init__(self, cooldown_hours: int = 24) -> None:
        """Initialize the alert manager.

        Args:
            cooldown_hours: Minimum hours between identical alerts.
        """
        self.alert_history: dict[str, datetime] = {}
        self.cooldown_hours = cooldown_hours

    def filter_alerts(self, alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Filter out alerts that are within cooldown period.

        Args:
            alerts: List of alert dictionaries.

        Returns:
            Filtered list of alerts that should be sent.
        """
        filtered_alerts = []
        current_time = datetime.now()

        for alert in alerts:
            alert_key = f"{alert['code']}_{alert['type']}"

            if self._is_in_cooldown(alert_key, current_time):
                logger.info(f"Alert {alert['message']} in cooldown, skipping")
                continue

            filtered_alerts.append(alert)
            self._update_alert_history(alert_key, current_time)

        return filtered_alerts

    def _is_in_cooldown(self, alert_key: str, current_time: datetime) -> bool:
        """Check if an alert is within cooldown period.

        Args:
            alert_key: Unique identifier for the alert.
            current_time: Current datetime.

        Returns:
            True if alert is in cooldown period.
        """
        if alert_key not in self.alert_history:
            return False

        last_alert_time = self.alert_history[alert_key]
        cooldown_period = timedelta(hours=self.cooldown_hours)

        return current_time - last_alert_time < cooldown_period

    def _update_alert_history(self, alert_key: str, current_time: datetime) -> None:
        """Update the last sent time for an alert.

        Args:
            alert_key: Unique identifier for the alert.
            current_time: Current datetime.
        """
        self.alert_history[alert_key] = current_time

    def clear_old_alerts(self) -> None:
        """Remove expired alert entries from history."""
        current_time = datetime.now()
        cooldown_period = timedelta(hours=self.cooldown_hours)

        self.alert_history = {
            key: time
            for key, time in self.alert_history.items()
            if current_time - time < cooldown_period
        }


# Global alert manager instance
alert_manager = AlertManager()
