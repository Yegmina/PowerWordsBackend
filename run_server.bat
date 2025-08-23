@echo off
echo Starting Finnish Learning Game Backend...
echo.
echo Note: Make sure you have a .env file with your API keys configured.
echo If you don't have one, run: py setup.py
echo.
venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
