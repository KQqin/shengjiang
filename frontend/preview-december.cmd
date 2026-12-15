@echo off
setlocal
cd /d "%~dp0"
title December classroom
if not exist dist\build\h5\index.html (
  call node_modules\.bin\uni.cmd build -p h5
  if errorlevel 1 goto fail
)
node preview-december.mjs
if not errorlevel 1 exit /b
:fail
echo Could not start the classroom. See the error above.
pause
exit /b 1
