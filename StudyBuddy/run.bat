@echo off
cd /d "%~dp0"
start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
timeout /t 5 >nul
call .venv\Scripts\activate
start http://127.0.0.1:5000
python app.py
pause