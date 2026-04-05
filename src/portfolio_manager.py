# -*- coding: utf-8 -*-
"""Portfolio state and allocation calculations."""

from typing import Any

import yaml


class PortfolioManager:
    """Manages portfolio state and allocation calculations."""

    def __init__(self, portfolio_file: str = "config/portfolio.yaml") -> None:
        """Initialize portfolio manager.

        Args:
            portfolio_file: Path to portfolio YAML file.
        """
        self.portfolio_file = portfolio_file
        self.portfolio: dict[str, Any] = {}
        self.load_portfolio()

    def load_portfolio(self) -> None:
        """Load portfolio from file, use defaults if file not found."""
        try:
            with open(self.portfolio_file, "r", encoding="utf-8") as f:
                self.portfolio = yaml.safe_load(f) or {}
            print(f"Portfolio loaded: {self.portfolio_file}")
        except (FileNotFoundError, yaml.YAMLError) as exc:
            print(f"Portfolio load failed: {exc}, using defaults")
            self._load_default_portfolio()

    def _load_default_portfolio(self) -> None:
        """Load default portfolio configuration."""
        self.portfolio = {
            "total_assets": 100000,
            "positions": {
                "长江电力": {"shares": 1000, "price": 25.8},
                "交通银行": {"shares": 2000, "price": 6.8},
                "中证红利ETF": {"shares": 3000, "price": 1.25},
                "港股红利低波ETF": {"shares": 4000, "price": 1.15},
                "标普500ETF南方": {"shares": 1000, "price": 5.8},
            },
        }

    def calculate_portfolio(self) -> dict[str, Any]:
        """Calculate portfolio metrics including market values and allocations.

        Returns:
            Dictionary with positions, market_values, total_assets, and allocations.
        """
        positions = self.portfolio.get("positions", {})
        total_assets = float(self.portfolio.get("total_assets", 0) or 0)

        market_values: dict[str, float] = {}
        calculated_total = 0.0

        for name, position in positions.items():
            shares = float(position.get("shares", 0) or 0)
            price = float(position.get("price", 0) or 0)
            mv = shares * price
            market_values[name] = mv
            calculated_total += mv

        if total_assets <= 0:
            total_assets = calculated_total

        allocations: dict[str, float] = {}
        for name, mv in market_values.items():
            allocations[name] = round((mv / total_assets * 100) if total_assets > 0 else 0.0, 2)

        return {
            "positions": positions,
            "market_values": market_values,
            "total_assets": total_assets,
            "allocations": allocations,
        }

    def get_current_allocations(self) -> dict[str, float]:
        """Get current portfolio allocations.

        Returns:
            Dictionary mapping asset names to allocation percentages.
        """
        return self.calculate_portfolio().get("allocations", {})

    def get_total_assets(self) -> float:
        """Get total portfolio assets value.

        Returns:
            Total assets value.
        """
        return float(self.calculate_portfolio().get("total_assets", 0.0))

    def get_market_values(self) -> dict[str, float]:
        """Get market values for each position.

        Returns:
            Dictionary mapping asset names to market values.
        """
        return self.calculate_portfolio().get("market_values", {})


# Global portfolio manager instance
portfolio_manager = PortfolioManager()
