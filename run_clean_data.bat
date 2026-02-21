@echo off
cd /d "%~dp0"
echo Installing dependencies...
pip install -r requirements.txt -q
echo Running data cleaning...
python scripts\clean_data.py
pause
