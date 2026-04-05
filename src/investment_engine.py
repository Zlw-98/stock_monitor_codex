# -*- coding: utf-8 -*-
"""Investment decision engine with deficit-first rebalancing."""

from dataclasses import dataclass
from typing import Any

from src.config_manager import config_manager
from src.iopv_monitor import iopv_monitor
from src.portfolio_manager import portfolio_manager
from src.stock_fetcher import stock_fetcher


@dataclass
class PlanContext:
    """Context for investment plan calculation."""

    total_amount: float
    target_allocations: dict[str, float]
    current_allocations: dict[str, float]


class InvestmentEngine:
    """Calculates investment plans using deficit-first rebalancing."""

    def __init__(self) -> None:
        """Initialize investment engine."""
        self.target_allocations = config_manager.get_target_allocations()

    def _build_context(self, total_amount: float) -> PlanContext:
        """Build plan context.

        Args:
            total_amount: Total investment amount.

        Returns:
            PlanContext instance.
        """
        current_allocations = portfolio_manager.get_current_allocations()

        return PlanContext(
            total_amount=total_amount,
            target_allocations=self.target_allocations,
            current_allocations=current_allocations,
        )

    def _fetch_stock_data_by_name(self) -> dict[str, dict[str, Any]]:
        """Fetch stock data indexed by name.

        Returns:
            Dictionary mapping stock names to their data.
        """
        data: dict[str, dict[str, Any]] = {}

        for stock in config_manager.get_stocks():
            fetched = stock_fetcher.fetch_stock_data(stock)
            if fetched:
                name = str(stock.get("name", ""))
                data[name] = fetched

        return data

    def _get_deficit_amount(
        self,
        name: str,
        current_alloc: dict[str, float],
        target_alloc: dict[str, float],
        total_assets: float,
    ) -> tuple[float, float, str]:
        """Calculate deficit amount and deviation for an asset.

        Args:
            name: Asset name.
            current_alloc: Current allocation percentages.
            target_alloc: Target allocation percentages.
            total_assets: Total portfolio value.

        Returns:
            Tuple of (deficit_amount, deviation_percent, reason).
        """
        current_pct = current_alloc.get(name, 0.0)
        target_pct = target_alloc.get(name, 0.0)

        deviation = target_pct - current_pct
        target_value = total_assets * target_pct / 100
        current_value = total_assets * current_pct / 100
        deficit = target_value - current_value

        if abs(deviation) < 1.0:
            return 0.0, deviation, f"当前 {current_pct:.1f}% / 目标 {target_pct:.1f}%，已平衡"

        if deviation > 0:
            return max(0.0, deficit), deviation, f"当前 {current_pct:.1f}% / 目标 {target_pct:.1f}%，低配 {deviation:.1f}%"
        else:
            return 0.0, deviation, f"当前 {current_pct:.1f}% / 目标 {target_pct:.1f}%，超配 {abs(deviation):.1f}%"

    def _calculate_deficit_first_plan(
        self,
        ctx: PlanContext,
        stock_data_map: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Calculate investment plan using deficit-first method.

        This method prioritizes assets that are most under-allocated.

        Args:
            ctx: Plan context.
            stock_data_map: Stock data indexed by name.

        Returns:
            List of investment plan items.
        """
        total_assets = portfolio_manager.get_total_assets()
        remaining_amount = ctx.total_amount

        # Calculate deficit for each asset
        deficits: list[tuple[str, float, float, str]] = []
        for name in ctx.target_allocations.keys():
            deficit_amount, deviation, reason = self._get_deficit_amount(
                name, ctx.current_allocations, ctx.target_allocations, total_assets
            )
            deficits.append((name, deficit_amount, deviation, reason))

        # Sort by deficit amount (highest deficit first)
        deficits.sort(key=lambda x: x[1], reverse=True)

        # Allocate funds to cover deficits
        plan: list[dict[str, Any]] = []
        allocations: dict[str, float] = {name: 0.0 for name in ctx.target_allocations.keys()}

        for name, deficit_amount, deviation, reason in deficits:
            if remaining_amount <= 0:
                break

            if deficit_amount > 0:
                # Allocate to cover deficit
                allocate = min(deficit_amount, remaining_amount)
                allocations[name] = allocate
                remaining_amount -= allocate

        # Distribute remaining amount proportionally to target allocations
        if remaining_amount > 0:
            total_target_pct = sum(ctx.target_allocations.values())
            for name in ctx.target_allocations.keys():
                pct = ctx.target_allocations.get(name, 0)
                if pct > 0:
                    allocate = remaining_amount * pct / total_target_pct
                    allocations[name] += allocate

        # Build plan items
        for name, _, deviation, reason in deficits:
            amount = allocations.get(name, 0.0)
            credibility = stock_data_map.get(name, {}).get("credibility", 0.8)

            plan.append(
                {
                    "name": name,
                    "final_amount": round(amount, 2),
                    "credibility": credibility,
                    "deviation": deviation,
                    "rebalance_note": reason,
                    "priority": 0,
                }
            )

        # Sort by amount (highest first) and assign priority
        plan.sort(key=lambda x: x["final_amount"], reverse=True)
        for idx, item in enumerate(plan, start=1):
            item["priority"] = idx

        return plan

    def calculate_final_investment_plan(self, total_amount: float) -> list[dict[str, Any]]:
        """Calculate final investment plan using deficit-first rebalancing.

        The total allocated amount will strictly equal the input total_amount.

        Args:
            total_amount: Total investment amount.

        Returns:
            List of investment plan items.
        """
        ctx = self._build_context(total_amount)
        data_map = self._fetch_stock_data_by_name()

        plan = self._calculate_deficit_first_plan(ctx, data_map)

        self._apply_iopv_risk_gate(plan)

        # Verify total allocation matches input amount
        allocated = sum(item.get("final_amount", 0) for item in plan)
        if abs(allocated - total_amount) > 0.01:
            print(f"Warning: Allocated {allocated:.2f} != Target {total_amount:.2f}")

        return plan

    def _apply_iopv_risk_gate(self, plan: list[dict[str, Any]]) -> None:
        """Apply IOPV risk gate to adjust plan.

        When S&P 500 ETF has high premium, move its allocation to cash.

        Args:
            plan: Investment plan list (modified in place).
        """
        premium = iopv_monitor.get_premium_status()

        if not premium.should_pause_investment:
            return

        cash_bucket = 0.0
        for item in plan:
            if item["name"] == premium.name:
                cash_bucket += float(item["final_amount"])
                item["final_amount"] = 0.0
                item["risk_note"] = premium.reason

        if cash_bucket > 0:
            plan.append(
                {
                    "name": "现金管理",
                    "final_amount": round(cash_bucket, 2),
                    "credibility": 1.0,
                    "deviation": 0.0,
                    "rebalance_note": "由标普500ETF溢价风控转入",
                    "risk_note": premium.reason,
                    "priority": len(plan) + 1,
                }
            )


# Global investment engine instance
investment_engine = InvestmentEngine()
