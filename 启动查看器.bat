@echo off
chcp 65001 >nul
title NPZ Viewer

rem 以本 bat 所在目录为工具目录，文件夹改名或整体移动后仍可用
set "TOOLS=%~dp0"
set PORT=8771
set URL=http://127.0.0.1:%PORT%
rem 日志放临时目录，工具目录只读时也能启动
set "LOG=%TEMP%\npz_viewer.log"
set "STATUSFILE=%TEMP%\npz_viewer_status_%RANDOM%.txt"

set "PY="
where py >nul 2>&1
if %errorlevel%==0 set "PY=py -3"
if not defined PY (
    where python >nul 2>&1
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    echo 未找到 Python，请先安装 Python 3 并加入 PATH
    pause
    exit /b 1
)

echo ============================================
echo   NPZ Viewer
echo   Tool dir: %TOOLS%
echo   Log:      %LOG%
echo   Open %URL% in browser
echo ============================================
echo.

for /f "tokens=5" %%P in ('netstat -ano -p tcp ^| findstr ":%PORT% " ^| findstr "LISTENING"') do (
    echo Kill leftover PID %%P
    taskkill /PID %%P /F >nul 2>&1
)

start "NPZ-Viewer-Server" /min %PY% -u "%TOOLS%npz_viewer.py" --port %PORT% > "%LOG%" 2>&1

rem 最多等 30 秒，失败时显示日志而不是无限循环
set /a TRIES=0
:wait
set /a TRIES+=1
if %TRIES% GTR 30 goto failed
timeout /t 1 /nobreak >nul
powershell -NoProfile -Command "try { (Invoke-WebRequest -Uri '%URL%' -UseBasicParsing -TimeoutSec 2).StatusCode } catch { 0 }" > "%STATUSFILE%" 2>nul
set "STATUS="
set /p STATUS= < "%STATUSFILE%"
if "%STATUS%"=="200" goto ready
goto wait

:failed
del "%STATUSFILE%" >nul 2>&1
echo 启动失败，日志如下：
type "%LOG%"
echo.
pause
exit /b 1

:ready
del "%STATUSFILE%" >nul 2>&1
start "" "%URL%"
echo Server ready at %URL%
echo To stop: run stop_viewer.bat in this folder
echo.
