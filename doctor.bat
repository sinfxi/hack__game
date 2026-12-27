@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title Cyber Arena - Diagnostics

set "VPY="
if exist ".venv\Scripts\python.exe" set "VPY=.venv\Scripts\python.exe"
if defined VPY goto :run

where py >nul 2>nul
if %errorlevel%==0 (set "VPY=py -3") else (set "VPY=python")

:run
echo [*] Python: %VPY%
%VPY% -m app.doctor
echo.
pause
