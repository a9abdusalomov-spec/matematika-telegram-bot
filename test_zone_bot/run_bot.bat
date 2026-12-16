@echo off
setlocal
cd /d "%~dp0"
call "..\.venv\Scripts\activate.bat"
python bot.py
if errorlevel 1 (
    echo.
    echo Bot ishlamadi. Yuqoridagi xato xabarini tekshiring.
)
pause
