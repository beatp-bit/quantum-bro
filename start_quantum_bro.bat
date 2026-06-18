@echo off
title QUANTUM BRO Bot
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im pythonw.exe >nul 2>&1
cd /d "%~dp0"
pythonw main.py
exit