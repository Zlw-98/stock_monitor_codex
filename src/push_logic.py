# -*- coding: utf-8 -*-
"""Push logic manager to optimize notification frequency."""

import json
import os
from datetime import datetime
from typing import Any

from src.config_manager import config_manager
from src.portfolio_manager import portfolio_manager


class PushLogic:
    """Manages push notification logic and state."""

    def __init__(self) -> None:
        """Initialize the push logic manager."""
        self.data_file = "data/push_state.json"
        self.state = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        """Load push state from file.

        Returns:
            Push state dictionary.
        """
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            logger.warning(f"Failed to load push state: {exc}")

        return {
            "last_valuation_state": {},
            "last_investment_push_date": None,
            "last_daily_push_date": None,
        }

    def _save_state(self) -> None:
        """Save push state to file."""
        try:
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.state, f, ensure_ascii=False, indent=2)
        except OSError as exc:
            logger.warning(f"Failed to save push state: {exc}")

    def should_push_investment_day(self) -> bool:
        """Check if investment day reminder should be pushed.

        Returns:
            True if should push.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        last_date = self.state.get("last_investment_push_date")

        day = datetime.now().day

        if day == 10 and last_date != today:
            return True

        return False

    def check_valuation_changes(self, current_valuation: dict[str, Any]) -> list[dict[str, Any]]:
        """Check for valuation changes.

        Args:
            current_valuation: Current valuation data.

        Returns:
            List of valuation changes.
        """
        changes = []
        last_state = self.state.get("last_valuation_state", {})

        for name, data in current_valuation.items():
            last_data = last_state.get(name, {})
            current_status = data.get("status")
            last_status = last_data.get("status")

            if current_status != last_status and current_status is not None:
                changes.append(
                    {
                        "name": name,
                        "old_status": last_status,
                        "new_status": current_status,
                        "data": data,
                    }
                )

        self.state["last_valuation_state"] = current_valuation
        self._save_state()

        return changes

    def should_push_daily(self) -> bool:
        """Check if daily reminder should be pushed.

        Returns:
            True if should push.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        last_date = self.state.get("last_daily_push_date")

        return last_date != today

    def record_investment_push(self) -> None:
        """Record investment day push."""
        today = datetime.now().strftime("%Y-%m-%d")
        self.state["last_investment_push_date"] = today
        self._save_state()

    def record_daily_push(self) -> None:
        """Record daily push."""
        today = datetime.now().strftime("%Y-%m-%d")
        self.state["last_daily_push_date"] = today
        self._save_state()

    def generate_investment_day_message(
        self, investment_plan: list[dict[str, Any]], current_valuation: dict[str, Any]
    ) -> str:
        """Generate investment day push message.

        Args:
            investment_plan: Investment plan list.
            current_valuation: Current valuation data.

        Returns:
            Formatted message string.
        """
        message = "📅 Investment Day Reminder\n\n"
        message += "This month's investment plan:\n"

        for item in investment_plan:
            name = item["name"]
            amount = item.get("final_amount", item.get("suggested_amount", 0))
            message += f"• {name}: ¥{amount:.0f}\n"

        message += "\nCurrent valuation status:\n"

        for name, data in current_valuation.items():
            status = data.get("status", "Unknown")
            value = data.get("value", "N/A")
            message += f"• {name}: {value} ({status})\n"

        message += "\n👉 Execute according to plan!"

        return message

    def generate_valuation_change_message(self, changes: list[dict[str, Any]]) -> str:
        """Generate valuation change push message.

        Args:
            changes: List of valuation changes.

        Returns:
            Formatted message string.
        """
        message = "📊 Valuation Change Alert\n\n"

        for change in changes:
            name = change["name"]
            old_status = change["old_status"] or "Unknown"
            new_status = change["new_status"]
            data = change["data"]
            value = data.get("value", "N/A")

            message += f"{name}:\n"
            message += f"  {old_status} → {new_status}\n"
            message += f"  Current valuation: {value}\n"

            if new_status == "Undervalued":
                message += "  👉 Increase allocation\n"
            elif new_status == "Overvalued":
                message += "  👉 Decrease allocation\n"
            message += "\n"

        return message

    def generate_daily_message(
        self, market_data: dict[str, Any], has_changes: bool
    ) -> str:
        """Generate daily push message.

        Args:
            market_data: Market data dictionary.
            has_changes: Whether there are significant changes.

        Returns:
            Formatted message string.
        """
        if not has_changes:
            return "📈 No significant changes today, no action needed"

        message = "📈 Daily Market Summary\n\n"

        for name, data in market_data.items():
            change = data.get("change_percent", 0)
            message += f"• {name}: {change:+.2f}%\n"

        message += "\n👉 Signals changed, monitor valuation changes"

        return message


# Global push logic instance
push_logic = PushLogic()
