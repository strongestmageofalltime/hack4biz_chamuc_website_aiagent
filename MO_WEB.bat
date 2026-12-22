@echo off
chcp 65001 >nul
title CapitalFlow AI - dang mo web
cd /d "%~dp0"
echo.
echo   CapitalFlow AI
echo.
set "VENV=.venv\Scripts\python.exe"
if not exist "%VENV%" goto setup
"%VENV%" -c "import importlib.util as u, sys; sys.exit(any(u.find_spec(m) is None for m in ('uvicorn','fastapi','sqlalchemy','alembic','argon2','openpyxl','httpx','pydantic_settings','python_multipart','tzdata')))" >nul 2>nul
if errorlevel 1 goto setup

:start
"%VENV%" -B manage.py start %*
if errorlevel 1 goto failed
timeout /t 8 >nul 2>nul
exit /b 0

:setup
echo   Lần đầu chạy trên máy này: đang cài đặt, cần mạng và mất vài phút.
set "PY="
py -3.14 -c "" >nul 2>nul
if not errorlevel 1 set "PY=py -3.14"
if defined PY goto havepy
python -c "import sys; sys.exit(sys.version_info < (3, 14))" >nul 2>nul
if not errorlevel 1 set "PY=python"
if not defined PY goto nopython
:havepy
if not exist "%VENV%" %PY% -m venv .venv
if not exist "%VENV%" goto failed
"%VENV%" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto nopackages
echo   Cài đặt xong.
echo.
goto start

:nopython
echo.
echo   Máy chưa có Python 3.14. Làm như sau:
echo   1. Tải Python 3.14 tại https://www.python.org/downloads/windows/
echo   2. Khi cài, đánh dấu ô "Add python.exe to PATH".
echo   3. Bấm đúp lại file MO_WEB.bat.
goto failed

:nopackages
echo.
echo   Chưa tải được thư viện. Kiểm tra mạng rồi bấm đúp lại MO_WEB.bat.

:failed
echo.
echo   Web chưa mở được. Chụp màn hình cửa sổ này và gửi lại để được hỗ trợ.
echo.
pause
exit /b 1
