@echo off
chcp 65001 >nul
title CapitalFlow AI - tat web
cd /d "%~dp0"
echo.
".venv\Scripts\python.exe" -B manage.py stop %*
echo.
timeout /t 5 >nul 2>nul
