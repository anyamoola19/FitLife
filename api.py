"""
FitLife API — Cardio risk, diabetes risk, nutrition & activity bullets
=========================================================================
Run from project root: uvicorn api:app --reload
"""

from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent
MODELS_DIR = PROJECT_ROOT / "models"
GOLD_DIR = PROJECT_ROOT / "data" / "gold"

app = FastAPI(title="FitLife", description="Cardio & diabetes risk + nutrition & activity guidance")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load models and NHANES cohort at startup
_cardio_bundle = None
_diabetes_bundle = None
_nhanes_cohort = None


@app.on_event("startup")
def startup():
    path = GOLD_DIR / "features_nhanes_cohort.csv"
    global _nhanes_cohort
    if path.exists():
        _nhanes_cohort = pd.read_csv(path)
    else:
        _nhanes_cohort = pd.DataFrame()


def _load_models():
    global _cardio_bundle, _diabetes_bundle
    if _cardio_bundle is None:
        p = MODELS_DIR / "cardio_risk.joblib"
        if not p.exists():
            raise HTTPException(status_code=503, detail="Cardio model not found. Run scripts/model_building.py first.")
        _cardio_bundle = joblib.load(p)
    if _diabetes_bundle is None:
        p = MODELS_DIR / "diabetes_risk.joblib"
        if not p.exists():
            raise HTTPException(status_code=503, detail="Diabetes model not found. Run scripts/model_building.py first.")
        _diabetes_bundle = joblib.load(p)




class AssessRequest(BaseModel):
    age: float = Field(..., ge=1, le=120)
    sex: str = Field(..., pattern="^(M|F|Male|Female)$")
    bmi: float = Field(..., ge=10, le=70)
    systolic_bp: float | None = Field(None, ge=60, le=250)
    diastolic_bp: float | None = Field(None, ge=40, le=200)
    hypertension: int = Field(0, ge=0, le=1)
    cholesterol_ordinal: int = Field(0, ge=0, le=2)
    glucose_ordinal: int = Field(0, ge=0, le=2)
    smoking: int = Field(0, ge=0, le=1)
    heart_disease: int = Field(0, ge=0, le=1)
    hba1c: float | None = Field(None, ge=0, le=20)
    blood_glucose: float | None = Field(None, ge=0, le=500)


class ActivityHRGuidance(BaseModel):
    max_hr: int
    moderate_bpm_min: int
    moderate_bpm_max: int
    vigorous_bpm_min: int
    vigorous_bpm_max: int
    minutes_per_session: int = 30
    minutes_per_week_moderate: int = 150


class CalorieGoal(BaseModel):
    min_kcal: int
    max_kcal: int


class BurnEstimate(BaseModel):
    """Estimated daily burn (TDEE) and BMR from age, sex, BMI (assumed height 1.7 m)."""
    bmr_kcal: int
    tdee_kcal: int
    estimated_weight_kg: float


class AssessResponse(BaseModel):
    cardio_risk: float
    diabetes_risk: float
    nutrition_bullets: list[str]
    activity_bullets: list[str]
    activity_hr_guidance: ActivityHRGuidance | None = None
    calorie_goal: CalorieGoal | None = None
    burn_estimate: BurnEstimate | None = None


def _sex_encoded(sex: str) -> int:
    return 1 if sex.upper().startswith("M") else 0


def _hr_zones(age: float) -> tuple[int, int, int, int, int]:
    """Max HR (220 - age), then moderate min/max (50–70%), vigorous min/max (70–85%)."""
    age = max(15, min(100, int(age)))
    max_hr = 220 - age
    mod_lo = int(max_hr * 0.50)
    mod_hi = int(max_hr * 0.70)
    vig_lo = int(max_hr * 0.70)
    vig_hi = int(max_hr * 0.85)
    return max_hr, mod_lo, mod_hi, vig_lo, vig_hi


def _burn_estimate(age: float, sex: str, bmi: float) -> BurnEstimate:
    """BMR (Mifflin-St Jeor) and TDEE using assumed height 1.7 m, activity factor 1.4."""
    height_m = 1.7
    weight_kg = bmi * (height_m ** 2)
    age = max(18, min(100, int(age)))
    # Mifflin-St Jeor: BMR = 10*weight + 6.25*height_cm - 5*age + s (s: M +5, F -161)
    height_cm = height_m * 100
    s = 5 if sex.upper().startswith("M") else -161
    bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + s
    bmr = max(800, min(4000, bmr))
    tdee = bmr * 1.4  # light activity default
    return BurnEstimate(
        bmr_kcal=int(round(bmr)),
        tdee_kcal=int(round(tdee)),
        estimated_weight_kg=round(weight_kg, 1),
    )


def _calorie_goal(age: float, bmi: float) -> tuple[int, int]:
    """Return (min_kcal, max_kcal) for daily goal based on age and BMI."""
    if age < 19:
        cal_lo, cal_hi = 1800, 2400
    elif age < 51:
        cal_lo, cal_hi = 2000, 2600
    else:
        cal_lo, cal_hi = 1800, 2200
    if bmi >= 30:
        return cal_lo, cal_lo + 200
    return cal_lo, cal_hi


def _nutrition_bullets(
    age: float,
    bmi: float,
    hypertension: int,
    cholesterol_ordinal: int,
    glucose_ordinal: int,
    smoking: int,
    cardio_risk: float,
    diabetes_risk: float,
    systolic_bp: float | None,
    diastolic_bp: float | None,
) -> list[str]:
    bullets = []
    cal_lo, cal_hi = _calorie_goal(age, bmi)
    if bmi < 18.5:
        bullets.append(f"Aim for enough calories to reach a healthy weight (around {cal_lo}–{cal_hi} kcal/day for your age). Focus on nutrient-dense foods.")
    elif bmi >= 30:
        bullets.append(f"A modest calorie target (around {cal_lo}–{cal_hi} kcal/day) with plenty of protein and fiber can support weight and metabolic health.")
    elif bmi >= 25:
        bullets.append(f"Aim for around {cal_lo}–{cal_hi} kcal daily; a small deficit can help if you're working toward a lower weight.")
    else:
        bullets.append(f"Aim for around {cal_lo}–{cal_hi} kcal daily to maintain energy and health (typical for your age).")
    # Sodium by BP and risk
    high_bp = (
        (systolic_bp is not None and systolic_bp >= 130)
        or (diastolic_bp is not None and diastolic_bp >= 85)
        or hypertension
    )
    if high_bp or cardio_risk >= 0.5:
        bullets.append("Keep sodium under 2,300 mg per day (ideally under 1,500 mg if you have high blood pressure). Limit processed and packaged foods.")
    else:
        bullets.append("Keep sodium under 2,300 mg per day to support heart health.")
    # Fiber — more if cholesterol or glucose concerns
    fib_min = 28 if (cholesterol_ordinal >= 1 or glucose_ordinal >= 1 or diabetes_risk >= 0.5) else 25
    bullets.append(f"Get at least {fib_min} g of fiber from vegetables, fruits, whole grains, and legumes.")
    if cholesterol_ordinal >= 1 or cardio_risk >= 0.5:
        bullets.append("Choose heart-friendly fats: olive oil, nuts, avocados; limit saturated fat (full-fat dairy, fatty meats).")
    if diabetes_risk >= 0.5 or glucose_ordinal >= 1:
        bullets.append("Spread carbs across the day and pair with protein and fiber to help manage blood sugar.")
    if smoking:
        bullets.append("Eating plenty of fruits and vegetables can support your body while you work on quitting smoking.")
    return bullets


def _activity_bullets(
    cardio_risk: float,
    diabetes_risk: float,
    age: float,
    bmi: float,
    heart_disease: int,
) -> tuple[list[str], ActivityHRGuidance | None]:
    bullets = []
    max_hr, mod_lo, mod_hi, vig_lo, vig_hi = _hr_zones(age)
    hr_guidance = ActivityHRGuidance(
        max_hr=max_hr,
        moderate_bpm_min=mod_lo,
        moderate_bpm_max=mod_hi,
        vigorous_bpm_min=vig_lo,
        vigorous_bpm_max=vig_hi,
        minutes_per_session=30,
        minutes_per_week_moderate=150,
    )
    if heart_disease:
        bullets.append("Stick to activities cleared by your doctor: often walking, light stretching, and supervised cardiac rehab.")
        hr_guidance = None
    elif cardio_risk >= 0.5:
        bullets.append("Stick to gentle activity: walking, chair exercises, and light stretching. Avoid high intensity until cleared by your doctor.")
        hr_guidance = None
    else:
        if age < 18:
            bullets.append("Aim for at least 60 minutes of moderate-to-vigorous activity most days (play, sports, active transport).")
        elif age >= 65:
            bullets.append(
                f"Aim for 150 minutes per week in the moderate heart rate zone (about {mod_lo}–{mod_hi} bpm for your age). "
                "Aim for at least 30 minutes per session. Add strength and balance on 2+ days."
            )
        else:
            bullets.append(
                f"Aim for 150 minutes per week of moderate activity: heart rate in the moderate zone (about {mod_lo}–{mod_hi} bpm for your age). "
                f"Aim for at least 30 minutes per session. Vigorous zone (about {vig_lo}–{vig_hi} bpm) counts double (75 min/week)."
            )
    if bmi >= 30:
        bullets.append("Low-impact options (walking, swimming, cycling) are easier on joints while you build fitness.")
    if diabetes_risk >= 0.5:
        bullets.append("Regular movement helps blood sugar — try a short walk after meals.")
    if age >= 50:
        bullets.append("Include muscle-strengthening activities (e.g. resistance bands, bodyweight) at least 2 days a week.")
    if age >= 65:
        bullets.append("Include balance exercises (e.g. standing on one foot, heel-to-toe walk) to reduce fall risk.")
    if not bullets:
        bullets.append(
            f"Build movement into your day. For structured cardio: aim for 150 min/week in the moderate zone ({mod_lo}–{mod_hi} bpm), 30+ min per session."
        )
    return bullets, hr_guidance


@app.get("/")
def root():
    return {"message": "FitLife API", "docs": "/docs", "assess": "POST /assess"}


@app.post("/assess", response_model=AssessResponse)
def assess(req: AssessRequest):
    _load_models()
    fn_c = _cardio_bundle["feature_names"]
    fn_d = _diabetes_bundle["feature_names"]

    # Build cardio input (same order as feature_names)
    row_c = {}
    for f in fn_c:
        if f == "age":
            row_c[f] = req.age
        elif f == "sex_encoded":
            row_c[f] = _sex_encoded(req.sex)
        elif f == "bmi":
            row_c[f] = req.bmi
        elif f == "systolic_bp":
            row_c[f] = float(req.systolic_bp) if req.systolic_bp is not None else 120.0
        elif f == "diastolic_bp":
            row_c[f] = float(req.diastolic_bp) if req.diastolic_bp is not None else 80.0
        elif f == "cholesterol_ordinal":
            row_c[f] = req.cholesterol_ordinal
        elif f == "glucose_ordinal":
            row_c[f] = req.glucose_ordinal
        elif f == "smoking":
            row_c[f] = req.smoking
        elif f == "hypertension":
            row_c[f] = req.hypertension
        else:
            row_c[f] = 0
    X_c = pd.DataFrame([row_c])
    X_c = X_c[fn_c]
    X_c_s = _cardio_bundle["scaler"].transform(X_c)
    cardio_prob = float(_cardio_bundle["model"].predict_proba(X_c_s)[0, 1])

    # Build diabetes input
    hba1c = req.hba1c if req.hba1c is not None else 5.5
    blood_glucose = req.blood_glucose if req.blood_glucose is not None else 100.0
    row_d = {}
    for f in fn_d:
        if f == "age":
            row_d[f] = req.age
        elif f == "sex_encoded":
            row_d[f] = _sex_encoded(req.sex)
        elif f == "bmi":
            row_d[f] = req.bmi
        elif f == "hypertension":
            row_d[f] = req.hypertension
        elif f == "heart_disease":
            row_d[f] = req.heart_disease
        elif f == "hba1c":
            row_d[f] = hba1c
        elif f == "blood_glucose":
            row_d[f] = blood_glucose
        elif f == "smoking_encoded":
            row_d[f] = 1 if req.smoking else 0
        else:
            row_d[f] = 0
    X_d = pd.DataFrame([row_d])
    X_d = X_d[fn_d]
    X_d_s = _diabetes_bundle["scaler"].transform(X_d)
    diabetes_prob = float(_diabetes_bundle["model"].predict_proba(X_d_s)[0, 1])

    nutrition_bullets = _nutrition_bullets(
        req.age, req.bmi, req.hypertension, req.cholesterol_ordinal, req.glucose_ordinal,
        req.smoking, cardio_prob, diabetes_prob,
        req.systolic_bp, req.diastolic_bp,
    )
    activity_bullets, activity_hr_guidance = _activity_bullets(
        cardio_prob, diabetes_prob, req.age, req.bmi, req.heart_disease,
    )
    cal_min, cal_max = _calorie_goal(req.age, req.bmi)
    burn = _burn_estimate(req.age, req.sex, req.bmi)
    return AssessResponse(
        cardio_risk=round(cardio_prob, 4),
        diabetes_risk=round(diabetes_prob, 4),
        nutrition_bullets=nutrition_bullets,
        activity_bullets=activity_bullets,
        activity_hr_guidance=activity_hr_guidance,
        calorie_goal=CalorieGoal(min_kcal=cal_min, max_kcal=cal_max),
        burn_estimate=burn,
    )
