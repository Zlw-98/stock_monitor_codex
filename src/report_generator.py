# -*- coding: utf-8 -*-
"""Daily report generator module with Chinese localization."""

from datetime import datetime
from typing import Any

from src.config_manager import config_manager
from src.dividend_monitor import dividend_monitor
from src.investment_engine import investment_engine
from src.iopv_monitor import iopv_monitor
from src.macro_monitor import macro_monitor
from src.portfolio_manager import portfolio_manager


class ReportGenerator:
    """Generates daily investment reports in Chinese."""

    def generate_daily_report(self, report_data: dict[str, Any]) -> str:
        """Generate daily report in Chinese.

        Args:
            report_data: Report data dictionary.

        Returns:
            Formatted report string.
        """
        date = datetime.now().strftime("%Y-%m-%d")
        monthly_amount = config_manager.get_monthly_investment()
        investment_plan = investment_engine.calculate_final_investment_plan(monthly_amount)
        premium = iopv_monitor.get_premium_status()
        dividends = dividend_monitor.get_upcoming_dividends(days=30)
        macro = macro_monitor.generate_macro_analysis()

        lines: list[str] = []
        lines.append(f"投资监控日报 - {date}")
        lines.append("=" * 50)
        lines.append("")

        lines.append("一、市场概览")
        lines.append(f"- 上证指数变化: {report_data.get('sh_index_change', 0)}%")
        lines.append(f"- 港股指数变化: {report_data.get('hk_index_change', 0)}%")
        lines.append(f"- 美股指数变化: {report_data.get('us_index_change', 0)}%")
        lines.append("")

        lines.append("二、宏观经济与非农")
        lines.append(macro)
        lines.append("")

        lines.append("三、本月定投计划（差额补足法 + IOPV风控）")
        total_allocated = 0
        for item in investment_plan:
            total_allocated += item.get("final_amount", 0)
            note = item.get("risk_note") or item.get("rebalance_note", "")
            suffix = f" | 说明: {note}" if note else ""
            lines.append(f"- {item['name']}: {item['final_amount']:.2f} 元{suffix}")

        allocation_diff = total_allocated - monthly_amount
        if abs(allocation_diff) > 0.01:
            lines.append(f"\n⚠️ 分配总额: {total_allocated:.2f} 元 / 预算: {monthly_amount:.2f} 元 (差异: {allocation_diff:.2f} 元)")
        else:
            lines.append(f"\n✅ 分配总额: {total_allocated:.2f} 元 / 预算: {monthly_amount:.2f} 元")
        lines.append("")

        lines.append("四、标普500ETF 折溢价（IOPV）")
        lines.append(f"- {premium.reason}")
        lines.append("")

        lines.append("五、即将分红（未来30天）")
        if dividends:
            for item in dividends:
                dps = item.get("dividend_per_share", "")
                dps_text = f", 每份分红: {dps} 元" if dps else ", 数据更新中"
                lines.append(
                    f"- {item['name']}({item.get('code', '')}) 除权日: {item['ex_dividend_date']}, "
                    f"剩余 {item['days_left']} 天{dps_text}"
                )
        else:
            lines.append("- 暂无未来30天分红事件")
        lines.append("")

        lines.append("六、持仓健康度")
        alloc = portfolio_manager.get_current_allocations()
        target = config_manager.get_target_allocations()
        for name, current in alloc.items():
            tgt = float(target.get(name, 0))
            dev = current - tgt
            status = "✅ 已平衡" if abs(dev) < 1 else "⚠️ 需调整"
            lines.append(f"- {name}: 当前 {current:.2f}% / 目标 {tgt:.2f}% / 偏离 {dev:+.2f}% {status}")

        lines.append("")
        lines.append("=" * 50)
        lines.append("免责声明: 本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。")

        return "\n".join(lines)

    def calculate_final_investment_plan(self, total_amount: float) -> list[dict[str, Any]]:
        """Calculate investment plan.

        Args:
            total_amount: Total investment amount.

        Returns:
            List of investment plan items.
        """
        return investment_engine.calculate_final_investment_plan(total_amount)


# Global report generator instance
report_generator = ReportGenerator()
