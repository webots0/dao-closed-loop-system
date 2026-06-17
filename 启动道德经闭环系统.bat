@echo off
chcp 65001 >nul
title 道德经闭环系统 - 事件演化分析工具

cd /d "%~dp0"
if not exist "main.py" (
    echo 错误：找不到main.py文件
    echo 请确保此bat文件在dao系统2目录中
    pause
    exit /b 1
)

if not exist "C:\Users\webot\miniconda3\pythonw.exe" (
    echo 错误：找不到Python环境
    echo 请检查Python安装路径
    pause
    exit /b 1
)

echo 正在启动道德经闭环系统...
start "" "C:\Users\webot\miniconda3\pythonw.exe" main.py
exit