@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Falta el entorno. Sigue la instalacion del README para crear .venv.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run "app\streamlit_app.py" --server.address localhost
if errorlevel 1 pause
