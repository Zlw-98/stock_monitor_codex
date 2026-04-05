# -*- coding: utf-8 -*-
"""Stock monitor modules."""

from src.alert_checker import alert_checker
from src.alert_manager import alert_manager
from src.backtest_live_comparator import backtest_live_comparator
from src.config_manager import config_manager
from src.dividend_monitor import dividend_monitor
from src.email_pusher import email_pusher
from src.investment_engine import investment_engine
from src.iopv_monitor import iopv_monitor
from src.logger import logger
from src.macro_monitor import macro_monitor
from src.portfolio_manager import portfolio_manager
from src.push_logic import push_logic
from src.report_generator import report_generator
from src.scheduler import run_scheduler, stop_scheduler
from src.stock_fetcher import stock_fetcher
from src.technical_analyzer import technical_analyzer
from src.trade_executor import trade_executor
from src.wechat_push import wechat_pusher, push_alerts

__all__ = [
    "alert_checker",
    "alert_manager",
    "backtest_live_comparator",
    "config_manager",
    "dividend_monitor",
    "email_pusher",
    "investment_engine",
    "iopv_monitor",
    "logger",
    "macro_monitor",
    "portfolio_manager",
    "push_logic",
    "report_generator",
    "run_scheduler",
    "stop_scheduler",
    "stock_fetcher",
    "technical_analyzer",
    "trade_executor",
    "wechat_pusher",
    "push_alerts",
]
