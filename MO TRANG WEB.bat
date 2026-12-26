@echo off
chcp 65001 >nul
title Quan ly sang kien - KHCN (giu cua so nay mo)
cd /d "%~dp0"
set "PY=%LocalAppData%\Programs\Python\Python312\python.exe"
if exist "%PY%" goto chay
where py >nul 2>nul && set "PY=py" && goto chay
where python >nul 2>nul && set "PY=python" && goto chay
echo Khong tim thay Python tren may nay.
pause
exit /b 1
:chay
"%PY%" -X utf8 may_chu.py
if errorlevel 1 pause
