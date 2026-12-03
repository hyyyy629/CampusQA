@echo off
cd /d %~dp0
title CampusQA
set PY=python
if exist ".venv\Scripts\python.exe" set PY=.venv\Scripts\python.exe
"%PY%" start.py
echo.
pause
