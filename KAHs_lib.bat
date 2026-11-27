@echo off
chcp 65001 >nul
title READBOOK
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Lan dau chay: dang cai dat moi truong, vui long cho mot chut...
    python -m venv .venv || goto :error
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :error
)

rem Cho .venv biet code nam o src\code (python -m app, import translate/utils/management)
if not exist ".venv\Lib\site-packages\readbook.pth" (
    echo %~dp0src\code> ".venv\Lib\site-packages\readbook.pth"
)

".venv\Scripts\python.exe" -m app serve
if errorlevel 1 goto :error
exit /b 0

:error
echo.
echo Co loi xay ra. Chup man hinh cua so nay gui cho Claude de duoc ho tro.
pause
exit /b 1
