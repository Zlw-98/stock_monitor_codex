# -*- coding: utf-8 -*-
"""Runtime entry: dashboard + daily email, no default WeChat push."""

import time

from src.config_manager import config_manager
from src.email_pusher import email_pusher
from src.logger import logger
from src.macro_monitor import macro_monitor
from src.scheduler import run_scheduler
from src.stock_fetcher import stock_fetcher
from src.technical_analyzer import technical_analyzer


def check_stocks() -> None:
    """Optional intraday check hook; disabled by default via scheduler config."""
    try:
        stocks = config_manager.get_stocks()
        quotes = stock_fetcher.fetch_all_stocks(stocks)
        logger.info(f"Fetched {len(quotes)} symbols for intraday check")
    except Exception as exc:
        logger.error(f"Intraday check failed: {exc}")


def send_daily_report() -> None:
    """Send daily report via email."""
    try:
        stocks = config_manager.get_stocks()
        quotes = stock_fetcher.fetch_all_stocks(stocks)

        if not quotes:
            logger.warning("No quotes fetched, skip daily report")
            return

        analyzed = [technical_analyzer.analyze_stock(q) for q in quotes.values()]
        report_data = {
            "stocks": analyzed,
            "sh_index_change": 0.0,
            "hk_index_change": 0.0,
            "us_index_change": 0.0,
            "macro_analysis": macro_monitor.generate_macro_analysis(),
        }

        notification_cfg = config_manager.get_notification_config()
        if notification_cfg.get("email_enabled", True):
            ok = email_pusher.send_daily_report(report_data)
            logger.info("Daily email sent" if ok else "Daily email failed")
        else:
            logger.info("Email is disabled by configuration")
    except Exception as exc:
        logger.error(f"Daily report failed: {exc}")


def main() -> None:
    """Main entry point."""
    config_manager.ensure_directories()
    run_scheduler(check_stocks, send_daily_report, enable_intraday_checks=False)
    logger.info("System started: dashboard + daily email mode")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("User terminated program")


if __name__ == "__main__":
    main()
