@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".local\itime-home\python\python.exe" (
 echo 缺少本机运行环境，请按 README.md 完成安装。
 pause
 exit /b 1
)
".local\itime-home\python\python.exe" -X utf8 "scripts\itime_home.py" silent
if errorlevel 1 (
 pause
 exit /b 1
)
start "" "http://127.0.0.1:18765/admin/login"
