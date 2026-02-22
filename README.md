# FitLife

Health app for **cardiovascular** and **diabetes risk**, with **nutrition** and **activity** guidance. Uses a two-model system (cardio + diabetes) plus NHANES dietary data to return risk scores and personalized bullets.

---

## What it does

- **Cardio risk** — Probability of cardiovascular disease (from BP, age, BMI, cholesterol, smoking, etc.)
- **Diabetes risk** — Probability of diabetes (from HbA1c, blood glucose, hypertension, heart disease, etc.)
- **Nutrition bullets** — Diet tips (calories, sodium, fiber; risk-based advice)
- **Activity bullets** — Movement tips (gentle vs moderate, walking, balance/strength for 65+)

All returned from a single **POST /assess** API call.

---

## Quick start

### 1. Setup

```bash
# Clone or open the project, then:
pip install -r requirements.txt
```

### 2. Run the pipeline (in order)

| Step | What it does | How to run |
|------|----------------|------------|
| **Data layer** | Bronze → Silver → Gold (cardio, diabetes, Framingham, NHANES) | `run_data_layer.bat` or `python scripts/data_layer.py` |
| **Models** | Trains cardio & diabetes models, saves them for the API | `run_model_building.bat` or `python scripts/model_building.py` |
| **API** | Serves risk scores + nutrition & activity bullets | `run_api.bat` or `python -m uvicorn api:app --reload` |

### 3. Run the API and frontend

1. **Start the API** (from project root):
   ```bash
   run_api.bat
   ```
   Or: `python -m uvicorn api:app --reload`

2. **Start the React frontend** (in another terminal):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open http://localhost:5173 — the app will proxy `/assess` to the API.

- **API docs (Swagger):** http://127.0.0.1:8000/docs  
- **API root:** http://127.0.0.1:8000/

**Example request (POST /assess):**

```json
{
  "age": 55,
  "sex": "M",
  "bmi": 28,
  "systolic_bp": 138,
  "diastolic_bp": 88,
  "hypertension": 1,
  "cholesterol_ordinal": 1,
  "glucose_ordinal": 0,
  "smoking": 0,
  "heart_disease": 0,
  "hba1c": 5.8,
  "blood_glucose": 105
}
```

**Example response:**

```json
{
  "cardio_risk": 0.42,
  "diabetes_risk": 0.15,
  "nutrition_bullets": ["Aim for around 2100 kcal daily...", "Keep sodium under 2,300 mg...", ...],
  "activity_bullets": ["Aim for at least 150 minutes of moderate activity...", ...]
}
```

---

## Data

- **Cardio:** `data/raw/cardio_train.csv` + Framingham (`framingham.csv`)
- **Diabetes:** `data/raw/diabetes_prediction_dataset.csv`
- **Nutrition + labs (same people):** NHANES (e.g. `DR1TOT_L.xpt`, `DEMO_L.xpt`, `BPXO_L.xpt`, `BMX_L.xpt`, `GHB_L.xpt`, `TCHOL_L.xpt`) in project root or `data/raw/`

Pipeline outputs go to `data/bronze/`, `data/silver/`, and `data/gold/`. Models are saved under `models/`.

---

## Project layout

```
FitLife/
├── api.py                 # FitLife API (FastAPI)
├── run_api.bat            # Start API
├── run_data_layer.bat     # Run data pipeline
├── run_model_building.bat
├── frontend/              # React (Vite) UI
│   ├── src/
│   │   ├── App.tsx        # Assessment form + results
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts     # Proxies /assess to API
├── scripts/
│   ├── data_layer.py      # Bronze → Silver → Gold
│   └── model_building.py  # Train & save cardio + diabetes models
├── data/
│   ├── raw/               # Input CSVs
│   ├── bronze/            # Raw copied
│   ├── silver/            # Canonical tables
│   └── gold/              # features_*.csv
├── models/                # cardio_risk.joblib, diabetes_risk.joblib
└── requirements.txt
```

---

## What’s next to complete the app

You already have: **data pipeline**, **trained models**, **API** with risk + nutrition + activity bullets, and **run scripts**. To make this a full app people can use end-to-end, consider:

| Priority | Item | Why |
|----------|------|-----|
| **High** | **Frontend (web or mobile)** | Right now only the API exists. Add a simple UI (e.g. React, Vue, or a single HTML page that calls `POST /assess`) so users can enter health data and see risk + nutrition + exercise focus areas. |
| **High** | **CORS** | If the frontend runs on another origin (e.g. `localhost:3000`), enable CORS in FastAPI so the browser can call the API. |
| **Medium** | **Structured goals** | Optionally extend the API to return concrete targets (e.g. “Walk 30 min, 5×/week”, “Sodium &lt; 2,300 mg/day”) in addition to bullets, so the app can show clear “focus on doing” items. |
| **Medium** | **Tests** | Add pytest (or similar) for the API (e.g. `POST /assess` with sample payload) and for critical parts of `data_layer.py` / `model_building.py` so changes don’t break the pipeline. |
| **Lower** | **Deployment** | Document or automate how to run in production (e.g. Docker, or `uvicorn` with workers) and where to put data/models. |
| **Optional** | **Saving assessments** | If you want “track over time,” add a simple DB or file store and endpoints to save/retrieve assessments per user or session. |

**Minimal path to “complete”:**  
1) Build a small frontend that posts to `/assess` and displays cardio/diabetes risk plus nutrition and activity bullets.  
2) Enable CORS if the frontend is on a different port.  
3) Optionally add a few API tests and structured goals so users see clear things to focus on.

---

## Disclaimer

FitLife is for educational and demo use. It is not medical advice. Always consult a healthcare provider for health decisions.
