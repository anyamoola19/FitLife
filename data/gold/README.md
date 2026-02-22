# Gold — Feature Tables

Output of `scripts/data_layer.py`. Used by `scripts/model_building.py`.

- **features_cardio.csv** — BP, age, BMI, cholesterol, glucose, smoking, hypertension → cardiovascular_disease (cardio_train + Framingham)
- **features_diabetes.csv** — age, BMI, hba1c, blood_glucose, hypertension, heart_disease → has_diabetes
- **features_nutrition.csv** — NHANES dietary recall (calories, carbs, sugar, sodium, fiber)
