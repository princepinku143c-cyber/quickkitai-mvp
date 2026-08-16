@echo off
REM ============================================================
REM QuickKitAI Laptop Agent - Chrome Remote Control (QUICK TUNNEL)
REM Run as ADMIN on your Windows laptop (double-click)
REM This connects your laptop Chrome (CDP port 9222) to VPS
REM FREE - uses Cloudflare quick tunnel, no billing
REM ============================================================

echo [1/4] Checking Chrome...
where chrome >nul 2>&1
if %errorlevel% neq 0 (
    echo Chrome not in PATH, trying default location...
    set CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe"
) else (
    set CHROME=chrome
)

echo [2/4] Launching Chrome with Remote Debugging (port 9222)...
start "" %CHROME% --remote-debugging-port=9222 --user-data-dir="%USERPROFILE%\ChromeDebug"
timeout /t 3 >nul
echo    Chrome launched in remote mode.

echo [3/4] Checking cloudflared...
where cloudflared >nul 2>&1
if %errorlevel% neq 0 (
    echo    Downloading cloudflared...
    powershell -Command "Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile '%USERPROFILE%\cloudflared.exe'"
    set CF=%USERPROFILE%\cloudflared.exe
) else (
    set CF=cloudflared
)

echo [4/4] Starting quick tunnel (gives you a URL)...
echo    Your Chrome is now reachable from VPS securely.
echo    COPY the URL shown below and send it to the agent.
echo    Keep this window OPEN. Close to disconnect.
%CF% tunnel --url http://localhost:9222

pause
