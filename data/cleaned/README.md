# Cleaned Data

This folder contains cleaned datasets for the FitLife project.

## How to generate

From the project root:

```bash
pip install -r requirements.txt
python scripts/clean_data.py
```

## Output files

| File | Source | Description |
|------|--------|-------------|
| `cardio_cleaned.csv` | cardio_train.csv | Cardiovascular data with valid BP, height, weight, age 18–100 |
| `diabetes_cleaned.csv` | diabetes_prediction_dataset.csv | Diabetes prediction data, adults 18+, valid BMI/glucose |
| `heart_disease_cleaned.csv` | 4 heart-disease .data files | Combined Cleveland, Hungarian, Switzerland, VA datasets |

## Cleaning steps applied

### Cardio
- Age converted from days to years
- Duplicates removed
- Blood pressure: ap_hi > ap_lo, systolic 70–250, diastolic 40–150 mmHg
- Height 100–250 cm, weight 30–300 kg
- Age 18–100 years

### Diabetes
- Duplicates removed
- Age 18–120
- BMI 10–70, HbA1c 3.5–15%, blood glucose 40–400 mg/dL
- "No Info" → "Unknown" for smoking_history

### Heart disease
- Combined 4 sources with source column
- Missing values (? and -9) handled
- Binary target: heart_disease (0/1)
- Valid ranges for age, trestbps, chol, thalach, oldpeak
