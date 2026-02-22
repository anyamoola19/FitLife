@echo off
cd /d "%~dp0"
echo Running Data Layer - Bronze -> Silver -> Gold...
python scripts\data_layer.py
pause
