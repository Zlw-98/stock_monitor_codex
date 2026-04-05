# -*- coding: utf-8 -*-
"""Task scheduler for intraday checks and daily report."""

import threading
import time
from datetime import datetime, time as dt_time
from typing import Callable, Optional

from src.config_manager import config_manager
from src.logger import logger


class Scheduler:
    """Manages scheduled tasks for stock monitoring."""

    def __init__(self) -> None:
        """Initialize the scheduler with configuration."""
        self.check_interval = config_manager.get_check_interval()
        self.daily_report_time = config_manager.get_daily_report_time()
        self.trading_hours = config_manager.get_trading_hours()
        self.running = False
        self.thread: Optional[threading.Thread] = None

    def run_scheduler(
        self,
        check_function: Optional[Callable] = None,
        report_function: Optional[Callable] = None,
        enable_intraday_checks: bool = False,
    ) -> None:
        """Start the scheduler thread.

        Args:
            check_function: Function to call during trading hours.
            report_function: Function to call at daily report time.
            enable_intraday_checks: Whether to enable intraday checks.
        """
        self.running = True
        self.thread = threading.Thread(
            target=self._scheduler_loop,
            args=(check_function, report_function, enable_intraday_checks),
            daemon=True,
        )
        self.thread.start()
        logger.info("Scheduler started")

    def _scheduler_loop(
        self,
        check_function: Optional[Callable],
        report_function: Optional[Callable],
        enable_intraday_checks: bool,
    ) -> None:
        """Main scheduler loop."""
        while self.running:
            try:
                now = datetime.now()
                now_str = now.strftime("%H:%M")

                if enable_intraday_checks and check_function and self._is_trading_time(now):
                    check_function()
                    time.sleep(self.check_interval * 60)
                    continue

                if report_function and now_str == self.daily_report_time:
                    report_function()
                    time.sleep(60)
                    continue

                time.sleep(30)
            except OSError as exc:
                logger.error(f"Scheduler loop failed: {exc}")
                time.sleep(60)

    def _is_trading_time(self, current_time: datetime) -> bool:
        """Check if current time is within trading hours.

        Args:
            current_time: Current datetime.

        Returns:
            True if within trading hours on a weekday.
        """
        if current_time.weekday() >= 5:  # Weekend
            return False

        morning_start = dt_time.fromisoformat(self.trading_hours.get("morning_start", "09:30"))
        morning_end = dt_time.fromisoformat(self.trading_hours.get("morning_end", "11:30"))
        afternoon_start = dt_time.fromisoformat(self.trading_hours.get("afternoon_start", "13:00"))
        afternoon_end = dt_time.fromisoformat(self.trading_hours.get("afternoon_end", "15:00"))

        t = current_time.time()
        return (morning_start <= t <= morning_end) or (afternoon_start <= t <= afternoon_end)

    def stop(self) -> None:
        """Stop the scheduler."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        logger.info("Scheduler stopped")


# Global scheduler instance
scheduler = Scheduler()


def run_scheduler(
    check_function: Optional[Callable] = None,
    report_function: Optional[Callable] = None,
    enable_intraday_checks: bool = False,
) -> None:
    """Run the scheduler with specified functions.

    Args:
        check_function: Function to call during trading hours.
        report_function: Function to call at daily report time.
        enable_intraday_checks: Whether to enable intraday checks.
    """
    scheduler.run_scheduler(check_function, report_function, enable_intraday_checks)


def stop_scheduler() -> None:
    """Stop the scheduler."""
    scheduler.stop()
