@echo off
cd /d "%~dp0"
echo Running Layer 2 - Feature Engineering...
python scripts\feature_engineering.py
pause
