@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title Cyber Arena - Deploy to Cloudflare Containers

echo.
echo  ==========================================================
echo   Cyber Arena - Cloudflare Containers + Workers deploy
echo   Needs: Node.js 20+, Docker Desktop, Workers Paid plan
echo   (No Docker/Node? Use Cloudflare Workers Builds from the
echo    GitHub repo instead - see README section "Cloudflare")
echo  ==========================================================
echo.

where node >nul 2>nul
if errorlevel 1 (
  echo  [!] Node.js not found. Install Node.js LTS from https://nodejs.org/ and run again.
  pause
  exit /b 1
)

if not exist ".env" (
  echo  [!] .env not found. Run run_on_cloudflare.bat once first so .env is created.
  pause
  exit /b 1
)

set "BOT_TOKEN="
set "WEB_SECRET="
set "DATABASE_URL="
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
  if /i "%%A"=="BOT_TOKEN" set "BOT_TOKEN=%%B"
  if /i "%%A"=="WEB_SECRET" set "WEB_SECRET=%%B"
  if /i "%%A"=="DATABASE_URL" set "DATABASE_URL=%%B"
)

if not defined BOT_TOKEN (
  echo  [!] BOT_TOKEN is missing in .env
  pause
  exit /b 1
)
if not defined WEB_SECRET (
  echo  [!] WEB_SECRET is missing in .env
  pause
  exit /b 1
)

docker info >nul 2>nul
if errorlevel 1 (
  echo  [!] Docker Desktop is not installed or not running.
  echo      Wrangler builds the container image locally, so Docker is required for this script.
  echo      Alternatives:
  echo        - Install and start Docker Desktop: https://www.docker.com/products/docker-desktop/
  echo        - Or connect the GitHub repo in Cloudflare Workers Builds ^(no Docker / Node needed^);
  echo          see README section "Cloudflare".
  pause
  exit /b 1
)

if not exist "node_modules\wrangler" (
  echo  [*] Installing wrangler ^(first time only, needs internet^) ...
  call npm install --no-audit --no-fund
  if errorlevel 1 ( echo  [!] npm install failed. & pause & exit /b 1 )
)

call npx wrangler whoami >nul 2>nul
if errorlevel 1 (
  echo  [*] Cloudflare login: a browser window opens, click Allow ...
  call npx wrangler login
  if errorlevel 1 ( echo  [!] Cloudflare login failed. & pause & exit /b 1 )
)

if exist "deploy_url.txt" del /q "deploy_url.txt"

echo.
echo  [*] Step 1/4 - first deploy ^(creates the Worker and builds the container image; may take 3-8 minutes^) ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$env:NO_COLOR='1'; $out = & npx.cmd wrangler deploy 2>&1 | Out-String; Write-Output $out; $m = [regex]::Match($out, 'https://[A-Za-z0-9_.-]+\.workers\.dev'); if ($m.Success) { [IO.File]::WriteAllText((Join-Path $PWD 'deploy_url.txt'), $m.Value, (New-Object System.Text.UTF8Encoding($false))) }"
if not exist "deploy_url.txt" (
  echo.
  echo  [!] Deploy failed. Common causes:
  echo      - Cloudflare account is not on the Workers Paid plan ^(Containers require it^):
  echo        https://dash.cloudflare.com/?to=/:account/workers/plans
  echo      - Docker Desktop is not running
  echo      - Not logged in ^(run: npx wrangler login^)
  echo.
  pause
  exit /b 1
)
set /p "WORKER_URL="<"deploy_url.txt"
echo  [*] Worker URL: %WORKER_URL%

echo.
echo  [*] Step 2/4 - uploading secrets to Cloudflare ^(values are read from .env, never printed^) ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$env:BOT_TOKEN | & npx.cmd wrangler secret put BOT_TOKEN; exit $LASTEXITCODE"
if errorlevel 1 ( echo  [!] Failed to upload BOT_TOKEN. & pause & exit /b 1 )
powershell -NoProfile -ExecutionPolicy Bypass -Command "$env:WEB_SECRET | & npx.cmd wrangler secret put WEB_SECRET; exit $LASTEXITCODE"
if errorlevel 1 ( echo  [!] Failed to upload WEB_SECRET. & pause & exit /b 1 )

if defined DATABASE_URL if /i not "%DATABASE_URL:~0,6%"=="sqlite" (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$env:DATABASE_URL | & npx.cmd wrangler secret put DATABASE_URL; exit $LASTEXITCODE"
  if errorlevel 1 ( echo  [!] Failed to upload DATABASE_URL. & pause & exit /b 1 )
  goto :db_done
)
echo  [i] DATABASE_URL is SQLite: inside Cloudflare the container disk is temporary,
echo      so game data resets on every restart. For permanent data put a Postgres URL in .env
echo      ^(e.g. Neon/Supabase: postgresql+asyncpg://USER:PASS@HOST/DB?ssl=require^) and run again.
:db_done

echo.
echo  [*] Step 3/4 - writing WEB_BASE_URL = %WORKER_URL% into wrangler.jsonc ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$u = (Get-Content -LiteralPath 'deploy_url.txt' -Raw).Trim(); $p = Join-Path $PWD 'wrangler.jsonc'; $t = [IO.File]::ReadAllText($p); $q = [char]34; $pat = '(' + $q + 'WEB_BASE_URL' + $q + '\s*:\s*' + $q + ')[^' + $q + ']*(' + $q + ')'; $t = [regex]::Replace($t, $pat, '${1}' + $u + '${2}'); [IO.File]::WriteAllText($p, $t, (New-Object System.Text.UTF8Encoding($false)))"

echo  [*] Step 4/4 - final deploy with secrets + WEB_BASE_URL ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$env:NO_COLOR='1'; & npx.cmd wrangler deploy 2>&1 | Out-String | Write-Output; exit $LASTEXITCODE"
if errorlevel 1 ( echo  [!] Final deploy failed. Run this file again after fixing the error above. & pause & exit /b 1 )

echo.
echo  ==========================================================
echo   Done! Health URL : %WORKER_URL%/health
echo   First start can take 1-3 minutes, then in Telegram send /panel.
echo   Logs: Cloudflare Dashboard -^> Workers ^& Pages -^> cyber-arena -^> Logs
echo   Note: stop any local bot window first ^(same token = polling conflict^).
echo  ==========================================================
echo.
pause
