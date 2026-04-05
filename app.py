# -*- coding: utf-8 -*-
"""投资仪表盘 - 全面汉化与UI优化版本."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from typing import Any

from src.config_manager import config_manager
from src.dividend_monitor import dividend_monitor
from src.investment_engine import investment_engine
from src.iopv_monitor import iopv_monitor
from src.macro_monitor import macro_monitor
from src.portfolio_manager import portfolio_manager

# 配置页面
st.set_page_config(page_title="投资仪表盘", page_icon="📊", layout="wide")

# 自定义CSS样式
st.markdown(
    """
<style>
    .stMetric {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        border-left: 4px solid #1f77b4;
    }
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 30px;
    }
    .section-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #2c3e50;
        margin-top: 20px;
        margin-bottom: 10px;
        border-bottom: 2px solid #3498db;
        padding-bottom: 5px;
    }
    .dataframe-container {
        border-radius: 10px;
        overflow: hidden;
    }
    .progress-container {
        padding: 20px;
        background-color: #f8f9fa;
        border-radius: 10px;
        margin: 20px 0;
    }
</style>
""",
    unsafe_allow_html=True,
)

# 主标题
st.markdown('<div class="main-header">📊 投资组合仪表盘</div>', unsafe_allow_html=True)

# 刷新按钮
col_refresh = st.columns(1)[0]
if col_refresh.button("🔄 刷新数据", use_container_width=True, type="primary"):
    with st.spinner("正在刷新数据..."):
        portfolio_manager.load_portfolio()
        st.rerun()

# 获取数据
monthly_amount = config_manager.get_monthly_investment()
plan = investment_engine.calculate_final_investment_plan(monthly_amount)
alloc = portfolio_manager.get_current_allocations()
target = config_manager.get_target_allocations()
market_values = portfolio_manager.get_market_values()
premium = iopv_monitor.get_premium_status()
dividends = dividend_monitor.get_upcoming_dividends(days=30)
total_assets = portfolio_manager.get_total_assets()

# 顶部指标卡片
col1, col2, col3, col4 = st.columns(4)
col1.metric("💰 总资产", f"¥{total_assets:,.2f}")
col2.metric("📅 月度定投", f"¥{monthly_amount:,.2f}")
col3.metric("📈 标普500溢价", "数据更新中" if premium.premium_percent is None else f"{premium.premium_percent:.2f}%")
col4.metric("🎯 配置标的", f"{len(alloc)} 个")

# 资产配置部分
st.markdown('<div class="section-header">📊 资产配置分析</div>', unsafe_allow_html=True)

# 准备配置数据
alloc_data = []
for name in alloc.keys():
    current = alloc.get(name, 0.0)
    tgt = float(target.get(name, 0))
    dev = current - tgt
    mv = market_values.get(name, 0.0)
    alloc_data.append(
        {
            "标的名称": name,
            "当前比例 (%)": round(current, 2),
            "目标比例 (%)": round(tgt, 2),
            "偏离度 (%)": round(dev, 2),
            "市值 (元)": round(mv, 2),
        }
    )

alloc_df = pd.DataFrame(alloc_data)

# 根据偏离度添加颜色标记
def color_deviation(val):
    """根据偏离度返回颜色样式."""
    if abs(val) < 1:
        return "background-color: #d4edda"  # 绿色 - 已平衡
    elif val > 0:
        return "background-color: #fff3cd"  # 黄色 - 低配
    else:
        return "background-color: #f8d7da"  # 红色 - 超配

# 显示配置表格
st.dataframe(
    alloc_df.style.applymap(color_deviation, subset=["偏离度 (%)"]).format(
        {
            "当前比例 (%)": "{:.2f}",
            "目标比例 (%)": "{:.2f}",
            "偏离度 (%)": "{:.2f}",
            "市值 (元)": "{:,.2f}",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

# 饼图展示
col_left, col_right = st.columns([1, 1])
with col_left:
    fig_alloc = px.pie(
        alloc_df,
        values="市值 (元)",
        names="标的名称",
        title="当前持仓市值分布",
        color_discrete_sequence=px.colors.qualitative.Set3,
    )
    fig_alloc.update_traces(
        textposition="inside",
        textinfo="percent+label",
        textfont_size=12,
    )
    fig_alloc.update_layout(
        title_font_size=16,
        height=400,
        margin=dict(l=20, r=20, t=40, b=20),
    )
    st.plotly_chart(fig_alloc, use_container_width=True)

with col_right:
    # 目标 vs 当前对比图
    fig_compare = go.Figure()
    fig_compare.add_trace(
        go.Bar(
            name="当前比例",
            x=alloc_df["标的名称"],
            y=alloc_df["当前比例 (%)"],
            marker_color="#3498db",
        )
    )
    fig_compare.add_trace(
        go.Bar(
            name="目标比例",
            x=alloc_df["标的名称"],
            y=alloc_df["目标比例 (%)"],
            marker_color="#e74c3c",
        )
    )
    fig_compare.update_layout(
        title="当前配置 vs 目标配置对比",
        barmode="group",
        height=400,
        xaxis_title="标的",
        yaxis_title="比例 (%)",
        yaxis_range=[0, max(alloc_df["目标比例 (%)"].max(), alloc_df["当前比例 (%)"].max()) + 10],
        margin=dict(l=20, r=20, t=40, b=20),
    )
    st.plotly_chart(fig_compare, use_container_width=True)

# 定投计划部分
st.markdown('<div class="section-header">💰 本月定投计划（差额补足法 + IOPV风控）</div>', unsafe_allow_html=True)

# 准备定投计划数据
plan_data = []
total_allocated = 0
for item in plan:
    total_allocated += item.get("final_amount", 0)
    note = item.get("risk_note") or item.get("rebalance_note", "")
    deviation = item.get("deviation", 0)
    credibility = item.get("credibility", 0.8)

    # 数据源说明
    source_desc = "实时数据" if credibility >= 0.8 else "缓存数据" if credibility >= 0.5 else "估算数据"

    plan_data.append(
        {
            "优先级": item.get("priority", 0),
            "标的名称": item["name"],
            "建议金额 (元)": round(item["final_amount"], 2),
            "偏离状态": note,
            "偏离度 (%)": round(deviation, 2),
            "数据来源": source_desc,
        }
    )

plan_df = pd.DataFrame(plan_data)

# 定投金额验证
allocation_diff = total_allocated - monthly_amount
if abs(allocation_diff) > 0.01:
    st.warning(f"⚠️ 注意：分配总额 (¥{total_allocated:.2f}) 与月度预算 (¥{monthly_amount:.2f}) 存在差异 ¥{allocation_diff:.2f}")
else:
    st.success(f"✅ 定投分配完整：¥{total_allocated:.2f} / ¥{monthly_amount:.2f}")

# 显示定投计划表格
st.dataframe(
    plan_df.style.format(
        {
            "建议金额 (元)": "{:,.2f}",
            "偏离度 (%)": "{:.2f}",
        }
    ),
    use_container_width=True,
    hide_index=True,
    column_config={
        "优先级": st.column_config.NumberColumn("优先级", format="%d"),
        "标的名称": st.column_config.TextColumn("标的名称", width="medium"),
        "建议金额 (元)": st.column_config.NumberColumn("建议金额 (元)", format="¥%0.2f"),
        "偏离状态": st.column_config.TextColumn("偏离状态", width="large"),
        "偏离度 (%)": st.column_config.NumberColumn("偏离度 (%)"),
        "数据来源": st.column_config.TextColumn("数据来源"),
    },
)

# IOPV 风控提示
if premium.should_pause_investment:
    st.error(f"🚨 {premium.reason}")
else:
    st.success(f"✅ {premium.reason}")

# 月分红进度条
st.markdown('<div class="section-header">💎 距离月分红目标</div>', unsafe_allow_html=True)

# 计算月分红
monthly_dividend_target = 5000  # 目标月分红
current_monthly_dividend = 0.0
dividend_sources = []

# 从配置和持仓计算当前月分红
for name in alloc.keys():
    shares = 0.0
    div_per_share = 0.0

    # 从配置文件获取分红信息
    for div_info in config_manager.get_upcoming_dividends():
        if div_info.get("name") == name:
            div_per_share = float(div_info.get("dividend_per_share", 0))
            break

    # 从持仓获取股数
    positions = portfolio_manager.portfolio.get("positions", {})
    if name in positions:
        shares = float(positions[name].get("shares", 0))
        monthly_div = shares * div_per_share
        current_monthly_dividend += monthly_div
        if monthly_div > 0:
            dividend_sources.append({"标的": name, "月分红": monthly_div})

# 计算进度
dividend_progress = min(current_monthly_dividend / monthly_dividend_target * 100, 100)
remaining = max(monthly_dividend_target - current_monthly_dividend, 0)

# 显示进度条
st.markdown(
    f"""
<div class="progress-container">
    <h3>当前月分红：¥{current_monthly_dividend:.2f} / 目标：¥{monthly_dividend_target:.2f}</h3>
    <div style="background-color: #e9ecef; border-radius: 10px; padding: 5px; margin: 15px 0;">
        <div style="background-color: #28a745; width: {dividend_progress}%; padding: 10px; border-radius: 8px; text-align: center; color: white; font-weight: bold;">
            {dividend_progress:.1f}%
        </div>
    </div>
    <p><strong>还需：¥{remaining:.2f}</strong></p>
</div>
""",
    unsafe_allow_html=True,
)

# 显示分红来源表格
if dividend_sources:
    div_df = pd.DataFrame(dividend_sources)
    div_df.columns = ["标的名称", "预计月分红 (元)"]
    st.dataframe(
        div_df.style.format({"预计月分红 (元)": "{:,.2f}"}),
        use_container_width=True,
        hide_index=True,
    )

# 即将分红部分
st.markdown('<div class="section-header">📅 未来30天分红预告</div>', unsafe_allow_html=True)

if dividends:
    div_data = []
    for item in dividends:
        days_left = item.get("days_left", 0)
        dps = item.get("dividend_per_share", "")
        dps_display = f"{dps}元/份" if dps else "数据更新中"

        # 紧急程度标识
        if days_left <= 7:
            urgency = "🔴 紧急"
        elif days_left <= 15:
            urgency = "🟡 即将"
        else:
            urgency = "🟢 正常"

        div_data.append(
            {
                "标的名称": item.get("name", "未知"),
                "股票代码": item.get("code", ""),
                "除权日": item.get("ex_dividend_date", "数据更新中"),
                "每份分红": dps_display,
                "剩余天数": days_left,
                "状态": urgency,
            }
        )

    div_df = pd.DataFrame(div_data)
    div_df = div_df.sort_values("剩余天数")

    st.dataframe(
        div_df.style.format(
            {
                "剩余天数": "{} 天",
            }
        ),
        use_container_width=True,
        hide_index=True,
        column_config={
            "标的名称": st.column_config.TextColumn("标的名称"),
            "股票代码": st.column_config.TextColumn("股票代码"),
            "除权日": st.column_config.TextColumn("除权日"),
            "每份分红": st.column_config.TextColumn("每份分红"),
            "剩余天数": st.column_config.NumberColumn("剩余天数"),
            "状态": st.column_config.TextColumn("状态"),
        },
    )
else:
    st.info("ℹ️ 未来30天暂无已知的分红事件")

# 宏观经济部分
st.markdown('<div class="section-header">🌍 宏观经济与非农</div>', unsafe_allow_html=True)

macro_text = macro_monitor.generate_macro_analysis()
newline = '\n'
st.markdown(
    f"""
<div style="background-color: #f8f9fa; padding: 20px; border-radius: 10px; line-height: 1.8;">
{macro_text.replace(newline, '<br>')}
</div>
""",
    unsafe_allow_html=True,
)

# 页脚
st.markdown("---")
st.caption(
    """
<div style="text-align: center; color: #6c757d;">
    ⚠️ 免责声明：本仪表盘仅供研究与参考，不构成任何投资建议。投资有风险，入市需谨慎。
</div>
""",
    unsafe_allow_html=True,
)

# 数据更新时间
st.caption(
    f"""
<div style="text-align: center; color: #adb5bd; margin-top: 10px;">
    最后更新：{pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")}
</div>
""",
    unsafe_allow_html=True,
)
