# -*- coding: utf-8 -*-
"""Macro calendar and event-impact summary module."""

from datetime import datetime, timedelta
from typing import Any

from src.config_manager import config_manager


class MacroMonitor:
    """Monitors macroeconomic calendar events."""

    def __init__(self) -> None:
        """Initialize the macro monitor."""
        self.macro_calendar = config_manager.get_macro_calendar()

    @staticmethod
    def _today_str() -> str:
        """Get today's date as string.

        Returns:
            Today's date in YYYY-MM-DD format.
        """
        return datetime.now().strftime("%Y-%m-%d")

    def get_today_macro_data(self) -> list[dict[str, Any]]:
        """Get macro events for today.

        Returns:
            List of today's macro events.
        """
        today = self._today_str()
        return [event for event in self.macro_calendar if str(event.get("date")) == today]

    def get_upcoming_macro_data(self, days: int = 7) -> list[dict[str, Any]]:
        """Get upcoming macro events.

        Args:
            days: Lookahead days.

        Returns:
            List of upcoming macro events.
        """
        now = datetime.now().date()
        horizon = now + timedelta(days=days)
        result: list[dict[str, Any]] = []

        for event in self.macro_calendar:
            try:
                date = datetime.strptime(str(event.get("date", "")), "%Y-%m-%d").date()
            except ValueError:
                continue

            if now < date <= horizon:
                result.append(event)

        return result

    @staticmethod
    def _nfp_comment(actual: str, expected: str, previous: str) -> str:
        """Generate NFP (Non-Farm Payroll) comment.

        Args:
            actual: Actual NFP value.
            expected: Expected NFP value.
            previous: Previous NFP value.

        Returns:
            Analysis comment.
        """
        if actual:
            return (
                f"NFP announced (Actual {actual} / Expected {expected} / Previous {previous}), "
                "focus on USD and treasury yield direction."
            )
        return (
            f"NFP pending (Expected {expected} / Previous {previous}). "
            "If significantly above expected, rate cut expectations suppressed; "
            "if below expected, risk asset sentiment may improve."
        )

    def generate_macro_analysis(self) -> str:
        """Generate macroeconomic analysis summary.

        Returns:
            Formatted analysis string.
        """
        today_events = self.get_today_macro_data()
        upcoming = self.get_upcoming_macro_data(days=10)

        lines: list[str] = []
        lines.append("Today's macro events:")

        if today_events:
            for event in today_events:
                lines.append(
                    f"- {event.get('name', 'Unknown')} {event.get('time', '')} "
                    f"(Expected: {event.get('expected', '-')}, Previous: {event.get('previous', '-')}, "
                    f"Actual: {event.get('actual', 'Pending')})"
                )
        else:
            lines.append("- None")

        lines.append("\nNext 10 days key events:")

        if upcoming:
            for event in upcoming:
                lines.append(
                    f"- {event.get('date', '')} {event.get('time', '')} {event.get('name', 'Unknown')} "
                    f"(Expected: {event.get('expected', '-')})"
                )
        else:
            lines.append("- None")

        nfp_events = [
            e
            for e in today_events + upcoming
            if "非农" in str(e.get("name", "")) or "NFP" in str(e.get("name", "")).upper()
        ]
        if nfp_events:
            lines.append("\nNFP Special Analysis:")
            for event in nfp_events:
                lines.append(
                    "- "
                    + self._nfp_comment(
                        actual=str(event.get("actual", "") or ""),
                        expected=str(event.get("expected", "-") or "-"),
                        previous=str(event.get("previous", "-") or "-"),
                    )
                )

        return "\n".join(lines)


# Global macro monitor instance
macro_monitor = MacroMonitor()
