# -*- coding: utf-8 -*-
"""Logging module for system operations."""

import logging
import os
from datetime import datetime, timedelta

from src.config_manager import config_manager


class Logger:
    """System logger with file and console handlers."""

    def __init__(self) -> None:
        """Initialize the logger with file and console handlers."""
        self.logs_dir = config_manager.get_logs_dir()
        os.makedirs(self.logs_dir, exist_ok=True)
        self._setup_logger()

    def _setup_logger(self) -> None:
        """Configure the logger with file and console handlers."""
        self.logger = logging.getLogger("stock_monitor")
        self.logger.setLevel(logging.INFO)

        # Clear existing handlers
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)

        # Create file handler
        log_file = os.path.join(self.logs_dir, f"stock_monitor_{datetime.now().strftime('%Y-%m-%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.INFO)

        # Create console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # Set format
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def info(self, message: str) -> None:
        """Log an info message.

        Args:
            message: The message to log.
        """
        self.logger.info(message)

    def warning(self, message: str) -> None:
        """Log a warning message.

        Args:
            message: The message to log.
        """
        self.logger.warning(message)

    def error(self, message: str) -> None:
        """Log an error message.

        Args:
            message: The message to log.
        """
        self.logger.error(message)

    def clear_old_logs(self, days: int = 30) -> None:
        """Remove log files older than specified days.

        Args:
            days: Number of days to keep logs.
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            for filename in os.listdir(self.logs_dir):
                if filename.startswith("stock_monitor_") and filename.endswith(".log"):
                    try:
                        file_date_str = filename.split("_")[2].split(".")[0]
                        file_date = datetime.strptime(file_date_str, "%Y-%m-%d")
                        if file_date < cutoff_date:
                            file_path = os.path.join(self.logs_dir, filename)
                            os.remove(file_path)
                            self.info(f"Cleared old log: {filename}")
                    except ValueError:
                        pass
        except OSError as e:
            self.error(f"Failed to clear old logs: {e}")


# Global logger instance
logger = Logger()
