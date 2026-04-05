@echo off
chcp 65001 >nul
title 投资仪表盘
echo 启动投资仪表盘...
echo.
streamlit run app.py
pause
