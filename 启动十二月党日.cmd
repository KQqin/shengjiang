@echo off
setlocal
cd /d "%~dp0frontend" || exit /b 1
call preview-december.cmd
