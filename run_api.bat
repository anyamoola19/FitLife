@echo off
cd /d "%~dp0"
echo Starting FitLife API...
echo Open http://127.0.0.1:8000/docs for interactive docs
python -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
pause
