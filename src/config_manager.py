# -*- coding: utf-8 -*-
"""Configuration access layer."""

import os
from typing import Any

import yaml


class ConfigManager:
    """Loads and exposes project settings."""

    DEFAULT_CONFIG: dict[str, Any] = {
        "stocks": [
            {"code": "600900", "name": "长江电力", "market": "sh", "type": "stock"},
            {"code": "601328", "name": "交通银行", "market": "sh", "type": "stock"},
            {"code": "515080", "name": "中证红利ETF", "market": "sh", "type": "etf"},
            {"code": "520550", "name": "港股红利低波ETF", "market": "sh", "type": "hk_etf"},
            {"code": "513650", "name": "标普500ETF南方", "market": "sh", "type": "us_etf", "index": "^GSPC"},
        ],
        "check_interval": 5,
        "daily_report_time": "15:10",
        "monthly_investment": 4000,
        "target_allocations": {
            "长江电力": 20,
            "交通银行": 20,
            "中证红利ETF": 20,
            "港股红利低波ETF": 20,
            "标普500ETF南方": 20,
        },
        "notification": {"wechat_enabled": False, "email_enabled": True},
        "dynamic_rebalance": {"enabled": True, "deviation_threshold": 3.0},
        "iopv_monitor": {
            "enabled": True,
            "symbol": "513650",
            "name": "标普500ETF南方",
            "premium_threshold": 3.0,
            "pause_on_high_premium": True,
        },
        "macro_calendar": [],
        "upcoming_dividends": [],
        "data_dir": "./data",
        "logs_dir": "./logs",
        "email_config": {
            "smtp_server": "smtp.qq.com",
            "smtp_port": 465,
            "sender_email": "",
            "sender_password": "",
            "receiver_email": "",
        },
        "wechat_push": {"serverchan_sendkey": "", "wechat_robot_webhook": ""},
        "trading_hours": {
            "morning_start": "09:30",
            "morning_end": "11:30",
            "afternoon_start": "13:00",
            "afternoon_end": "15:00",
        },
        "alert_conditions": {"down_percent": -3.0, "up_percent": 5.0, "volume_multiplier": 2.0},
    }

    def __init__(self, config_file: str = "config/config.yaml") -> None:
        """Initialize config manager.

        Args:
            config_file: Path to configuration file.
        """
        self.config_file = config_file
        self.config: dict[str, Any] = {}
        self.load_config()

    def load_config(self) -> None:
        """Load YAML config from disk, fallback to defaults on error."""
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f) or {}
            print(f"Config loaded: {self.config_file}")
        except (FileNotFoundError, yaml.YAMLError) as exc:
            print(f"Failed to load config {self.config_file}: {exc}, using defaults")
            self.config = self.DEFAULT_CONFIG.copy()

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.

        Args:
            key: Configuration key.
            default: Default value if key not found.

        Returns:
            Configuration value or default.
        """
        return self.config.get(key, default)

    def get_stocks(self) -> list[dict[str, Any]]:
        """Get list of stocks to monitor."""
        return self.get("stocks", [])

    def get_alert_conditions(self) -> dict[str, Any]:
        """Get alert conditions configuration."""
        return self.get("alert_conditions", {})

    def get_trading_hours(self) -> dict[str, Any]:
        """Get trading hours configuration."""
        return self.get("trading_hours", {})

    def get_check_interval(self) -> int:
        """Get check interval in minutes."""
        return int(self.get("check_interval", 5))

    def get_wechat_push(self) -> dict[str, Any]:
        """Get WeChat push configuration."""
        return self.get("wechat_push", {})

    def get_email_config(self) -> dict[str, Any]:
        """Get email configuration."""
        return self.get("email_config", {})

    def get_daily_report_time(self) -> str:
        """Get daily report time."""
        return str(self.get("daily_report_time", "15:10"))

    def get_macro_calendar(self) -> list[dict[str, Any]]:
        """Get macro calendar events."""
        return self.get("macro_calendar", [])

    def get_upcoming_dividends(self) -> list[dict[str, Any]]:
        """Get upcoming dividends calendar."""
        return self.get("upcoming_dividends", [])

    def get_data_dir(self) -> str:
        """Get data directory path."""
        return str(self.get("data_dir", "./data"))

    def get_logs_dir(self) -> str:
        """Get logs directory path."""
        return str(self.get("logs_dir", "./logs"))

    def get_monthly_investment(self) -> float:
        """Get monthly investment amount."""
        return float(self.get("monthly_investment", 4000))

    def get_target_allocations(self) -> dict[str, float]:
        """Get target allocation percentages."""
        return self.get(
            "target_allocations",
            {
                "长江电力": 20,
                "交通银行": 20,
                "中证红利ETF": 20,
                "港股红利低波ETF": 20,
                "标普500ETF南方": 20,
            },
        )

    def get_notification_config(self) -> dict[str, Any]:
        """Get notification configuration."""
        return self.get("notification", {"wechat_enabled": False, "email_enabled": True})

    def get_dynamic_rebalance_config(self) -> dict[str, Any]:
        """Get dynamic rebalance configuration."""
        return self.get("dynamic_rebalance", {"enabled": True, "deviation_threshold": 3.0})

    def get_iopv_monitor_config(self) -> dict[str, Any]:
        """Get IOPV monitor configuration."""
        return self.get(
            "iopv_monitor",
            {
                "enabled": True,
                "symbol": "513650",
                "name": "标普500ETF南方",
                "premium_threshold": 3.0,
                "pause_on_high_premium": True,
            },
        )

    def ensure_directories(self) -> None:
        """Ensure required directories exist."""
        os.makedirs(self.get_data_dir(), exist_ok=True)
        os.makedirs(self.get_logs_dir(), exist_ok=True)


# Global config instance
config_manager = ConfigManager()
