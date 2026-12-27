@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title Cyber Arena - Cloudflare Quick Tunnel

REM ============================================================
REM  فقط همین یک خط را ویرایش کن و توکن رباتت را جایگزین کن:
REM  توکن را از @BotFather با دستور /newbot می گیری
REM ============================================================
set "BOT_TOKEN=PASTE_YOUR_BOT_TOKEN_HERE"
REM ============================================================

if "%BOT_TOKEN%"=="PASTE_YOUR_BOT_TOKEN_HERE" (
  echo.
  echo  [!] Open run_on_cloudflare.bat with Notepad and replace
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
  echo      and tick "Add python.exe to PATH", then run this file again.
  echo.
  pause
  exit /b 1
)
echo  [*] Creating virtual environment .venv ...
%PY% -m venv .venv
if errorlevel 1 ( echo  [!] venv creation failed. & pause & exit /b 1 )
set "VPY=.venv\Scripts\python.exe"

:have_python
echo  [*] Using Python: "%VPY%"
"%VPY%" --version
if errorlevel 1 ( echo  [!] Virtual environment is broken. Delete .venv and run again. & pause & exit /b 1 )

if not exist ".deps_ok" (
  echo  [*] Installing dependencies ^(only once^) ...
  "%VPY%" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 ( echo  [!] pip install failed. Check your internet connection. & pause & exit /b 1 )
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
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$f='.env'; $t=$env:BOT_TOKEN; $c=@(Get-Content -LiteralPath $f); $c=$c | ForEach-Object { if($_ -like 'BOT_TOKEN=*'){'BOT_TOKEN='+$t}else{$_} }; if(-not ($c | Where-Object { $_ -like 'BOT_TOKEN=*' })){ $c+='BOT_TOKEN='+$t }; Set-Content -LiteralPath $f -Value $c -Encoding ascii"
)

if not exist "cloudflared.exe" (
  echo  [*] Downloading cloudflared from Cloudflare ...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $urls=@('https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe','https://github.com/cloudflare/cloudflared/releases/download/2026.12.2/cloudflared-windows-amd64.exe'); foreach($u in $urls){ foreach($i in 1..2){ try{ Invoke-WebRequest -Uri $u -OutFile 'cloudflared.exe' -UseBasicParsing -TimeoutSec 90; if((Get-Item 'cloudflared.exe').Length -gt 1000000){ exit 0 } }catch{ Remove-Item 'cloudflared.exe' -Force -ErrorAction SilentlyContinue } } }; exit 1"
  if not exist "cloudflared.exe" (
    echo.
    echo  [!] Download failed. Download cloudflared-windows-amd64.exe manually from:
    echo      https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
    echo      and place it next to this .bat file as cloudflared.exe
    echo.
    pause
    exit /b 1
  )
)

if exist "cloudflared.log" del /q "cloudflared.log"
if exist "cloudflared.err.log" del /q "cloudflared.err.log"
echo  [*] Starting Cloudflare Quick Tunnel ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = Start-Process -FilePath 'cloudflared.exe' -ArgumentList 'tunnel --url http://127.0.0.1:8000 --logfile cloudflared.log' -RedirectStandardError 'cloudflared.err.log' -PassThru -WindowStyle Hidden; Set-Content -LiteralPath 'cloudflared.pid' -Value $p.Id"

for /f "delims=" %%U in ('powershell -NoProfile -ExecutionPolicy Bypass -File .\cloudflare_tunnel.ps1') do set "TUNNEL_URL=%%U"

if not defined TUNNEL_URL set "TUNNEL_URL=TUNNEL_FAILED"
if "%TUNNEL_URL%"=="TUNNEL_FAILED" (
  echo  [!] Could not get a Cloudflare tunnel URL. Check internet access / VPN / proxy.
  echo      --- cloudflared.log ---
  powershell -NoProfile -ExecutionPolicy Bypass -Command "if(Test-Path 'cloudflared.log'){Get-Content 'cloudflared.log' -Tail 15}"
  echo      --- cloudflared.err.log ---
  powershell -NoProfile -ExecutionPolicy Bypass -Command "if(Test-Path 'cloudflared.err.log'){Get-Content 'cloudflared.err.log' -Tail 15}"
  if exist "cloudflared.pid" (
    for /f %%P in (cloudflared.pid) do taskkill /f /pid %%P >nul 2>&1
    del /q "cloudflared.pid" >nul 2>&1
  )
  pause
  exit /b 1
)

echo.
echo  ==========================================================
echo   Cloudflare panel URL : %TUNNEL_URL%
echo   /panel in Telegram will send a link using this URL.
echo   Bot is starting now ... press Ctrl+C to stop
echo  ==========================================================
echo.

"%VPY%" -m app.main

if exist "cloudflared.pid" (
  for /f %%P in (cloudflared.pid) do taskkill /f /pid %%P >nul 2>&1
  del /q "cloudflared.pid" >nul 2>&1
)
echo.
echo  [i] Stopped.
pause
