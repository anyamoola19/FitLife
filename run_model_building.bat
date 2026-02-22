@echo off
cd /d "%~dp0"
echo Running Model Building - Cardio + Diabetes two-model system...
echo (Run run_data_layer.bat first if gold features are missing)
python scripts\model_building.py
pause
