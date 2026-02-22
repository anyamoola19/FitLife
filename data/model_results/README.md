# Model Results

Two-model system for FitLife: Cardiovascular + Diabetes risk for seniors.

## Pipeline

1. **Data Layer** (`run_data_layer.bat` or `python scripts/data_layer.py`)
   - Bronze: raw cardio_train, diabetes_prediction_dataset, framingham
   - Silver: canonical tables (person, vitals, labs, nutrition, outcomes)
   - Gold: features_cardio, features_diabetes, features_nutrition

2. **Model Building** (`run_model_building.bat` or `python scripts/model_building.py`)
   - Cardio model: predicts cardiovascular_disease
   - Diabetes model: predicts has_diabetes
   - Models: Logistic Regression, XGBoost, LightGBM

## Output

- `model_comparison.csv` — F1, AUC-ROC, Accuracy for each model and task
- `models/cardio_risk.joblib`, `models/diabetes_risk.joblib` — Saved for API

## API

Run `run_api.bat` or `uvicorn api:app --reload` from project root.  
POST `/assess` with age, sex, bmi, BP, labs, etc. → returns cardio_risk, diabetes_risk, nutrition_bullets, activity_bullets.  
Docs: http://127.0.0.1:8000/docs
