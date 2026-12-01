@echo off
cd /d "%~dp0"

where ollama >nul 2>nul
if errorlevel 1 (
    echo Installing Ollama...
    winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
)

echo Downloading AI model...
ollama pull qwen3.5:4b

echo Creating virtual environment...
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt

echo Setup complete. Now double-click run.bat
pause