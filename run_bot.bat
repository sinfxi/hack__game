@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title Cyber Arena - Local Server

REM ============================================================
REM  فقط همین یک خط را ویرایش کن و توکن رباتت را جایگزین کن:
REM  توکن را از @BotFather با دستور /newbot می گیری
REM ============================================================
set "BOT_TOKEN=PASTE_YOUR_BOT_TOKEN_HERE"
REM ============================================================

if "%BOT_TOKEN%"=="PASTE_YOUR_BOT_TOKEN_HERE" (
  echo.
  echo  [!] Open run_bot.bat with Notepad and replace
  echo      PASTE_YOUR_BOT_TOKEN_HERE with your Telegram bot token.
  echo.
  pause
  exit /b 1
)

REM  استفاده از .venv موجود در اولویت است تا نیازی به PATH نباشد
set "VPY="
if exist ".venv\Scripts\python.exe" set "VPY=.venv\Scripts\python.exe"
if defined VPY goto :have_python

where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo.
  echo  [!] Python not found. Install Python 3.11+ from https://www.python.org/downloads/
  echo      and tick "Add python.exe to PATH", then double-click this file again.
  echo.
  pause
  exit /b 1
)
echo  [*] Creating virtual environment .venv ...
%PY% -m venv .venv
if errorlevel 1 (
  echo  [!] Could not create .venv
  pause
  exit /b 1
)
set "VPY=.venv\Scripts\python.exe"

:have_python
echo  [*] Using Python: "%VPY%"
"%VPY%" --version
if errorlevel 1 ( echo  [!] Virtual environment is broken. Delete .venv and run again. & pause & exit /b 1 )

if not exist ".deps_ok" (
  echo  [*] Installing dependencies ^(only once^) ...
  "%VPY%" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 (
    echo  [!] pip install failed. Check your internet connection.
    pause
    exit /b 1
  )
  echo ok > ".deps_ok"
)

if not exist ".env" (
  > ".env" (
    echo BOT_TOKEN=%BOT_TOKEN%
    echo DATABASE_URL=sqlite+aiosqlite:///./cyber_arena.db
    echo WEB_SECRET=local_%RANDOM%%RANDOM%
    echo WEB_BASE_URL=http://127.0.0.1:8000
    echo TZ=Asia/Tehran
    echo DEFAULT_GROUP_CHAT_ID=
    echo OWNER_TG_ID=
  )
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$f='.env'; $t=$env:BOT_TOKEN; $c=@(Get-Content -LiteralPath $f); $c=$c | ForEach-Object { if($_ -like 'BOT_TOKEN=*'){'BOT_TOKEN='+$t} elseif($_ -like 'WEB_BASE_URL=*'){'WEB_BASE_URL=http://127.0.0.1:8000'} else{$_} }; Set-Content -LiteralPath $f -Value $c -Encoding ascii"
)

echo.
echo  ==========================================================
echo   Cyber Arena is running on your computer
echo   Telegram Bot : polling
echo   Web Panel    : http://127.0.0.1:8000
echo   Press Ctrl+C to stop
echo  ==========================================================
echo.

"%VPY%" -m app.main

echo.
echo  [i] Server stopped.
pause
