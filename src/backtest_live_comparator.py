# -*- coding: utf-8 -*-
"""Backtest vs Live portfolio comparator module."""

import json
from pathlib import Path
from typing import Any, Optional

from src.config_manager import config_manager
from src.portfolio_manager import portfolio_manager


class BacktestLiveComparator:
    """Compares backtest strategy returns with actual live portfolio returns."""

    def __init__(self) -> None:
        """Initialize the comparator."""
        self.data_dir = Path(config_manager.get_data_dir())

    def _load_close_series(self, code: str) -> list[tuple[str, float]]:
        """Load daily closing price series from cache.

        Args:
            code: Stock code.

        Returns:
            List of (date, close_price) tuples.
        """
        file_path = self.data_dir / f"{code}_daily.json"
        if not file_path.exists():
            return []

        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

        series: list[tuple[str, float]] = []
        for day, payload in data.items():
            close = payload.get("close")
            if isinstance(close, (int, float)) and close > 0:
                series.append((day, float(close)))

        series.sort(key=lambda x: x[0])
        return series

    def _calc_period_return(self, code: str, lookback_days: int) -> Optional[float]:
        """Calculate return over specified period.

        Args:
            code: Stock code.
            lookback_days: Number of trading days to look back.

        Returns:
            Period return or None if calculation fails.
        """
        series = self._load_close_series(code)
        if len(series) < 2:
            return None

        window = series[-(lookback_days + 1):]
        if len(window) < 2:
            return None

        start_price = window[0][1]
        end_price = window[-1][1]

        if start_price <= 0:
            return None

        return (end_price / start_price) - 1.0

    def build_comparison_summary(self, lookback_days: int = 20) -> dict[str, Any]:
        """Build comparison summary between backtest and live portfolio.

        Args:
            lookback_days: Number of trading days to compare.

        Returns:
            Comparison summary dictionary.
        """
        from src.report_generator import report_generator

        total_amount = config_manager.get_monthly_investment()
        investment_plan = report_generator.calculate_final_investment_plan(total_amount)
        live_allocations = portfolio_manager.get_current_allocations()

        total_final_amount = sum(item.get("final_amount", 0) for item in investment_plan)
        if total_final_amount <= 0:
            total_final_amount = 1.0

        backtest_allocations = {
            item["name"]: (item.get("final_amount", 0) / total_final_amount) * 100
            for item in investment_plan
        }

        code_map = {stock["name"]: stock["code"] for stock in config_manager.get_stocks()}

        all_assets = sorted(set(backtest_allocations.keys()) | set(live_allocations.keys()))
        allocation_gap = sum(
            abs(backtest_allocations.get(name, 0) - live_allocations.get(name, 0)) for name in all_assets
        )

        backtest_return = 0.0
        live_return = 0.0
        covered_assets = 0

        for name in all_assets:
            code = code_map.get(name)
            if not code:
                continue

            period_return = self._calc_period_return(code, lookback_days)
            if period_return is None:
                continue

            covered_assets += 1
            backtest_return += (backtest_allocations.get(name, 0) / 100.0) * period_return
            live_return += (live_allocations.get(name, 0) / 100.0) * period_return

        return {
            "lookback_days": lookback_days,
            "backtest_return": backtest_return,
            "live_return": live_return,
            "return_gap": backtest_return - live_return,
            "allocation_gap": allocation_gap,
            "covered_assets": covered_assets,
            "total_assets": len(all_assets),
        }


# Global backtest live comparator instance
backtest_live_comparator = BacktestLiveComparator()
