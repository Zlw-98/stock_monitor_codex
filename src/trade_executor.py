# -*- coding: utf-8 -*-
"""Trade execution module for generating trading instructions."""

from decimal import Decimal, ROUND_DOWN
from typing import Any


class TradeExecutor:
    """Generates trading instructions based on investment plan."""

    def generate_trade_instructions(
        self, investment_plan: list[dict[str, Any]], stock_prices: dict[str, float]
    ) -> list[dict[str, Any]]:
        """Generate trading instructions from investment plan.

        Args:
            investment_plan: List of planned investments.
            stock_prices: Dictionary of current stock prices.

        Returns:
            List of trading instruction dictionaries.
        """
        trade_instructions = []

        for item in investment_plan:
            name = item["name"]
            suggested_amount = item.get("final_amount", item.get("suggested_amount", 0))

            if suggested_amount <= 0:
                continue

            price = stock_prices.get(name, 0)
            if price <= 0:
                continue

            shares = self._calculate_shares(suggested_amount, price)

            trade_instructions.append(
                {"name": name, "amount": suggested_amount, "shares": shares, "price": price}
            )

        return trade_instructions

    def _calculate_shares(self, amount: float, price: float) -> int:
        """Calculate shares to buy (rounded down to nearest 100).

        Args:
            amount: Investment amount.
            price: Current price per share.

        Returns:
            Number of shares to buy.
        """
        if price <= 0:
            return 0

        amount_decimal = Decimal(str(amount))
        price_decimal = Decimal(str(price))
        shares_decimal = (amount_decimal / price_decimal).quantize(Decimal("0"), rounding=ROUND_DOWN)

        shares = int(shares_decimal)
        shares = (shares // 100) * 100

        return shares

    def format_trade_instructions(self, trade_instructions: list[dict[str, Any]]) -> str:
        """Format trading instructions as readable text.

        Args:
            trade_instructions: List of trading instruction dictionaries.

        Returns:
            Formatted text string.
        """
        if not trade_instructions:
            return "No trading recommendations today"

        message = "Today's trading recommendations:\n\n"

        for instruction in trade_instructions:
            name = instruction["name"]
            amount = instruction["amount"]
            shares = instruction["shares"]
            price = instruction["price"]

            message += f"* {name}: Buy {amount:.0f} yuan (approx {shares} shares, price {price:.2f} yuan)\n"

        return message

    def generate_brokerage_clipboard(self, trade_instructions: list[dict[str, Any]]) -> str:
        """Generate clipboard-friendly format for brokerage execution.

        Args:
            trade_instructions: List of trading instruction dictionaries.

        Returns:
            Tab-separated text for clipboard.
        """
        if not trade_instructions:
            return ""

        clipboard = ""

        for instruction in trade_instructions:
            name = instruction["name"]
            shares = instruction["shares"]

            clipboard += f"{name}\tBuy\t{shares}\n"

        return clipboard


# Global trade executor instance
trade_executor = TradeExecutor()
