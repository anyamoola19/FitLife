# Layer 2 — Feature Engineering Outputs

Feature-enhanced datasets for VitalSteps. Run `python scripts/feature_engineering.py` (or `run_feature_engineering.bat`) after Layer 1 cleaning.

## Feature Reference

| Feature | Description | Why It Matters |
|---------|-------------|----------------|
| **Comorbidity Score** | Count and weighted severity of co-occurring conditions | Multi-condition users need more conservative recommendations |
| **Mobility Limitation Index** | Composite of age, BMI, inactivity, cardiac status (proxies for joint pain, balance, fall risk) | Core input for safe exercise type selection |
| **Cardiovascular Load Tolerance** | `safe_hr_min`, `safe_hr_max`, `cv_load_tolerance_zone` — estimated safe heart rate range | Prevents dangerous overexertion in heart patients |
| **Bone Stress Risk Score** | Derived from age, sex, BMI, activity (proxies for osteoporosis/fall risk) | Flags exercises that risk fracture |
| **Glycemic Activity Response** | Estimated blood sugar sensitivity to activity | Critical for diabetes management during exercise |
| **Dropout Risk Score** | Composite of comorbidity, inactivity, age, smoking | Predicts who needs extra support to stay engaged |

## Data Limitations (Proxies Used)

- **Mobility Limitation Index**: No direct joint pain, balance, or fall history. Uses age, BMI, `physically_active`, and cardiac status.
- **Bone Stress Risk Score**: No DEXA or fracture data. Uses age, sex, BMI, and activity level.
- **Dropout Risk Score**: No social isolation or self-efficacy data. Uses comorbidity, prior inactivity, age, and smoking.

## Output Files

- `cardio_features.csv` — Cardiovascular dataset with all Layer 2 features
- `diabetes_features.csv` — Diabetes dataset with all Layer 2 features
