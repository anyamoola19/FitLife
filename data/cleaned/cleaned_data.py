"""
VitalSteps — Dataset Cleaning Script
Datasets: cardio_train.csv + diabetes_prediction_dataset.csv
"""

import pandas as pd
import numpy as np

# ─────────────────────────────────────────
# 1. CARDIO DATASET
# ─────────────────────────────────────────
print("=" * 50)
print("CLEANING: cardio_train.csv")
print("=" * 50)

cardio = pd.read_csv("C:\\Users\\sabre\\FitLife\\data\\raw\\cardio_train.csv", sep=';')
print(f"Raw shape: {cardio.shape}")

# --- Drop ID column (not a feature) ---
cardio.drop(columns=['id'], inplace=True)

# --- Convert age from days → years ---
cardio['age'] = (cardio['age'] / 365.25).round(1)
print(f"Age range after conversion: {cardio['age'].min():.1f} – {cardio['age'].max():.1f} years")

# --- Remove physiologically impossible blood pressure values ---
# Normal human range: systolic 60–250, diastolic 40–200; systolic must be > diastolic
before = len(cardio)
cardio = cardio[
    (cardio['ap_hi'] >= 60)  & (cardio['ap_hi'] <= 250) &
    (cardio['ap_lo'] >= 40)  & (cardio['ap_lo'] <= 200) &
    (cardio['ap_hi'] > cardio['ap_lo'])
]
print(f"Rows removed (bad BP values): {before - len(cardio)}")

# --- Remove impossible height / weight values ---
before = len(cardio)
cardio = cardio[
    (cardio['height'] >= 100) & (cardio['height'] <= 220) &
    (cardio['weight'] >= 30)  & (cardio['weight'] <= 200)
]
print(f"Rows removed (bad height/weight): {before - len(cardio)}")

# --- Derive BMI ---
cardio['bmi'] = (cardio['weight'] / (cardio['height'] / 100) ** 2).round(1)

# --- Remove outlier BMIs (clinical range 10–70) ---
before = len(cardio)
cardio = cardio[(cardio['bmi'] >= 10) & (cardio['bmi'] <= 70)]
print(f"Rows removed (BMI outliers): {before - len(cardio)}")

# --- Map categorical codes to readable labels ---
cardio['gender'] = cardio['gender'].map({1: 'Female', 2: 'Male'})

cardio['cholesterol'] = cardio['cholesterol'].map({
    1: 'Normal', 2: 'Above Normal', 3: 'Well Above Normal'
})

cardio['gluc'] = cardio['gluc'].map({
    1: 'Normal', 2: 'Above Normal', 3: 'Well Above Normal'
})

# --- Rename columns for clarity ---
cardio.rename(columns={
    'ap_hi':   'systolic_bp',
    'ap_lo':   'diastolic_bp',
    'gluc':    'glucose_level',
    'smoke':   'smoker',
    'alco':    'alcohol_user',
    'active':  'physically_active',
    'cardio':  'cardiovascular_disease'
}, inplace=True)

# --- Derived clinical features for VitalSteps ---

# Hypertension flag (Stage 1: systolic ≥130 or diastolic ≥80)
cardio['hypertension'] = (
    (cardio['systolic_bp'] >= 130) | (cardio['diastolic_bp'] >= 80)
).astype(int)

# Rough cardiovascular load tolerance (simplified Karvonen-style safe HR ceiling)
# Safe max HR zone ≈ 50–70% of (220 - age), capped conservatively for hypertensive patients
cardio['safe_hr_max'] = (
    (220 - cardio['age']) *
    cardio['hypertension'].map({0: 0.70, 1: 0.60})
).round(0).astype(int)

# BMI category
cardio['bmi_category'] = pd.cut(
    cardio['bmi'],
    bins=[0, 18.5, 25, 30, 70],
    labels=['Underweight', 'Normal', 'Overweight', 'Obese']
)

# Comorbidity score (simple count for cardio dataset)
cardio['comorbidity_score'] = (
    cardio['hypertension'] +
    (cardio['cholesterol'] != 'Normal').astype(int) +
    (cardio['glucose_level'] != 'Normal').astype(int)
)

print(f"\nFinal cardio shape: {cardio.shape}")
print(cardio.head(3).to_string())

cardio.to_csv('cardio_clean.csv', index=False)
print("\n✓ Saved: cardio_clean.csv")


# ─────────────────────────────────────────
# 2. DIABETES DATASET
# ─────────────────────────────────────────
print("\n" + "=" * 50)
print("CLEANING: diabetes_prediction_dataset.csv")
print("=" * 50)

diabetes = pd.read_csv("C:\\Users\\sabre\\FitLife\\data\\raw\\diabetes_prediction_dataset.csv")
print(f"Raw shape: {diabetes.shape}")

# --- Remove 'Other' gender (only 18 rows — too few to be meaningful) ---
before = len(diabetes)
diabetes = diabetes[diabetes['gender'] != 'Other']
print(f"Rows removed (gender='Other'): {before - len(diabetes)}")

# --- Remove unrealistically young ages (< 1 year old — likely data entry errors) ---
before = len(diabetes)
diabetes = diabetes[diabetes['age'] >= 1]
print(f"Rows removed (age < 1): {before - len(diabetes)}")

# --- Remove implausible BMI values ---
before = len(diabetes)
diabetes = diabetes[(diabetes['bmi'] >= 10) & (diabetes['bmi'] <= 70)]
print(f"Rows removed (BMI outliers): {before - len(diabetes)}")

# --- Standardise smoking_history ---
# Consolidate 'ever', 'former', 'not current' → 'former' for simplicity
# 'No Info' → np.nan so models can handle it explicitly
smoking_map = {
    'never':       'never',
    'current':     'current',
    'former':      'former',
    'ever':        'former',       # smoked at some point, not currently
    'not current': 'former',
    'No Info':     'unknown'
}
diabetes['smoking_history'] = diabetes['smoking_history'].map(smoking_map)

print(f"Smoking categories after consolidation:\n{diabetes['smoking_history'].value_counts().to_dict()}")

# --- Round age to whole number (it's stored as float) ---
diabetes['age'] = diabetes['age'].round(0).astype(int)

# --- Rename for clarity ---
diabetes.rename(columns={
    'HbA1c_level':          'hba1c',
    'blood_glucose_level':  'blood_glucose',
    'diabetes':             'has_diabetes'
}, inplace=True)

# --- Derived clinical features for VitalSteps ---

# Glycemic risk tier (based on HbA1c — standard clinical thresholds)
diabetes['glycemic_risk'] = pd.cut(
    diabetes['hba1c'],
    bins=[0, 5.7, 6.5, 100],
    labels=['Normal', 'Prediabetes', 'Diabetes Range']
)

# BMI category
diabetes['bmi_category'] = pd.cut(
    diabetes['bmi'],
    bins=[0, 18.5, 25, 30, 70],
    labels=['Underweight', 'Normal', 'Overweight', 'Obese']
)

# Comorbidity score
diabetes['comorbidity_score'] = (
    diabetes['hypertension'] +
    diabetes['heart_disease'] +
    diabetes['has_diabetes']
)

# Glycemic Activity Response proxy:
# Combines HbA1c and blood glucose into a 0–1 scaled sensitivity estimate
# Higher = more sensitive to blood sugar changes, needs closer monitoring during exercise
from sklearn.preprocessing import MinMaxScaler  # noqa: E402
scaler = MinMaxScaler()
diabetes['glycemic_activity_response'] = scaler.fit_transform(
    diabetes[['hba1c', 'blood_glucose']].values.mean(axis=1).reshape(-1, 1)
).round(3).flatten()

# Age group (useful for VitalSteps segmentation)
diabetes['age_group'] = pd.cut(
    diabetes['age'],
    bins=[0, 40, 60, 80, 120],
    labels=['Under 40', '40–60', '60–80', '80+']
)

print(f"\nFinal diabetes shape: {diabetes.shape}")
print(diabetes.head(3).to_string())

diabetes.to_csv('diabetes_clean.csv', index=False)
print("\n✓ Saved: diabetes_clean.csv")


# ─────────────────────────────────────────
# 3. SUMMARY REPORT
# ─────────────────────────────────────────
print("\n" + "=" * 50)
print("CLEANING SUMMARY")
print("=" * 50)

print(f"""
cardio_clean.csv
  Rows:     {len(cardio):,}
  Columns:  {len(cardio.columns)}
  New cols: bmi, bmi_category, hypertension, safe_hr_max, comorbidity_score
  Target:   cardiovascular_disease

diabetes_clean.csv
  Rows:     {len(diabetes):,}
  Columns:  {len(diabetes.columns)}
  New cols: glycemic_risk, bmi_category, comorbidity_score, glycemic_activity_response, age_group
  Target:   has_diabetes

Both files are ready for feature engineering (Layer 2) and model training (Layer 3).
""")