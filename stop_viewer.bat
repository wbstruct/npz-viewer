@echo off
chcp 65001 >nul
title Stop NPZ Viewer
set PORT=8771

echo Stopping server on port %PORT% ...
for /f "tokens=5" %%P in ('netstat -ano -p tcp ^| findstr ":%PORT% " ^| findstr "LISTENING"') do (
    echo Kill PID %%P
    taskkill /PID %%P /F
)
echo Done.
timeout /t 2 /nobreak >nul
